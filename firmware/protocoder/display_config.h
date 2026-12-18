// Display setup for the ESP32-2432S028 "Cheap Yellow Display", two-USB variant.
//
// The two-USB (micro-USB + USB-C) boards usually have an ST7789 panel instead
// of the original ILI9341. Community configs disagree on colour inversion and
// red/blue order, so both are switches below. The sketch shows a colour test
// at boot: if the "RED" bar isn't red, flip the switches and upload again.
//
// Confirmed on Luis's board (2026-12-18): ST7789 with both switches false
// (the defaults below) gives correct colours.
#pragma once

#define LGFX_USE_V1
#include <LovyanGFX.hpp>

// ---- Switches to fix colours (see firmware/README.md) ----------------------
// Colours look like a photo negative (black background shows white)? Flip this.
#define PROTO_INVERT_COLOURS false
// Red and blue swapped (the "RED" bar shows blue)? Flip this.
#define PROTO_SWAP_RED_BLUE false
// Screen white or garbled and nothing above helps? Set this to 1 to try the
// original ILI9341 driver instead.
#define PROTO_USE_ILI9341 0
// ---------------------------------------------------------------------------

class LGFX : public lgfx::LGFX_Device {
#if PROTO_USE_ILI9341
  lgfx::Panel_ILI9341 _panel;
#else
  lgfx::Panel_ST7789 _panel;
#endif
  lgfx::Bus_SPI _bus;
  lgfx::Light_PWM _light;

 public:
  LGFX() {
    {  // SPI bus wired to the display (HSPI on this board)
      auto cfg = _bus.config();
      cfg.spi_host = SPI2_HOST;  // SPI2 is the ESP32's HSPI
      cfg.spi_mode = 0;
      cfg.freq_write = 40000000;
      cfg.freq_read = 16000000;
      cfg.pin_sclk = 14;
      cfg.pin_mosi = 13;
      cfg.pin_miso = 12;
      cfg.pin_dc = 2;
      _bus.config(cfg);
      _panel.setBus(&_bus);
    }
    {  // The panel itself
      auto cfg = _panel.config();
      cfg.pin_cs = 15;
      cfg.pin_rst = -1;   // tied to the board's reset
      cfg.pin_busy = -1;
      cfg.panel_width = 240;
      cfg.panel_height = 320;
      cfg.offset_x = 0;
      cfg.offset_y = 0;
      cfg.offset_rotation = 0;
      cfg.readable = true;
      cfg.invert = PROTO_INVERT_COLOURS;
      cfg.rgb_order = PROTO_SWAP_RED_BLUE;
      cfg.dlen_16bit = false;
      cfg.bus_shared = false;  // touch and microSD use their own SPI pins
      _panel.config(cfg);
    }
    {  // Backlight on GPIO 21
      auto cfg = _light.config();
      cfg.pin_bl = 21;
      cfg.invert = false;
      cfg.freq = 44100;
      cfg.pwm_channel = 7;
      _light.config(cfg);
      _panel.setLight(&_light);
    }
    setPanel(&_panel);
  }
};
