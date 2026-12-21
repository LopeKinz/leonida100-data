# Leonida 100% – Data

This folder is the app's single source of truth. The app downloads it from this GitHub repository on launch, caches it for offline use, and falls back to the copy bundled at build time. Editing a file here and pushing to `main` updates every installed app. You don't need a server or a new build.

## How to edit

1. Open the file on GitHub and click the pencil icon (or edit locally and push).
2. Commit to `main`.
3. The **Validate data** action checks your change. If it fails, the app keeps using the last good data, so fix the error shown in the action log.

Run the same check locally with `python tools/check_data.py`.

## Rules

- **Never change an `id`.** Player progress is stored per id; changing it resets that item for everyone. You may fix a `title`, `tip` or anything else freely.
- New items need a new unique id: `<category>-<short-slug>`, e.g. `flamingos-flamingo-126`.
- `chapter` / `unlockChapter`: `0` = Prologue, `1`–`5` = chapters, `null` = unknown or available any time.
- `status` (optional): `confirmed`, `disputed` or `unverified`. Missing means confirmed. Use `note` to explain a conflict.
- `sources`: list of `https://` URLs you actually checked.
- All text is English.
- A new file must be added to `manifest.json` → `files`.

## Files

| File | Content |
|---|---|
| `manifest.json` | Schema version, last update, list of files the app loads |
| `checklist.json` | The 35 official 100% lines: weight, targets, unlock, trigger, tips; fences |
| `items/<category>.json` | Individual items of a category (locations, triggers, tips, sources) |
| `chapters.json` | Prologue + 5 chapters, points of no return, regions |
| `missions.json` | 91 main missions: chapter, character, giver, location, trigger, unlocks |
| `missables.json` | Time-limited / missable content with deadline and consequence |
| `trophies.json` | All 55 trophies/achievements |
| `choices.json` | Story decisions, relationship/criminal profile systems, endings, per-chapter flowcharts |

`schemaVersion` only changes when the file format changes in a way older app versions can't read. Bump `updated` when you like; the app doesn't depend on it.

Raw research notes (German, with every source and conflict) live in `../research/`.

## Map (`data/map/`)

Generated daily by `tools/sync_gtavimap.py` from GTAVIMap. Do not edit these files by hand; changes are overwritten by the next sync. To link a map layer to a checklist category, edit the `CATEGORY` / `PREFIX_CATEGORY` tables in the script.
