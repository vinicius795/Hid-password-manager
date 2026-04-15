#pragma once

#include "../config/FeatureConfigCore.h"

#if DISPLAY_DRIVER_IS(adafruit) || \
    (DISPLAY_DRIVER_IS(auto) && TARGET_IS(esp32s2_lolin_mini))
  #define DISPLAY_USES_ADAFRUIT 1
  #define DISPLAY_USES_TEXT 0
#else
  #define DISPLAY_USES_ADAFRUIT 0
  #define DISPLAY_USES_TEXT 1
#endif
