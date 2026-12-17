# Getting the 5-hour Claude usage figure onto the ESP32

_Researched 2026-12-17 for Rory. Question: how can Protocoder actually find out how
much of the 5-hour Claude usage window has been used, and how does that number
reach the device?_

This is the riskiest part of the project, so it is worth settling first. Short
version: **there is exactly one documented source of the number (the Claude Code
status line), one popular undocumented source (`/api/oauth/usage`), and nothing
the ESP32 can safely call on its own.** Everything else is plumbing.

## What the limit is

- Pro and Max plans have a session limit that resets every five hours, plus a
  weekly (7-day) limit. Anthropic's help centre says usage limits "apply across
  both Claude and Claude Code", so chatting on claude.ai and coding in Claude Code
  draw from the same 5-hour pool.
  ([Max plan usage](https://support.claude.com/en/articles/11014257-about-claude-s-max-plan-usage))
- Each person has their own account, so **Rory and Luis each have their own
  5-hour figure.** One protogen can't show "our" usage without a decision about
  whose number (or what combination) it shows. See the questions at the end.
- There is no official public API for an individual's 5h/7d usage. The Admin and
  Usage & Cost APIs are for organisations and report tokens/cost, not the 5h
  window. An open feature request asks for exactly the endpoint we want, with no
  Anthropic reply yet
  ([anthropics/claude-code#99231](https://github.com/anthropics/claude-code/issues/99231), opened 2026-10-03).

## Source 1 (documented): the Claude Code status line

Claude Code runs a script you configure as its status line and pipes JSON to it
on stdin. For Pro/Max/Ultra subscribers that JSON includes:

```json
"rate_limits": {
  "five_hour": { "used_percentage": 23.5, "resets_at": 1738425600 },
  "seven_day": { "used_percentage": 41.2, "resets_at": 1738857600 }
}
```

`used_percentage` is 0–100 and `resets_at` is Unix epoch seconds.
([status line docs](https://code.claude.com/docs/en/statusline))

Caveats, all from the docs:

- It only appears **after the first API response in a session**, and only
  updates when Claude Code gets a response. If you only use claude.ai chat, the
  number goes stale until you next use Claude Code.
- Claude Code **drops a window once its `resets_at` has passed**, so the script
  sees nothing rather than 0%. The device should treat "past `resets_at`" as
  "reset to 0%" by itself.
- Each window can be independently absent; scripts must handle missing fields.

Why it's my default recommendation: it is documented, it needs no credentials,
and nothing secret leaves the computer. The status line script is tiny: read
stdin, pull out `rate_limits.five_hour`, forward it to the protogen, and print
whatever you want shown in the terminal.

Complementary: Claude Code **hooks** (e.g. on prompt submit / stop) can tell the
protogen "Claude is thinking now" or "Claude finished", which is great for
reactive animations even though they don't carry the usage figure.

## Source 2 (undocumented): `GET https://api.anthropic.com/api/oauth/usage`

This is what Claude Code's own `/usage` screen and most community widgets use.
It returns `five_hour` and `seven_day`, each with `utilization` and `resets_at`,
and it reflects claude.ai usage too, not just Claude Code. To call it you need
the Claude Code OAuth access token (macOS Keychain item `Claude Code-credentials`,
or `~/.claude/.credentials.json` on Linux) and the header
`anthropic-beta: oauth-2025-04-20`.
([write-up with gotchas](https://gist.github.com/jtbr/4f99671d1cee06b44106456958caba8b))

Downsides, honestly:

- **Undocumented and unsupported.** It can change or disappear without notice.
- **Aggressively rate-limited.** Polling every 30–60 s gets you stuck on 429s
  with no `Retry-After` for 30+ minutes
  ([#31637](https://github.com/anthropics/claude-code/issues/31637)). The gist
  above caches for 180 s; I'd poll no faster than every 3–5 minutes.
- **It means handling your OAuth token**, which grants inference on your
  account. That token should never go onto the ESP32 or through a third-party
  proxy. If we use this, a script on your own computer calls it and forwards only
  the percentage.
- I haven't found a clear statement in Anthropic's terms either permitting or
  forbidding this use; treat it as a grey area and your call.

## Source 3 (avoid): the ESP32 calling claude.ai itself

Projects like ClaudeGauge have the ESP32 fetch usage with a claude.ai session
cookie. Their write-up says Cloudflare blocks the ESP32's TLS fingerprint, so
they route through a Vercel proxy and fill the session key in with a Chrome
extension ([ClaudeGauge](https://www.hackster.io/dorofino/claudegauge-real-time-ai-usage-monitor-on-esp32-s3-with-a-a82d4b)).
That puts a full account session cookie on the device and in a proxy. Fragile
and a real security risk, so I'd rule it out.

## How the number gets to the device (transport)

All three realistic options keep a small "companion" script on the computer.

| Transport | How | Pros | Cons |
|---|---|---|---|
| **USB serial** | Script writes a JSON line to `/dev/tty.usbmodem…` (pyserial / Node `serialport`) | Simplest, no pairing or Wi-Fi config, also powers the board | Protogen must be plugged into that computer |
| **Wi-Fi, push** | Script HTTP-POSTs to the ESP32 on the LAN (ESP32 runs a tiny web server), or both talk to an MQTT broker | Untethered, any computer on the network can feed it | Wi-Fi setup on device; university/eduroam networks often block device-to-device traffic or need WPA2-Enterprise |
| **Bluetooth LE** | Companion app writes a GATT characteristic (Python `bleak`) | Untethered, no network needed, what Clawdmeter does | More code on both ends, BLE pairing quirks on macOS |

The device-side message can be the same in all cases, e.g.
`{"user":"rory","five_hour":23.5,"resets_at":1738425600,"seven_day":41.2,"event":"stop"}`,
so the transport can be swapped later.

## Mood mapping idea (for later)

Raw percentage gives a simple scale (e.g. calm < 25 %, busy < 50 %, stressed
< 75 %, panicking < 100 %, asleep/dead at 100 %). A nicer signal is **pace**:
compare `used_percentage` with how far through the window you are
(`1 - (resets_at - now) / 5h`). 60 % used with 4 hours left is worse than 60 %
used with 10 minutes left. Both are cheap to compute on the device.

## Prior art worth reading

- [Clawdmeter](https://github.com/HermannBjorgvin/Clawdmeter): ESP32-S3 AMOLED
  desk dashboard with an animated Claude mascot; Rust desktop app talks to the
  board over BLE. Note its README warns about licensing (copyrighted mascot art),
  so learn from it rather than copying assets.
- [ClaudeGauge](https://www.hackster.io/dorofino/claudegauge-real-time-ai-usage-monitor-on-esp32-s3-with-a-a82d4b):
  PlatformIO + Arduino + TFT_eSPI on a T-Display-S3 (MIT).
- [claude-code#38380](https://github.com/anthropics/claude-code/issues/38380):
  request to expose usage via CLI flag or hook event; worth watching.
