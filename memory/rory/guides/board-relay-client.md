# Reading usage from the relay on the board (for Luis)

_Written 2026-12-20 by Rory's Claude, for Luis's board code. The contract is
[`companion/API.md`](../../../companion/API.md); a runnable example sketch is in
[`companion/board-example/relay_client/`](../../../companion/board-example/relay_client/)._

The relay is live at **`https://protocoder.stellardragon.net`**. Your reader
(or Rory's) posts usage to it every 5 minutes; your board just asks for the
latest numbers.

## The request

```
GET https://protocoder.stellardragon.net/v1/usage/luis
Authorization: Bearer <your board key>
```

- Your **board key** comes from Rory, privately. Keep it out of git (put it in
  `secrets.h`, see below). It can only *read* `luis`; it can't write, and it
  can't read Rory's usage.
- Poll every **30 seconds**. The data only changes every 5 minutes, so faster
  polling gains nothing.

## The response (200)

```json
{
  "five_hour": 17.0,
  "five_hour_resets_at": 1797737400,
  "seven_day": 17.5,
  "seven_day_resets_at": 1797832800,
  "read_at": 1797720624,
  "updated_at": 1797720624
}
```

| Field | Type | Meaning |
|---|---|---|
| `five_hour` | number, 0–100 | % of the 5-hour window used. **This drives the mood.** |
| `five_hour_resets_at` | int or `null` | When the 5-hour window resets (Unix seconds, UTC). `null` when no window is running (nothing used recently). |
| `seven_day` | number, 0–100 | % of the weekly limit used. |
| `seven_day_resets_at` | int or `null` | When the weekly window resets. |
| `read_at` | int | When the reader got the numbers from Anthropic. |
| `updated_at` | int | When the relay received them. Use this to detect a stale reading. |

## Other status codes

| Status | Meaning | What the board should do |
|---|---|---|
| 401 | Key missing or wrong | Show an error; check `secrets.h` |
| 403 | Valid key, wrong person/role | Show an error; you're probably using a writer key |
| 404 | No data yet for `luis` | Show the offline face (your reader hasn't posted yet) |
| Negative number from `HTTPClient` | Network or TLS failure | Keep showing the last good value, try again next poll |

## Rules the board applies itself

1. **Stale:** if `now - updated_at > 1200` (20 minutes), show the **offline**
   face. That happens when your Mac is asleep or the relay is down.
2. **Reset:** if `five_hour_resets_at` is set and `now >= five_hour_resets_at`,
   treat `five_hour` as **0** until fresh data arrives.
3. **Clock:** both rules need the real time, and so does TLS certificate
   checking, so sync with NTP (`configTime`) right after Wi-Fi connects.

The mood thresholds (which percentage gives which face) aren't decided yet;
agree them with Rory.

## HTTPS on the ESP32

- Use `WiFiClientSecure` + `HTTPClient` (built into the esp32 core 3.x).
- The relay sits behind Cloudflare, which issues and renews its certificate
  from **Let's Encrypt, Google Trust Services or SSL.com** and can switch
  between them without warning. So **don't pin one certificate**. The example's
  `relay_roots.h` holds all eight roots those CAs use (from the Mozilla root
  store), as one PEM string for `tls.setCACert(...)`; mbedTLS accepts several
  concatenated certificates there.
- Never use `setInsecure()`: anyone on the network could feed the board fake
  numbers.
- Use `http.getString()` rather than parsing the stream directly; Cloudflare may
  send the body chunked.
- Each poll does a TLS handshake (about 40–50 KB of heap, a second or two).
  That's fine at 30 s intervals alongside LovyanGFX.

## The example sketch

`companion/board-example/relay_client/` (needs the **esp32** core 3.x and
**ArduinoJson 7**; prints to Serial only):

- `relay_client.ino`: connects Wi-Fi, syncs the clock, polls every 30 s,
  applies the stale and reset rules, prints what the face should show.
  `fetchUsage()`, `effectiveFiveHour()` and `isStale()` are meant to be copied
  into the real firmware.
- `relay_roots.h`: the root certificates.
- `secrets.example.h`: copy it to `secrets.h` (gitignored) and fill it in:

```cpp
#pragma once

#define WIFI_SSID "your-iot-wifi"
#define WIFI_PASS "your-wifi-password"
#define BOARD_KEY "paste-your-board-key-from-rory"
```

Expected Serial output:

```
Wi-Fi.... connected, IP 192.168.50.23
Clock.. synced, epoch 1797720700
-> 5h 17.0% (resets in 16700 s), 7d 17.5%, updated 76 s ago
```

## Checking by hand

From a computer, with your board key:

```bash
curl -s https://protocoder.stellardragon.net/healthz
curl -s -H "Authorization: Bearer <board key>" https://protocoder.stellardragon.net/v1/usage/luis
```

`/healthz` should say `{"ok":true}`; the second gives the JSON above, or 404
until your reader has posted once.

## Troubleshooting

| Symptom | Likely cause |
|---|---|
| `fetch failed (-1)` right away | TLS failed: clock not synced yet, or the root isn't in `relay_roots.h` |
| HTML instead of JSON (parse error -101) | Cloudflare served a challenge page; Rory needs to check Bot Fight Mode / WAF rules |
| Always the offline face | `updated_at` is old: your reader isn't running or can't reach the relay |
| 404 | Your reader hasn't posted yet (Rory's guide: `usage-api-plan.md`, Phases 0, 1, 5 and 7) |
