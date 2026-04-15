#include "ButtonInput.h"

#include "../config/AppConfig.h"
#include "../config/FeatureConfigCore.h"

namespace {
bool isPressed(uint8_t pin) {
  return digitalRead(pin) == LOW;
}
}  // namespace

namespace ButtonInput {
uint8_t readMask() {
  uint8_t mask = 0;
  if (isPressed(AppConfig::kBtnUpPin)) {
    mask |= BUTTON_UP;
  }
  if (isPressed(AppConfig::kBtnDownPin)) {
    mask |= BUTTON_DOWN;
  }
  if (isPressed(AppConfig::kBtnAuxPin)) {
    mask |= BUTTON_AUX;
  }
  if (isPressed(AppConfig::kBtnSendPin)) {
    mask |= BUTTON_SEND;
  }
  return mask;
}

void waitForRelease() {
  while (readMask() != 0) {
    delay(10);
  }
}
}  // namespace ButtonInput
