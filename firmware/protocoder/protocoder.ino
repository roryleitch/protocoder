// Protocoder: first test sketch for the ESP32-2432S028 (Cheap Yellow Display).
//
// Shows a short colour test (so we can check the display settings), then 13
// 240x240 full-colour images in the middle of the 320x240 screen every 6 seconds.
//
// Board: "ESP32 Dev Module". Library: LovyanGFX. Setup steps: firmware/README.md
// To show your own picture, regenerate image.c/image.h with firmware/tools/convert_image.py.

#include "display_config.h"
#include "src/images/imagearray.h"

#define SHOW_COLOUR_TEST 1   // set to 0 once the colours are right

static LGFX lcd;
unsigned long lastPoll = 0;
const unsigned long FAKE_LAP_MS = 120000; // 2min in ms 
int current_mood = -1; 

void drawColourTest() {
  struct Bar { const char* name; uint8_t r, g, b; };
  const Bar bars[] = {
    {"RED", 255, 0, 0}, {"GREEN", 0, 255, 0}, {"BLUE", 0, 0, 255}, {"WHITE", 255, 255, 255},
  };
  int h = lcd.height() / 5;
  lcd.fillScreen(TFT_BLACK);
  lcd.setTextSize(2);
  for (int i = 0; i < 4; i++) {
    lcd.fillRect(0, i * h, lcd.width(), h, lcd.color565(bars[i].r, bars[i].g, bars[i].b));
    lcd.setTextColor(i == 3 ? TFT_BLACK : TFT_WHITE);
    lcd.setCursor(8, i * h + h / 2 - 8);
    lcd.print(bars[i].name);
  }
  lcd.setTextColor(TFT_WHITE);
  lcd.setCursor(8, 4 * h + h / 2 - 8);
  lcd.print("This strip is BLACK");
}

void setup() {
  Serial.begin(115200);
  lcd.init();
  lcd.setRotation(1);       // landscape, 320x240. Try 3 if it's upside down.
  lcd.setBrightness(200);   // 0-255

#if SHOW_COLOUR_TEST
  drawColourTest();
  delay(3000);
#endif

  lcd.fillScreen(TFT_BLACK);
  // image.c stores plain RGB565 pixels; tell LovyanGFX not to expect swapped bytes.
  lcd.setSwapBytes(true);
}

void showImage(int image) {
  if (current_mood == image) {
    return;
  }
  lcd.fillScreen(TFT_BLACK);
  int x = (lcd.width() - stickers[image].width) / 2;
  int y = (lcd.height() - stickers[image].height) / 2;
  lcd.pushImage(x, y, stickers[image].width, stickers[image].height, stickers[image].pixels);
  current_mood = image;
  Serial.println("Protocoder: image drawn");
}

int moodFor(float pct) { // selects a mood based on claude usage %
  if (pct <= 20) {
    return MOOD_CRY_BODY;
  } else if (pct <= 50) {
    return MOOD_CONTEMPLATE;
  } else if (pct <= 80) {
    return MOOD_BLEP;
  } else if (pct > 80) {
    return MOOD_MATH;
  } else { // For offline 
    return MOOD_PROCASTINATING;
  }
}

float fakeUsage() { // test for reacting to usage 
  unsigned long lap_ms = millis() % FAKE_LAP_MS;
  float pct = (lap_ms * 100) / FAKE_LAP_MS;
  return pct;
}

void loop() {
  if (millis() - lastPoll >= 6000) {
    lastPoll = millis();
    showImage(moodFor(fakeUsage()));
  } 
}
