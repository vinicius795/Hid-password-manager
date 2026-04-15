#include "DisplayHelpers.h"

#include "../config/AppConfig.h"
#include "../localization/Localization.h"

namespace DisplayHelpers {
void DrawHeader(Ssd1306TextDisplay& display, const __FlashStringHelper* title) {
  display.setTextColor(SSD1306_WHITE);
  display.setTextSize(1);
  display.setCursor(0, 0);
  display.println(title);
  display.drawLine(0, 10, AppConfig::kScreenWidth - 1, 10, SSD1306_WHITE);
}

void DrawFooter(Ssd1306TextDisplay& display, const __FlashStringHelper* text) {
  display.setTextColor(SSD1306_WHITE);
  display.drawLine(0, 59, AppConfig::kScreenWidth - 1, 59, SSD1306_WHITE);
  display.setCursor(0, 53);
  display.print(text);
}

void DrawSelectableRow(Ssd1306TextDisplay& display, int16_t y, bool selected) {
  if (selected) {
    display.fillRect(0, (y / 8) * 8, AppConfig::kScreenWidth, 8, SSD1306_WHITE);
    display.setTextColor(SSD1306_BLACK);
  } else {
    display.setTextColor(SSD1306_WHITE);
  }
}
}  // namespace DisplayHelpers
