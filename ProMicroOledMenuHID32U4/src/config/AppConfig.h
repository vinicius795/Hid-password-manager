#pragma once

#include <Arduino.h>

namespace AppConfig {
constexpr uint8_t kScreenWidth = 128;
constexpr uint8_t kScreenHeight = 64;
constexpr int8_t kOledReset = -1;
constexpr uint8_t kOledAddressPrimary = 0x3C;
constexpr uint8_t kOledAddressFallback = 0x3D;

// Ajuste estes pinos conforme a sua ligacao K1..K4.
constexpr uint8_t kBtnUpPin = 2;
constexpr uint8_t kBtnDownPin = 3;
constexpr uint8_t kBtnAuxPin = 4;
constexpr uint8_t kBtnSendPin = 5;

constexpr unsigned long kDebounceMs = 35;
constexpr unsigned long kSendFeedbackMs = 900;
constexpr unsigned long kHidBootDelayMs = 1500;
constexpr uint8_t kVisibleRows = 4;
constexpr uint8_t kHidKeyNonUsBackslash = 136 + 0x64;
}  // namespace AppConfig
