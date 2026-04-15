#include "PlatformHid.h"

#include "../config/AppConfig.h"
#include "../config/FeatureConfigCore.h"

#if TARGET_IS(atmega32u4)
  #include <Keyboard.h>
#elif TARGET_IS(esp32s2_lolin_mini)
  #if !defined(ARDUINO_USB_MODE)
    #error ESP32-S2 HID requires native USB support from the esp32 Arduino core.
  #elif ARDUINO_USB_MODE == 1
    #error ESP32-S2 HID requires USB OTG/TinyUSB mode, not hardware CDC mode.
  #endif
  #include "USB.h"
  #include "USBHIDKeyboard.h"

namespace {
USBHIDKeyboard keyboard;
}
#endif

namespace PlatformHid {
void begin() {
#if TARGET_IS(atmega32u4)
  Keyboard.begin(KeyboardLayout_pt_PT);
  Keyboard.releaseAll();
#elif TARGET_IS(esp32s2_lolin_mini)
  keyboard.begin(KeyboardLayout_pt_PT);
  USB.begin();
  keyboard.releaseAll();
#endif
}

void writeByte(char value) {
  switch (value) {
    case '\\':
#if TARGET_IS(atmega32u4)
      Keyboard.press(AppConfig::kHidKeyNonUsBackslash);
      Keyboard.release(AppConfig::kHidKeyNonUsBackslash);
#elif TARGET_IS(esp32s2_lolin_mini)
      keyboard.press(AppConfig::kHidKeyNonUsBackslash);
      keyboard.release(AppConfig::kHidKeyNonUsBackslash);
#endif
      break;
    case '\r':
    case '\n':
#if TARGET_IS(atmega32u4)
      Keyboard.write(KEY_RETURN);
#elif TARGET_IS(esp32s2_lolin_mini)
      keyboard.write(KEY_RETURN);
#endif
      break;
    case '\t':
#if TARGET_IS(atmega32u4)
      Keyboard.write(KEY_TAB);
#elif TARGET_IS(esp32s2_lolin_mini)
      keyboard.write(KEY_TAB);
#endif
      break;
    case '\b':
#if TARGET_IS(atmega32u4)
      Keyboard.write(KEY_BACKSPACE);
#elif TARGET_IS(esp32s2_lolin_mini)
      keyboard.write(KEY_BACKSPACE);
#endif
      break;
    default:
#if TARGET_IS(atmega32u4)
      Keyboard.write(static_cast<uint8_t>(value));
#elif TARGET_IS(esp32s2_lolin_mini)
      keyboard.write(static_cast<uint8_t>(value));
#endif
      break;
  }
}

void releaseAll() {
#if TARGET_IS(atmega32u4)
  Keyboard.releaseAll();
#elif TARGET_IS(esp32s2_lolin_mini)
  keyboard.releaseAll();
#endif
}
}  // namespace PlatformHid
