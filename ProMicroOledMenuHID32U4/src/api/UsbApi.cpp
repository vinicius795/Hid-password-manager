#include "UsbApi.h"

#if ENABLE(USB_API)
#include <stdlib.h>
#include <string.h>

namespace {
constexpr unsigned long kSerialBaud = 115200;
constexpr uint8_t kApiVersion = 1;
constexpr uint8_t kMaxFields = 5;

uint8_t splitFields(char* line, char** fields) {
  uint8_t count = 1;
  bool escaped = false;
  fields[0] = line;

  while (*line != '\0') {
    if (escaped) {
      escaped = false;
    } else if (*line == '\\') {
      escaped = true;
    } else if (*line == '|') {
      if (count >= kMaxFields) {
        return kMaxFields + 1;
      }

      *line = '\0';
      fields[count++] = line + 1;
    }

    ++line;
  }

  return count;
}

void unescapeInPlace(char* text) {
  char* read = text;
  char* write = text;

  while (*read != '\0') {
    if (*read == '\\' && *(read + 1) != '\0') {
      ++read;
      switch (*read) {
        case 'n':
          *write++ = '\n';
          break;
        case 'r':
          *write++ = '\r';
          break;
        case 't':
          *write++ = '\t';
          break;
        case 'b':
          *write++ = '\b';
          break;
        case '|':
          *write++ = '|';
          break;
        case '\\':
          *write++ = '\\';
          break;
        default:
          *write++ = *read;
          break;
      }
    } else {
      *write++ = *read;
    }

    ++read;
  }

  *write = '\0';
}

uint16_t parseId(const char* text) {
  return static_cast<uint16_t>(strtoul(text, nullptr, 10));
}

bool fieldsTooLong(const char* name, const char* username, const char* password) {
  return (name != nullptr && strlen(name) >= EepromConfig::kNameCapacity) ||
         (username != nullptr && strlen(username) >= EepromConfig::kUsernameCapacity) ||
         (password != nullptr && strlen(password) >= EepromConfig::kPasswordCapacity);
}

void printEscaped(const char* text) {
  while (*text != '\0') {
    switch (*text) {
      case '\n':
        Serial.print(F("\\n"));
        break;
      case '\r':
        Serial.print(F("\\r"));
        break;
      case '\t':
        Serial.print(F("\\t"));
        break;
      case '\b':
        Serial.print(F("\\b"));
        break;
      case '|':
        Serial.print(F("\\|"));
        break;
      case '\\':
        Serial.print(F("\\\\"));
        break;
      default:
        Serial.print(*text);
        break;
    }

    ++text;
  }
}

void respondOk(char command, uint16_t id) {
  Serial.print(F("OK|"));
  Serial.print(command);
  Serial.print('|');
  Serial.println(id);
}

void respondError(char command, const __FlashStringHelper* code) {
  Serial.print(F("ERR|"));
  Serial.print(command);
  Serial.print('|');
  Serial.println(code);
}

void respondBadId(char command) {
  respondError(command, F("BI"));
}

void respondFields(char command) {
  respondError(command, F("FL"));
}

void respondNotFound(char command) {
  respondError(command, F("NF"));
}

void respondTooLong(char command) {
  respondError(command, F("TL"));
}

void respondUnknown() {
  respondError('?', F("UN"));
}

void respondOverflow() {
  respondError('?', F("OV"));
}

void respondInfo() {
  Serial.print(F("OK|I|"));
  Serial.print(kApiVersion);
  Serial.print('|');
  Serial.print(EepromConfig::kVersion);
  Serial.print('|');
  Serial.print(EepromConfig::kMaxItems);
  Serial.print('|');
  Serial.print(EepromConfig::kNameCapacity - 1);
  Serial.print('|');
  Serial.print(EepromConfig::kUsernameCapacity - 1);
  Serial.print('|');
  Serial.print(EepromConfig::kPasswordCapacity - 1);
  Serial.print('|');
  Serial.println(UsbApi::kLineBufferCapacity - 1);
}

void dumpCredentials(const Storage::State& storage) {
  Serial.print(F("OK|B|"));
  Serial.print(storage.itemCount);
  Serial.print('|');
  Serial.print(EepromConfig::kMaxItems);
  Serial.print('|');
  Serial.print(storage.nextId);
  Serial.print('|');
  Serial.println(EepromConfig::kVersion);

  for (uint8_t index = 0; index < storage.itemCount; ++index) {
    EepromConfig::CredentialRecord item{};
    if (!Storage::readCredential(storage, index, item)) {
      continue;
    }

    Serial.print(F("ITEM|"));
    Serial.print(item.id);
    Serial.print('|');
    printEscaped(item.name);
    Serial.print('|');
    printEscaped(item.username);
    Serial.print('|');
    printEscaped(item.password);
    Serial.println();
  }

  Serial.println(F("END|B"));
}

UsbApi::PollResult processLine(char* line, Storage::State& storage) {
  UsbApi::PollResult result{false, 0};
  char* fields[kMaxFields] = {};
  const uint8_t fieldCount = splitFields(line, fields);
  if (fields[0][0] == '\0') {
    return result;
  }
  if (fields[0][1] != '\0') {
    respondUnknown();
    return result;
  }

  const char command = fields[0][0];

  if (command == 'I') {
    if (fieldCount != 1) {
      respondFields(command);
      return result;
    }

    respondInfo();
    return result;
  }

  if (command == 'B') {
    if (fieldCount != 1) {
      respondFields(command);
      return result;
    }

    dumpCredentials(storage);
    return result;
  }

  if (command == 'C') {
    if (fieldCount != 4) {
      respondFields(command);
      return result;
    }

    unescapeInPlace(fields[1]);
    unescapeInPlace(fields[2]);
    unescapeInPlace(fields[3]);
    if (fieldsTooLong(fields[1], fields[2], fields[3])) {
      respondTooLong(command);
      return result;
    }

    const uint16_t id =
        Storage::createCredential(storage, fields[1], fields[2], fields[3]);
    if (id == 0) {
      respondError(command, F("FU"));
      return result;
    }

    respondOk(command, id);
    result.storageChanged = true;
    return result;
  }

  if (command == 'E') {
    if (fieldCount != 5) {
      respondFields(command);
      return result;
    }

    const uint16_t id = parseId(fields[1]);
    if (id == 0) {
      respondBadId(command);
      return result;
    }

    const char* name = nullptr;
    const char* username = nullptr;
    const char* password = nullptr;

    if (fields[2][0] != '\0') {
      unescapeInPlace(fields[2]);
      name = fields[2];
    }
    if (fields[3][0] != '\0') {
      unescapeInPlace(fields[3]);
      username = fields[3];
    }
    if (fields[4][0] != '\0') {
      unescapeInPlace(fields[4]);
      password = fields[4];
    }

    if (fieldsTooLong(name, username, password)) {
      respondTooLong(command);
      return result;
    }

    if (!Storage::updateCredential(storage, id, name, username, password)) {
      respondNotFound(command);
      return result;
    }

    respondOk(command, id);
    result.storageChanged = true;
    return result;
  }

  if (command == 'D') {
    if (fieldCount != 2) {
      respondFields(command);
      return result;
    }

    const uint16_t id = parseId(fields[1]);
    if (id == 0) {
      respondBadId(command);
      return result;
    }

    if (!Storage::deleteCredential(storage, id)) {
      respondNotFound(command);
      return result;
    }

    respondOk(command, id);
    result.storageChanged = true;
    result.deletedId = id;
    return result;
  }

  respondUnknown();
  return result;
}
}  // namespace

namespace UsbApi {
void begin(State& state) {
  state.length = 0;
  state.overflowed = false;
  state.lineBuffer[0] = '\0';
  Serial.begin(kSerialBaud);
}

PollResult poll(State& state, Storage::State& storage) {
  while (Serial.available() > 0) {
    const char value = static_cast<char>(Serial.read());

    if (value == '\r') {
      continue;
    }

    if (value == '\n') {
      if (state.overflowed) {
        state.length = 0;
        state.overflowed = false;
        state.lineBuffer[0] = '\0';
        respondOverflow();
        return PollResult{false, 0};
      }

      state.lineBuffer[state.length] = '\0';
      PollResult result = processLine(state.lineBuffer, storage);
      state.length = 0;
      state.lineBuffer[0] = '\0';
      return result;
    }

    if (state.overflowed) {
      continue;
    }

    if (state.length + 1 >= sizeof(state.lineBuffer)) {
      state.length = 0;
      state.overflowed = true;
      state.lineBuffer[0] = '\0';
      continue;
    }

    state.lineBuffer[state.length++] = value;
  }

  return PollResult{false, 0};
}
}  // namespace UsbApi
#endif
