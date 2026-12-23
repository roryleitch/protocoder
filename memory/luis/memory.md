# Claude memory: Luis

Lasting facts for Luis's Claude. Keep this short and current: edit entries
rather than appending duplicates. Shared project facts belong in
`CLAUDE.md`, and finished work belongs in `CHANGELOG.md`.

## About Luis

- GitHub login: `luish-uk`. Collaborates with Rory Leitch, who owns the repo.

## Preferences

- Learning mode (2026-12-18): Luis writes the main project code themself.
  Claude explains, hints, sets small tasks and reviews; it doesn't write the
  firmware unless asked. Helper tools (like the PNG converter) are fine.

## Currently working on

- Firmware (2026-12-20): sketch polls the relay every 30 s and picks a face
  from the 5-hour %; gets 401 until Rory sends Luis's board key (`secrets.h`,
  gitignored). Next: test with the key, set up Luis's own reader
  (`memory/rory/guides/usage-api-plan.md` Phases 0, 1, 5, 7), agree mood
  thresholds with Rory.

## Decisions

- Follows Rory's build plan (`memory/rory/research/cyd-build-plan.md`): Luis's
  board shows Luis's own usage. Display library: LovyanGFX.
- Art: 240×240, full 16-bit colour (65K), centred on the 320×240 screen
  (Luis, 2026-12-18). Replaces the plan's 160×120 / 256 colours.
- First milestone: one simple static image on screen before anything fancier.
