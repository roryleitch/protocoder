# Firmware framework, libraries and the Aseprite pipeline

_Researched 2026-12-17 for Rory. Question: what toolchain and libraries do we need
to turn an Aseprite protogen into mood animations on an ESP32, and to receive the
usage figure? Choices only Rory and Luis can make are flagged._

## Framework / toolchain

| Option | What it is | Pros | Cons |
|---|---|---|---|
| **Arduino core (arduino-esp32 3.x) via PlatformIO** | Arduino APIs, built with PlatformIO in VS Code | Huge library ecosystem (all display libs below); `platformio.ini` pins board, core and library versions in the repo, so Rory and Luis build identically | Official PlatformIO `espressif32` platform is still on Arduino core 2.0.17; for core 3.x use the community **pioarduino** platform (latest listed: core 3.3.9 on ESP-IDF 5.5.4) ([version table](https://github.com/sivar2311/platform-espressif32-versions)) |
| Arduino core via Arduino IDE 2 | Same code, simpler IDE | Easiest first blink | Library versions aren't pinned per project, so two people drift apart |
| **ESP-IDF 5.x** | Espressif's native C framework (FreeRTOS, CMake, `idf.py`) | Full control, best docs for DMA/PSRAM/LCD peripherals, `esp_lcd` drivers, component registry has LVGL | Steeper; fewer drop-in display libraries; more boilerplate |
| Rust (`esp-hal` / `esp-idf-hal`) | Rust on ESP32 | Memory safety, nice tooling, e.g. a no-std HUB75 driver exists | Smaller display ecosystem; slower start for a first embedded project |
| MicroPython / CircuitPython | Python on device | Fast iteration | Too slow for smooth full-screen colour animation without native modules |

My view: **PlatformIO + Arduino core 3.x (pioarduino)** is the best balance for
two people, since it's reproducible and has every library we need. ESP-IDF is the
stronger choice if you want to learn embedded properly for your degree. Your call
(see questions).

## Display / graphics libraries

| Library | Good for | Notes |
|---|---|---|
| **TFT_eSPI** (Bodmer) | SPI/parallel LCDs like the T-Display-S3 | Very fast, sprites (off-screen buffers) in PSRAM, DMA on S3. Configured at compile time via `User_Setup.h`. README says tested with Arduino core 3.3.6. No AMOLED QSPI support |
| **LovyanGFX** | Most LCDs **and** AMOLED/QSPI, e-ink | Runtime config, DMA, sprites, also works as an LVGL backend. Good default if the display isn't decided yet |
| **Arduino_GFX** (moononournation) | Widest list of panels, including many AMOLED and RGB parallel panels | Often what vendor examples use for new boards |
| **LVGL 9.x** | Full GUI: widgets, layouts, settings screens, touch | 9.6 (Nov 2026) is the last v9 release; v10 will bring breaking changes. Overkill for sprite animation alone, useful if we add menus or touch |
| **ESP32-HUB75-MatrixPanel-DMA** | HUB75 RGB LED panels | Only if we choose the LED-matrix visor. Drop-in Adafruit-GFX-style API |
| U8g2 / Adafruit GFX | Mono OLEDs / simple displays | Only for a monochrome prototype |

How the animation will actually be drawn (any of the first three libraries):
1. Keep the protogen frames in flash as **palette-indexed** pixels (4 or 8 bits
   per pixel plus a 16/256-colour palette). A 64×64 frame at 4 bpp is 2 KB, so
   hundreds of frames fit easily.
2. Each tick, expand the current frame through the palette, scale it ×N into an
   RGB565 sprite (framebuffer) in PSRAM, then push the sprite to the panel with
   DMA. No flicker, and palette swaps give cheap recolouring (useful for the
   customisation website later).
3. Timing comes from the frame durations Aseprite exports.

## Other device-side libraries (depend on decisions)

| Need | Library |
|---|---|
| Parse the JSON usage message | **ArduinoJson 7** |
| Store assets/config as files | **LittleFS** (built into the core) |
| Wi-Fi setup without hard-coding passwords | **WiFiManager** (captive portal) or Improv-Wi-Fi via the browser |
| Receive pushes over Wi-Fi | `WebServer` (built in) or ESPAsyncWebServer (ESP32Async fork); or **PubSubClient** for MQTT |
| Receive over BLE | **NimBLE-Arduino** (lighter than the built-in BLE stack) |
| Decode PNG/GIF at runtime (if we store images instead of C arrays) | bitbank2 **PNGdec** / **AnimatedGIF** |
| Over-the-air updates | `ArduinoOTA` / `Update` (built in) |

## Computer-side companion (whatever transport we pick)

- **Status line script** (Claude Code calls it): Python, Node or even `bash`+`jq`.
  Reads `rate_limits.five_hour` from stdin and forwards it. See
  [claude-usage-data.md](claude-usage-data.md).
- Transport helpers: `pyserial` (USB), `requests`/`curl` (Wi-Fi HTTP),
  `paho-mqtt` (MQTT), `bleak` (BLE).

## Aseprite → ESP32 pipeline

Aseprite has a full command-line mode, so the export can be one repeatable
script that either person runs (or CI runs) whenever the `.aseprite` file
changes.

**How to organise the art file**
- One `.aseprite` file for the protogen, at the device's target canvas size.
- **Tags** for each mood animation (`idle`, `happy`, `busy`, `stressed`,
  `panic`, `sleep`, plus one-shot reactions like `blink`, `thinking`). Tags
  carry direction and repeat settings.
- **Layers** for separable parts (visor, eyes, mouth, ears, body, accent
  colours). Keeping them separate now is what makes the future customisation
  website possible (swap a layer or recolour a palette).
- A fixed **indexed palette** (Sprite → Color Mode → Indexed) so the export maps
  straight onto the device's palette.

**Export command (example)**
```bash
aseprite -b art/protogen.aseprite \
  --sheet build/protogen.png --sheet-type packed \
  --data build/protogen.json --format json-array \
  --list-tags --list-layers
```
- `--split-tags` / `--tag <name>` export one mood at a time; `--split-layers`
  exports parts separately for the customiser.
- The JSON gives each frame's rectangle and **duration in ms**, plus tag ranges.
- Aseprite also has a Lua scripting API (`--script`) for anything the flags
  can't express.
- On macOS the binary is
  `/Applications/Aseprite.app/Contents/MacOS/aseprite`.

**Converter (we'd write this)**
A small Python script using Pillow reads the sheet + JSON and writes either a
C header (`const uint8_t frames[]`, palette, durations, tag table) compiled into
the firmware, or a binary blob uploaded to LittleFS. C headers are simplest to
start; a LittleFS blob lets you update art without recompiling. PlatformIO can
run it automatically as a pre-build step (`extra_scripts`).

Both people need an Aseprite licence to edit the art (it's paid on Steam/itch,
or free if you compile it from source yourselves).

## Rough architecture

```
Claude Code --status line JSON--> companion script --USB / Wi-Fi / BLE--> ESP32: mood state machine
               (on each PC)        (forwards the %)                        (% used + pace)
                                                                                 |
art/protogen.aseprite --aseprite -b--> PNG + JSON --python--> frames.h --> ESP32: renderer
                                                                          (palette -> sprite -> DMA)
```
