#pragma once

#include "../config/FeatureConfigCore.h"

#if ENABLE(EDIT_ENTRY)
#include "../display/Ssd1306TextDisplay.h"
#include "../storage/Storage.h"

namespace EditEntryMode {
bool run(Ssd1306TextDisplay& display, Storage::State& storage, uint8_t credentialIndex);
}  // namespace EditEntryMode
#endif
