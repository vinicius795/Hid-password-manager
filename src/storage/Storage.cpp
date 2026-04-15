#include "Storage.h"

#include <Arduino.h>
#include <EEPROM.h>
#include <string.h>

#include "../platform/PlatformStorage.h"

namespace {
template <size_t N>
void copyString(char (&destination)[N], const char* source) {
  strncpy(destination, source, N - 1);
  destination[N - 1] = '\0';
}

int recordAddress(uint8_t index) {
  return EepromConfig::kRecordsAddress +
         (static_cast<int>(index) * sizeof(EepromConfig::CredentialRecord));
}

void clearState(Storage::State& state) {
  state.itemCount = 0;
  state.nextId = 1;
}

void writeCredential(uint8_t index, const EepromConfig::CredentialRecord& item) {
  EEPROM.put(recordAddress(index), item);
}

void clearCredentialSlots() {
  const EepromConfig::CredentialRecord blank{};
  for (uint8_t index = 0; index < EepromConfig::kMaxItems; ++index) {
    writeCredential(index, blank);
  }
}

bool load(Storage::State& state) {
  EepromConfig::StorageHeader header{};
  int address = EepromConfig::kStorageHeaderAddress;

  EEPROM.get(address, header);

  if (header.magic != EepromConfig::kStorageMagic ||
      header.version != EepromConfig::kVersion ||
      header.itemCount > EepromConfig::kMaxItems || header.nextId == 0) {
    return false;
  }

  state.itemCount = header.itemCount;
  state.nextId = header.nextId;
  return true;
}

void seed(Storage::State& state) {
  clearState(state);
  clearCredentialSlots();
  Storage::save(state);
}
}  // namespace

namespace Storage {
void begin(State& state) {
  PlatformStorage::begin();

  if (!load(state)) {
    seed(state);
  }
}

void save(const State& state) {
  const EepromConfig::StorageHeader header{
      EepromConfig::kStorageMagic,
      EepromConfig::kVersion,
      state.itemCount,
      state.nextId,
  };

  int address = EepromConfig::kStorageHeaderAddress;
  EEPROM.put(address, header);
  PlatformStorage::commit();
}

bool readCredential(const State& state,
                    uint8_t index,
                    EepromConfig::CredentialRecord& item) {
  if (index >= state.itemCount) {
    return false;
  }

  EEPROM.get(recordAddress(index), item);
  item.name[EepromConfig::kNameCapacity - 1] = '\0';
  item.username[EepromConfig::kUsernameCapacity - 1] = '\0';
  item.password[EepromConfig::kPasswordCapacity - 1] = '\0';
  return true;
}

bool readCredentialName(const State& state, uint8_t index, char* name, uint8_t capacity) {
  if (capacity == 0) {
    return false;
  }

  EepromConfig::CredentialRecord item{};
  if (!readCredential(state, index, item)) {
    name[0] = '\0';
    return false;
  }

  strncpy(name, item.name, capacity - 1);
  name[capacity - 1] = '\0';
  return true;
}

uint16_t credentialIdAt(const State& state, uint8_t index) {
  EepromConfig::CredentialRecord item{};
  if (!readCredential(state, index, item)) {
    return 0;
  }
  return item.id;
}

int8_t findIndexById(const State& state, uint16_t credentialId) {
  if (credentialId == 0) {
    return -1;
  }

  for (uint8_t index = 0; index < state.itemCount; ++index) {
    EepromConfig::CredentialRecord item{};
    if (readCredential(state, index, item) && item.id == credentialId) {
      return static_cast<int8_t>(index);
    }
  }

  return -1;
}

uint16_t createCredential(State& state,
                          const char* name,
                          const char* username,
                          const char* password) {
  if (state.itemCount >= EepromConfig::kMaxItems) {
    return 0;
  }

  EepromConfig::CredentialRecord item{};
  item.id = state.nextId++;
  copyString(item.name, name);
  copyString(item.username, username);
  copyString(item.password, password);
  writeCredential(state.itemCount, item);
  ++state.itemCount;
  save(state);
  return item.id;
}

bool updateCredential(State& state,
                      uint16_t credentialId,
                      const char* name,
                      const char* username,
                      const char* password) {
  const int8_t index = findIndexById(state, credentialId);
  if (index < 0) {
    return false;
  }

  EepromConfig::CredentialRecord item{};
  if (!readCredential(state, static_cast<uint8_t>(index), item)) {
    return false;
  }

  if (name != nullptr) {
    copyString(item.name, name);
  }
  if (username != nullptr) {
    copyString(item.username, username);
  }
  if (password != nullptr) {
    copyString(item.password, password);
  }

  writeCredential(static_cast<uint8_t>(index), item);
  PlatformStorage::commit();
  return true;
}

bool deleteCredential(State& state, uint16_t credentialId) {
  const int8_t index = findIndexById(state, credentialId);
  if (index < 0) {
    return false;
  }

  for (uint8_t current = static_cast<uint8_t>(index); current + 1 < state.itemCount;
       ++current) {
    EepromConfig::CredentialRecord item{};
    readCredential(state, current + 1, item);
    writeCredential(current, item);
  }

  const EepromConfig::CredentialRecord blank{};
  writeCredential(state.itemCount - 1, blank);
  --state.itemCount;
  save(state);
  return true;
}

void wipeCredentials(State& state) {
  clearState(state);
  clearCredentialSlots();
  save(state);
}
}  // namespace Storage
