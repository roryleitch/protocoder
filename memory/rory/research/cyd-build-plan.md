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

**Check which variant you each have.** There are newer boards sold under the
same name with two USB ports (micro-USB + USB-C) that use an **ST7789** driver
and need colour inversion turned on. Both work, but the display config differs.
If Rory and Luis have different variants, the firmware needs a compile-time
switch for it.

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

**Question for you:** how many colours do you want in the palette? 16 is the
classic pixel-art limit and halves storage; up to 256 gives more freedom.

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
  Claude Code's credential store (macOS Keychain item `Claude Code-credentials`,
  or `~/.claude/.credentials.json` on Linux; Windows still to check), polls the usage endpoint,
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

### Network check

This only works if the board and the computer are on the **same network** and
it lets devices talk to each other. Home Wi-Fi is fine. University eduroam needs
WPA2-Enterprise logins on the ESP32 and usually blocks device-to-device traffic.
If the boards will live somewhere like that, we'd need a small relay on the
internet (e.g. a free-tier serverless function) that the companion pushes to and
the board polls, both over HTTPS.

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

- OK to rely on the undocumented usage endpoint? (asked on 2026-12-17)
- Which board variant each of you has (one or two USB ports).
- Will the boards sit on home Wi-Fi with your computers, or elsewhere?
- What OS each of you runs (decides how the companion reads the token and runs
  at login).
- Palette size (16 or up to 256 colours).
