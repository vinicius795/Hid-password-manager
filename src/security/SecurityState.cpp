#include "SecurityState.h"

#if ENABLE(UNLOCK_PASSWORD) || ENABLE(SELF_DESTRUCTION)
#include <EEPROM.h>

#include "../config/EepromConfig.h"
#include "../platform/PlatformStorage.h"

namespace {
#if ENABLE(SELF_DESTRUCTION)
void save(const SecurityState::State& state) {
  const EepromConfig::SecurityHeader header{
      EepromConfig::kSecurityMagic,
      EepromConfig::kVersion,
      state.failedUnlockAttempts,
  };

  EEPROM.put(EepromConfig::kSecurityHeaderAddress, header);
  PlatformStorage::commit();
}

bool load(SecurityState::State& state) {
  EepromConfig::SecurityHeader header{};
  EEPROM.get(EepromConfig::kSecurityHeaderAddress, header);

  if (header.magic != EepromConfig::kSecurityMagic ||
      header.version != EepromConfig::kVersion) {
    return false;
  }

  state.failedUnlockAttempts = header.failedUnlockAttempts;
  return true;
}
#endif
}  // namespace

namespace SecurityState {
void begin(State& state) {
  state.failedUnlockAttempts = 0;
#if ENABLE(SELF_DESTRUCTION)
  if (!load(state)) {
    save(state);
  }
#endif
}

uint8_t failedUnlockAttempts(const State& state) {
  return state.failedUnlockAttempts;
}

bool recordFailedUnlock(State& state) {
#if ENABLE(SELF_DESTRUCTION)
  if (state.failedUnlockAttempts < 255) {
    ++state.failedUnlockAttempts;
  }
  save(state);
  return state.failedUnlockAttempts >= SELF_DESTRUCTION_MAX_ATTEMPTS;
#else
  (void)state;
  return false;
#endif
}

void resetFailedUnlocks(State& state) {
  if (state.failedUnlockAttempts == 0) {
    return;
  }

  state.failedUnlockAttempts = 0;
#if ENABLE(SELF_DESTRUCTION)
  save(state);
#endif
}
}  // namespace SecurityState
#endif
