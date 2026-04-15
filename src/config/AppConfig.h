#pragma once

#include <Arduino.h>

#include "FeatureConfigCore.h"

namespace AppConfig {
constexpr uint8_t kScreenWidth = 128;
constexpr uint8_t kScreenHeight = 64;
constexpr int8_t kOledReset = -1;
constexpr uint8_t kOledAddressPrimary = 0x3C;
constexpr uint8_t kOledAddressFallback = 0x3D;

// Ajuste estes pinos conforme a sua ligacao K1..K4 no FeatureConfig.h.
constexpr uint8_t kBtnUpPin = PLATFORM_BTN_UP_PIN;
constexpr uint8_t kBtnDownPin = PLATFORM_BTN_DOWN_PIN;
constexpr uint8_t kBtnAuxPin = PLATFORM_BTN_AUX_PIN;
constexpr uint8_t kBtnSendPin = PLATFORM_BTN_SEND_PIN;

#if TARGET_IS(esp32s2_lolin_mini)
constexpr uint8_t kI2cSdaPin = PLATFORM_I2C_SDA_PIN;
constexpr uint8_t kI2cSclPin = PLATFORM_I2C_SCL_PIN;
#endif

constexpr unsigned long kDebounceMs = 35;
constexpr unsigned long kSendFeedbackMs = 900;
constexpr unsigned long kHidBootDelayMs = 1500;
constexpr uint8_t kVisibleRows = 4;
constexpr uint8_t kHidKeyNonUsBackslash = 136 + 0x64;
}  // namespace AppConfig
