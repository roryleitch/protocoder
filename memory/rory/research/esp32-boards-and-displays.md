# ESP32 boards, displays and power for Protocoder

_Researched 2026-12-17 for Rory. Question: which ESP32 chip, display and power
setup suit an animated pixel-art protogen? Nothing here is decided; the choices
only Rory and Luis can make are listed at the end._

Prices are rough single-unit guides from common sellers in late 2026 and move a
lot; check before buying.

## Which ESP32 chip

| Chip | Why it matters here | Verdict |
|---|---|---|
| **ESP32-S3** (with PSRAM) | Dual-core 240 MHz, Wi-Fi + BLE 5, native USB (shows up as a serial port with no adapter), vector instructions, and most display boards ship with 8 MB PSRAM | **Best fit.** PSRAM lets us hold full-screen framebuffers and many animation frames |
| ESP32 (classic) | Dual-core, Wi-Fi + BLE 4.2, usually no PSRAM on cheap display boards, USB via a UART bridge chip | Works (e.g. the "Cheap Yellow Display"), but tight on RAM for smooth full-screen animation |
| ESP32-C3 / C6 | Single-core RISC-V, cheap, small; C6 adds Wi-Fi 6 / Thread | Fine for a tiny OLED, cramped for colour animation |
| ESP32-P4 | Very fast, MIPI-DSI displays | No built-in Wi-Fi/BLE (needs a companion chip); overkill |

Rule of thumb for memory: one full RGB565 frame is `width × height × 2` bytes.
170×320 → 109 KB, 240×240 → 115 KB, 480×480 → 461 KB. Internal SRAM on the S3 is
512 KB shared with Wi-Fi, so double-buffering anything larger than about 240×240
wants PSRAM.

## Display options

The protogen is pixel art, so it will be drawn small (e.g. 64×32 or 64×64) and
**integer-scaled** (×3, ×4…) to stay crisp. Pick a panel whose resolution divides
nicely by your canvas size.

### A. Small colour IPS LCD, all-in-one board (easiest start)
- **LilyGO T-Display-S3**: ESP32-S3, 16 MB flash, 8 MB PSRAM, 1.9" 170×320
  ST7789 on an 8-bit parallel bus (fast), two buttons, LiPo charging circuit
  built in. Roughly £15–25. Very well supported (TFT_eSPI, LovyanGFX), and the
  board ClaudeGauge uses. A touch version exists.
- Waveshare ESP32-S3-LCD-1.47 (172×320, SPI): similar, smaller, single button.
- Pros: one board, no wiring, cheap, huge community. Cons: smallish, IPS
  blacks glow grey, so a "visor in the dark" look is weaker.

### B. AMOLED (best-looking)
- LilyGO T-Display-S3 AMOLED (1.91", 240×536) or Waveshare ESP32-S3-Touch-AMOLED
  (1.8" up to 2.16" 480×480, the board Clawdmeter uses). Roughly £25–45.
- True black pixels make a glowing protogen visor look superb.
- Cons: QSPI panel drivers (RM67162, SH8601, CO5300…) are supported by
  LovyanGFX / Arduino_GFX / vendor examples but **not** by TFT_eSPI out of the
  box; 480×480 frames need PSRAM and careful bandwidth; burn-in risk if a static
  face sits on screen for weeks (shift a pixel or two now and then).

### C. Round LCD (face-shaped)
- Waveshare ESP32-S3 1.28" round (240×240, GC9A01), often with touch and an IMU.
  Roughly £15–25. Cute for a "head", but a round mask crops a rectangular
  pixel-art canvas.

### D. RGB LED matrix "visor" (the real protogen look)
- Real protogen costume visors are built from **HUB75 RGB LED panels**, usually
  two 64×32 panels side by side (128×32). A 64×32 canvas maps 1:1 to the LEDs,
  which suits Aseprite pixel art perfectly.
- Driven by an ESP32-S3 (or Adafruit MatrixPortal S3) using
  [ESP32-HUB75-MatrixPanel-DMA](https://github.com/mrcodetastic/ESP32-HUB75-MatrixPanel-DMA).
- Roughly £12–25 per P2.5/P3 panel, plus a 5 V 4 A+ supply and some wiring.
- Pros: bright, eye-catching, authentic. Cons: big (a P3 64×32 is ~19×10 cm),
  power-hungry (needs a wall supply, not a battery), more wiring, and the
  later customisation website would preview a 64×32 image rather than a sharp
  LCD render.

### E. Ruled out unless you want them
- **E-paper:** 1–15 s refreshes; no animation. Only for a static mood face.
- **Monochrome OLED (SSD1306/SH1106 128×64):** cheap and crisp, but loses all
  colour from the Aseprite art. Fine for a prototype on a breadboard.
- **"Cheap Yellow Display" (ESP32-2432S028, 2.8" 320×240, ~£10–15):** great
  value and big, but classic ESP32 without PSRAM, so animation needs care
  (partial redraws). Good backup option.

## Power

| Option | Notes |
|---|---|
| **USB-C from the computer** | Simplest. If the usage data arrives over USB serial, it's tethered anyway |
| USB-C wall adapter | Needed for Wi-Fi/BLE data without a computer nearby; also required for HUB75 panels (5 V, several amps at full white) |
| 1S LiPo battery | T-Display-S3 and many Waveshare boards have a charger and JST connector. With Wi-Fi on and the backlight lit, expect roughly 100–200 mA, so a 1000 mAh cell lasts several hours, not days. Light sleep between updates and dimming help a lot. Not realistic for LED matrices |

## Extras you may want
- **Enclosure:** 3D-printed (Strathclyde makerspaces / a friend's printer) or a
  laser-cut acrylic box. Many boards have published case models.
- **Buttons / touch:** to cycle moods, show the raw percentage, or switch
  between Rory's and Luis's usage.
- **Small speaker / buzzer:** for an alert at 90 %+ (some Waveshare boards
  include one).
- **Ambient light sensor:** auto-dim at night (more relevant for AMOLED/LED).

## My suggested shortlist (pending your answers)
1. **Prototype:** LilyGO T-Display-S3. Cheap, no wiring, PSRAM, battery-ready,
   lots of examples. Good for learning while the art is being drawn.
2. **"Final" look, desk gadget:** an ESP32-S3 AMOLED board.
3. **"Final" look, costume-style:** ESP32-S3 + two 64×32 HUB75 panels.

Firmware written against a small display abstraction can move between these, so
buying a T-Display-S3 first doesn't lock you in.
