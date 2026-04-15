# USB API Protocol

This document describes the serial protocol used by the PC app to manage
credentials stored on the ATmega32u4 device.

The protocol is intentionally compact because the firmware targets a small
32u4 flash budget.

## Transport

- Port: USB CDC serial.
- Baud rate: `115200`.
- Line ending: commands are terminated by `\n`.
- `\r` is ignored by the firmware, so `\r\n` is accepted.
- Maximum command line length: reported by `I`; currently `191` characters,
  excluding the line ending.
- When `UNLOCK_PASSWORD` is enabled, the API is only available after the device
  is unlocked.

## Escaping

Fields are separated by `|`.

Text fields support these escapes:

```text
\n  newline
\r  carriage return
\t  tab
\b  backspace
\|  literal pipe
\\  literal backslash
```

Length limits are checked after unescaping.

## Info

Request:

```text
I
```

Response:

```text
OK|I|apiVersion|eepromVersion|maxItems|maxNameLen|maxUsernameLen|maxPasswordLen|maxLineLen
```

Current expected response:

```text
OK|I|1|6|8|15|23|48|191
```

The length values are usable text lengths, not raw EEPROM array capacities.

## Create Credential

Request:

```text
C|Name|Username|Password
```

Success:

```text
OK|C|ID
```

Errors:

```text
ERR|C|FL
ERR|C|FU
ERR|C|TL
```

## Edit Credential

Request:

```text
E|ID|Name|Username|Password
```

Empty edit fields keep the current value:

```text
E|3||new.user|
```

Success:

```text
OK|E|ID
```

Errors:

```text
ERR|E|FL
ERR|E|BI
ERR|E|NF
ERR|E|TL
```

This version does not support clearing a field to an empty value through `E`.

## Delete Credential

Request:

```text
D|ID
```

Success:

```text
OK|D|ID
```

Errors:

```text
ERR|D|FL
ERR|D|BI
ERR|D|NF
```

## Backup Dump

Request:

```text
B
```

Response:

```text
OK|B|count|maxItems|nextId|eepromVersion
ITEM|ID|Name|Username|Password
ITEM|ID|Name|Username|Password
END|B
```

`B` returns a logical credential dump only. It does not return raw EEPROM bytes,
recent entries, unlock counters, or compile-time feature settings.

## Generic Errors

```text
ERR|?|UN
ERR|?|OV
ERR|I|FL
ERR|B|FL
```

Error code meanings:

```text
UN  unknown command
OV  line overflow
FL  wrong field count
FU  credential store full
BI  bad ID
NF  ID not found
TL  text field too long
```

`OV` means the incoming command line exceeded `maxLineLen`. The firmware
ignores the rest of that line and reports the error when the next `\n` arrives.

## TODO

- Add a restore/import command if the project needs full device-to-device
  restoration while preserving IDs and `nextId`.
