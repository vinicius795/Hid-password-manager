#include <avr/pgmspace.h>
#include "Keyboard.h"
#include "HID.h"
#include "USBAPI.h"

namespace {
constexpr uint32_t BAUD_RATE = 115200;
constexpr uint8_t COMMAND_HEADER = 0xA5;
constexpr uint8_t HID_KEY_NON_US_BACKSLASH = 136 + 0x64;
constexpr unsigned long USB_READY_DELAY_MS = 1000;

const char MESSAGE_1[] PROGMEM = "";
const char MESSAGE_2[] PROGMEM = "datashow@unibrasil.com.br";
const char MESSAGE_3[] PROGMEM = "unibrasil2050";
const char MESSAGE_4[] PROGMEM = ".\\unibr";
const char MESSAGE_5[] PROGMEM = " twy6697";
const char MESSAGE_6[] PROGMEM = "acad\\dev";
const char MESSAGE_7[] PROGMEM = "UniBrasil%55744";
const char MESSAGE_8[] PROGMEM = ".\\user";
const char MESSAGE_9[] PROGMEM = "viniciusmoraes";
const char MESSAGE_10[] PROGMEM = "07111995";
const char MESSAGE_11[] PROGMEM = "String D11\r";
const char MESSAGE_12[] PROGMEM = "String D12\r";
const char MESSAGE_13[] PROGMEM = "String D13\r";

bool usbWasConfigured = false;
unsigned long usbConfiguredAtMs = 0;

bool waitingForCommandId = false;
uint8_t pendingCommandId = 0;
bool hasPendingCommand = false;

void typeByte(char value) {
  switch (value) {
    case '\\':
      Keyboard.press(HID_KEY_NON_US_BACKSLASH);
      Keyboard.release(HID_KEY_NON_US_BACKSLASH);
      break;
    case '\r':
    case '\n':
      Keyboard.write(KEY_RETURN);
      break;
    case '\t':
      Keyboard.write(KEY_TAB);
      break;
    case '\b':
      Keyboard.write(KEY_BACKSPACE);
      break;
    default:
      Keyboard.write(static_cast<uint8_t>(value));
      break;
  }
}

const char* getMessageForCommand(uint8_t commandId) {
  switch (commandId) {
    case 1:
      return MESSAGE_1;
    case 2:
      return MESSAGE_2;
    case 3:
      return MESSAGE_3;
    case 4:
      return MESSAGE_4;
    case 5:
      return MESSAGE_5;
    case 6:
      return MESSAGE_6;
    case 7:
      return MESSAGE_7;
    case 8:
      return MESSAGE_8;
    case 9:
      return MESSAGE_9;
    case 10:
      return MESSAGE_10;
    case 11:
      return MESSAGE_11;
    case 12:
      return MESSAGE_12;
    case 13:
      return MESSAGE_13;
    default:
      return nullptr;
  }
}

void typeMessage(uint8_t commandId) {
  const char* messagePtr = getMessageForCommand(commandId);
  if (messagePtr == nullptr) {
    return;
  }

  for (uint8_t index = 0;; ++index) {
    const char value = static_cast<char>(pgm_read_byte(messagePtr + index));
    if (value == '\0') {
      break;
    }

    typeByte(value);
  }

  Keyboard.releaseAll();
}

void readCommands() {
  while (Serial1.available() > 0) {
    const uint8_t value = static_cast<uint8_t>(Serial1.read());

    if (!waitingForCommandId) {
      if (value == COMMAND_HEADER) {
        waitingForCommandId = true;
      }
      continue;
    }

    waitingForCommandId = false;
    pendingCommandId = value;
    hasPendingCommand = true;
  }
}

void updateUsbReadyTime() {
  const bool configured = USBDevice.configured();

  if (configured && !usbWasConfigured) {
    usbConfiguredAtMs = millis();
  }

  usbWasConfigured = configured;
}

bool canTypeNow() {
  return usbWasConfigured && (millis() - usbConfiguredAtMs >= USB_READY_DELAY_MS);
}

void processPendingCommand() {
  if (!hasPendingCommand || !canTypeNow()) {
    return;
  }

  typeMessage(pendingCommandId);
  hasPendingCommand = false;
}
}  // namespace

void setup() {
  Serial1.begin(BAUD_RATE);
  Keyboard.begin(KeyboardLayout_pt_PT);
  Keyboard.releaseAll();
}

void loop() {
  updateUsbReadyTime();
  readCommands();
  processPendingCommand();
}
