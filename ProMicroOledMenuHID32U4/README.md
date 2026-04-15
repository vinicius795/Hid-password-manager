# Pro Micro OLED HID Password Manager

Firmware prototype for an ATmega32u4 board, such as an Arduino Pro Micro or
Leonardo-compatible board, connected to a small I2C SSD1306 OLED display with
four buttons. The device stores credential entries in EEPROM and can type the
selected username or password as a USB HID keyboard.

This project is still in active prototyping. EEPROM layout compatibility is not
guaranteed between firmware revisions.

## Current Hardware Assumptions

- Board: ATmega32u4 USB HID-capable board.
- Arduino CLI FQBN used for Caterina-compatible builds: `arduino:avr:leonardo`.
- nanoBoot builds use the same FQBN with `upload.maximum_size=32256`.
- Display: SSD1306 I2C OLED, primary address `0x3C`, fallback `0x3D`.
- Display driver: local text-only SSD1306 driver; Adafruit SSD1306/GFX is not
  used by the current firmware.
- Buttons use `INPUT_PULLUP` and are active-low.
- Default button pins are configured in `src/config/AppConfig.h`:
  - `UP`: pin `2`
  - `DOWN`: pin `3`
  - `AUX`: pin `4`
  - `SEND`: pin `5`

## Build

From the parent workspace directory:

```powershell
arduino-cli compile --fqbn arduino:avr:leonardo ProMicroOledMenuHID32U4
```

Current all-features configuration compiles at about `22928 bytes` of flash and
`955 bytes` of RAM on the default `arduino:avr:leonardo` build, leaving roughly
`5744 bytes` with the Caterina 4 KB bootloader.

For a board already flashed with nanoBoot, compile with the larger 512-byte
bootloader limit:

```powershell
.\ProMicroOledMenuHID32U4\build_nanoboot.cmd
```

Equivalent direct command:

```powershell
arduino-cli compile --fqbn arduino:avr:leonardo --build-property upload.maximum_size=32256 ProMicroOledMenuHID32U4
```

With the current all-features configuration this reports about `22928 bytes` of
flash out of `32256 bytes`, leaving roughly `9328 bytes`.

## Configuration

The user-facing configuration file is `FeatureConfig.h` in the sketch root.
Most internal support files live under `src/config`.

Language is selected at compile time:

```cpp
#define APP_LANGUAGE pt_br
```

Supported values:

- `pt_br`
- `en`
- `es`

Features use a Marlin-style pattern: uncomment a `#define` to enable it.
The current setup assumes a board already flashed with nanoBoot. The same
feature set does not fit with the default Caterina 4 KB bootloader.

```cpp
#define MENU_RECENT
#define MENU_LIST
#define MENU_JUMP_LETTER
#define MENU_SEARCH
#define USB_API
#define SECURE_BOOT
#define UNLOCK_PASSWORD
#define DISPLAY_UNLOCK_PASSWORD
#define SELF_DESTRUCTION
#define EDIT_ENTRY
#define GENERATE_RANDOM_PASSWORD
```

## Security Flow

When `SECURE_BOOT` is enabled, the firmware only continues booting if the exact
configured button combination is pressed during startup. The current default is:

```cpp
#define SECURE_BOOT_REQUIRED_BUTTONS (BUTTON_UP | BUTTON_DOWN)
```

When `UNLOCK_PASSWORD` is enabled, the display prompts for a button sequence
before the menu and USB API are available. The current default is:

```cpp
#define UNLOCK_PASSWORD_SEQUENCE { BUTTON_UP, BUTTON_DOWN, BUTTON_UP, BUTTON_SEND }
```

When `SELF_DESTRUCTION` is enabled, failed unlock attempts are persisted in
EEPROM. After `SELF_DESTRUCTION_MAX_ATTEMPTS`, the firmware wipes stored
credentials and recent history, then resets the failed-attempt counter.

## Menus

- `List`: shows all stored credentials sorted alphabetically by display name.
- `Recent`: stores the 10 most recently transmitted entries.
- `Jump to letter`: lets the operator choose `A-Z` or `0-9`, then lists entries
  whose display name starts with that character.
- `Search`: lets the operator build an `A-Z0-9` query with the four buttons,
  then lists case-insensitive name matches.
- Entry detail screen: lets the operator select username or password and send it
  through HID.
- Edit entry: lets the operator replace the current credential password.

## USB API

The USB API uses the serial port at `115200` baud and newline-terminated
commands. When `UNLOCK_PASSWORD` is enabled, the API starts only after unlock.

Current commands provide device info, create, edit, delete, and logical backup
of credentials. The full wire protocol is documented in `API_PROTOCOL.md`.

## EEPROM Data Model

Current credential records contain:

- `id`
- `name`
- `username`
- `password`

Current prototype limits are configured in `src/config/EepromConfig.h`:

- Maximum credentials: `8`
- Maximum recent entries: `10`
- Name capacity: `16`
- Username capacity: `24`
- Password capacity: `49`

The firmware keeps only storage metadata in RAM. Credential records are read
from and written to EEPROM on demand. On first initialization the credential
database starts empty; entries should be created through the USB API.

## Source Layout

- `FeatureConfig.h`: user-facing feature and language configuration.
- `ProMicroOledMenuHID32U4.ino`: sketch entry point and main UI flow.
- `src/api`: USB serial command API.
- `src/config`: internal configuration helpers, EEPROM layout, validation.
- `src/display`: common OLED drawing and menu navigation helpers.
- `src/input`: button bitmask input.
- `src/localization`: language router and language-specific text headers.
- `src/modes`: menu modes and entry editing mode.
- `src/password`: random password generator.
- `src/security`: secure boot, unlock password, security state.
- `src/storage`: EEPROM credential storage.

## Current Limitations

- EEPROM layout is intentionally unstable during prototyping.
- No encryption is implemented yet; EEPROM stores credential data directly.
- Search matches only credential display names, not usernames or passwords.
- Random password invisible characters are configurable but intentionally ignored
  by the current generator because HID/layout behavior is not stable yet.
- The all-features build now fits with the default Caterina bootloader, but
  nanoBoot still provides a larger margin for future features.
