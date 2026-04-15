#include "PlatformStorage.h"

#include <EEPROM.h>

#include "../config/EepromConfig.h"
#include "../config/FeatureConfigCore.h"

namespace PlatformStorage {
void begin() {
#if TARGET_IS(esp32s2_lolin_mini)
  EEPROM.begin(EepromConfig::kAllocatedBytes);
#endif
}

void commit() {
#if TARGET_IS(esp32s2_lolin_mini)
  EEPROM.commit();
#endif
}
}  // namespace PlatformStorage
