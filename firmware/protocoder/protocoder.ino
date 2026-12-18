// Protocoder: first test sketch for the ESP32-2432S028 (Cheap Yellow Display).
//
// 1. Shows a colour test for 4 seconds, so we can confirm the display settings
//    (see the switches in display_config.h).
// 2. Draws a 160x120 indexed image scaled 2x to fill the 320x240 screen.
//
// Board: "ESP32 Dev Module". Library: LovyanGFX. Setup steps: firmware/README.md

#include "display_config.h"
#include "indexed_image.h"
#include "placeholder_face.h"

static LGFX lcd;

// Draws `img` at (x, y), each image pixel becoming a scale x scale block.
// Works in strips so only a few KB of RAM are needed, not a full 150 KB frame.
void drawIndexedImage(const IndexedImage& img, int x, int y, int scale) {
  // Turn the RGB palette into the screen's 16-bit colours once. LovyanGFX
  // expects raw uint16_t pixel buffers to be byte-swapped RGB565, hence swap565.
  uint16_t palette565[256];
  for (int i = 0; i < img.palette_size; i++) {
    palette565[i] = lgfx::swap565(img.palette[i * 3], img.palette[i * 3 + 1], img.palette[i * 3 + 2]);
  }

  const int rowsPerStrip = 8;                 // image rows per push
  const int outWidth = img.width * scale;
  static uint16_t strip[320 * 8 * 2];          // big enough for 320 px wide, 8 rows at 2x
  if (outWidth * rowsPerStrip * scale > (int)(sizeof(strip) / sizeof(strip[0]))) {
    return;  // image too wide for the strip buffer
  }

  lcd.startWrite();
  for (int sy = 0; sy < img.height; sy += rowsPerStrip) {
    int rows = min(rowsPerStrip, img.height - sy);
    uint16_t* out = strip;
    for (int r = 0; r < rows; r++) {
      const uint8_t* src = img.pixels + (sy + r) * img.width;
      uint16_t* line = out;
      for (int sx = 0; sx < img.width; sx++) {
        uint16_t c = palette565[src[sx]];
        for (int k = 0; k < scale; k++) *out++ = c;
      }
      for (int k = 1; k < scale; k++) {          // repeat the line for vertical scale
        memcpy(out, line, outWidth * sizeof(uint16_t));
        out += outWidth;
      }
    }
    lcd.pushImage(x, y + sy * scale, outWidth, rows * scale, strip);
  }
  lcd.endWrite();
}

void drawColourTest() {
  struct Bar { const char* name; uint8_t r, g, b; };
  const Bar bars[] = {
    {"RED", 255, 0, 0}, {"GREEN", 0, 255, 0}, {"BLUE", 0, 0, 255}, {"WHITE", 255, 255, 255},
  };
  lcd.fillScreen(TFT_BLACK);
  int h = lcd.height() / 5;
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

  drawColourTest();
  delay(4000);

  lcd.fillScreen(TFT_BLACK);
  int scale = 2;
  int x = (lcd.width() - placeholder_face_image.width * scale) / 2;
  int y = (lcd.height() - placeholder_face_image.height * scale) / 2;
  drawIndexedImage(placeholder_face_image, x, y, scale);
  Serial.println("Protocoder: image drawn");
}

void loop() {
}
