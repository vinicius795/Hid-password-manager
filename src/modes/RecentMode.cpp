#include "RecentMode.h"

#if ENABLE(MENU_RECENT)
#include <EEPROM.h>

#include "../config/AppConfig.h"
#include "../display/DisplayHelpers.h"
#include "../display/MenuNavigation.h"
#include "../localization/Localization.h"
#include "../platform/PlatformStorage.h"

namespace {

bool load(RecentMode::State& state) {
  EepromConfig::RecentHeader header{};
  int address = EepromConfig::kRecentHeaderAddress;

  EEPROM.get(address, header);
  address += sizeof(header);

  if (header.magic != EepromConfig::kRecentMagic ||
      header.version != EepromConfig::kVersion ||
      header.count > EepromConfig::kRecentMaxEntries) {
    return false;
  }

  state.count = header.count;
  state.selectedRow = 0;
  state.scrollOffset = 0;

  for (uint8_t index = 0; index < EepromConfig::kRecentMaxEntries; ++index) {
    EEPROM.get(address, state.credentialIds[index]);
    address += sizeof(uint16_t);
  }

  return true;
}

void save(const RecentMode::State& state) {
  const EepromConfig::RecentHeader header{
      EepromConfig::kRecentMagic,
      EepromConfig::kVersion,
      state.count,
  };

  int address = EepromConfig::kRecentHeaderAddress;
  EEPROM.put(address, header);
  address += sizeof(header);

  for (uint8_t index = 0; index < EepromConfig::kRecentMaxEntries; ++index) {
    EEPROM.put(address, state.credentialIds[index]);
    address += sizeof(uint16_t);
  }

  PlatformStorage::commit();
}
}  // namespace

namespace RecentMode {
void begin(State& state) {
  for (uint16_t& value : state.credentialIds) {
    value = 0;
  }

  if (!load(state)) {
    state.count = 0;
    state.selectedRow = 0;
    state.scrollOffset = 0;
    save(state);
  }
}

void clear(State& state) {
  for (uint16_t& value : state.credentialIds) {
    value = 0;
  }
  state.count = 0;
  state.selectedRow = 0;
  state.scrollOffset = 0;
  save(state);
}

void registerTransmission(State& state, uint16_t credentialId) {
  if (credentialId == 0) {
    return;
  }

  uint8_t existingIndex = state.count;
  for (uint8_t index = 0; index < state.count; ++index) {
    if (state.credentialIds[index] == credentialId) {
      existingIndex = index;
      break;
    }
  }

  if (existingIndex < state.count) {
    for (uint8_t index = existingIndex; index > 0; --index) {
      state.credentialIds[index] = state.credentialIds[index - 1];
    }
    state.credentialIds[0] = credentialId;
  } else {
    if (state.count < EepromConfig::kRecentMaxEntries) {
      ++state.count;
    }

    for (uint8_t index = state.count - 1; index > 0; --index) {
      state.credentialIds[index] = state.credentialIds[index - 1];
    }
    state.credentialIds[0] = credentialId;
  }

  state.selectedRow = 0;
  state.scrollOffset = 0;
  save(state);
}

void removeCredentialId(State& state, uint16_t credentialId) {
  if (credentialId == 0 || state.count == 0) {
    return;
  }

  uint8_t writeIndex = 0;
  for (uint8_t readIndex = 0; readIndex < state.count; ++readIndex) {
    if (state.credentialIds[readIndex] == credentialId) {
      continue;
    }

    state.credentialIds[writeIndex++] = state.credentialIds[readIndex];
  }

  for (uint8_t index = writeIndex; index < EepromConfig::kRecentMaxEntries; ++index) {
    state.credentialIds[index] = 0;
  }

  state.count = writeIndex;
  MenuNavigation::SyncScroll(state.count, state.selectedRow, state.scrollOffset);
  save(state);
}

void moveUp(State& state) {
  MenuNavigation::MoveUp(state.count, state.selectedRow, state.scrollOffset);
}

void moveDown(State& state) {
  MenuNavigation::MoveDown(state.count, state.selectedRow, state.scrollOffset);
}

int8_t selectedCredentialIndex(const State& state, const Storage::State& storage) {
  if (state.count == 0) {
    return -1;
  }

  return Storage::findIndexById(storage, state.credentialIds[state.selectedRow]);
}

void draw(DisplayType& display, const State& state, const Storage::State& storage) {
  DisplayHelpers::DrawHeader(display, TXT_MENU_RECENT);

  if (state.count == 0) {
    display.setTextColor(SSD1306_WHITE);
    display.setCursor(0, 20);
    display.println(TXT_NONE_SENT_1);
    display.setCursor(0, 31);
    display.println(TXT_NONE_SENT_2);
    DisplayHelpers::DrawFooter(display, TXT_ONLY_BACK);
    return;
  }

  for (uint8_t row = 0; row < AppConfig::kVisibleRows; ++row) {
    const uint8_t listIndex = state.scrollOffset + row;
    if (listIndex >= state.count) {
      break;
    }

    const int8_t credentialIndex =
        Storage::findIndexById(storage, state.credentialIds[listIndex]);
    const int16_t y = 16 + (row * 11);
    DisplayHelpers::DrawSelectableRow(display, y, listIndex == state.selectedRow);

    display.setCursor(2, y);
    display.print(listIndex + 1);
    display.print(F(". "));
    if (credentialIndex >= 0) {
      char name[EepromConfig::kNameCapacity] = {};
      Storage::readCredentialName(storage, static_cast<uint8_t>(credentialIndex),
                                  name, sizeof(name));
      display.print(name);
    } else {
      display.print(F("[indisponivel]"));
    }
  }

  DisplayHelpers::DrawFooter(display, TXT_OPEN_BACK);
}
}  // namespace RecentMode
#endif
