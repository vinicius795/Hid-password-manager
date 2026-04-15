#pragma once

#include "DisplayDriverConfig.h"

#if DISPLAY_USES_ADAFRUIT
  #include <Adafruit_GFX.h>
  #include <Adafruit_SSD1306.h>

using DisplayType = Adafruit_SSD1306;
#else
  #include "Ssd1306TextDisplay.h"

using DisplayType = Ssd1306TextDisplay;
#endif
