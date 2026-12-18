# Changelog

What each person's Claude has done in this repo, newest first. See
`CLAUDE.md` section 3 for the entry format and section 4 for the
after-pull catch-up routine.

<!-- new entries below -->

### 2026-12-18 · Luis · First sketch: colour test and image on the CYD
- Added the first Arduino sketch. It shows a labelled colour test, then draws a
  160×120 indexed image scaled 2× to fill the screen, in strips (10 KB RAM).
  LovyanGFX config for the two-USB board (ST7789) with switches for inversion,
  red/blue order and ILI9341 fallback. Added a PNG→header converter for
  Aseprite exports and a placeholder face.
- Files: `firmware/`, `memory/luis/guides/first-image-on-cyd.md`, `CLAUDE.md` (layout)
- Notes for Rory: not yet tested on hardware. When either of us confirms which
  colour switches work, commit them in `firmware/protocoder/display_config.h`.
  Setup steps are in Luis's guide and `firmware/README.md`.

### 2026-12-17 · Rory · Build plan for the ESP32-2432S028 boards
- Rory decided: use the two ESP32-2432S028 boards we own, one per person, each
  tracking its owner's usage; desk gadget; Arduino IDE + C++; HTTPS for data.
  Added a build plan covering the board's limits, a 160x120 art canvas, a
  companion program that polls usage and serves it to the board over HTTPS, and
  the Arduino libraries to install.
- Files: `memory/rory/research/cyd-build-plan.md`, `memory/rory/research/README.md`,
  `memory/rory/memory.md`
- Notes for Luis: the decisions so far are listed at the top of
  `cyd-build-plan.md`; shout if you disagree with any of them.
- Update: Rory chose the companion-program approach using the undocumented
  usage endpoint, confirmed both boards are the two-port variant, IoT Wi-Fi,
  macOS, and a relay that can run on the Macs or a VPS. Plan updated to match.
- Update: added microSD art storage (recommended) and a VPS-only option (needs
  its own Claude login on the VPS) to the plan.
- Update: decided 256 colours on microSD, and the relay on Rory's existing VPS
  with the reader on each Mac.

### 2026-12-17 · Rory · Research hardware modules and libraries
- Researched how the 5-hour usage figure can be obtained (documented Claude Code
  status line `rate_limits.five_hour` vs the undocumented `/api/oauth/usage`),
  ESP32 boards/displays/power, firmware frameworks, graphics libraries and an
  Aseprite export pipeline. Nothing decided yet; open questions are listed in the PR.
- Files: `memory/rory/research/claude-usage-data.md`,
  `memory/rory/research/esp32-boards-and-displays.md`,
  `memory/rory/research/firmware-libraries-and-art-pipeline.md`,
  `memory/rory/research/README.md`, `memory/rory/memory.md`
- Notes for Luis: these notes are useful to both of you, especially
  `claude-usage-data.md`. Each of you has your own 5-hour limit, so you'll need
  to agree whose usage the protogen shows (one device each, or one shared).

### 2026-12-17 · Luis · Fill in Luis's index row and first sync
- Filled in Luis's git user names and GitHub login (`luish-uk`) in the index,
  and added a note on matching people by GitHub login in cloud sessions, where
  the git identity is a generic `Claude` one.
- Started Luis's `memory.md` and recorded the first changelog sync in `sync.md`.
- Files: `memory/INDEX.md`, `memory/luis/memory.md`, `memory/luis/sync.md`, `CHANGELOG.md`
- Notes for Rory: your Claude can also match you by GitHub login (`roryleitch`)
  when it runs in a cloud session.

### 2026-12-17 · Rory · Set up shared Claude memory and changelog
- Added `CLAUDE.md` describing how each person's Claude finds its own memory
  folder, writes changelog entries, and catches up after `git pull`.
- Added `memory/INDEX.md` and per-person folders `memory/rory/` and
  `memory/luis/` (each with `memory.md`, `sync.md`, `guides/`, `research/`).
- Files: `CLAUDE.md`, `CHANGELOG.md`, `memory/`
- Notes for Luis: have your Claude fill in your git user name and GitHub
  login in `memory/INDEX.md` on your first session.
