#pragma once

#include <Arduino.h>

namespace MenuNavigation {
void SyncScroll(uint8_t count, uint8_t& selectedRow, uint8_t& scrollOffset);
void MoveUp(uint8_t count, uint8_t& selectedRow, uint8_t& scrollOffset);
void MoveDown(uint8_t count, uint8_t& selectedRow, uint8_t& scrollOffset);
}  // namespace MenuNavigation
