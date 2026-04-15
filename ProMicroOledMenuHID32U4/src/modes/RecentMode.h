#pragma once

#include "../config/FeatureConfigCore.h"

#if ENABLE(MENU_RECENT)
#include "../display/Ssd1306TextDisplay.h"
#include "../storage/Storage.h"

namespace RecentMode {
struct State {
  uint16_t credentialIds[EepromConfig::kRecentMaxEntries];
  uint8_t count;
  uint8_t selectedRow;
  uint8_t scrollOffset;
};

void begin(State& state);
void clear(State& state);
void registerTransmission(State& state, uint16_t credentialId);
void removeCredentialId(State& state, uint16_t credentialId);
void moveUp(State& state);
void moveDown(State& state);
int8_t selectedCredentialIndex(const State& state, const Storage::State& storage);
void draw(Ssd1306TextDisplay& display, const State& state, const Storage::State& storage);
}  // namespace RecentMode
#endif
