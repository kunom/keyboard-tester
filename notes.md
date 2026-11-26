# Special Keys

## Media Control

- Volume up:

    ```
    KEYDOWN    vk=0xAF              scan=0x00 (E0) name='?'              flags=0x11 EXT,INJ      t=1372750
    KEYUP      vk=0xAF              scan=0x00 (E0) name='?'              flags=0x91 EXT,INJ,UP   t=1372750
    ```

- Volume down:

    ```
    KEYDOWN    vk=0xAE              scan=0x00 (E0) name='?'              flags=0x11 EXT,INJ      t=1373125
    KEYUP      vk=0xAE              scan=0x00 (E0) name='?'              flags=0x91 EXT,INJ,UP   t=1373125
    ```

- Volume mute:

    ```
    KEYDOWN    vk=0xAD              scan=0x00 (E0) name='?'              flags=0x11 EXT,INJ      t=1470750
    KEYUP      vk=0xAD              scan=0x00 (E0) name='?'              flags=0x91 EXT,INJ,UP   t=1470828
    ```

- Play/Pause:

    ```
    KEYDOWN    vk=0xB3              scan=0x00 (E0) name='?'              flags=0x11 EXT,INJ      t=1473156
    KEYUP      vk=0xB3              scan=0x00 (E0) name='?'              flags=0x91 EXT,INJ,UP   t=1473328
    ```

- Stop:

    ```
    KEYDOWN    vk=0xB2              scan=0x00 (E0) name='?'              flags=0x11 EXT,INJ      t=1473812
    KEYUP      vk=0xB2              scan=0x00 (E0) name='?'              flags=0x91 EXT,INJ,UP   t=1473906
    ```

- Rewind:

    ```
    KEYDOWN    vk=0xB1              scan=0x00 (E0) name='?'              flags=0x11 EXT,INJ      t=1474484
    KEYUP      vk=0xB1              scan=0x00 (E0) name='?'              flags=0x91 EXT,INJ,UP   t=1474609
    ```

- Forward:

    ```
    KEYDOWN    vk=0xB0              scan=0x00 (E0) name='?'              flags=0x11 EXT,INJ      t=1475046
    KEYUP      vk=0xB0              scan=0x00 (E0) name='?'              flags=0x91 EXT,INJ,UP   t=1475218
    ```

## MISC

- Copilot Key

    ```
    KEYDOWN    vk=0x5B LWIN         scan=0x5B (E0) name='LINKE WINDOWS'  flags=0x01 EXT          dev=? (blocked, no raw input)
    KEYDOWN    vk=0xA0 LSHIFT       scan=0x2A      name='UMSCHALT'       flags=0x00              dev=? (blocked, no raw input)
    KEYDOWN    vk=0x86 F23          scan=0x6E      name='?'              flags=0x00              dev=? (blocked, no raw input)
    KEYUP      vk=0x5B LWIN         scan=0x5B (E0) name='LINKE WINDOWS'  flags=0x81 EXT,UP       dev=? (blocked, no raw input)
    KEYUP      vk=0xA0 LSHIFT       scan=0x2A      name='UMSCHALT'       flags=0x80 UP           dev=? (blocked, no raw input)
    KEYUP      vk=0x86 F23          scan=0x6E      name='?'              flags=0x80 UP           dev=? (blocked, no raw input)
    ```

## Power Management

- TODO: power on/oof
-  TODO: standby
