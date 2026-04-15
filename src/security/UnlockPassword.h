#pragma once

#include "../config/FeatureConfigCore.h"

#if ENABLE(UNLOCK_PASSWORD)
#include "../display/DisplayType.h"

#include "SecurityState.h"

namespace UnlockPassword {
enum class Result : uint8_t {
  kUnlocked,
  kSelfDestruct,
};

Result run(DisplayType& display,
           bool displayEnabled,
           SecurityState::State& securityState);
}  // namespace UnlockPassword
#endif
