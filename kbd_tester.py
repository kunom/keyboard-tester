"""Print low-level keyboard events and the physical keyboard that sent them (Windows).

Combines a WH_KEYBOARD_LL hook (flags, injection, blocking) with Raw Input (source
device). Each hook event is matched with the Raw Input event that follows it.
No dependencies.

Usage:  py kbd_tester.py              log events
        py kbd_tester.py --no-start   log events; Win key does not open the Start menu
                                      (device info still available)
        py kbd_tester.py --block      log and swallow all keys. Blocked keys never
                                      produce Raw Input, so the device is unknown.
Quit with Ctrl+C.
"""
import argparse
import collections
import ctypes
import re
from ctypes import wintypes

user32 = ctypes.WinDLL("user32", use_last_error=True)
kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)

BLOCK = False      # set from the command line in main()
NO_START = False

# --- constants -------------------------------------------------------------------
WH_KEYBOARD_LL = 13
WM_INPUT, WM_TIMER = 0x00FF, 0x0113
WM_KEYDOWN, WM_KEYUP, WM_SYSKEYDOWN, WM_SYSKEYUP = 0x100, 0x101, 0x104, 0x105
LLKHF_EXTENDED, LLKHF_INJECTED, LLKHF_ALTDOWN, LLKHF_UP = 0x01, 0x10, 0x20, 0x80
RID_INPUT, RIDI_DEVICENAME, RIM_TYPEKEYBOARD = 0x10000003, 0x20000007, 1
RIDEV_INPUTSINK = 0x00000100
RI_KEY_BREAK, RI_KEY_E0 = 1, 2
KEYEVENTF_KEYUP = 0x2
HWND_MESSAGE = wintypes.HWND(-3)
VK_LWIN, VK_RWIN, VK_MASK = 0x5B, 0x5C, 0xFF  # 0xFF = unassigned "mask" key
OWN_MARK = 0x4B424454                         # dwExtraInfo tag for our own injected keys
RAW_TIMEOUT_MS = 250                          # hook events without Raw Input after this

MSG_NAMES = {WM_KEYDOWN: "KEYDOWN", WM_KEYUP: "KEYUP",
             WM_SYSKEYDOWN: "SYSKEYDOWN", WM_SYSKEYUP: "SYSKEYUP"}
VK_NAMES = {
    0x08: "BACK", 0x09: "TAB", 0x0D: "RETURN", 0x10: "SHIFT", 0x11: "CONTROL",
    0x12: "MENU(ALT)", 0x13: "PAUSE", 0x14: "CAPITAL", 0x1B: "ESCAPE", 0x20: "SPACE",
    0x21: "PRIOR", 0x22: "NEXT", 0x23: "END", 0x24: "HOME", 0x25: "LEFT", 0x26: "UP",
    0x27: "RIGHT", 0x28: "DOWN", 0x2C: "SNAPSHOT", 0x2D: "INSERT", 0x2E: "DELETE",
    0x5B: "LWIN", 0x5C: "RWIN", 0x5D: "APPS", 0x90: "NUMLOCK", 0x91: "SCROLL",
    0xA0: "LSHIFT", 0xA1: "RSHIFT", 0xA2: "LCONTROL", 0xA3: "RCONTROL",
    0xA4: "LMENU(LALT)", 0xA5: "RMENU(RALT)", 0xFF: "(none/Fn?)",
}
VK_NAMES.update({0x30 + i: chr(0x30 + i) for i in range(10)})
VK_NAMES.update({0x41 + i: chr(0x41 + i) for i in range(26)})
VK_NAMES.update({0x70 + i: f"F{i + 1}" for i in range(24)})
VK_NAMES.update({0x60 + i: f"NUMPAD{i}" for i in range(10)})


# --- structures ------------------------------------------------------------------
class KBDLLHOOKSTRUCT(ctypes.Structure):
    _fields_ = [("vkCode", wintypes.DWORD), ("scanCode", wintypes.DWORD),
                ("flags", wintypes.DWORD), ("time", wintypes.DWORD),
                ("dwExtraInfo", ctypes.c_size_t)]


LRESULT = ctypes.c_ssize_t
HOOKPROC = ctypes.WINFUNCTYPE(LRESULT, ctypes.c_int, wintypes.WPARAM, wintypes.LPARAM)
WNDPROC = ctypes.WINFUNCTYPE(LRESULT, wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM)


class WNDCLASSEXW(ctypes.Structure):
    _fields_ = [("cbSize", wintypes.UINT), ("style", wintypes.UINT), ("lpfnWndProc", WNDPROC),
                ("cbClsExtra", ctypes.c_int), ("cbWndExtra", ctypes.c_int),
                ("hInstance", wintypes.HINSTANCE), ("hIcon", wintypes.HICON),
                ("hCursor", wintypes.HANDLE), ("hbrBackground", wintypes.HBRUSH),
                ("lpszMenuName", wintypes.LPCWSTR), ("lpszClassName", wintypes.LPCWSTR),
                ("hIconSm", wintypes.HICON)]


class RAWINPUTDEVICE(ctypes.Structure):
    _fields_ = [("usUsagePage", wintypes.USHORT), ("usUsage", wintypes.USHORT),
                ("dwFlags", wintypes.DWORD), ("hwndTarget", wintypes.HWND)]


class RAWINPUTHEADER(ctypes.Structure):
    _fields_ = [("dwType", wintypes.DWORD), ("dwSize", wintypes.DWORD),
                ("hDevice", wintypes.HANDLE), ("wParam", wintypes.WPARAM)]


class RAWKEYBOARD(ctypes.Structure):
    _fields_ = [("MakeCode", wintypes.USHORT), ("Flags", wintypes.USHORT),
                ("Reserved", wintypes.USHORT), ("VKey", wintypes.USHORT),
                ("Message", wintypes.UINT), ("ExtraInformation", wintypes.ULONG)]


class RAWINPUT(ctypes.Structure):
    _fields_ = [("header", RAWINPUTHEADER), ("keyboard", RAWKEYBOARD)]


# --- API signatures --------------------------------------------------------------
user32.SetWindowsHookExW.argtypes = [ctypes.c_int, HOOKPROC, wintypes.HINSTANCE, wintypes.DWORD]
user32.SetWindowsHookExW.restype = wintypes.HHOOK
user32.CallNextHookEx.argtypes = [wintypes.HHOOK, ctypes.c_int, wintypes.WPARAM, wintypes.LPARAM]
user32.CallNextHookEx.restype = LRESULT
user32.UnhookWindowsHookEx.argtypes = [wintypes.HHOOK]
user32.DefWindowProcW.argtypes = [wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM]
user32.DefWindowProcW.restype = LRESULT
user32.RegisterClassExW.argtypes = [ctypes.POINTER(WNDCLASSEXW)]
user32.CreateWindowExW.argtypes = [wintypes.DWORD, wintypes.LPCWSTR, wintypes.LPCWSTR, wintypes.DWORD,
                                   ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int,
                                   wintypes.HWND, wintypes.HMENU, wintypes.HINSTANCE, wintypes.LPVOID]
user32.CreateWindowExW.restype = wintypes.HWND
user32.RegisterRawInputDevices.argtypes = [ctypes.POINTER(RAWINPUTDEVICE), wintypes.UINT, wintypes.UINT]
user32.GetRawInputData.argtypes = [wintypes.HANDLE, wintypes.UINT, wintypes.LPVOID,
                                   ctypes.POINTER(wintypes.UINT), wintypes.UINT]
user32.GetRawInputData.restype = wintypes.UINT
user32.GetRawInputDeviceInfoW.argtypes = [wintypes.HANDLE, wintypes.UINT, wintypes.LPVOID,
                                          ctypes.POINTER(wintypes.UINT)]
user32.GetRawInputDeviceInfoW.restype = wintypes.UINT
user32.GetKeyNameTextW.argtypes = [wintypes.LONG, wintypes.LPWSTR, ctypes.c_int]
user32.keybd_event.argtypes = [wintypes.BYTE, wintypes.BYTE, wintypes.DWORD, ctypes.c_size_t]
user32.SetTimer.argtypes = [wintypes.HWND, ctypes.c_size_t, wintypes.UINT, wintypes.LPVOID]
kernel32.GetModuleHandleW.restype = wintypes.HMODULE
kernel32.GetTickCount.restype = wintypes.DWORD

# --- state -----------------------------------------------------------------------
Pending = collections.namedtuple("Pending", "text scan e0 up tick")
pending = collections.deque()   # hook events waiting for their Raw Input counterpart
device_cache = {}
ctrl_down = set()


def key_name(scan, e0):
    buf = ctypes.create_unicode_buffer(64)
    return buf.value if user32.GetKeyNameTextW((scan << 16) | (e0 << 24), buf, 64) else "?"


def device_label(hdev):
    if not hdev:
        return "<injected/none>"
    if hdev not in device_cache:
        size = wintypes.UINT(0)
        user32.GetRawInputDeviceInfoW(hdev, RIDI_DEVICENAME, None, ctypes.byref(size))
        buf = ctypes.create_unicode_buffer(size.value + 1)
        user32.GetRawInputDeviceInfoW(hdev, RIDI_DEVICENAME, buf, ctypes.byref(size))
        path = buf.value
        m = re.search(r"VID_([0-9A-F]{4})&PID_([0-9A-F]{4})(?:&MI_([0-9A-F]{2}))?", path, re.I)
        if m:
            label = f"VID={m[1]} PID={m[2]}" + (f" MI={m[3]}" if m[3] else "")
        else:  # e.g. ACPI#HPQ8002 = built-in laptop keyboard
            label = "#".join(path.lstrip("\\?").split("#")[:2]) or path
        device_cache[hdev] = label = f"[{hdev:#x}] {label}"
        print(f"  (new device {label}  path: {path})", flush=True)
    return device_cache[hdev]


def emit(text, dev):
    print(f"{text} dev={dev}", flush=True)


def flush_pending(older_than_ms=None):
    now = kernel32.GetTickCount()
    while pending and (older_than_ms is None or now - pending[0].tick > older_than_ms):
        emit(pending.popleft().text, "? (no raw input)")


# --- low-level hook --------------------------------------------------------------
@HOOKPROC
def hook(nCode, wParam, lParam):
    if nCode != 0:
        return user32.CallNextHookEx(None, nCode, wParam, lParam)
    k = KBDLLHOOKSTRUCT.from_address(lParam)
    if k.dwExtraInfo == OWN_MARK:  # our own mask key: pass through silently
        return user32.CallNextHookEx(None, nCode, wParam, lParam)

    e0 = 1 if k.flags & LLKHF_EXTENDED else 0
    up = bool(k.flags & LLKHF_UP)
    flags = ",".join(n for bit, n in ((LLKHF_EXTENDED, "EXT"), (LLKHF_INJECTED, "INJ"),
                                      (LLKHF_ALTDOWN, "ALT"), (LLKHF_UP, "UP")) if k.flags & bit)
    text = (f"{MSG_NAMES.get(wParam, hex(wParam)):<10} "
            f"vk=0x{k.vkCode:02X} {VK_NAMES.get(k.vkCode, ''):<12} "
            f"scan=0x{k.scanCode:02X}{' (E0)' if e0 else '     '} "
            f"name={key_name(k.scanCode, e0)!r:<16} flags=0x{k.flags:02X} {flags:<12}")

    # Ctrl+C quits (the message loop blocks the normal KeyboardInterrupt)
    if k.vkCode in (0xA2, 0xA3):
        (ctrl_down.discard if up else ctrl_down.add)(k.vkCode)
    elif k.vkCode == 0x43 and not up and ctrl_down:
        flush_pending()
        user32.PostQuitMessage(0)
        return 1

    if BLOCK:
        emit(text, "? (blocked, no raw input)")
        return 1

    pending.append(Pending(text, k.scanCode, e0, up, kernel32.GetTickCount()))
    if NO_START and k.vkCode in (VK_LWIN, VK_RWIN) and not up:
        # A key event between Win down and Win up stops the Start menu from opening
        user32.keybd_event(VK_MASK, 0, 0, OWN_MARK)
        user32.keybd_event(VK_MASK, 0, KEYEVENTF_KEYUP, OWN_MARK)
    return user32.CallNextHookEx(None, nCode, wParam, lParam)


# --- raw input window ------------------------------------------------------------
def on_raw_input(lparam):
    size = wintypes.UINT(0)
    hdr = ctypes.sizeof(RAWINPUTHEADER)
    user32.GetRawInputData(lparam, RID_INPUT, None, ctypes.byref(size), hdr)
    buf = ctypes.create_string_buffer(size.value)
    if user32.GetRawInputData(lparam, RID_INPUT, buf, ctypes.byref(size), hdr) != size.value:
        return
    ri = RAWINPUT.from_buffer(buf)
    if ri.header.dwType != RIM_TYPEKEYBOARD:
        return
    kb = ri.keyboard
    if kb.ExtraInformation == OWN_MARK:
        return
    dev = device_label(ri.header.hDevice)
    e0 = 1 if kb.Flags & RI_KEY_E0 else 0
    up = bool(kb.Flags & RI_KEY_BREAK)

    for i, p in enumerate(pending):
        if p.scan == kb.MakeCode and p.e0 == e0 and p.up == up:
            for _ in range(i):  # older events that never got raw input
                emit(pending.popleft().text, "? (no raw input)")
            emit(pending.popleft().text, dev)
            return
    # Raw input without a hook event (should be rare)
    emit(f"{MSG_NAMES.get(kb.Message, hex(kb.Message)):<10} vk=0x{kb.VKey:02X} (raw only)  "
         f"scan=0x{kb.MakeCode:02X}{' (E0)' if e0 else '     '} "
         f"name={key_name(kb.MakeCode, e0)!r:<16}", dev)


@WNDPROC
def wndproc(hwnd, msg, wparam, lparam):
    if msg == WM_INPUT:
        on_raw_input(lparam)
    elif msg == WM_TIMER:
        flush_pending(RAW_TIMEOUT_MS)
    return user32.DefWindowProcW(hwnd, msg, wparam, lparam)


def create_raw_input_window():
    hinst = kernel32.GetModuleHandleW(None)
    wc = WNDCLASSEXW(cbSize=ctypes.sizeof(WNDCLASSEXW), lpfnWndProc=wndproc,
                     hInstance=hinst, lpszClassName="KbdTesterRawInputSink")
    if not user32.RegisterClassExW(ctypes.byref(wc)):
        raise ctypes.WinError(ctypes.get_last_error())
    hwnd = user32.CreateWindowExW(0, wc.lpszClassName, "kbd_tester", 0, 0, 0, 0, 0,
                                  HWND_MESSAGE, None, hinst, None)
    if not hwnd:
        raise ctypes.WinError(ctypes.get_last_error())
    rid = RAWINPUTDEVICE(0x01, 0x06, RIDEV_INPUTSINK, hwnd)  # Generic Desktop / Keyboard
    if not user32.RegisterRawInputDevices(ctypes.byref(rid), 1, ctypes.sizeof(rid)):
        raise ctypes.WinError(ctypes.get_last_error())
    user32.SetTimer(hwnd, 1, 100, None)
    return hwnd


def parse_args():
    parser = argparse.ArgumentParser(
        description="Print low-level keyboard events and the physical keyboard that sent them. "
                    "Quit with Ctrl+C.")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--no-start", action="store_true",
                      help="keep the Win key from opening the Start menu "
                           "(device info still available)")
    mode.add_argument("--block", action="store_true",
                      help="swallow all keys; blocked keys produce no Raw Input, "
                           "so the device is unknown")
    return parser.parse_args()


def main():
    global BLOCK, NO_START
    args = parse_args()
    BLOCK, NO_START = args.block, args.no_start

    create_raw_input_window()
    h = user32.SetWindowsHookExW(WH_KEYBOARD_LL, hook, kernel32.GetModuleHandleW(None), 0)
    if not h:
        raise ctypes.WinError(ctypes.get_last_error())
    mode = " (BLOCKING input)" if BLOCK else " (Start menu suppressed)" if NO_START else ""
    print(f"Listening for keyboard events{mode}... Ctrl+C to quit.\n", flush=True)
    msg = wintypes.MSG()
    try:
        while user32.GetMessageW(ctypes.byref(msg), None, 0, 0) > 0:
            user32.TranslateMessage(ctypes.byref(msg))
            user32.DispatchMessageW(ctypes.byref(msg))
    finally:
        user32.UnhookWindowsHookEx(h)


if __name__ == "__main__":
    main()
