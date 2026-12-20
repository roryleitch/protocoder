// Protocoder: first test sketch for the ESP32-2432S028 (Cheap Yellow Display).
//
// Shows a short colour test (so we can check the display settings), then 13
// 240x240 full-colour images in the middle of the 320x240 screen based on claude usage.
//
// Board: "ESP32 Dev Module". Library: LovyanGFX. Setup steps: firmware/README.md
// To show your own picture, regenerate image.c/image.h with firmware/tools/convert_image.py.

#include "display_config.h"
#include "src/images/imagearray.h"
#include "relay_roots.h"
#include "secrets.h"
#include <WiFi.h>
#include <WiFiClientSecure.h>
#include <HTTPClient.h>
#include <ArduinoJson.h>
#include <time.h>

#define SHOW_COLOUR_TEST 1   // set to 0 once the colours are right
#define USE_FAKE_USAGE 0 // For testing without the key 

static const char* RELAY_URL = "https://protocoder.stellardragon.net/v1/usage/luis";
static const uint32_t POLL_MS = 30 * 1000;       // API.md: every 30 seconds
static const time_t STALE_AFTER_S = 20 * 60;     // API.md: offline face after 20 minutes

struct Usage {
  float fiveHour = 0;          // 0-100
  time_t fiveHourResetsAt = 0; // 0 = no active window (null in JSON)
  float sevenDay = 0;          // 0-100
  time_t sevenDayResetsAt = 0;
  time_t updatedAt = 0;        // when the relay got the last reading
  bool valid = false;          // false until the first successful fetch
};

WiFiClientSecure tls;
Usage latest;

static LGFX lcd;
unsigned long lastPoll = 0;
const unsigned long FAKE_LAP_MS = 120000; // 2min in ms 
int current_mood = -1; 

void connectWifi() {
  WiFi.mode(WIFI_STA);
  WiFi.begin(WIFI_SSID, WIFI_PASS);
  Serial.print("Wi-Fi");
  while (WiFi.status() != WL_CONNECTED) {
    delay(500);
    Serial.print(".");
  }
  Serial.printf(" connected, IP %s\n", WiFi.localIP().toString().c_str());
}

// TLS certificate checks need the real date, so sync the clock first.
void syncClock() {
  configTime(0, 0, "pool.ntp.org", "time.google.com");
  Serial.print("Clock");
  while (time(nullptr) < 1700000000) {  // still 1970
    delay(500);
    Serial.print(".");
  }
  Serial.printf(" synced, epoch %ld\n", (long)time(nullptr));
}


// Returns the HTTP status (200 on success) or a negative HTTPClient error.
// On success fills `out`; on failure leaves it untouched.
int fetchUsage(Usage& out) {
  HTTPClient http;
  if (!http.begin(tls, RELAY_URL)) return -100;
  http.setTimeout(10000);
  http.addHeader("Authorization", String("Bearer ") + BOARD_KEY);
  http.addHeader("Accept", "application/json");

  int status = http.GET();
  if (status != HTTP_CODE_OK) {
    http.end();
    return status;
  }

  String body = http.getString();  // getString() copes with chunked responses
  http.end();

  JsonDocument doc;
  if (deserializeJson(doc, body)) return -101;

  // `| 0` gives the default when a field is null (e.g. no active 5-hour window).
  out.fiveHour = doc["five_hour"] | 0.0f;
  out.fiveHourResetsAt = doc["five_hour_resets_at"] | 0L;
  out.sevenDay = doc["seven_day"] | 0.0f;
  out.sevenDayResetsAt = doc["seven_day_resets_at"] | 0L;
  out.updatedAt = doc["updated_at"] | 0L;
  out.valid = true;
  return status;
}

// API.md: once the reset time has passed, the window is empty until new data.
float effectiveFiveHour(const Usage& u, time_t now) {
  if (u.fiveHourResetsAt != 0 && now >= u.fiveHourResetsAt) return 0;
  return u.fiveHour;
}

bool isStale(const Usage& u, time_t now) {
  return !u.valid || now - u.updatedAt > STALE_AFTER_S;
}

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
  connectWifi();
  syncClock();
  tls.setCACert(RELAY_ROOT_CAS);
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
  }
}

float fakeUsage() { // test for reacting to usage 
  unsigned long lap_ms = millis() % FAKE_LAP_MS;
  float pct = (lap_ms * 100) / FAKE_LAP_MS;
  return pct;
}

void loop() {
  if (WiFi.status() != WL_CONNECTED) connectWifi();
  #if USE_FAKE_USAGE 
    if (millis() - lastPoll >= 6000) {
      lastPoll = millis();
      showImage(moodFor(fakeUsage()));
    }
  #else 
    if (millis() - lastPoll >= POLL_MS) {   
      Serial.println(fetchUsage(latest));
      time_t now = time(nullptr);
      lastPoll = millis();
      if (isStale(latest, now)) {
        showImage(MOOD_PROCASTINATING);
      } else {
        showImage(moodFor(effectiveFiveHour(latest, now)));
      }
    }
  #endif
}
