# Guide: get the first image onto the Cheap Yellow Display

_Written 2026-12-18 for Luis. Board: ESP32-2432S028, two-USB variant. Computer: macOS._

The sketch is `firmware/protocoder/`. It shows a colour test for 4 seconds,
then a placeholder protogen face (160×120 art, drawn at 2× to fill 320×240).

## 1. Install the tools (once)

1. Install **Arduino IDE 2** from arduino.cc.
2. Arduino IDE > Settings > *Additional boards manager URLs*, add:
   `https://espressif.github.io/arduino-esp32/package_esp32_index.json`
3. Tools > Board > Boards Manager: search **esp32**, install
   **esp32 by Espressif Systems**.
4. Tools > Manage Libraries: search **LovyanGFX**, install **LovyanGFX by lovyan03**.

## 2. Connect the board

- Use a **data** USB cable (some charge-only cables show no port). Either USB
  port on the board should work; if no port appears, try the other one.
- Tools > Board > esp32 > **ESP32 Dev Module**.
- Tools > Port: pick the one named like `/dev/cu.usbserial-…` or
  `/dev/cu.wchusbserial…`. If none appears, the board's USB chip is a CH340:
  recent macOS has the driver built in, otherwise install WCH's CH34x driver.

## 3. Upload

1. File > Open > `firmware/protocoder/protocoder.ino` from your clone of the repo.
2. Click **Upload** (→). It compiles (first time takes a few minutes) then flashes.
3. If it stalls on `Connecting.....`, hold the **BOOT** button on the board
   until the upload starts. If it fails partway, set Tools > Upload Speed to 115200.

## 4. Check the colour test

You should see strips labelled RED, GREEN, BLUE, WHITE and a black strip, then
the face. If the strips don't match their labels, use the table in
[`firmware/README.md`](../../../firmware/README.md#if-the-colour-test-looks-wrong):
flip the switch at the top of `display_config.h` and upload again. Once it's
right, commit the setting and add an entry to `CHANGELOG.md` saying what
worked, since Rory's board is the same variant.

Also fill in the esp32 core and LovyanGFX versions you used in
`firmware/LIBRARIES.md`.

## 5. Draw your own image

See "Swapping in your own image" in `firmware/README.md`: export a 160×120
indexed PNG from Aseprite, run `firmware/tools/png_to_header.py`, change the
`#include` in the sketch, upload.

## What's next

Animating parts of the face (eyes, mouth) on top of a static head, then
loading art from the microSD card. See `memory/rory/research/cyd-build-plan.md`.
