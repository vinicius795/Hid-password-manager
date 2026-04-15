#include "SearchMode.h"

#if ENABLE(MENU_SEARCH)
#include "../config/AppConfig.h"
#include "../display/DisplayHelpers.h"
#include "../display/MenuNavigation.h"
#include "../localization/Localization.h"

namespace {
constexpr char kAlphabet[] = "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789";
constexpr uint8_t kAlphabetCount = sizeof(kAlphabet) - 1;
constexpr uint8_t kDeleteIndex = kAlphabetCount;
constexpr uint8_t kOkIndex = kAlphabetCount + 1;
constexpr uint8_t kSelectorCount = kAlphabetCount + 2;

char toUpperAscii(char value) {
  if (value >= 'a' && value <= 'z') {
    return value - ('a' - 'A');
  }
  return value;
}

char selectorChar(const SearchMode::State& state) {
  return kAlphabet[state.selectorIndex];
}

bool containsIgnoreCase(const char* text, const char* query) {
  if (*query == '\0') {
    return false;
  }

  for (; *text != '\0'; ++text) {
    const char* textCursor = text;
    const char* queryCursor = query;

    while (*queryCursor != '\0' && *textCursor != '\0' &&
           toUpperAscii(*textCursor) == toUpperAscii(*queryCursor)) {
      ++textCursor;
      ++queryCursor;
    }

    if (*queryCursor == '\0') {
      return true;
    }
  }

  return false;
}

void drawSelectorValue(Ssd1306TextDisplay& display, const SearchMode::State& state) {
  if (state.selectorIndex == kDeleteIndex) {
    display.print(TXT_SEARCH_DELETE);
  } else if (state.selectorIndex == kOkIndex) {
    display.print(TXT_SEARCH_OK);
  } else {
    display.print(selectorChar(state));
  }
}
}  // namespace

namespace SearchMode {
void begin(State& state, const Storage::State& storage) {
  reset(state);
  rebuild(state, storage);
}

void reset(State& state) {
  state.query[0] = '\0';
  state.queryLength = 0;
  state.selectorIndex = 0;
  state.filteredCount = 0;
  state.selectedRow = 0;
  state.scrollOffset = 0;
  state.showingResults = false;
}

void rebuild(State& state, const Storage::State& storage) {
  state.filteredCount = 0;

  for (uint8_t index = 0; index < storage.itemCount; ++index) {
    char name[EepromConfig::kNameCapacity] = {};
    Storage::readCredentialName(storage, index, name, sizeof(name));
    if (containsIgnoreCase(name, state.query)) {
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

  state.selectorIndex =
      state.selectorIndex == 0 ? kSelectorCount - 1 : state.selectorIndex - 1;
}

void moveDown(State& state) {
  if (state.showingResults) {
    MenuNavigation::MoveDown(state.filteredCount, state.selectedRow, state.scrollOffset);
    return;
  }

  state.selectorIndex = (state.selectorIndex + 1) % kSelectorCount;
}

bool confirm(State& state, const Storage::State& storage) {
  if (state.showingResults) {
    return state.filteredCount > 0;
  }

  if (state.selectorIndex == kDeleteIndex) {
    if (state.queryLength > 0) {
      state.query[--state.queryLength] = '\0';
    }
    return false;
  }

  if (state.selectorIndex == kOkIndex) {
    state.showingResults = true;
    state.selectedRow = 0;
    state.scrollOffset = 0;
    rebuild(state, storage);
    return false;
  }

  if (state.queryLength + 1 < kQueryCapacity) {
    state.query[state.queryLength++] = selectorChar(state);
    state.query[state.queryLength] = '\0';
  }
  return false;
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
  DisplayHelpers::DrawHeader(display, TXT_MENU_SEARCH);

  if (!state.showingResults) {
    display.setTextColor(SSD1306_WHITE);
    display.setCursor(0, 16);
    display.print(TXT_SEARCH_QUERY);
    display.print(state.query);

    DisplayHelpers::DrawSelectableRow(display, 34, true);
    display.setCursor(2, 34);
    drawSelectorValue(display, state);

    DisplayHelpers::DrawFooter(display, TXT_OPEN_BACK);
    return;
  }

  if (state.filteredCount == 0) {
    display.setTextColor(SSD1306_WHITE);
    display.setCursor(0, 28);
    display.print(TXT_NO_MATCHES);
    DisplayHelpers::DrawFooter(display, TXT_ONLY_BACK);
    return;
  }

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
}  // namespace SearchMode
#endif
