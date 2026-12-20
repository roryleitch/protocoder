### 2026-12-20 · Luis · Board reacts to usage from the relay
- Sketch now polls the relay every 30 s and picks a face from the 5-hour %
  (placeholder thresholds: ≤20 cry_body, ≤50 contemplate, ≤80 blep, else math;
  procastinating when stale/offline). Images moved to `src/images/imagearray.h/.cpp`.
  `USE_FAKE_USAGE` cycles a fake % for testing without the relay.
- Files: `firmware/protocoder/`
- Notes for Rory: your example sketch compiles and runs on my board (Wi-Fi, NTP
  and TLS fine, 401 with a placeholder key). I need my board key, and let's
  agree the mood thresholds.
