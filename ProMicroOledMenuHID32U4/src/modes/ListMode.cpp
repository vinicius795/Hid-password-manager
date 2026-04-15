#include "ListMode.h"

#if ENABLE(MENU_LIST)
#include "../config/AppConfig.h"
#include "../display/DisplayHelpers.h"
#include "../display/MenuNavigation.h"
#include "../localization/Localization.h"

namespace {
char toLowerAscii(char value) {
  if (value >= 'A' && value <= 'Z') {
    return value + ('a' - 'A');
  }
  return value;
}

int compareIgnoreCase(const char* left, const char* right) {
  while (*left != '\0' && *right != '\0') {
    const char leftChar = toLowerAscii(*left);
    const char rightChar = toLowerAscii(*right);
    if (leftChar != rightChar) {
      return leftChar - rightChar;
    }

    ++left;
    ++right;
  }

  return static_cast<unsigned char>(*left) - static_cast<unsigned char>(*right);
}

int compareCredentialsByName(const Storage::State& storage,
                             uint8_t leftIndex,
                             uint8_t rightIndex) {
  char left[EepromConfig::kNameCapacity] = {};
  char right[EepromConfig::kNameCapacity] = {};
  Storage::readCredentialName(storage, leftIndex, left, sizeof(left));
  Storage::readCredentialName(storage, rightIndex, right, sizeof(right));
  return compareIgnoreCase(left, right);
}
}  // namespace

namespace ListMode {
void begin(State& state, const Storage::State& storage) {
  state.sortedCount = 0;
  state.selectedRow = 0;
  state.scrollOffset = 0;
  rebuild(state, storage);
}

void rebuild(State& state, const Storage::State& storage) {
  state.sortedCount = storage.itemCount;
  state.selectedRow = 0;
  state.scrollOffset = 0;

  for (uint8_t index = 0; index < storage.itemCount; ++index) {
    state.sortedIndices[index] = index;
  }

  for (uint8_t left = 0; left < storage.itemCount; ++left) {
    for (uint8_t right = left + 1; right < storage.itemCount; ++right) {
      const uint8_t leftIndex = state.sortedIndices[left];
      const uint8_t rightIndex = state.sortedIndices[right];
      if (compareCredentialsByName(storage, leftIndex, rightIndex) > 0) {
        state.sortedIndices[left] = rightIndex;
        state.sortedIndices[right] = leftIndex;
      }
    }
  }
}

void moveUp(State& state) {
  MenuNavigation::MoveUp(state.sortedCount, state.selectedRow, state.scrollOffset);
}

void moveDown(State& state) {
  MenuNavigation::MoveDown(state.sortedCount, state.selectedRow, state.scrollOffset);
}

int8_t selectedCredentialIndex(const State& state) {
  if (state.sortedCount == 0) {
    return -1;
  }

  return static_cast<int8_t>(state.sortedIndices[state.selectedRow]);
}

void draw(Ssd1306TextDisplay& display, const State& state, const Storage::State& storage) {
  DisplayHelpers::DrawHeader(display, TXT_MENU_LIST);

  if (state.sortedCount == 0) {
    display.setTextColor(SSD1306_WHITE);
    display.setCursor(0, 20);
    display.println(TXT_NONE_ITEMS_1);
    display.setCursor(0, 31);
    display.println(TXT_NONE_ITEMS_2);
    DisplayHelpers::DrawFooter(display, TXT_ONLY_BACK);
    return;
  }

  for (uint8_t row = 0; row < AppConfig::kVisibleRows; ++row) {
    const uint8_t listIndex = state.scrollOffset + row;
    if (listIndex >= state.sortedCount) {
      break;
    }

    const uint8_t credentialIndex = state.sortedIndices[listIndex];
    char name[EepromConfig::kNameCapacity] = {};
    Storage::readCredentialName(storage, credentialIndex, name, sizeof(name));
    const int16_t y = 16 + (row * 11);
    DisplayHelpers::DrawSelectableRow(display, y, listIndex == state.selectedRow);

    display.setCursor(2, y);
    display.print(listIndex + 1);
    display.print(F(". "));
    display.print(name);
  }

  DisplayHelpers::DrawFooter(display, TXT_OPEN_BACK);
}
}  // namespace ListMode
#endif
