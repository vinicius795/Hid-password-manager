#pragma once

#include "../config/FeatureConfigCore.h"

#if ENABLE(SECURE_BOOT)
namespace SecureBoot {
bool shouldStart();
}  // namespace SecureBoot
#endif
