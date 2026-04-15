#include "PlatformWire.h"

#include <Wire.h>

#include "../config/AppConfig.h"
#include "../config/FeatureConfigCore.h"

namespace PlatformWire {
void begin() {
#if TARGET_IS(esp32s2_lolin_mini)
  Wire.begin(AppConfig::kI2cSdaPin, AppConfig::kI2cSclPin);
#else
  Wire.begin();
#endif
}
}  // namespace PlatformWire
