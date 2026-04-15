#pragma once

#include "../config/FeatureConfigCore.h"

#if ENABLE(UNLOCK_PASSWORD)
#include "../display/Ssd1306TextDisplay.h"

#include "SecurityState.h"

namespace UnlockPassword {
enum class Result : uint8_t {
  kUnlocked,
  kSelfDestruct,
};

Result run(Ssd1306TextDisplay& display,
           bool displayEnabled,
           SecurityState::State& securityState);
}  // namespace UnlockPassword
#endif
