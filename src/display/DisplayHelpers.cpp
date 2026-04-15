#include "DisplayHelpers.h"

#include "../config/AppConfig.h"
#include "../localization/Localization.h"

namespace DisplayHelpers {
void DrawHeader(DisplayType& display, const __FlashStringHelper* title) {
  display.setTextColor(SSD1306_WHITE);
  display.setTextSize(1);
  display.setCursor(0, 0);
  display.println(title);
  display.drawLine(0, 10, AppConfig::kScreenWidth - 1, 10, SSD1306_WHITE);
}

void DrawFooter(DisplayType& display, const __FlashStringHelper* text) {
  display.setTextColor(SSD1306_WHITE);
  display.drawLine(0, 59, AppConfig::kScreenWidth - 1, 59, SSD1306_WHITE);
  display.setCursor(0, 53);
  display.print(text);
}

void DrawSelectableRow(DisplayType& display, int16_t y, bool selected) {
  if (selected) {
#if DISPLAY_USES_ADAFRUIT
    display.fillRect(0, y - 1, AppConfig::kScreenWidth, 10, SSD1306_WHITE);
#else
    display.fillRect(0, (y / 8) * 8, AppConfig::kScreenWidth, 8, SSD1306_WHITE);
#endif
    display.setTextColor(SSD1306_BLACK);
  } else {
    display.setTextColor(SSD1306_WHITE);
  }
}
}  // namespace DisplayHelpers
