#pragma once

#include <Arduino.h>

namespace PlatformHid {
void begin();
void writeByte(char value);
void releaseAll();
}  // namespace PlatformHid
