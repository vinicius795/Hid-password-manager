#pragma once

#include "Ssd1306TextDisplay.h"

namespace DisplayHelpers {
void DrawHeader(Ssd1306TextDisplay& display, const __FlashStringHelper* title);
void DrawFooter(Ssd1306TextDisplay& display, const __FlashStringHelper* text);
void DrawSelectableRow(Ssd1306TextDisplay& display, int16_t y, bool selected);
}  // namespace DisplayHelpers
