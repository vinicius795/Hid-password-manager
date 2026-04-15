#include "SecureBoot.h"

#if ENABLE(SECURE_BOOT)
#include <Arduino.h>

#include "../input/ButtonInput.h"

namespace SecureBoot {
bool shouldStart() {
  delay(SECURE_BOOT_SAMPLE_DELAY_MS);
  return ButtonInput::readMask() == SECURE_BOOT_REQUIRED_BUTTONS;
}
}  // namespace SecureBoot
#endif
