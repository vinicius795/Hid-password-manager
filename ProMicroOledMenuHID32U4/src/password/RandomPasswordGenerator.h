#pragma once

#include "../config/FeatureConfigCore.h"

#if ENABLE(GENERATE_RANDOM_PASSWORD)
#include "../display/Ssd1306TextDisplay.h"

namespace RandomPasswordGenerator {
bool run(Ssd1306TextDisplay& display, char* output, uint8_t outputCapacity);
}  // namespace RandomPasswordGenerator
#endif
