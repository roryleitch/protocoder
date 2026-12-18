# Libraries and versions

The Arduino IDE doesn't pin versions per project, so record here what a
working build used. Update this when you upgrade something and it still works.

| What | Where to install | Version known to work |
|---|---|---|
| esp32 by Espressif Systems | Boards Manager | _not yet confirmed: fill in after the first successful upload_ |
| LovyanGFX by lovyan03 | Library Manager | _not yet confirmed_ (1.3.1 was the latest on 2026-12-18) |

Board settings: **ESP32 Dev Module**, Upload speed 921600 (drop to 115200 if
uploads fail), Partition scheme "Default 4MB with spiffs" for now (one 240×240 image is
112 KB; switch to "Huge APP (3MB No OTA)" if many images go into flash).
