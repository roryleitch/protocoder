# Protocoder: instructions for Claude

Protocoder is a pixel-art protogen character (drawn in Aseprite) that runs on an
ESP32 with a display and changes mood based on how much of the 5-hour Claude
usage window has been used. A website for customising the protogen comes later.

Two people work on this repo, each with their own Claude: **Rory** and **Luis**.
Their Claudes never share a session, so this repo is how they share context.
Follow the conventions below in every session.

## 1. Work out whose Claude you are

At the start of a session, find out who you are working for:

1. Run `git config user.name` and `git config user.email`.
2. Match the result against the table in [`memory/INDEX.md`](memory/INDEX.md).
3. If nothing matches, ask the person who they are. Do not guess.

From then on, use **only that person's folder** for memory, guides and research.
You may read the other person's folder for context, but never edit it.

## 2. Memory folders

Each person has a folder under `memory/` (see the index for paths):

| File / folder     | What goes in it |
|-------------------|-----------------|
| `memory.md`       | Lasting facts and preferences for this person's Claude: how they like to work, decisions they made, what they are currently working on. Keep it short and current; edit rather than append duplicates. |
| `sync.md`         | The last commit whose changelog entries this person's Claude has read. Updated by the after-pull routine. |
| `guides/`         | How-to guides Claude wrote for this person (e.g. flashing the ESP32, exporting from Aseprite). |
| `research/`       | Research notes Claude produced (e.g. display options, usage-API findings). One file per topic. |

If a guide or research note would help both people, write it in your own
folder and mention it in the changelog so the other Claude can find it.

## 3. The changelog

[`CHANGELOG.md`](CHANGELOG.md) records what each person's Claude has done.

**Add an entry whenever you change the repo**, in the same commit as the change.
Newest entries go at the top, under the `<!-- new entries below -->` marker,
in this format:

```markdown
### 2026-12-17 · Rory · short title
- What changed and why, in a line or two.
- Files: `path/one`, `path/two`
- Notes for the other person (optional): anything they need to know or do.
```

Use the date in `YYYY-MM-DD` and the person's name exactly as in the index.

If a pull gives a merge conflict in `CHANGELOG.md`, keep **both** sides' entries
and order them newest first by date.

## 4. After every `git pull`: catch up on the other person's work

Every time you run `git pull` (or the person tells you they pulled), do this
before starting other work:

1. See which changelog lines arrived with the pull:
   ```bash
   git diff ORIG_HEAD HEAD -- CHANGELOG.md
   ```
   (`ORIG_HEAD` is where your branch was before the pull. If the pull said
   "Already up to date", there is nothing new.)
2. If `ORIG_HEAD` is missing or looks wrong, fall back to `sync.md`: read every
   changelog entry by the other person dated on or after the date recorded there,
   or run `git diff <commit in sync.md> HEAD -- CHANGELOG.md`.
3. Give the person a short summary of what the other person's Claude did, and
   flag anything that affects what they are working on (changed files, new
   decisions, things they were asked to do).
4. Update your person's `sync.md` with the current `git rev-parse HEAD` and today's date.

## 5. Project layout

```
CLAUDE.md          this file
CHANGELOG.md       shared log of what each person's Claude has done
memory/
  INDEX.md         who is who, and where each person's folder is
  rory/            Rory's Claude memory, guides and research
  luis/            Luis's Claude memory, guides and research
firmware/          Arduino sketch, art PNGs and the image->.c converter (see firmware/README.md)
companion/         Python usage API: reader/ (runs on each Mac), relay/ (runs on Rory's miniserver),
                   API.md (the contract) and board-example/ (Arduino sketch that reads the relay)
images/            images added by hand (Claude doesn't look in here)
```

Firmware, art and website folders will be added as the project grows; add
them to this layout when they appear.
