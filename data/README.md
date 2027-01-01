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
- `freeRoamReturnsAfter` on a chapter is the mission ID that restores free roam when the point of no return starts a continuous story sequence. It can be in the next chapter.
- `status` (optional): `confirmed`, `disputed` or `unverified`. Missing means confirmed. Use `note` to explain a conflict.
- `sources`: list of `https://` URLs you actually checked.
- All text is English, finished copy: no source names, links, notes to self or dashes as separators in texts. The validator rejects them.
- `amount`: how many an entry counts for. Missing means 1, `3` is a roof with three hoops, `0` is an entry that is worth listing but does not count.
- `points`: ids of the map markers that show this entry (from `map/*.json`). A marker shares its tick with the entry it stands for: the only one that lists it, or the only one of its layer's category. Any other marker offers the entries it hosts one by one (the races of a meet). If a marker is only the place where an entry starts and something else itself (a bar), give the entry a marker of its own in `map/own-places.json`.
- `guidePoints` on a mission or side quest lists markers specifically linked to that mission. Keep nearby sights out of this list. The guide finds those separately by distance. Keep mission-only codes as strings with their destination in `guideCodes`. Use `trivia` for short, sourced facts about the mission.
- `layers`: keys of whole map layers (from `map/index.json`), for sets, species and vehicle models.
- `unlockedBy` / `availableUntil`: id of the story mission that opens or ends an entry. `after`: id of the previous part of its quest chain, in the same file or a required side quest from `items/optional.json`.
- `location` of a mission or missable: `x`, `y` copied from an existing map marker at the place where it starts, `anchor` is the id of that marker. The daily sync moves the pin along with it. Leave it out if there is no such marker.
- `requires` of a mission: ids of the missions needed first. Missing means the mission before it. All 91 must stay reachable.
- Signs of a flowchart in `choices.json`: the id names the mission (`M8` the mission, `D8` its decision, `R8A` or `P8B` what comes of it). Any other id needs `mission`. The app covers a sign until the player has reached that mission. Texts of `systems` are never covered, so they must not tell how something ends.
- A new file must be added to `manifest.json` → `files`.

## Files

| File | Content |
|---|---|
| `manifest.json` | Schema version, last update, list of files the app loads |
| `checklist.json` | The 35 official 100% lines: weight, targets, unlock, trigger, tips; fences |
| `items/<category>.json` | Individual items of a category (locations, triggers, tips, sources) |
| `chapters.json` | Prologue + 5 chapters, points of no return, base (`place`) and road to the next chapter (`route`, map coordinates 0 to 1) |
| `missions.json` | 91 main missions: chapter, character, giver, location, trigger, unlocks |
| `missables.json` | Time-limited / missable content: `before` is the mission that ends it, `quests` the entries that are the same thing (side quests, a meditation spot) |
| `trophies.json` | All 55 trophies/achievements |
| `places.json` | Names printed on the map: position, kind and the zoom level they appear at |
| `choices.json` | Story decisions, relationship/criminal profile systems, endings, per-chapter flowcharts |

`schemaVersion` only changes when the file format changes in a way older app versions can't read. Apps download only when `updated` changes. The action stamps it on every push to `main`, so you don't have to.

Raw research notes (German, with every source and conflict) live in `../research/`.

## Map (`data/map/`)

Generated daily from GTAVIMap (`tools/sync_gtavimap.py`) and the Open GTA 6 Map (`tools/sync_open_gta6_map.py`: `open-gta6-map.json`). Do not edit these files by hand; changes are overwritten by the next sync. Links to checklist entries live in `items/` (`points`, `layers`) and survive every sync. To link a map layer to a checklist category, edit the `CATEGORY` / `PREFIX_CATEGORY` tables in the first script or `LAYERS` in the second.

`own-places.json` is ours: where side quests start and where challenges can be done, one marker per entry. A marker has an id (`map-quest-<slug>` or `map-challenge-<slug>`), the title of its entry, `x`, `y` and the `anchor` they were copied from, and its entry lists the id under `points`. The next sync corrects `count` in `map/index.json`; a new layer needs its own entry there.
