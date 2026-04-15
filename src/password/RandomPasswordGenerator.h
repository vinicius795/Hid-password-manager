#pragma once

#include "../config/FeatureConfigCore.h"

#if ENABLE(GENERATE_RANDOM_PASSWORD)
#include "../display/DisplayType.h"

namespace RandomPasswordGenerator {
bool run(DisplayType& display, char* output, uint8_t outputCapacity);
}  // namespace RandomPasswordGenerator
#endif
