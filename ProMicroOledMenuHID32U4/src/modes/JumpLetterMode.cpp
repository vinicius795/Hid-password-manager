#include "JumpLetterMode.h"

#if ENABLE(MENU_JUMP_LETTER)
#include "../config/AppConfig.h"
#include "../display/DisplayHelpers.h"
#include "../display/MenuNavigation.h"
#include "../localization/Localization.h"

namespace {
constexpr char kAlphabet[] = "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789";
constexpr uint8_t kAlphabetCount = sizeof(kAlphabet) - 1;

char toUpperAscii(char value) {
  if (value >= 'a' && value <= 'z') {
    return value - ('a' - 'A');
  }
  return value;
}

char currentChar(const JumpLetterMode::State& state) {
  return kAlphabet[state.charIndex];
}

bool startsWithSelectedChar(const char* name, char selected) {
  if (*name == '\0') {
    return false;
  }
  return toUpperAscii(*name) == selected;
}
}  // namespace

namespace JumpLetterMode {
void begin(State& state, const Storage::State& storage) {
  reset(state);
  rebuild(state, storage);
}

void reset(State& state) {
  state.charIndex = 0;
  state.filteredCount = 0;
  state.selectedRow = 0;
  state.scrollOffset = 0;
  state.showingResults = false;
}

void rebuild(State& state, const Storage::State& storage) {
  state.filteredCount = 0;
  const char selected = currentChar(state);

  for (uint8_t index = 0; index < storage.itemCount; ++index) {
    char name[EepromConfig::kNameCapacity] = {};
    Storage::readCredentialName(storage, index, name, sizeof(name));
    if (startsWithSelectedChar(name, selected)) {
      state.filteredIndices[state.filteredCount++] = index;
    }
  }

  MenuNavigation::SyncScroll(state.filteredCount, state.selectedRow,
                             state.scrollOffset);
}

void moveUp(State& state) {
  if (state.showingResults) {
    MenuNavigation::MoveUp(state.filteredCount, state.selectedRow, state.scrollOffset);
    return;
  }

  state.charIndex = state.charIndex == 0 ? kAlphabetCount - 1 : state.charIndex - 1;
}

void moveDown(State& state) {
  if (state.showingResults) {
    MenuNavigation::MoveDown(state.filteredCount, state.selectedRow, state.scrollOffset);
    return;
  }

  state.charIndex = (state.charIndex + 1) % kAlphabetCount;
}

bool confirm(State& state, const Storage::State& storage) {
  if (!state.showingResults) {
    state.showingResults = true;
    state.selectedRow = 0;
    state.scrollOffset = 0;
    rebuild(state, storage);
    return false;
  }

  return state.filteredCount > 0;
}

bool back(State& state) {
  if (state.showingResults) {
    state.showingResults = false;
    return false;
  }

  return true;
}

int8_t selectedCredentialIndex(const State& state) {
  if (!state.showingResults || state.filteredCount == 0) {
    return -1;
  }

  return static_cast<int8_t>(state.filteredIndices[state.selectedRow]);
}

void draw(Ssd1306TextDisplay& display, const State& state, const Storage::State& storage) {
  DisplayHelpers::DrawHeader(display, TXT_MENU_JUMP_LETTER);

  if (!state.showingResults) {
    display.setTextColor(SSD1306_WHITE);
    display.setCursor(0, 18);
    display.print(TXT_SELECT_LETTER);
    display.setTextSize(2);
    display.setCursor(55, 32);
    display.print(currentChar(state));
    display.setTextSize(1);
    DisplayHelpers::DrawFooter(display, TXT_OPEN_BACK);
    return;
  }

  if (state.filteredCount == 0) {
    display.setTextColor(SSD1306_WHITE);
    display.setCursor(0, 20);
    display.print(TXT_NO_MATCHES);
    DisplayHelpers::DrawFooter(display, TXT_ONLY_BACK);
    return;
  }

  display.setTextColor(SSD1306_WHITE);
  display.setCursor(0, 12);
  display.print(currentChar(state));

  for (uint8_t row = 0; row < AppConfig::kVisibleRows; ++row) {
    const uint8_t listIndex = state.scrollOffset + row;
    if (listIndex >= state.filteredCount) {
      break;
    }

    const uint8_t credentialIndex = state.filteredIndices[listIndex];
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
}  // namespace JumpLetterMode
#endif
