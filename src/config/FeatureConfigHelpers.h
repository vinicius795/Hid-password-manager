#pragma once

// Estilo Marlin: para ativar uma feature, descomente a linha.
#define ENABLE(option) _CONFIG_BOOL(option)
#define _CONFIG_BOOL(option) _CONFIG_BOOL_IMPL(option)
#define _CONFIG_BOOL_IMPL(option) _CONFIG_BOOL_##option
#define _CONFIG_BOOL_ 1
#define _CONFIG_BOOL_1 1
#define _CONFIG_BOOL_true 1
#define _CONFIG_BOOL_0 0
#define _CONFIG_BOOL_false 0

#define CONFIG_ID(option) _CONFIG_ID(option)
#define _CONFIG_ID(option) _CONFIG_ID_IMPL(option)
#define _CONFIG_ID_IMPL(option) _CONFIG_ID_##option
#define _CONFIG_ID_atmega32u4 1
#define _CONFIG_ID_esp32s2_lolin_mini 2

#define TARGET_IS(option) (CONFIG_ID(TARGET_MCU) == CONFIG_ID(option))

#define DISPLAY_DRIVER_ID(option) _DISPLAY_DRIVER_ID(option)
#define _DISPLAY_DRIVER_ID(option) _DISPLAY_DRIVER_ID_IMPL(option)
#define _DISPLAY_DRIVER_ID_IMPL(option) _DISPLAY_DRIVER_ID_##option
#define _DISPLAY_DRIVER_ID_auto 1
#define _DISPLAY_DRIVER_ID_adafruit 2
#define _DISPLAY_DRIVER_ID_text 3

#define DISPLAY_DRIVER_IS(option) \
  (DISPLAY_DRIVER_ID(DISPLAY_DRIVER) == DISPLAY_DRIVER_ID(option))
