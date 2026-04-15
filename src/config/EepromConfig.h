#pragma once

#include <Arduino.h>

namespace EepromConfig {
constexpr int kBaseAddress = 0;
constexpr uint16_t kStorageMagic = 0x504D;
constexpr uint16_t kRecentMagic = 0x524D;
constexpr uint16_t kSecurityMagic = 0x534D;
constexpr uint8_t kVersion = 6;

// Banco temporario do prototipo atual: nome, usuario e senha.
constexpr uint8_t kMaxItems = 8;
constexpr uint8_t kRecentMaxEntries = 10;
constexpr uint8_t kNameCapacity = 16;
constexpr uint8_t kUsernameCapacity = 24;
constexpr uint8_t kPasswordCapacity = 49;

struct StorageHeader {
  uint16_t magic;
  uint8_t version;
  uint8_t itemCount;
  uint16_t nextId;
};

struct RecentHeader {
  uint16_t magic;
  uint8_t version;
  uint8_t count;
};

struct SecurityHeader {
  uint16_t magic;
  uint8_t version;
  uint8_t failedUnlockAttempts;
};

struct CredentialRecord {
  uint16_t id;
  char name[kNameCapacity];
  char username[kUsernameCapacity];
  char password[kPasswordCapacity];
};

constexpr int kStorageHeaderAddress = kBaseAddress;
constexpr int kRecordsAddress = kStorageHeaderAddress + sizeof(StorageHeader);
constexpr int kRecentHeaderAddress =
    kRecordsAddress + (sizeof(CredentialRecord) * kMaxItems);
constexpr int kRecentIdsAddress = kRecentHeaderAddress + sizeof(RecentHeader);
constexpr int kSecurityHeaderAddress =
    kRecentIdsAddress + (sizeof(uint16_t) * kRecentMaxEntries);
constexpr int kAllocatedBytes =
    kSecurityHeaderAddress + sizeof(SecurityHeader) - kBaseAddress;
}  // namespace EepromConfig
