#pragma once

#include "../config/FeatureConfigCore.h"

#if ENABLE(EDIT_ENTRY)
#include "../display/DisplayType.h"
#include "../storage/Storage.h"

namespace EditEntryMode {
bool run(DisplayType& display, Storage::State& storage, uint8_t credentialIndex);
}  // namespace EditEntryMode
#endif
