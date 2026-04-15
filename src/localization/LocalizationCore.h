#pragma once

#include <Arduino.h>

#include "../config/FeatureConfigCore.h"
#include "LocalizationValidation.h"

#define _LOCALIZATION_HEADER(language) _LOCALIZATION_HEADER_IMPL(language)
#define _LOCALIZATION_HEADER_IMPL(language) _LOCALIZATION_HEADER_##language
#define _LOCALIZATION_HEADER_pt_br "Localization_pt_br.h"
#define _LOCALIZATION_HEADER_en "Localization_en.h"
#define _LOCALIZATION_HEADER_es "Localization_es.h"

#if LOCALIZATION_LANGUAGE_SUPPORTED(APP_LANGUAGE)
  #include _LOCALIZATION_HEADER(APP_LANGUAGE)
#endif
