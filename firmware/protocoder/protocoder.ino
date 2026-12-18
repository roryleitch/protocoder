// Protocoder: first test sketch for the ESP32-2432S028 (Cheap Yellow Display).
//
// Shows a short colour test (so we can check the display settings), then one
// 240x240 full-colour image in the middle of the 320x240 screen.
//
// Board: "ESP32 Dev Module". Library: LovyanGFX. Setup steps: firmware/README.md
// To show your own picture, regenerate image.c/image.h with firmware/tools/convert_image.py.

#include "display_config.h"

#include "src/images/aaa.h"
#include "src/images/beg_chibi.h"
#include "src/images/blep.h"
#include "src/images/bonk.h"
#include "src/images/boop.h"
#include "src/images/contemplate.h"
#include "src/images/cry_body.h"
#include "src/images/flop.h"
#include "src/images/lonely_again.h"
#include "src/images/math.h"
#include "src/images/procastinating.h"
#include "src/images/sad.h"
#include "src/images/sleep.h"

#define SHOW_COLOUR_TEST 1   // set to 0 once the colours are right

static LGFX lcd;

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
  lcd.fillScreen(TFT_BLACK);
  delay(10);
  struct Sticker { const uint16_t width, height; const uint16_t* pixels; };
  const Sticker stickers[] = {
    {aaa_width, aaa_height, aaa_pixels},
    {beg_chibi_width, beg_chibi_height, beg_chibi_pixels},
    {blep_width, blep_height, blep_pixels},
    {bonk_width, bonk_height, bonk_pixels},
    {boop_width, boop_height, boop_pixels},
    {contemplate_width, contemplate_height, contemplate_pixels},
    {cry_body_width, cry_body_height, cry_body_pixels},
    {flop_width, flop_height, flop_pixels},
    {lonely_again_width, lonely_again_height, lonely_again_pixels},
    {math_width, math_height, math_pixels},
    {procastinating_width, procastinating_height, procastinating_pixels},
    {sad_width, sad_height, sad_pixels},
    {sleep_width, sleep_height, sleep_pixels}
  };
  int x = (lcd.width() - stickers[image].width) / 2;
  int y = (lcd.height() - stickers[image].height) / 2;
  lcd.pushImage(x, y, stickers[image].width, stickers[image].height, stickers[image].pixels);

  Serial.println("Protocoder: image drawn");
  delay(60000);
}

void loop() {
  for (int i = 0; i < 13; i++) {
    showImage(i);
  }
}
