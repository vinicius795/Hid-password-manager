#pragma once

#include "../config/FeatureConfigCore.h"

#if ENABLE(USB_API)
#include <Arduino.h>

#include "../storage/Storage.h"

namespace UsbApi {
constexpr uint8_t kLineBufferCapacity = 192;

struct State {
  char lineBuffer[kLineBufferCapacity];
  uint8_t length;
  bool overflowed;
};

struct PollResult {
  bool storageChanged;
  uint16_t deletedId;
};

void begin(State& state);
PollResult poll(State& state, Storage::State& storage);
}  // namespace UsbApi
#endif
