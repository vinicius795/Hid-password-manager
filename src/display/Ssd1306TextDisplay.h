#pragma once

#include <Arduino.h>
#include <Print.h>
#include <Wire.h>

constexpr uint8_t SSD1306_BLACK = 0;
constexpr uint8_t SSD1306_WHITE = 1;
constexpr uint8_t SSD1306_SWITCHCAPVCC = 0x02;

class Ssd1306TextDisplay : public Print {
 public:
  Ssd1306TextDisplay(uint8_t width, uint8_t height, TwoWire* wire, int8_t resetPin);

  bool begin(uint8_t switchVcc, uint8_t address);
  void clearDisplay();
  void display();
  void setCursor(int16_t x, int16_t y);
  void setTextColor(uint16_t color);
  void setTextSize(uint8_t size);
  void drawLine(int16_t x0, int16_t y0, int16_t x1, int16_t y1, uint16_t color);
  void fillRect(int16_t x, int16_t y, int16_t w, int16_t h, uint16_t color);
  size_t write(uint8_t value) override;

 private:
  uint8_t width_;
  uint8_t height_;
  TwoWire* wire_;
  int8_t resetPin_;
  uint8_t address_;
  int16_t cursorX_;
  int16_t cursorY_;
  uint8_t textColor_;
  uint8_t textSize_;

  void command(uint8_t value);
  void setAddress(uint8_t page, uint8_t column);
  void writeData(uint8_t value);
  void writeRepeated(uint8_t value, uint8_t count);
  void drawChar(uint8_t value);
  void drawChar1(uint8_t value);
  void drawChar2(uint8_t value);
};
