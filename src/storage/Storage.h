#pragma once

#include "../config/EepromConfig.h"

namespace Storage {
struct State {
  uint8_t itemCount;
  uint16_t nextId;
};

void begin(State& state);
void save(const State& state);
bool readCredential(const State& state,
                    uint8_t index,
                    EepromConfig::CredentialRecord& item);
bool readCredentialName(const State& state, uint8_t index, char* name, uint8_t capacity);
uint16_t credentialIdAt(const State& state, uint8_t index);
int8_t findIndexById(const State& state, uint16_t credentialId);
uint16_t createCredential(State& state,
                          const char* name,
                          const char* username,
                          const char* password);
bool updateCredential(State& state,
                      uint16_t credentialId,
                      const char* name,
                      const char* username,
                      const char* password);
bool deleteCredential(State& state, uint16_t credentialId);
void wipeCredentials(State& state);
}  // namespace Storage
