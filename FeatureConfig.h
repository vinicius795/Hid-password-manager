#pragma once

// Idioma da interface: pt_br, en, es.
#define APP_LANGUAGE pt_br

// Processador alvo: atmega32u4, esp32s2_lolin_mini.
#define TARGET_MCU esp32s2_lolin_mini

// Driver do display: auto, adafruit, text.
// auto usa adafruit no ESP32-S2 e text no ATmega32u4.
#define DISPLAY_DRIVER auto

// Mascara comum dos 4 botoes do display.
#define BUTTON_UP 0x01
#define BUTTON_DOWN 0x02
#define BUTTON_AUX 0x04
#define BUTTON_SEND 0x08

// Pinagem por plataforma.
#if TARGET_IS(atmega32u4)
  #define PLATFORM_BTN_UP_PIN 2
  #define PLATFORM_BTN_DOWN_PIN 3
  #define PLATFORM_BTN_AUX_PIN 4
  #define PLATFORM_BTN_SEND_PIN 5
#endif

#if TARGET_IS(esp32s2_lolin_mini)
  #define PLATFORM_I2C_SDA_PIN 33
  #define PLATFORM_I2C_SCL_PIN 35
  #define PLATFORM_BTN_UP_PIN 1
  #define PLATFORM_BTN_DOWN_PIN 2
  #define PLATFORM_BTN_AUX_PIN 3
  #define PLATFORM_BTN_SEND_PIN 4
#endif

// Menus.
#define MENU_RECENT
#define MENU_LIST
#define MENU_JUMP_LETTER
#define MENU_SEARCH

// Comunicacao USB.
#define USB_API

// Seguranca no boot.
// #define SECURE_BOOT
#if ENABLE(SECURE_BOOT)
  #define SECURE_BOOT_REQUIRED_BUTTONS (BUTTON_UP | BUTTON_DOWN)
  #define SECURE_BOOT_SAMPLE_DELAY_MS 80
#endif

// Senha de desbloqueio.
// #define UNLOCK_PASSWORD
// #define DISPLAY_UNLOCK_PASSWORD
#if ENABLE(UNLOCK_PASSWORD)
  #define UNLOCK_PASSWORD_SEQUENCE \
    { BUTTON_UP, BUTTON_DOWN, BUTTON_UP, BUTTON_SEND }
  #define UNLOCK_PASSWORD_LENGTH 4
#endif

#if ENABLE(DISPLAY_UNLOCK_PASSWORD)
  #define UNLOCK_PASSWORD_DISPLAY_TOGGLE_BUTTONS (BUTTON_UP | BUTTON_DOWN)
#endif

// Autodestruicao do banco apos falhas de unlock.
// #define SELF_DESTRUCTION
#if ENABLE(SELF_DESTRUCTION)
  #define SELF_DESTRUCTION_MAX_ATTEMPTS 5
#endif

// Edicao local.
#define EDIT_ENTRY

// Geracao local de senha.
#define GENERATE_RANDOM_PASSWORD
#if ENABLE(GENERATE_RANDOM_PASSWORD)
  #define RANDOM_PASSWORD_DEFAULT_LENGTH 16
  #define RANDOM_PASSWORD_MIN_LENGTH 8
  #define RANDOM_PASSWORD_MAX_LENGTH 32
  #define RANDOM_PASSWORD_USE_UPPERCASE 1
  #define RANDOM_PASSWORD_USE_LOWERCASE 1
  #define RANDOM_PASSWORD_USE_NUMBERS 1
  #define RANDOM_PASSWORD_USE_SPECIALS 1
  // Configuravel para o escopo futuro, mas ignorado pelo gerador atual por HID/layout.
  #define RANDOM_PASSWORD_USE_INVISIBLE 0
#endif


