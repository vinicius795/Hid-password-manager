#pragma once

#include <Arduino.h>

#include "../config/FeatureConfigCore.h"

#if ENABLE(UNLOCK_PASSWORD) || ENABLE(SELF_DESTRUCTION)
namespace SecurityState {
struct State {
  uint8_t failedUnlockAttempts;
};

void begin(State& state);
uint8_t failedUnlockAttempts(const State& state);
bool recordFailedUnlock(State& state);
void resetFailedUnlocks(State& state);
}  // namespace SecurityState
#endif
