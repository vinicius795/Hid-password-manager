#include <Arduino.h>

namespace {
constexpr uint32_t BAUD_RATE = 115200;
constexpr uint8_t COMMAND_HEADER = 0xA5;
constexpr unsigned long DEBOUNCE_MS = 30;

// D1 is reserved for the serial link between the 328P and the 16U2.
const uint8_t BUTTON_PINS[] = {2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13};
const uint8_t BUTTON_COMMANDS[] = {2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13};
constexpr uint8_t BUTTON_COUNT = sizeof(BUTTON_PINS) / sizeof(BUTTON_PINS[0]);

bool lastSamples[BUTTON_COUNT] = {HIGH, HIGH, HIGH};
bool stableStates[BUTTON_COUNT] = {HIGH, HIGH, HIGH};
unsigned long lastChangeMs[BUTTON_COUNT] = {0, 0, 0};

void sendCommand(uint8_t commandId) {
  Serial.write(COMMAND_HEADER);
  Serial.write(commandId);
}
}  // namespace

void setup() {
  Serial.begin(BAUD_RATE);

  for (uint8_t index = 0; index < BUTTON_COUNT; ++index) {
    pinMode(BUTTON_PINS[index], INPUT_PULLUP);
  }
}

void loop() {
  for (uint8_t index = 0; index < BUTTON_COUNT; ++index) {
    const bool sample = digitalRead(BUTTON_PINS[index]);

    if (sample != lastSamples[index]) {
      lastSamples[index] = sample;
      lastChangeMs[index] = millis();
    }

    if (millis() - lastChangeMs[index] < DEBOUNCE_MS) {
      continue;
    }

    if (sample != stableStates[index]) {
      stableStates[index] = sample;

      if (stableStates[index] == LOW) {
        sendCommand(BUTTON_COMMANDS[index]);
      }
    }
  }
}
