#pragma once

#include "../config/FeatureConfigCore.h"

#if ENABLE(MENU_SEARCH)
#include "../display/Ssd1306TextDisplay.h"
#include "../storage/Storage.h"

namespace SearchMode {
constexpr uint8_t kQueryCapacity = 9;

struct State {
  char query[kQueryCapacity];
  uint8_t queryLength;
  uint8_t selectorIndex;
  uint8_t filteredIndices[EepromConfig::kMaxItems];
  uint8_t filteredCount;
  uint8_t selectedRow;
  uint8_t scrollOffset;
  bool showingResults;
};

void begin(State& state, const Storage::State& storage);
void reset(State& state);
void rebuild(State& state, const Storage::State& storage);
void moveUp(State& state);
void moveDown(State& state);
bool confirm(State& state, const Storage::State& storage);
bool back(State& state);
int8_t selectedCredentialIndex(const State& state);
void draw(Ssd1306TextDisplay& display, const State& state, const Storage::State& storage);
}  // namespace SearchMode
#endif
