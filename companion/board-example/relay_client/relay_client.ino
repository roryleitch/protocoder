// Protocoder: minimal example of reading usage from the relay on the CYD.
// Board: ESP32 Dev Module, esp32 core 3.x. Library: ArduinoJson 7.
// Prints to Serial only; copy fetchUsage() and effectiveFiveHour() into the
// real firmware. See memory/rory/guides/board-relay-client.md.

#include <WiFi.h>
#include <WiFiClientSecure.h>
#include <HTTPClient.h>
#include <ArduinoJson.h>
#include <time.h>

#include "relay_roots.h"
#include "secrets.h"  // WIFI_SSID, WIFI_PASS, BOARD_KEY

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
uint32_t lastPoll = 0;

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

void poll() {
  int status = fetchUsage(latest);
  time_t now = time(nullptr);

  switch (status) {
    case 200: break;
    case 401: Serial.println("401: board key missing or wrong (check secrets.h)"); break;
    case 403: Serial.println("403: key is valid but not a board key for this person"); break;
    case 404: Serial.println("404: relay has no data yet (is the reader running?)"); break;
    default:  Serial.printf("fetch failed (%d), keeping last value\n", status); break;
  }

  if (isStale(latest, now)) {
    Serial.println("-> offline face");
    return;
  }
  long resetIn = latest.fiveHourResetsAt ? (long)(latest.fiveHourResetsAt - now) : -1;
  Serial.printf("-> 5h %.1f%% (resets in %ld s), 7d %.1f%%, updated %ld s ago\n",
                effectiveFiveHour(latest, now), resetIn, latest.sevenDay,
                (long)(now - latest.updatedAt));
}

void setup() {
  Serial.begin(115200);
  delay(200);
  connectWifi();
  syncClock();
  tls.setCACert(RELAY_ROOT_CAS);  // all roots in one PEM string
  poll();
  lastPoll = millis();
}

void loop() {
  if (WiFi.status() != WL_CONNECTED) connectWifi();
  if (millis() - lastPoll >= POLL_MS) {
    lastPoll = millis();
    poll();
  }
}
