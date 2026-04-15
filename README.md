# HID Password Manager

Firmware prototype for USB HID-capable boards connected to a small I2C SSD1306
OLED display with four buttons. The device stores credential entries in
persistent storage and can type the selected username or password as a USB HID
keyboard.

This project is still in active prototyping. EEPROM layout compatibility is not
guaranteed between firmware revisions.

## Current Hardware Assumptions

- Supported targets:
  - `atmega32u4`: Arduino Pro Micro/Leonardo-compatible boards.
  - `esp32s2_lolin_mini`: LOLIN/WEMOS S2 Mini with native USB.
- Arduino CLI FQBNs:
  - ATmega32u4: `arduino:avr:leonardo`.
  - ESP32-S2 LOLIN Mini: `esp32:esp32:lolin_s2_mini`.
- Display: SSD1306 I2C OLED, primary address `0x3C`, fallback `0x3D`.
- Display driver: selectable between Adafruit SSD1306/GFX and local text-only.
- Buttons use `INPUT_PULLUP` and are active-low.
- Default ATmega32u4 button pins:
  - `UP`: pin `2`
  - `DOWN`: pin `3`
  - `AUX`: pin `4`
  - `SEND`: pin `5`
- Default ESP32-S2 LOLIN Mini pins:
  - I2C `SDA`: GPIO `33`
  - I2C `SCL`: GPIO `35`
  - `UP`: GPIO `1`
  - `DOWN`: GPIO `2`
  - `AUX`: GPIO `3`
  - `SEND`: GPIO `4`

## Build

Select the target and display driver in `FeatureConfig.h` before building:

```cpp
#define TARGET_MCU esp32s2_lolin_mini
#define DISPLAY_DRIVER auto
```

Supported `TARGET_MCU` values:

- `esp32s2_lolin_mini`
- `atmega32u4`

Supported `DISPLAY_DRIVER` values:

- `auto`: Adafruit on ESP32-S2, text-only on ATmega32u4.
- `adafruit`: Adafruit SSD1306/GFX.
- `text`: local text-only SSD1306 driver.

For ESP32-S2, install the ESP32 Arduino core once:

```powershell
arduino-cli config add board_manager.additional_urls https://raw.githubusercontent.com/espressif/arduino-esp32/gh-pages/package_esp32_index.json
arduino-cli core update-index
arduino-cli core install esp32:esp32
```

Build for ESP32-S2 LOLIN Mini:

```powershell
arduino-cli compile --fqbn esp32:esp32:lolin_s2_mini .
```

Build for ATmega32u4 Caterina from the repository root:

```powershell
arduino-cli compile --fqbn arduino:avr:leonardo .
```

With `DISPLAY_DRIVER auto`, the ATmega32u4 build uses the text-only display
driver to reduce flash usage.

For a board already flashed with nanoBoot, compile with the larger 512-byte
bootloader limit:

```powershell
.\build_nanoboot.cmd
```

Equivalent direct command:

```powershell
arduino-cli compile --fqbn arduino:avr:leonardo --build-property upload.maximum_size=32256 .
```

Use `DISPLAY_DRIVER adafruit` on ATmega32u4 only when the selected feature set
still fits the available flash.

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
The default configuration keeps boot security disabled so the USB API can be
tested without the OLED/button unlock flow. Re-enable the security flags before
using the device as a real credential tool.

```cpp
#define MENU_RECENT
#define MENU_LIST
#define MENU_JUMP_LETTER
#define MENU_SEARCH
#define USB_API
// #define SECURE_BOOT
// #define UNLOCK_PASSWORD
// #define DISPLAY_UNLOCK_PASSWORD
// #define SELF_DESTRUCTION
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
- `Hid-password-manager.ino`: sketch entry point and main UI flow.
- `Arduino as HID.ino`: compatibility entry for the current local folder name.
- `src/api`: USB serial command API.
- `src/config`: internal configuration helpers, EEPROM layout, validation.
- `src/display`: common OLED drawing and menu navigation helpers.
- `src/input`: button bitmask input.
- `src/localization`: language router and language-specific text headers.
- `src/modes`: menu modes and entry editing mode.
- `src/password`: random password generator.
- `src/platform`: target-specific HID, I2C and EEPROM compatibility.
- `src/security`: secure boot, unlock password, security state.
- `src/storage`: EEPROM credential storage.

## Current Limitations

- EEPROM layout is intentionally unstable during prototyping.
- No encryption is implemented yet; EEPROM stores credential data directly.
- Search matches only credential display names, not usernames or passwords.
- Random password invisible characters are configurable but intentionally ignored
  by the current generator because HID/layout behavior is not stable yet.
- ATmega32u4 builds with Adafruit display may require nanoBoot or a reduced
  feature set.
