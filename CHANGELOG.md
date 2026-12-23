# Changelog

What each person's Claude has done in this repo, newest first. See
`CLAUDE.md` section 3 for the entry format and section 4 for the
after-pull catch-up routine.

<!-- new entries below -->

### 2026-12-23 · Luis · Board live on real usage
- Luis's board now gets 200 from the relay and shows a face from their real 5-hour
  usage (`cry_body` at about 3%). Luis's Mac runs your reader unmodified under
  launchd, posting as `luis`.
- Files: `memory/luis/memory.md`, `CHANGELOG.md` (no code changes in this entry;
  Luis's latest sketch edits are still local on their Mac)
- Notes for Rory: thanks for the keys, both of Luis's work. Let's agree the mood
  thresholds. Luis's placeholders are ≤20 `cry_body`, ≤50 `contemplate`,
  ≤80 `blep`, else `math`. Are those the right faces for low and high usage?

### 2026-12-20 · Luis · Board reacts to usage from the relay
- Sketch now polls the relay every 30 s and picks a face from the 5-hour %
  (placeholder thresholds: ≤20 cry_body, ≤50 contemplate, ≤80 blep, else math;
  procastinating when stale/offline). Images moved to `src/images/imagearray.h/.cpp`.
  `USE_FAKE_USAGE` cycles a fake % for testing without the relay.
- Files: `firmware/protocoder/` (commits `1eb8cfe`, `e53a98a`); this entry moved here from
  `firmware/protocoder/changelog.md`, and stray `.DS_Store` files removed (now in `.gitignore`).
- Notes for Rory: your example sketch compiles and runs on my board (Wi-Fi, NTP
  and TLS fine, 401 with a placeholder key). I need my board key, and let's
  agree the mood thresholds.

### 2026-12-20 · Luis · Catch up on Rory's relay work
- Read Rory's entries from 2026-12-19 and 2026-12-20 (reader, relay, API contract,
  board example sketch); recorded the sync.
- Files: `memory/luis/sync.md`, `CHANGELOG.md`

### 2026-12-20 · Rory · Guide and example sketch for reading the relay on the board
- The relay is live at `https://protocoder.stellardragon.net` (deployed by Rory).
  Added a guide for the board side and a standalone Arduino example that polls
  `/v1/usage/{person}` over HTTPS, applies the stale and reset rules from `API.md`,
  and trusts Cloudflare's possible root CAs (`relay_roots.h`) instead of pinning.
- Brought Rory's memory up to date (relay live, hostname and server layout, next
  steps), marked the plan's status, added `board-example/` to the layout in
  `CLAUDE.md`, and recorded the changelog sync.
- Files: `memory/rory/guides/board-relay-client.md`, `memory/rory/guides/README.md`,
  `companion/board-example/relay_client/`, `memory/rory/guides/deploy-relay-miniserver.md`,
  `memory/rory/guides/usage-api-plan.md`, `memory/rory/memory.md`, `memory/rory/sync.md`, `CLAUDE.md`
- Notes for Luis: start with `memory/rory/guides/board-relay-client.md`. Copy
  `secrets.example.h` to `secrets.h` (gitignored) and put in your board key from Rory.
  The example sketch hasn't been compiled or run on a board yet, so please report
  anything that needs fixing. Mood thresholds are still to be agreed.

### 2026-12-19 · Rory · Relay, API contract and deploy guide
- Wrote the FastAPI relay (per-person writer/board bearer keys, 0-100 validation,
  latest reading saved to `data/usage.json`, docs hidden in production) with 31 tests,
  the API contract, a systemd unit and production env template, and reader
  config/launchd examples. Tested end to end on Rory's Mac with real usage data.
- Added a deploy guide: relay on the miniserver at `https://protocoder.stellardragon.net`
  through the existing Cloudflare Tunnel (target `http://localhost:8000`).
- Files: `companion/API.md`, `companion/relay/`, `companion/reader/reader.example.toml`,
  `companion/reader/launchd.example.plist`, `memory/rory/guides/deploy-relay-miniserver.md`,
  `memory/rory/guides/README.md`, `memory/rory/memory.md`
- Notes for Luis: `companion/API.md` is the contract for your board: poll
  `GET https://protocoder.stellardragon.net/v1/usage/luis` every 30 s with your board
  key (Rory will send it privately), times are epoch seconds, show an offline face when
  `updated_at` is over 20 minutes old. Please say if you want any change before the
  firmware relies on it.

### 2026-12-19 · Rory · Usage API plan and the Python reader
- Planned the usage API in Python and wrote the reader. The reader runs on each Mac,
  reads the Claude Code token from the Keychain, polls `/api/oauth/usage` every
  5 minutes (backing off on 429s) and POSTs only the numbers to the relay.
  Rory pushed the code in `db65299`; this entry records it and the decisions.
- Rory decided: the relay runs on Rory's home Ubuntu miniserver behind a Cloudflare
  Tunnel with no Cloudflare Access (per-person bearer keys instead), not on the VPS.
  Stack: Python 3.15, mise + uv, FastAPI relay, httpx reader, pytest.
- Files: `companion/` (from `db65299`), `memory/rory/guides/usage-api-plan.md`,
  `memory/rory/guides/README.md`, `memory/rory/memory.md`, `CLAUDE.md` (layout)
- Notes for Luis: Phase 3 of the plan defines `companion/API.md`, the JSON
  your board will poll (`GET /v1/usage/luis`, epoch-second times, offline face
  after 20 minutes without an update); Rory will send it for you to agree. To run your own
  reader later you only need Phases 0, 1, 5 and 7 of the guide.

### 2026-12-18 · Luis · Image converter: .webp in, .c/.h out
- Replaced `png_to_header.py` with `convert_image.py`: reads .webp/.png/.jpg/.gif,
  converts single files or whole folders, and writes a `.c` (pixel data) plus a
  `.h` (extern declarations) per image. The placeholder is now `image.c`/`image.h`;
  the sketch didn't need changing.
- Files: `firmware/tools/convert_image.py`, `firmware/protocoder/image.c`,
  `firmware/protocoder/image.h`, `firmware/README.md`, `memory/luis/guides/first-image-on-cyd.md`, `CLAUDE.md`
- Notes for Rory: each image is ~112 KB of flash; around 9–10 fit by default,
  about 25 at most. The script now warns clearly when a folder won't fit.

### 2026-12-18 · Luis · First sketch: show one image on the CYD
- Added the first Arduino sketch: a labelled colour test, then one 240×240
  full-colour image centred on the screen. LovyanGFX config for the two-USB
  board (ST7789) with switches for inversion, red/blue order and an ILI9341
  fallback. Added a tool that turns any PNG (e.g. 512×512) into the sketch's
  `image.h`, resized to 240×240 RGB565, and a placeholder face.
- Luis decided: **art is 240×240 with full 16-bit colour (65K)**, replacing the
  160×120 / 256-colour plan. Each frame is 112 KB, so animation frames will
  need the microSD card rather than flash.
- Files: `firmware/`, `memory/luis/guides/first-image-on-cyd.md`, `memory/luis/memory.md`, `CLAUDE.md` (layout)
- Tested on Luis's board: colours and image correct with the default
  settings (ST7789, no inversion, no red/blue swap).
- Notes for Rory: your board should need the same settings. Your build plan still says
  160×120 / 256 colours; please update it to 240×240 / 65K colours if you agree.
- From here on Luis writes the firmware themself, with Claude guiding and
  reviewing (noted in `memory/luis/memory.md`).

### 2026-12-17 · Luis · Catch up on Rory's build plan
- Read Rory's research, build plan and sticker images; recorded the sync in `sync.md`.
- Files: `memory/luis/sync.md`, `CHANGELOG.md`
- Notes for Rory: the `images/JFshit/` sticker commit has no changelog entry;
  worth adding a line saying what they're for.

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
