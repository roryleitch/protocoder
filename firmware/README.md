# Firmware

Arduino sketches for the ESP32-2432S028 ("Cheap Yellow Display") boards.

```
firmware/
  protocoder/            the Arduino sketch (open protocoder.ino in the Arduino IDE)
    protocoder.ino       colour test, then draws an image scaled 2x
    display_config.h     LovyanGFX pin setup + switches to fix colours
    indexed_image.h      the image format the sketch draws
    placeholder_face.h   generated from art/placeholder_face.png
  art/                   PNGs that get converted into headers
  tools/
    png_to_header.py     PNG (e.g. Aseprite export) -> C header
  LIBRARIES.md           library versions we've built with
```

Step-by-step setup (Arduino IDE on macOS, flashing, fixing colours):
[`memory/luis/guides/first-image-on-cyd.md`](../memory/luis/guides/first-image-on-cyd.md).

## Swapping in your own image

1. In Aseprite, make a **160×120** sprite (Sprite > Color Mode > Indexed keeps
   it to ≤256 colours). Export as PNG (File > Export As).
2. Convert it:
   ```bash
   python3 -m pip install pillow
   python3 firmware/tools/png_to_header.py my_face.png firmware/protocoder/my_face.h --name my_face
   ```
3. In `protocoder.ino`, change `#include "placeholder_face.h"` to
   `#include "my_face.h"` and `placeholder_face_image` to `my_face_image`.
4. Upload.

Transparent pixels become black. More than 256 colours is an error.

## If the colour test looks wrong

The sketch shows labelled RED / GREEN / BLUE / WHITE / BLACK strips for 4
seconds at boot. Fix it with the switches at the top of `display_config.h`:

| What you see | Change |
|---|---|
| Black strip is white, colours look like a negative | flip `PROTO_INVERT_COLOURS` |
| "RED" strip is blue (and "BLUE" is red) | flip `PROTO_SWAP_RED_BLUE` |
| Screen stays white or garbled | set `PROTO_USE_ILI9341` to `1` |
| Picture upside down | `lcd.setRotation(3)` instead of `1` in `protocoder.ino` |

When you've found the settings that work, commit them so the other board gets them too.
