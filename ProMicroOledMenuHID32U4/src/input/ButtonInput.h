#pragma once

#include <Arduino.h>

namespace ButtonInput {
uint8_t readMask();
void waitForRelease();
}  // namespace ButtonInput
