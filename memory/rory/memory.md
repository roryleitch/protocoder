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
- When asking Rory to create a non-.py file (config, TOML, unit file, plist),
  give one code block with the file's full contents, not a list of lines to add.
- Python tooling: Python 3.15 (pin the minor version), mise for tool versions
  and tasks, uv for packages and `uv.lock`. Projects use uv's `src/` layout.

## Currently working on

- The usage API in Python (`companion/`): reader and relay done and tested; the
  relay is **live at `https://protocoder.stellardragon.net`** (deployed by Rory
  2026-12-20 with `guides/deploy-relay-miniserver.md`; Claude has no SSH access
  and Rory usually does the commits).
- Next: Luis writes the board code from `guides/board-relay-client.md` and
  `companion/API.md`; mood list and thresholds still to be agreed.

## Decisions

- 2026-12-17: Hardware is the two ESP32-2432S028 boards already owned, one per
  person, each tracking its owner's usage. Desk gadget, 3D-printed cases.
- 2026-12-17: Claude is used mainly in the desktop app. Data must travel over
  HTTPS (or SSH) to any companion program. Toolchain: Arduino IDE + C++.
- 2026-12-17: Use the undocumented /api/oauth/usage endpoint via a companion
  program on each Mac. Both boards are the two-port (USB-C + micro-USB) variant.
  Boards on IoT Wi-Fi; relay may run on the Macs or a VPS. Both use macOS.
- 2026-12-17: 256-colour palette, art on microSD. Relay on Rory's existing VPS
  (superseded 2026-12-19, see below); reader stays on each Mac. IoT Wi-Fi allows outbound HTTPS.
- 2026-12-17: Art not started; wants plenty of detail (160x120 at 2x proposed).
- 2026-12-19: Relay moved from the VPS to Rory's home **Ubuntu miniserver**,
  published as a new hostname on its existing **Cloudflare Tunnel**
  (cloudflared runs as a system service), with **no Cloudflare Access**: the
  relay's own per-person bearer keys are the only lock. Domain is on Cloudflare.
- 2026-12-19: Usage API stack (Rory took Claude's recommendations): FastAPI +
  uvicorn relay storing a dict in `data/usage.json`, httpx reader, pytest +
  respx, launchd on the Macs, systemd on the miniserver.
- 2026-12-19: Relay hostname `protocoder.stellardragon.net`; tunnel target
  `http://localhost:8000`; service `protocoder-relay` runs as user `protocoder`
  from `/opt/protocoder/protocoder`, keys in `/etc/protocoder/relay.env`.
- 2026-12-19: Usage endpoint findings: `utilization` is 0-100 (prefer
  `utilization_precise`), `resets_at` is ISO-8601, `five_hour` has
  `resets_at: null` when no window is running.
- 2026-12-17: Shared Claude context lives in this repo (per-person memory
  folders + `CHANGELOG.md`), because Luis and Rory use separate Claude accounts.
