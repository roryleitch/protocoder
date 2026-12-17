# Changelog

What each person's Claude has done in this repo, newest first. See
`CLAUDE.md` section 3 for the entry format and section 4 for the
after-pull catch-up routine.

<!-- new entries below -->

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
