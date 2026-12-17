# Claude memory: Rory Leitch

Lasting facts for Rory's Claude. Keep this short and current: edit entries
rather than appending duplicates. Shared project facts belong in
`CLAUDE.md`, and finished work belongs in `CHANGELOG.md`.

## About Rory

- First-year MSc Computer Science student at the University of Strathclyde.
- Owner of the `roryleitch/protocoder` repo.

## Preferences

- Wants confident, in-depth answers on technical questions, and clarifying
  questions whenever something is unclear.
- Never assume their preferences (board, display, framework, budget, power,
  data source): lay out options and ask.

## Currently working on

- Research into hardware modules and libraries; current plan is
  `research/cyd-build-plan.md`, with a few questions still open there.

## Decisions

- 2026-12-17: Hardware is the two ESP32-2432S028 boards already owned, one per
  person, each tracking its owner's usage. Desk gadget, 3D-printed cases.
- 2026-12-17: Claude is used mainly in the desktop app. Data must travel over
  HTTPS (or SSH) to any companion program. Toolchain: Arduino IDE + C++.
- 2026-12-17: Use the undocumented /api/oauth/usage endpoint via a companion
  program on each Mac. Both boards are the two-port (USB-C + micro-USB) variant.
  Boards on IoT Wi-Fi; relay may run on the Macs or a VPS. Both use macOS.
- 2026-12-17: 256-colour palette, art on microSD. Relay on Rory's existing VPS;
  reader stays on each Mac. IoT Wi-Fi allows outbound HTTPS.
- 2026-12-17: Art not started; wants plenty of detail (160x120 at 2x proposed).
- 2026-12-17: Shared Claude context lives in this repo (per-person memory
  folders + `CHANGELOG.md`), because Luis and Rory use separate Claude accounts.
