#pragma once

#include "DisplayType.h"

namespace DisplayHelpers {
void DrawHeader(DisplayType& display, const __FlashStringHelper* title);
void DrawFooter(DisplayType& display, const __FlashStringHelper* text);
void DrawSelectableRow(DisplayType& display, int16_t y, bool selected);
}  // namespace DisplayHelpers
