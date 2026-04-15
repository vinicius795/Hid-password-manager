#include "RandomPasswordGenerator.h"

#if ENABLE(GENERATE_RANDOM_PASSWORD)
#include <Arduino.h>

#include "../config/AppConfig.h"
#include "../display/DisplayHelpers.h"
#include "../input/ButtonInput.h"
#include "../localization/Localization.h"

namespace {
constexpr uint8_t kRowCount = 4;

struct GeneratorOptions {
  uint8_t length;
  bool uppercase;
  bool lowercase;
  bool numbers;
  bool specials;
  bool showPreview;
};

uint8_t clampLength(uint8_t value, uint8_t outputCapacity) {
  const uint8_t maxByBuffer = outputCapacity > 0 ? outputCapacity - 1 : 0;
  uint8_t maxLength = RANDOM_PASSWORD_MAX_LENGTH;
  if (maxLength > maxByBuffer) {
    maxLength = maxByBuffer;
  }
  uint8_t minLength = RANDOM_PASSWORD_MIN_LENGTH;
  if (minLength > maxLength) {
    minLength = maxLength;
  }
  if (value < minLength) {
    return minLength;
  }
  if (value > maxLength) {
    return maxLength;
  }
  return value;
}

uint8_t appendChars(char* pool, uint8_t poolLength, const char* chars) {
  while (*chars != '\0') {
    pool[poolLength++] = *chars++;
  }
  return poolLength;
}

void ensureAtLeastOneType(GeneratorOptions& options) {
  if (!options.uppercase && !options.lowercase && !options.numbers && !options.specials) {
    options.lowercase = true;
  }
}

void generatePassword(const GeneratorOptions& options, char* output) {
  char pool[96] = {};
  uint8_t poolLength = 0;

  if (options.uppercase) {
    poolLength = appendChars(pool, poolLength, "ABCDEFGHIJKLMNOPQRSTUVWXYZ");
  }
  if (options.lowercase) {
    poolLength = appendChars(pool, poolLength, "abcdefghijklmnopqrstuvwxyz");
  }
  if (options.numbers) {
    poolLength = appendChars(pool, poolLength, "0123456789");
  }
  if (options.specials) {
    poolLength = appendChars(pool, poolLength, "!@#$%&*()-_=+[]{};:,.?/");
  }

  for (uint8_t index = 0; index < options.length; ++index) {
    output[index] = pool[random(poolLength)];
  }
  output[options.length] = '\0';
}

uint8_t waitForButtonMask() {
  while (true) {
    uint8_t mask = ButtonInput::readMask();
    if (mask == 0) {
      delay(10);
      continue;
    }

    delay(AppConfig::kDebounceMs);
    mask = ButtonInput::readMask();
    ButtonInput::waitForRelease();
    return mask;
  }
}

void drawTypes(Ssd1306TextDisplay& display, const GeneratorOptions& options) {
  display.print(options.uppercase ? 'U' : '-');
  display.print(options.lowercase ? 'L' : '-');
  display.print(options.numbers ? 'N' : '-');
  display.print(options.specials ? 'S' : '-');
}

void drawPreview(Ssd1306TextDisplay& display,
                 const GeneratorOptions& options,
                 const char* password) {
  for (uint8_t index = 0; index < options.length && index < 18; ++index) {
    display.print(options.showPreview ? password[index] : '*');
  }
}

void drawGenerator(Ssd1306TextDisplay& display,
                   const GeneratorOptions& options,
                   const char* password,
                   uint8_t selectedRow) {
  display.clearDisplay();
  DisplayHelpers::DrawHeader(display, TXT_RANDOM_TITLE);

  const int16_t yPositions[kRowCount] = {14, 25, 36, 47};
  for (uint8_t row = 0; row < kRowCount; ++row) {
    DisplayHelpers::DrawSelectableRow(display, yPositions[row], row == selectedRow);
    display.setCursor(2, yPositions[row]);

    switch (row) {
      case 0:
        display.print(TXT_RANDOM_LENGTH);
        display.print(F(": "));
        display.print(options.length);
        break;
      case 1:
        display.print(TXT_RANDOM_TYPES);
        display.print(F(": "));
        drawTypes(display, options);
        break;
      case 2:
        display.print(TXT_RANDOM_PREVIEW);
        display.print(F(": "));
        drawPreview(display, options, password);
        break;
      case 3:
        display.print(TXT_RANDOM_SAVE);
        break;
    }
  }

  display.setTextColor(SSD1306_WHITE);
  display.display();
}

void cycleTypes(GeneratorOptions& options) {
  if (options.uppercase && options.lowercase && options.numbers && options.specials) {
    options.uppercase = true;
    options.lowercase = true;
    options.numbers = true;
    options.specials = false;
  } else if (options.uppercase && options.lowercase && options.numbers) {
    options.uppercase = true;
    options.lowercase = true;
    options.numbers = false;
    options.specials = false;
  } else if (options.uppercase && options.lowercase) {
    options.uppercase = false;
    options.lowercase = true;
    options.numbers = false;
    options.specials = false;
  } else {
    options.uppercase = RANDOM_PASSWORD_USE_UPPERCASE;
    options.lowercase = RANDOM_PASSWORD_USE_LOWERCASE;
    options.numbers = RANDOM_PASSWORD_USE_NUMBERS;
    options.specials = RANDOM_PASSWORD_USE_SPECIALS;
  }
  ensureAtLeastOneType(options);
}
}  // namespace

namespace RandomPasswordGenerator {
bool run(Ssd1306TextDisplay& display, char* output, uint8_t outputCapacity) {
  if (outputCapacity < 2) {
    return false;
  }

  static bool seeded = false;
  if (!seeded) {
    randomSeed(analogRead(A0) ^ micros());
    seeded = true;
  }

  GeneratorOptions options{
      clampLength(RANDOM_PASSWORD_DEFAULT_LENGTH, outputCapacity),
      RANDOM_PASSWORD_USE_UPPERCASE,
      RANDOM_PASSWORD_USE_LOWERCASE,
      RANDOM_PASSWORD_USE_NUMBERS,
      RANDOM_PASSWORD_USE_SPECIALS,
      false,
  };
  ensureAtLeastOneType(options);

  uint8_t selectedRow = 0;
  generatePassword(options, output);
  drawGenerator(display, options, output, selectedRow);

  while (true) {
    const uint8_t mask = waitForButtonMask();

    if (mask == BUTTON_SEND) {
      return false;
    }

    if (mask == BUTTON_UP) {
      selectedRow = selectedRow == 0 ? kRowCount - 1 : selectedRow - 1;
    } else if (mask == BUTTON_DOWN) {
      selectedRow = (selectedRow + 1) % kRowCount;
    } else if (mask == BUTTON_AUX) {
      switch (selectedRow) {
        case 0:
          ++options.length;
          if (options.length >
              clampLength(RANDOM_PASSWORD_MAX_LENGTH, outputCapacity)) {
            options.length = clampLength(RANDOM_PASSWORD_MIN_LENGTH, outputCapacity);
          }
          generatePassword(options, output);
          break;
        case 1:
          cycleTypes(options);
          generatePassword(options, output);
          break;
        case 2:
          options.showPreview = !options.showPreview;
          break;
        case 3:
          return true;
      }
    }

    drawGenerator(display, options, output, selectedRow);
  }
}
}  // namespace RandomPasswordGenerator
#endif
