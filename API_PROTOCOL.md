# USB API Protocol

This document defines the USB serial API used by the PC application to manage
credentials stored in the ATmega32u4 EEPROM.

The `master` branch uses compact error codes to reduce firmware flash usage.

## Purpose

The API lets the PC application use the device EEPROM as the source of truth.
The PC can read the current credential database with `B`, edit it locally in
the UI, and then apply changes with `C`, `E`, and `D`.

This API is a logical credential API. It is not a raw EEPROM dump and it does
not expose recent entries, unlock counters, boot state, or compile-time feature
settings.

## Transport

- Physical interface: USB CDC serial from the ATmega32u4.
- Baud rate: `115200`.
- Command terminator: `\n`.
- Incoming `\r` characters are ignored, so `\r\n` is accepted.
- Responses are line-oriented and should be parsed after stripping `\r` and
  `\n`.
- Maximum incoming command line length: `191` characters, excluding the line
  terminator.
- A command is processed only when the firmware receives the terminating `\n`.

When `UNLOCK_PASSWORD` is enabled, the firmware starts the USB API only after
the user unlocks the device. When `SECURE_BOOT` is enabled and the boot button
condition fails, the firmware keeps the display off and the API is not started.

## Message Format

Commands and responses are pipe-separated text records:

```text
COMMAND|field|field|field
```

The command token is one uppercase character. Current commands are:

```text
I  API/device limits information
B  logical backup dump
C  create credential
E  edit credential
D  delete credential
```

An empty incoming line is ignored and produces no response.

## Escaping

The separator character is `|`. Text fields can include special characters by
using backslash escapes.

Supported escapes in requests and dump responses:

```text
\n  newline
\r  carriage return
\t  tab
\b  backspace
\|  literal pipe
\\  literal backslash
```

The firmware splits fields while respecting escaped pipes, then unescapes text
fields in place. Unknown escape sequences keep the escaped character. For
example, `\x` becomes `x`.

Field length checks are applied after unescaping. The raw command line must
still fit inside the `191` character line limit before unescaping.

## Data Model

Each credential has these fields:

```text
id
name
username
password
```

- `id` is assigned by the device when a credential is created.
- `id` value `0` is invalid.
- `name` is the display name shown in the device list.
- `username` and `password` are the values the device can send as USB HID
  keyboard output.

Current EEPROM/API limits:

```text
apiVersion      1
eepromVersion   6
freeBytes       available EEPROM bytes for new credential data
maxNameLen      15
maxUsernameLen  23
maxPasswordLen  48
maxLineLen      191
```

The length values are usable text lengths after unescaping. They do not include
the internal null terminator stored in EEPROM.

## Command: Info

Request:

```text
I
```

Success response:

```text
OK|I|apiVersion|eepromVersion|freeBytes|maxNameLen|maxUsernameLen|maxPasswordLen|maxLineLen
```

Example response:

```text
OK|I|1|6|512|15|23|48|191
```

Errors:

```text
ERR|I|FL
```

Use `I` when the PC application connects, so the UI can enforce the same field
limits as the firmware.

## Command: Backup Dump

Request:

```text
B
```

Success response:

```text
OK|B|count|freeBytes|nextId|eepromVersion
ITEM|id|name|username|password
ITEM|id|name|username|password
END|B
```

Example:

```text
B
OK|B|2|384|4|6
ITEM|1|GitHub|user@example.com|ghp_example
ITEM|3|Router|admin|pa\|ss\\word
END|B
```

Text fields in `ITEM` lines are escaped with the same rules used by requests.
The dump is streamed line by line and is not assembled as one large buffer in
RAM.

Errors:

```text
ERR|B|FL
```

## Command: Create Credential

Request:

```text
C|name|username|password
```

Success response:

```text
OK|C|id
```

Example:

```text
C|GitHub|user@example.com|pa\|ss\\word
OK|C|7
```

Errors:

```text
ERR|C|FL
ERR|C|FU
ERR|C|TL
```

The device assigns the new `id`. If the EEPROM credential table is full, the
firmware returns `FU`.

## Command: Edit Credential

Request:

```text
E|id|name|username|password
```

Success response:

```text
OK|E|id
```

Empty edit fields mean "keep the current value":

```text
E|3||new.user|
OK|E|3
```

This version does not support clearing a stored field to an empty value through
`E`. A PC application should treat empty edit fields as unchanged values.

Errors:

```text
ERR|E|FL
ERR|E|BI
ERR|E|NF
ERR|E|TL
```

## Command: Delete Credential

Request:

```text
D|id
```

Success response:

```text
OK|D|id
```

Example:

```text
D|7
OK|D|7
```

Errors:

```text
ERR|D|FL
ERR|D|BI
ERR|D|NF
```

Deleting a credential also lets the firmware remove that ID from in-memory UI
state and recent lists when those features are enabled.

## Generic Errors

Generic errors are returned when the firmware cannot associate the problem with
a valid command, or when a command has fields where none are expected.

```text
ERR|?|UN
ERR|?|OV
```

## Error Codes

The `master` branch uses compact codes:

```text
UN  unknown command
OV  incoming line overflow
FL  wrong field count
FU  credential store full
BI  bad ID
NF  ID not found
TL  text field too long
```

Notes:

- `OV` means the incoming line exceeded `maxLineLen`. The firmware ignores the
  rest of that line and returns `ERR|?|OV` when the next `\n` arrives.
- `BI` is returned for invalid ID values, mainly `0`.
- `NF` means the ID was syntactically accepted but no credential with that ID
  exists.
- `TL` is checked after text fields are unescaped and before EEPROM writes.
- On any error, the firmware does not modify EEPROM.

## Recommended PC Sync Flow

1. Open the USB serial port at `115200`.
2. Send `I` and store the returned protocol and limit values.
3. Send `B` and parse all `ITEM` lines until `END|B`.
4. Let the user edit the dump in the PC UI.
5. Apply changes with `C`, `E`, and `D`.
6. Send `B` again if the PC UI needs confirmation of the final EEPROM state.

The PC should not assume IDs are contiguous. It should treat `id` as the stable
key assigned by the device.

## Parser Requirements For The PC App

- Read complete response lines.
- Strip trailing `\r` and `\n`.
- Split response fields on unescaped `|`.
- Unescape text fields in `ITEM` lines.
- Treat unknown `ERR` codes as hard failures.
- Do not assume that `B` returns sorted items. The firmware returns EEPROM
  storage order.

## Unsupported In This Version

- Raw EEPROM dump.
- Bulk restore/import.
- Clearing a field to an empty string through `E`.
- Authentication or encryption on the USB API itself.

## TODO

- Add a restore/import command if the project needs full device-to-device
  restoration while preserving IDs and `nextId`.
