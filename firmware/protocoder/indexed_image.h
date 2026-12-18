// An 8-bit indexed image, as written by firmware/tools/png_to_header.py.
#pragma once
#include <stdint.h>

struct IndexedImage {
  uint16_t width;
  uint16_t height;
  uint16_t palette_size;      // number of colours (up to 256)
  const uint8_t* palette;     // palette_size * 3 bytes: r, g, b
  const uint8_t* pixels;      // width * height bytes, each an index into palette
};
