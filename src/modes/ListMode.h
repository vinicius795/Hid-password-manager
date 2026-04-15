#pragma once

#include "../config/FeatureConfigCore.h"

#if ENABLE(MENU_LIST)
#include "../display/DisplayType.h"
#include "../storage/Storage.h"

namespace ListMode {
struct State {
  uint8_t sortedIndices[EepromConfig::kMaxItems];
  uint8_t sortedCount;
  uint8_t selectedRow;
  uint8_t scrollOffset;
};

void begin(State& state, const Storage::State& storage);
void rebuild(State& state, const Storage::State& storage);
void moveUp(State& state);
void moveDown(State& state);
int8_t selectedCredentialIndex(const State& state);
void draw(DisplayType& display, const State& state, const Storage::State& storage);
}  // namespace ListMode
#endif
