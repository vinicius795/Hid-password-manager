#include "UnlockPassword.h"

#if ENABLE(UNLOCK_PASSWORD)
#include "../config/AppConfig.h"
#include "../config/FeatureConfigCore.h"
#include "../display/DisplayHelpers.h"
#include "../input/ButtonInput.h"
#include "../localization/Localization.h"

namespace {
const uint8_t kUnlockSequence[UNLOCK_PASSWORD_LENGTH] = UNLOCK_PASSWORD_SEQUENCE;

const __FlashStringHelper* labelForButton(uint8_t mask) {
  switch (mask) {
    case BUTTON_UP:
      return F("UP");
    case BUTTON_DOWN:
      return F("DN");
    case BUTTON_AUX:
      return F("#");
    case BUTTON_SEND:
      return F("*");
    default:
      return F("?");
  }
}

uint8_t waitForButtonMask() {
  while (true) {
    uint8_t mask = ButtonInput::readMask();
    if (mask == 0) {
      delay(10);
      continue;
    }

    delay(AppConfig::kDebounceMs);
    mask = ButtonInput::readMask();
    ButtonInput::waitForRelease();
    return mask;
  }
}

void drawPrompt(Ssd1306TextDisplay& display,
                bool displayEnabled,
                const uint8_t* entered,
                uint8_t enteredLength,
                bool showPassword,
                const __FlashStringHelper* status,
                const SecurityState::State& securityState) {
  if (!displayEnabled) {
    return;
  }

  display.clearDisplay();
  DisplayHelpers::DrawHeader(display, TXT_UNLOCK_TITLE);

  display.setTextColor(SSD1306_WHITE);
  display.setCursor(0, 16);
  display.print(TXT_UNLOCK_PROMPT);

  display.setCursor(0, 30);
  for (uint8_t index = 0; index < enteredLength; ++index) {
    if (showPassword) {
      display.print(labelForButton(entered[index]));
    } else {
      display.print('*');
    }
    display.print(' ');
  }

  display.setCursor(0, 42);
#if ENABLE(SELF_DESTRUCTION)
  display.print(TXT_UNLOCK_ATTEMPTS);
  display.print(SecurityState::failedUnlockAttempts(securityState));
  display.print('/');
  display.print(SELF_DESTRUCTION_MAX_ATTEMPTS);
#else
  display.print(status);
#endif

#if ENABLE(SELF_DESTRUCTION)
  if (status != nullptr) {
    display.setCursor(0, 52);
    display.print(status);
  }
#endif

  display.display();
}

bool matchesSequence(const uint8_t* entered) {
  for (uint8_t index = 0; index < UNLOCK_PASSWORD_LENGTH; ++index) {
    if (entered[index] != kUnlockSequence[index]) {
      return false;
    }
  }
  return true;
}
}  // namespace

namespace UnlockPassword {
Result run(Ssd1306TextDisplay& display,
           bool displayEnabled,
           SecurityState::State& securityState) {
  uint8_t entered[UNLOCK_PASSWORD_LENGTH] = {};
  uint8_t enteredLength = 0;
  bool showPassword = false;
  const __FlashStringHelper* status = TXT_UNLOCK_WAITING;

  drawPrompt(display, displayEnabled, entered, enteredLength, showPassword, status,
             securityState);

  while (true) {
    const uint8_t mask = waitForButtonMask();

#if ENABLE(DISPLAY_UNLOCK_PASSWORD)
    if (mask == UNLOCK_PASSWORD_DISPLAY_TOGGLE_BUTTONS) {
      showPassword = !showPassword;
      drawPrompt(display, displayEnabled, entered, enteredLength, showPassword,
                 TXT_UNLOCK_WAITING, securityState);
      continue;
    }
#endif

    entered[enteredLength++] = mask;
    status = TXT_UNLOCK_WAITING;

    if (enteredLength < UNLOCK_PASSWORD_LENGTH) {
      drawPrompt(display, displayEnabled, entered, enteredLength, showPassword, status,
                 securityState);
      continue;
    }

    if (matchesSequence(entered)) {
      SecurityState::resetFailedUnlocks(securityState);
      drawPrompt(display, displayEnabled, entered, enteredLength, showPassword,
                 TXT_UNLOCK_OK, securityState);
      delay(350);
      return Result::kUnlocked;
    }

    const bool selfDestruct = SecurityState::recordFailedUnlock(securityState);
    enteredLength = 0;
    status = selfDestruct ? TXT_UNLOCK_WIPE : TXT_UNLOCK_FAIL;
    drawPrompt(display, displayEnabled, entered, enteredLength, showPassword, status,
               securityState);
    delay(900);

    if (selfDestruct) {
      return Result::kSelfDestruct;
    }
  }
}
}  // namespace UnlockPassword
#endif
