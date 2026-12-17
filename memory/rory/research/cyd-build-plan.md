# Build plan for the ESP32-2432S028 ("Cheap Yellow Display")

_Written 2026-12-17 for Rory, after Rory's answers narrowed the options. Question:
given the boards we already own and how we use Claude, what modules, libraries
and architecture should Protocoder use? This replaces the "which board" parts of
[esp32-boards-and-displays.md](esp32-boards-and-displays.md); the general notes
there and in the other research files still apply._

## What's decided (Rory, 2026-12-17)

1. Hardware: the two **ESP32-2432S028** boards Rory and Luis already own. Each
   device tracks **one person's** usage (Rory's board shows Rory's, Luis's shows
   Luis's).
2. Form: **desk gadget**, in 3D-printed cases.
3. Claude is used mainly through the **Claude desktop app**.
4. Data travels over **HTTPS**. If a separate program is needed on the
   computer, the board talks to it over HTTPS or SSH.
5. Toolchain: **Arduino IDE with C++**.
6. No parts budget needed beyond what's owned.
7. Art canvas: not started; wants **plenty of detail**.
8. Usage source: use the **undocumented `/api/oauth/usage` endpoint via a
   companion program** on each person's computer (token stays on the computer).
9. Both boards are the **two-port (USB-C + micro-USB)** variant.
10. Boards go on an **IoT Wi-Fi network**; the server part should be able to run
    either on our own computers or on a **VPS**.
11. Both computers run **macOS**.
12. Art: **256-colour palette, stored on the microSD card**.
13. Relay: on **Rory's existing VPS** (already used as a network relay). The
    reader stays on each Mac, so no Claude token goes to the VPS.
14. IoT Wi-Fi allows outbound HTTPS (Rory's phone browsed HTTPS sites on it).

## The board

| | ESP32-2432S028R |
|---|---|
| Chip | ESP32-WROOM-32 (classic ESP32, dual-core 240 MHz, Wi-Fi, BT) |
| RAM | 520 KB SRAM, **no PSRAM** |
| Flash | 4 MB |
| Display | 2.8" 320×240 TFT, usually ILI9341 over SPI |
| Touch | Resistive, XPT2046 on its own SPI pins |
| Extras | RGB LED (GPIO 4/16/17), microSD slot, backlight control, a few spare GPIOs |

([Random Nerd Tutorials](https://randomnerdtutorials.com/cheap-yellow-display-esp32-2432s028R/),
[witnessmenow/ESP32-Cheap-Yellow-Display](https://github.com/witnessmenow/ESP32-Cheap-Yellow-Display))

**Variant:** both boards have two USB ports (micro-USB + USB-C). Community
reports say this variant usually has an **ST7789** driver and needs colour
inversion turned on, rather than the original ILI9341. We'll confirm on the
first test sketch (wrong driver shows a white or garbled screen; missing
inversion shows negative colours). Since both boards match, one display
config serves both.

## Art canvas: 160×120 at 2× scale

320×240 divides cleanly by 2, so a **160×120** Aseprite canvas fills the whole
screen at 2× with crisp square pixels. That's a lot of room for detail (a
typical protogen visor face fits comfortably). Alternatives: 106×80 at 3× (chunkier,
small borders) or 320×240 at 1× (most detail, but each pixel is tiny and memory
cost quadruples).

Memory budget for 160×120:

- A full-screen 16-bit framebuffer is 320×240×2 = **150 KB**. Possible on this
  board, but with Wi-Fi and a TLS connection also needing roughly 100 KB of heap,
  it's tight. Instead, keep the **160×120 frame as 8-bit indexed (19 KB)** and
  expand it through the palette and ×2 scale in strips while pushing to the
  screen. Smooth, and leaves plenty of RAM.
- Flash: one raw 160×120 frame is 9.6 KB at 16 colours or 19.2 KB at 256 colours.
  Pixel art compresses very well with simple run-length encoding, and most
  frames differ only in the eyes and mouth. So **animate parts, not whole
  frames**: draw the static head once, then animate smaller eye/mouth/visor
  sprites on top. That keeps dozens of animations within the 4 MB flash.
- In the Arduino IDE, pick the partition scheme **"Huge APP (3MB No OTA)"** if
  the art grows large, or store art on the **microSD card**.

**microSD for art (Rory's suggestion, recommended):** the CYD's SD slot sits on
a different SPI bus from the display, so they don't contend. A 4 bpp 160×120
frame (<10 KB) reads in a few ms; load a mood's frames into RAM when the mood
changes. This makes storage effectively unlimited (256 colours becomes
affordable) and lets art be updated by copying files, with no reflash, which
suits the future customiser website. Keep one fallback face in flash for a
missing/corrupt card. Use a FAT32 card (≤32 GB simplest). Library: `SD`
(built in).

**Palette size vs how much animation fits** (estimates; about 1.5 MB of the
4 MB flash left after firmware):

| 160×120 frames | 16 colours (4 bpp) | 256 colours (8 bpp) |
|---|---|---|
| One full frame | 9.6 KB | 19.2 KB |
| Full frames, uncompressed | ~160 | ~80 |
| Full frames, RLE (pixel art often 3–5× smaller) | ~500–800 | ~250–400 |

The palette is a choice of colours *from* the screen's 65,536, and palettes
can be swapped per mood (calm blue, stressed red) at no storage cost.
Suggestion: 16 colours plus a palette per mood. Animating only parts, or
using the microSD card, removes the limit almost entirely. (Decided: 256 colours on the microSD card.)

## How usage data reaches the board

### The catch with the desktop app

The only documented source of the 5-hour figure is the **Claude Code** status
line. Usage in the desktop app's chat never reaches it. So for desktop-app
usage, the only working source is the **undocumented** endpoint
`GET https://api.anthropic.com/api/oauth/usage`, which reports the same 5-hour
pool that chat draws from. It needs a Claude Code login token, is rate-limited
(poll every 3–5 minutes at most), and could change without notice. Details in
[claude-usage-data.md](claude-usage-data.md).

The token is short-lived: Claude Code stores an `expiresAt` time and refreshes
it with a refresh token, which may rotate. That's why **the token shouldn't live
on the ESP32**: a copy on the board would expire, and refreshing it from the
board could log Claude Code out on the computer. It would also be readable by
anyone who dumps the board's flash.

### Recommended: a small companion program on each computer

```
Claude desktop app ┐
Claude Code        ┴─ same 5-hour pool
                            │
api.anthropic.com/api/oauth/usage  ◀── HTTPS, every 3–5 min ── companion program (your computer)
                                                                   │  reads the token Claude Code keeps fresh
                                                                   │  serves only {five_hour, resets_at, seven_day}
ESP32-2432S028  ── HTTPS GET every ~30 s on your Wi-Fi ────────────┘
```

- **Companion** (Python or Node, one small file): reads the current token from
  Claude Code's credential store (macOS Keychain item `Claude Code-credentials`), polls the usage endpoint,
  and serves the result on a local HTTPS port with a self-signed certificate. It
  never sends the token to the board. Claude Code needs to be installed and
  signed in once on that computer so a token exists.
- **ESP32 as HTTPS client** using the built-in `WiFiClientSecure` + `HTTPClient`.
  The board **pins the companion's certificate**, so it only trusts your own
  program. The client side of TLS is much lighter than running an HTTPS server
  on the ESP32, which is why the board polls rather than gets pushed to.
- **SSH:** possible (LibSSH-ESP32 exists), but heavier on RAM and adds nothing
  over HTTPS here. I'd skip it unless you have a reason to want it.
- **When the computer is off or asleep**, the board shows the last value, counts
  down to `resets_at` itself, and drops to 0 % (or a "sleeping" face) once the
  window has passed.

### Network: IoT Wi-Fi and the VPS option

IoT Wi-Fi networks are normally isolated from the main network, so the board
probably can't reach the Mac directly. The design therefore splits the
companion into two roles that can run in either place:

```
Mac (always)                         Server (on the Mac, or on a VPS)          Board (IoT Wi-Fi)
reader: token from Keychain  ─HTTPS─▶ relay: stores latest % per person  ◀─HTTPS─ polls every ~30 s
polls /api/oauth/usage every 3–5 min   serves GET /usage/rory, /usage/luis          shows its owner's mood
sends only {five_hour, resets_at, seven_day}
```

- **Reader** always runs on each Mac (as a `launchd` login agent), because
  the token lives in the macOS Keychain and Claude Code keeps it fresh there.
- **Relay** is a tiny HTTPS service. On a VPS it needs a domain name and a real
  certificate (e.g. Let's Encrypt via Caddy), and the board trusts it like any
  website. Run on the Mac instead, it only works if the IoT network can reach the
  Mac; then use a self-signed certificate that the board pins.
- Each writer and each board gets its **own secret API key**, so Rory's board can
  only read Rory's usage and nobody else can post fake numbers. The relay never
  sees a Claude token.
- **When the Mac is off or asleep**, the relay keeps the last value and the board
  counts down to `resets_at` itself.

**VPS-only variant (Rory asked 2026-12-17):** the VPS could run the reader as
well, so no Mac needs to be on. It must then have its **own** Claude login
(install Claude Code on the VPS and sign in there), not a copy of the Mac's
token: access tokens expire and are refreshed with a refresh token that may
rotate, so two machines refreshing one login would likely log one out.
`claude setup-token` doesn't help (its token lacks the scope the usage
endpoint needs). Trade-off: always-on, but a token that can use the
subscription sits on an internet-facing server. Suggested path: start with
Mac reader + VPS relay, then trial VPS-only.

**Still to check:** whether your IoT network allows outbound HTTPS to the
internet (needed for the VPS) and whether it can reach your Macs.

## Libraries (Arduino IDE)

| Need | Library | Notes |
|---|---|---|
| ESP32 board support | **esp32 by Espressif** (Boards Manager), 3.x | Board: "ESP32 Dev Module" |
| Display | **LovyanGFX** (recommended) or **TFT_eSPI** | LovyanGFX keeps the display config inside our sketch, so it lives in the repo and handles both variants. TFT_eSPI needs its `User_Setup.h` edited inside the library folder on each person's machine, which is easy to get out of sync |
| Touch | **XPT2046_Touchscreen** (Paul Stoffregen), or LovyanGFX's built-in XPT2046 support | Tap to show the raw percentage, change moods, etc. |
| JSON | **ArduinoJson 7** | Parses the companion's reply |
| HTTPS | `WiFiClientSecure`, `HTTPClient` (built in) | Certificate pinning |
| Wi-Fi setup | **WiFiManager** (tzapu) | Captive portal, so no Wi-Fi passwords in the repo |
| Find the computer | `ESPmDNS` (built in) | Reach the companion by `rory-mac.local` instead of an IP |
| Time | `configTime` / SNTP (built in) | Needed to count down to `resets_at` |
| Files | `SD` / `LittleFS` (built in) | Only if art moves off flash |

The Arduino IDE doesn't pin library versions per project, so Rory and Luis
could end up on different versions. Suggest we keep a `firmware/LIBRARIES.md`
listing exact versions (or use `arduino-cli` with a `sketch.yaml` build profile
later).

## Art pipeline (unchanged, adapted)

Aseprite file at 160×120, **tags** per mood, **layers** for head / visor / eyes /
mouth / accents, indexed palette. Export with `aseprite -b … --sheet … --data …`,
then a Python + Pillow script converts frames to RLE-compressed palette-indexed
C arrays in a `.h` file that the sketch includes. Details in
[firmware-libraries-and-art-pipeline.md](firmware-libraries-and-art-pipeline.md).

## Still open

- Confirm the display driver (ST7789 expected) on the first test sketch.
- Next (design, not research): mood list and thresholds, relay API, first
  "hello screen" sketch.
