#pragma once

#if !TARGET_IS(atmega32u4) && !TARGET_IS(esp32s2_lolin_mini)
  #error Unsupported TARGET_MCU. Use atmega32u4 or esp32s2_lolin_mini.
#endif

#if TARGET_IS(atmega32u4) && !defined(ARDUINO_ARCH_AVR)
  #error TARGET_MCU atmega32u4 must be compiled with an AVR board, such as arduino:avr:leonardo.
#endif

#if TARGET_IS(esp32s2_lolin_mini) && !defined(ARDUINO_ARCH_ESP32)
  #error TARGET_MCU esp32s2_lolin_mini must be compiled with esp32:esp32:lolin_s2_mini.
#endif

#if !DISPLAY_DRIVER_IS(auto) && !DISPLAY_DRIVER_IS(adafruit) && !DISPLAY_DRIVER_IS(text)
  #error Unsupported DISPLAY_DRIVER. Use auto, adafruit, or text.
#endif

#if !defined(PLATFORM_BTN_UP_PIN) || !defined(PLATFORM_BTN_DOWN_PIN) || \
    !defined(PLATFORM_BTN_AUX_PIN) || !defined(PLATFORM_BTN_SEND_PIN)
  #error Button pins must be defined for the selected TARGET_MCU.
#endif

#if TARGET_IS(esp32s2_lolin_mini) && \
    (!defined(PLATFORM_I2C_SDA_PIN) || !defined(PLATFORM_I2C_SCL_PIN))
  #error ESP32-S2 target requires PLATFORM_I2C_SDA_PIN and PLATFORM_I2C_SCL_PIN.
#endif

#if !ENABLE(MENU_RECENT) && !ENABLE(MENU_LIST) && !ENABLE(MENU_JUMP_LETTER) && \
    !ENABLE(MENU_SEARCH)
  #error At least one menu feature must be enabled.
#endif

#if ENABLE(DISPLAY_UNLOCK_PASSWORD) && !ENABLE(UNLOCK_PASSWORD)
  #error DISPLAY_UNLOCK_PASSWORD requires UNLOCK_PASSWORD.
#endif

#if ENABLE(SELF_DESTRUCTION) && !ENABLE(UNLOCK_PASSWORD)
  #error SELF_DESTRUCTION requires UNLOCK_PASSWORD.
#endif

#if ENABLE(SELF_DESTRUCTION) && SELF_DESTRUCTION_MAX_ATTEMPTS < 1
  #error SELF_DESTRUCTION_MAX_ATTEMPTS must be at least 1.
#endif

#if ENABLE(UNLOCK_PASSWORD) && UNLOCK_PASSWORD_LENGTH < 1
  #error UNLOCK_PASSWORD_LENGTH must be at least 1.
#endif

#if ENABLE(GENERATE_RANDOM_PASSWORD) && \
    (RANDOM_PASSWORD_MIN_LENGTH < 1 || RANDOM_PASSWORD_MAX_LENGTH < RANDOM_PASSWORD_MIN_LENGTH)
  #error Invalid random password length range.
#endif
