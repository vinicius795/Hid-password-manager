#pragma once

#include "../config/FeatureConfigCore.h"

#if ENABLE(MENU_JUMP_LETTER)
#include "../display/Ssd1306TextDisplay.h"
#include "../storage/Storage.h"

namespace JumpLetterMode {
struct State {
  uint8_t charIndex;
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
}  // namespace JumpLetterMode
#endif
