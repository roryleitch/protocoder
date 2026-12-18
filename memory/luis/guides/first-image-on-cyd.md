# Guide: get the first image onto the Cheap Yellow Display

_Written 2026-12-18 for Luis. Board: ESP32-2432S028, two-USB variant. Computer: macOS._

The sketch is `firmware/protocoder/`. It shows a colour test for 3 seconds,
then one 240×240 full-colour image (a placeholder protogen face) in the middle
of the 320×240 screen.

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

## 5. Show your own image (e.g. a 512×512 .webp or .png)

You don't need to compress or shrink it first. On your Mac, in the repo folder:

```bash
python3 -m pip install pillow
python3 firmware/tools/convert_image.py ~/Downloads/my_image.webp -o firmware/protocoder --name image
```

It resizes to fit 240×240 and writes `image.c` and `image.h` (112 KB). To
convert a whole folder of images, see `firmware/README.md`. Add `--pixel-art`
if it's pixel art, so edges stay sharp. Then upload again in the Arduino IDE.

## What's next

Loading 240×240 frames from the microSD card and animating them. See `memory/rory/research/cyd-build-plan.md`.
