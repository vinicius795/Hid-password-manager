#include <Arduino.h>
#include <Keyboard.h>
#include <Wire.h>

#include "src/config/AppConfig.h"
#include "src/config/FeatureConfigCore.h"
#include "src/display/DisplayHelpers.h"
#include "src/display/Ssd1306TextDisplay.h"
#include "src/localization/Localization.h"
#include "src/modes/EditEntryMode.h"
#include "src/modes/JumpLetterMode.h"
#include "src/modes/ListMode.h"
#include "src/modes/RecentMode.h"
#include "src/modes/SearchMode.h"
#include "src/security/SecureBoot.h"
#include "src/security/SecurityState.h"
#include "src/security/UnlockPassword.h"
#include "src/storage/Storage.h"
#if ENABLE(USB_API)
#include "src/api/UsbApi.h"
#endif

namespace {
enum class Screen : uint8_t {
  kMainMenu,
#if ENABLE(MENU_RECENT)
  kRecentMode,
#endif
#if ENABLE(MENU_LIST)
  kListMode,
#endif
#if ENABLE(MENU_JUMP_LETTER)
  kJumpLetterMode,
#endif
#if ENABLE(MENU_SEARCH)
  kSearchMode,
#endif
  kDetail,
};

enum class DetailField : uint8_t {
  kUsername,
  kPassword,
#if ENABLE(EDIT_ENTRY)
  kEditPassword,
#endif
};

enum class SentField : uint8_t {
  kNone,
  kUsername,
  kPassword,
};

Ssd1306TextDisplay display(AppConfig::kScreenWidth, AppConfig::kScreenHeight, &Wire,
                           AppConfig::kOledReset);
Storage::State storage{};
#if ENABLE(MENU_RECENT)
RecentMode::State recentMode{};
#endif
#if ENABLE(MENU_LIST)
ListMode::State listMode{};
#endif
#if ENABLE(MENU_JUMP_LETTER)
JumpLetterMode::State jumpLetterMode{};
#endif
#if ENABLE(MENU_SEARCH)
SearchMode::State searchMode{};
#endif
#if ENABLE(USB_API)
UsbApi::State usbApi{};
#endif
#if ENABLE(UNLOCK_PASSWORD)
SecurityState::State securityState{};
#endif

Screen currentScreen = Screen::kMainMenu;
Screen detailReturnScreen = Screen::kMainMenu;
DetailField selectedDetailField = DetailField::kUsername;
uint8_t mainMenuIndex = 0;
uint8_t detailCredentialIndex = 0;
unsigned long readyAtMs = 0;
unsigned long feedbackUntilMs = 0;
bool displayOk = false;
uint8_t activeDisplayAddress = AppConfig::kOledAddressPrimary;
SentField lastSentField = SentField::kNone;
#if ENABLE(UNLOCK_PASSWORD)
bool deviceUnlocked = false;
#else
bool deviceUnlocked = true;
#endif

struct ButtonState {
  uint8_t pin;
  bool stablePressed;
  bool lastReading;
  unsigned long changedAtMs;
};

ButtonState upButton{AppConfig::kBtnUpPin, false, false, 0};
ButtonState downButton{AppConfig::kBtnDownPin, false, false, 0};
ButtonState auxButton{AppConfig::kBtnAuxPin, false, false, 0};
ButtonState sendButton{AppConfig::kBtnSendPin, false, false, 0};
const Screen kMainMenuItems[] = {
#if ENABLE(MENU_RECENT)
    Screen::kRecentMode,
#endif
#if ENABLE(MENU_LIST)
    Screen::kListMode,
#endif
#if ENABLE(MENU_JUMP_LETTER)
    Screen::kJumpLetterMode,
#endif
#if ENABLE(MENU_SEARCH)
    Screen::kSearchMode,
#endif
};
constexpr uint8_t kMainMenuCount = sizeof(kMainMenuItems) / sizeof(kMainMenuItems[0]);
constexpr uint8_t kDetailFieldCount =
#if ENABLE(EDIT_ENTRY)
    3;
#else
    2;
#endif

bool readPressed(uint8_t pin) {
  return digitalRead(pin) == LOW;
}

bool wasPressed(ButtonState& button) {
  const bool reading = readPressed(button.pin);

  if (reading != button.lastReading) {
    button.lastReading = reading;
    button.changedAtMs = millis();
  }

  if ((millis() - button.changedAtMs) < AppConfig::kDebounceMs) {
    return false;
  }

  if (reading != button.stablePressed) {
    button.stablePressed = reading;
    if (button.stablePressed) {
      return true;
    }
  }

  return false;
}

const __FlashStringHelper* mainMenuLabel(Screen screen) {
  switch (screen) {
#if ENABLE(MENU_RECENT)
    case Screen::kRecentMode:
      return TXT_MENU_RECENT;
#endif
#if ENABLE(MENU_LIST)
    case Screen::kListMode:
      return TXT_MENU_LIST;
#endif
#if ENABLE(MENU_JUMP_LETTER)
    case Screen::kJumpLetterMode:
      return TXT_MENU_JUMP_LETTER;
#endif
#if ENABLE(MENU_SEARCH)
    case Screen::kSearchMode:
      return TXT_MENU_SEARCH;
#endif
    default:
      return TXT_MAIN_MENU;
  }
}

void moveDetailSelection(int8_t delta) {
  int8_t fieldIndex = static_cast<int8_t>(selectedDetailField) + delta;
  if (fieldIndex < 0) {
    fieldIndex = kDetailFieldCount - 1;
  } else if (fieldIndex >= kDetailFieldCount) {
    fieldIndex = 0;
  }

  selectedDetailField = static_cast<DetailField>(fieldIndex);
}

void typeByte(char value) {
  switch (value) {
    case '\\':
      Keyboard.press(AppConfig::kHidKeyNonUsBackslash);
      Keyboard.release(AppConfig::kHidKeyNonUsBackslash);
      break;
    case '\r':
    case '\n':
      Keyboard.write(KEY_RETURN);
      break;
    case '\t':
      Keyboard.write(KEY_TAB);
      break;
    case '\b':
      Keyboard.write(KEY_BACKSPACE);
      break;
    default:
      Keyboard.write(static_cast<uint8_t>(value));
      break;
  }
}

void typeText(const char* text) {
  while (*text != '\0') {
    typeByte(*text++);
    delay(6);
  }

  Keyboard.releaseAll();
  feedbackUntilMs = millis() + AppConfig::kSendFeedbackMs;
}

void drawMainMenu() {
  DisplayHelpers::DrawHeader(display, TXT_MAIN_MENU);

  for (uint8_t row = 0; row < kMainMenuCount; ++row) {
    const int16_t y = 16 + (row * 11);
    DisplayHelpers::DrawSelectableRow(display, y, row == mainMenuIndex);

    display.setCursor(2, y);
    display.print(mainMenuLabel(kMainMenuItems[row]));
  }

  DisplayHelpers::DrawFooter(display, TXT_OPEN);
}

void drawDetailField(int16_t y,
                     bool selected,
                     const __FlashStringHelper* label,
                     const char* value) {
  DisplayHelpers::DrawSelectableRow(display, y, selected);

  display.setCursor(2, y);
  display.print(label);
  display.print(F(": "));
  display.print(value);
}

void drawDetailScreen() {
  DisplayHelpers::DrawHeader(display, TXT_DETAIL);

  EepromConfig::CredentialRecord item{};
  if (!Storage::readCredential(storage, detailCredentialIndex, item)) {
    return;
  }

  display.setTextColor(SSD1306_WHITE);
  display.setCursor(0, 14);
  display.print(item.name);

  drawDetailField(26, selectedDetailField == DetailField::kUsername, TXT_USERNAME_LABEL,
                  item.username);
  drawDetailField(38, selectedDetailField == DetailField::kPassword, TXT_PASSWORD_LABEL,
                  item.password);
#if ENABLE(EDIT_ENTRY)
  DisplayHelpers::DrawSelectableRow(display, 50,
                                    selectedDetailField == DetailField::kEditPassword);
  display.setCursor(2, 50);
  display.print(TXT_EDIT_PASSWORD_LABEL);
#endif

  if (millis() < feedbackUntilMs) {
    display.setTextColor(SSD1306_WHITE);
    display.drawLine(0, 59, AppConfig::kScreenWidth - 1, 59, SSD1306_WHITE);
    display.setCursor(0, 53);
    display.print(TXT_SENT_PREFIX);
    if (lastSentField == SentField::kUsername) {
      display.print(TXT_SENT_USERNAME);
    } else {
      display.print(TXT_SENT_PASSWORD);
    }
    display.print(TXT_SENT_SUFFIX);
  }
#if !ENABLE(EDIT_ENTRY)
  else {
    DisplayHelpers::DrawFooter(display, TXT_BACK_SEND);
  }
#endif
}

int8_t currentModeCredentialIndex() {
  switch (currentScreen) {
#if ENABLE(MENU_RECENT)
    case Screen::kRecentMode:
      return RecentMode::selectedCredentialIndex(recentMode, storage);
#endif
#if ENABLE(MENU_LIST)
    case Screen::kListMode:
      return ListMode::selectedCredentialIndex(listMode);
#endif
#if ENABLE(MENU_JUMP_LETTER)
    case Screen::kJumpLetterMode:
      return JumpLetterMode::selectedCredentialIndex(jumpLetterMode);
#endif
#if ENABLE(MENU_SEARCH)
    case Screen::kSearchMode:
      return SearchMode::selectedCredentialIndex(searchMode);
#endif
    default:
      return -1;
  }
}

void enterModeFromMainMenu() {
  currentScreen = kMainMenuItems[mainMenuIndex];
#if ENABLE(MENU_JUMP_LETTER)
  if (currentScreen == Screen::kJumpLetterMode) {
    JumpLetterMode::reset(jumpLetterMode);
  }
#endif
#if ENABLE(MENU_SEARCH)
  if (currentScreen == Screen::kSearchMode) {
    SearchMode::reset(searchMode);
  }
#endif
}

void openDetailFromCurrentMode() {
  const int8_t credentialIndex = currentModeCredentialIndex();
  if (credentialIndex < 0) {
    return;
  }

  detailCredentialIndex = static_cast<uint8_t>(credentialIndex);
  detailReturnScreen = currentScreen;
  selectedDetailField = DetailField::kUsername;
  currentScreen = Screen::kDetail;
}

void rebuildModeIndexes() {
#if ENABLE(MENU_LIST)
  ListMode::rebuild(listMode, storage);
#endif
#if ENABLE(MENU_JUMP_LETTER)
  JumpLetterMode::rebuild(jumpLetterMode, storage);
#endif
#if ENABLE(MENU_SEARCH)
  SearchMode::rebuild(searchMode, storage);
#endif
}

void sendSelectedField() {
  if (currentScreen != Screen::kDetail) {
    return;
  }

  EepromConfig::CredentialRecord item{};
  if (!Storage::readCredential(storage, detailCredentialIndex, item)) {
    currentScreen = Screen::kMainMenu;
    return;
  }

#if ENABLE(EDIT_ENTRY)
  if (selectedDetailField == DetailField::kEditPassword) {
    if (displayOk && EditEntryMode::run(display, storage, detailCredentialIndex)) {
      rebuildModeIndexes();
    }
    return;
  }
#endif

  if (selectedDetailField == DetailField::kUsername) {
    typeText(item.username);
    lastSentField = SentField::kUsername;
  } else {
    typeText(item.password);
    lastSentField = SentField::kPassword;
  }

#if ENABLE(MENU_RECENT)
  RecentMode::registerTransmission(recentMode, item.id);
#endif
}

void drawMenu() {
  if (!displayOk) {
    return;
  }

  display.clearDisplay();
  switch (currentScreen) {
    case Screen::kMainMenu:
      drawMainMenu();
      break;
#if ENABLE(MENU_RECENT)
    case Screen::kRecentMode:
      RecentMode::draw(display, recentMode, storage);
      break;
#endif
#if ENABLE(MENU_LIST)
    case Screen::kListMode:
      ListMode::draw(display, listMode, storage);
      break;
#endif
#if ENABLE(MENU_JUMP_LETTER)
    case Screen::kJumpLetterMode:
      JumpLetterMode::draw(display, jumpLetterMode, storage);
      break;
#endif
#if ENABLE(MENU_SEARCH)
    case Screen::kSearchMode:
      SearchMode::draw(display, searchMode, storage);
      break;
#endif
    case Screen::kDetail:
      drawDetailScreen();
      break;
  }

  display.display();
}

void drawDisplayError() {
  display.clearDisplay();
  display.setTextColor(SSD1306_WHITE);
  display.setTextSize(1);
  display.setCursor(0, 0);
  display.println(TXT_OLED_FAIL_1);
  display.println(TXT_OLED_FAIL_2);
  display.println(TXT_OLED_FAIL_3);
  display.display();
  delay(1500);
}

void drawStatusMessage(const __FlashStringHelper* message) {
  if (!displayOk) {
    return;
  }

  display.clearDisplay();
  DisplayHelpers::DrawHeader(display, TXT_UNLOCK_TITLE);
  display.setTextColor(SSD1306_WHITE);
  display.setCursor(0, 24);
  display.print(message);
  display.display();
}
}  // namespace

void setup() {
  pinMode(AppConfig::kBtnUpPin, INPUT_PULLUP);
  pinMode(AppConfig::kBtnDownPin, INPUT_PULLUP);
  pinMode(AppConfig::kBtnAuxPin, INPUT_PULLUP);
  pinMode(AppConfig::kBtnSendPin, INPUT_PULLUP);

#if ENABLE(SECURE_BOOT)
  if (!SecureBoot::shouldStart()) {
    while (true) {
      delay(1000);
    }
  }
#endif

  Storage::begin(storage);
#if ENABLE(MENU_RECENT)
  RecentMode::begin(recentMode);
#endif
#if ENABLE(UNLOCK_PASSWORD)
  SecurityState::begin(securityState);
#endif
#if ENABLE(MENU_JUMP_LETTER)
  JumpLetterMode::begin(jumpLetterMode, storage);
#endif
#if ENABLE(MENU_SEARCH)
  SearchMode::begin(searchMode, storage);
#endif

  Wire.begin();
  displayOk = display.begin(SSD1306_SWITCHCAPVCC, activeDisplayAddress);
  if (!displayOk) {
    activeDisplayAddress = AppConfig::kOledAddressFallback;
    displayOk = display.begin(SSD1306_SWITCHCAPVCC, activeDisplayAddress);
  }
  if (!displayOk) {
    drawDisplayError();
  }

  Keyboard.begin(KeyboardLayout_pt_PT);
  Keyboard.releaseAll();
  readyAtMs = millis() + AppConfig::kHidBootDelayMs;

#if ENABLE(UNLOCK_PASSWORD)
  while (!deviceUnlocked) {
    const UnlockPassword::Result unlockResult =
        UnlockPassword::run(display, displayOk, securityState);
    if (unlockResult == UnlockPassword::Result::kUnlocked) {
      deviceUnlocked = true;
      break;
    }

#if ENABLE(SELF_DESTRUCTION)
    Storage::wipeCredentials(storage);
#if ENABLE(MENU_RECENT)
    RecentMode::clear(recentMode);
#endif
    SecurityState::resetFailedUnlocks(securityState);
    drawStatusMessage(TXT_UNLOCK_WIPED);
    delay(1200);
#endif
  }
#endif

#if ENABLE(USB_API)
  if (deviceUnlocked) {
    UsbApi::begin(usbApi);
  }
#endif
#if ENABLE(MENU_LIST)
  ListMode::begin(listMode, storage);
#endif
#if ENABLE(MENU_JUMP_LETTER)
  JumpLetterMode::rebuild(jumpLetterMode, storage);
#endif
#if ENABLE(MENU_SEARCH)
  SearchMode::rebuild(searchMode, storage);
#endif

  drawMenu();
}

void loop() {
#if ENABLE(USB_API)
  if (deviceUnlocked) {
    const UsbApi::PollResult apiResult = UsbApi::poll(usbApi, storage);
    if (apiResult.storageChanged) {
#if ENABLE(MENU_RECENT)
      if (apiResult.deletedId != 0) {
        RecentMode::removeCredentialId(recentMode, apiResult.deletedId);
      }
#endif
      rebuildModeIndexes();
      currentScreen = Screen::kMainMenu;
      drawMenu();
      return;
    }
  }
#endif

  if (wasPressed(upButton)) {
    switch (currentScreen) {
      case Screen::kMainMenu:
        if (mainMenuIndex == 0) {
          mainMenuIndex = kMainMenuCount - 1;
        } else {
          --mainMenuIndex;
        }
        break;
#if ENABLE(MENU_RECENT)
      case Screen::kRecentMode:
        RecentMode::moveUp(recentMode);
        break;
#endif
#if ENABLE(MENU_LIST)
      case Screen::kListMode:
        ListMode::moveUp(listMode);
        break;
#endif
#if ENABLE(MENU_JUMP_LETTER)
      case Screen::kJumpLetterMode:
        JumpLetterMode::moveUp(jumpLetterMode);
        break;
#endif
#if ENABLE(MENU_SEARCH)
      case Screen::kSearchMode:
        SearchMode::moveUp(searchMode);
        break;
#endif
      case Screen::kDetail:
        moveDetailSelection(-1);
        break;
    }
    drawMenu();
  }

  if (wasPressed(downButton)) {
    switch (currentScreen) {
      case Screen::kMainMenu:
        mainMenuIndex = (mainMenuIndex + 1) % kMainMenuCount;
        break;
#if ENABLE(MENU_RECENT)
      case Screen::kRecentMode:
        RecentMode::moveDown(recentMode);
        break;
#endif
#if ENABLE(MENU_LIST)
      case Screen::kListMode:
        ListMode::moveDown(listMode);
        break;
#endif
#if ENABLE(MENU_JUMP_LETTER)
      case Screen::kJumpLetterMode:
        JumpLetterMode::moveDown(jumpLetterMode);
        break;
#endif
#if ENABLE(MENU_SEARCH)
      case Screen::kSearchMode:
        SearchMode::moveDown(searchMode);
        break;
#endif
      case Screen::kDetail:
        moveDetailSelection(1);
        break;
    }
    drawMenu();
  }

  if (wasPressed(auxButton)) {
    switch (currentScreen) {
      case Screen::kMainMenu:
        enterModeFromMainMenu();
        break;
#if ENABLE(MENU_RECENT)
      case Screen::kRecentMode:
        openDetailFromCurrentMode();
        break;
#endif
#if ENABLE(MENU_LIST)
      case Screen::kListMode:
        openDetailFromCurrentMode();
        break;
#endif
#if ENABLE(MENU_JUMP_LETTER)
      case Screen::kJumpLetterMode:
        if (JumpLetterMode::confirm(jumpLetterMode, storage)) {
          openDetailFromCurrentMode();
        }
        break;
#endif
#if ENABLE(MENU_SEARCH)
      case Screen::kSearchMode:
        if (SearchMode::confirm(searchMode, storage)) {
          openDetailFromCurrentMode();
        }
        break;
#endif
      case Screen::kDetail:
        currentScreen = detailReturnScreen;
        break;
    }
    drawMenu();
  }

  if (wasPressed(sendButton)) {
    if (currentScreen == Screen::kDetail && millis() >= readyAtMs) {
      sendSelectedField();
#if ENABLE(MENU_JUMP_LETTER)
    } else if (currentScreen == Screen::kJumpLetterMode) {
      if (JumpLetterMode::back(jumpLetterMode)) {
        currentScreen = Screen::kMainMenu;
      }
#endif
#if ENABLE(MENU_SEARCH)
    } else if (currentScreen == Screen::kSearchMode) {
      if (SearchMode::back(searchMode)) {
        currentScreen = Screen::kMainMenu;
      }
#endif
    } else if (currentScreen != Screen::kMainMenu) {
      currentScreen = Screen::kMainMenu;
    }
    drawMenu();
  }

  if (displayOk && feedbackUntilMs != 0 && millis() > feedbackUntilMs) {
    feedbackUntilMs = 0;
    drawMenu();
  }
}
