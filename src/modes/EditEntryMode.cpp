#include "EditEntryMode.h"

#if ENABLE(EDIT_ENTRY)
#include "../config/AppConfig.h"
#include "../config/EepromConfig.h"
#include "../display/DisplayHelpers.h"
#include "../input/ButtonInput.h"
#include "../localization/Localization.h"
#include "../password/RandomPasswordGenerator.h"

namespace {
#if !ENABLE(GENERATE_RANDOM_PASSWORD)
void waitForBack() {
  while (true) {
    const uint8_t mask = ButtonInput::readMask();
    if (mask == BUTTON_SEND || mask == BUTTON_AUX) {
      ButtonInput::waitForRelease();
      return;
    }
    delay(10);
  }
}
#endif
}  // namespace

namespace EditEntryMode {
bool run(Ssd1306TextDisplay& display, Storage::State& storage, uint8_t credentialIndex) {
  if (credentialIndex >= storage.itemCount) {
    return false;
  }

#if ENABLE(GENERATE_RANDOM_PASSWORD)
  char password[EepromConfig::kPasswordCapacity] = {};
  if (!RandomPasswordGenerator::run(display, password, sizeof(password))) {
    return false;
  }

  const uint16_t credentialId = Storage::credentialIdAt(storage, credentialIndex);
  if (credentialId == 0) {
    return false;
  }

  return Storage::updateCredential(storage, credentialId, nullptr, nullptr, password);
#else
  display.clearDisplay();
  DisplayHelpers::DrawHeader(display, TXT_EDIT_TITLE);
  display.setTextColor(SSD1306_WHITE);
  display.setCursor(0, 24);
  display.print(TXT_EDIT_UNAVAILABLE);
  display.display();
  waitForBack();
  return false;
#endif
}
}  // namespace EditEntryMode
#endif
