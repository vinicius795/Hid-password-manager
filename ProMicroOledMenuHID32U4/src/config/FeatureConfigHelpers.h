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
