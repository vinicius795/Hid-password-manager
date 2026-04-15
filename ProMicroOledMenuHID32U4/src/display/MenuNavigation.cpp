#include "MenuNavigation.h"

#include "../config/AppConfig.h"

namespace MenuNavigation {
void SyncScroll(uint8_t count, uint8_t& selectedRow, uint8_t& scrollOffset) {
  if (count == 0) {
    selectedRow = 0;
    scrollOffset = 0;
    return;
  }

  if (selectedRow >= count) {
    selectedRow = count - 1;
  }

  if (selectedRow < scrollOffset) {
    scrollOffset = selectedRow;
    return;
  }

  const uint8_t visibleEnd = scrollOffset + AppConfig::kVisibleRows;
  if (selectedRow >= visibleEnd) {
    scrollOffset = selectedRow - AppConfig::kVisibleRows + 1;
  }
}

void MoveUp(uint8_t count, uint8_t& selectedRow, uint8_t& scrollOffset) {
  if (count == 0) {
    return;
  }

  if (selectedRow == 0) {
    selectedRow = count - 1;
  } else {
    --selectedRow;
  }

  SyncScroll(count, selectedRow, scrollOffset);
}

void MoveDown(uint8_t count, uint8_t& selectedRow, uint8_t& scrollOffset) {
  if (count == 0) {
    return;
  }

  selectedRow = (selectedRow + 1) % count;
  SyncScroll(count, selectedRow, scrollOffset);
}
}  // namespace MenuNavigation
