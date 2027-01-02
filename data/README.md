# Leonida 100% – Data

This folder is the app's single source of truth. The app downloads it from this GitHub repository on launch, caches it for offline use, and falls back to the copy bundled at build time. Editing a file here and pushing to `main` updates every installed app. You don't need a server or a new build.

## How to edit

1. Open the file on GitHub and click the pencil icon (or edit locally and push).
2. Commit to `main`.
3. The **Validate data** action checks your change. If it fails, the app keeps using the last good data, so fix the error shown in the action log.

From the repository root, run the following checks after editing game content.

```sh
python tools/check_data.py
python tools/stamp_data.py
python tools/stamp_data.py --check
python tools/build_guide.py
```

## Languages and progress

The base files contain English. Supply German strings under `i18n/de.json` using exact English text as keys. Keep identity mappings for proper names. The validator checks all item titles and group names, complete region strings, location labels, rewards, requirements and mission text. A numbered activity or a location including a district needs its own entry. A translated title must never replace a mission ID, an item ID, a link, a choice effect or a save key. Check both language versions of any code, including leading zeroes. A word selected from a password menu may differ in German.

| Field | How the app uses it |
|---|---|
| `hintKeys` | Maps corrected English mission hints to the original English string used in older saves. Only needed when changing existing wording. |
| `finishReminders` | Use sparingly for optional opportunities during the mission. Each `hint` must match one English `missables` line. Set `pin` only if a standalone guide point refers to exactly that pickup. Both share the hint’s save key. |
| `timing` | Explains a call, time of day or short opportunity. The player supplies the actual game time. |
| `unlockedBy` | A story mission required for an entry or a whole checklist category, including categories with just a counter. Use the exact mission ID when the chapter alone would suggest it too early. |
| `alsoAfter` | Additional tasks required along with the main prerequisite. |
| `afterEvent` | A separately tracked event from `missables.json` that must have been completed first. Use an event without a quest list. |
| `alsoBefore` | Alternative deadlines. Reaching any one of them can end the opportunity. |
| `resolvedBy` | A completed mission that resolves this warning automatically. |
| `distinctGroups` | Count different groups completed for a trophy. A total alone cannot identify the groups. |
| `requiresDiscovery` | Do not suggest a place solely from its chapter. A player can save a discovered marker to include it. |
| `movedMarkers` | Maps retired checklist IDs to their surviving map markers. The player keeps the find. |
| `hintCodes` | Searchable numbers in the location description. They can apply to a nearby door or a single job. Only the marker’s own combination goes in `code`. |

## Game guide and speedrun

Both `knowledge.json` and `speedrun.json` carry the two languages together. The stable IDs are used across languages, playthroughs and backups. Never change an ID to correct a translation. Keep source URLs in `sources` on each article.

- Each article has a `group`, a unique `id`, and parallel `de` and `en` blocks with a title, summary, ordered steps and optional note. Keep the two step counts equal. Use `spoiler` for sensitive results and link the appropriate missions or chapter. Include alternate spellings in `keywords`.
- Link only existing `missions`, `categories`, `items` or `pins`. Do not infer the role of a location from distance. Speedrun entries have a `strategy` value of `mission`, `technique`, `jumps`, `street` or `rules`. Every main mission needs a dedicated single-mission route. Describe uncertain shortcuts as practice options, including the fallback when known.
- The eight story split lists use the linked community templates. A checkpoint list may omit a mission. A general story walkthrough is not evidence that a timing category permits skipping a mission. The official category, variable filters and proof links are separate from practice advice.
- The `itinerary` lists item IDs in the same order as the linked guide legs. The jump and street tours cover 130 and 16 distinct stops. Store a safe separately from `doors`. An optional safe has `bonus: true`. Keep codes as strings on the map point so 0300 retains its leading zero.
- Compare timing references with `python3 tools/sync_speedruns.py`. The top-level rules review date is independent of the last check for each reference run. Do not copy times to another category or fill an empty board.

## Mission parts

Keep the 91 story IDs and the IDs of existing optional quests stable. A new stage in an existing mission never adds a story tick. Use parts for real breaks, separate starts or new unlock conditions. Consecutive objectives can stay in a single description.

| Field | Meaning |
|---|---|
| `parts` | Ordered steps with a stable, locally unique `id`, a short `title` and an actionable `trigger`. The app stores the ID and the index per playthrough. |
| `wait` | The condition before this step can start. When the preceding part ends, this pauses the guide until the player confirms the event. A mission-level hint alone is advisory. |
| `question`, `paths` | The decision at the end of the preceding step. Each path has an ID, a title and its own wait or immediate trigger. The part's default wait covers an unanswered question. |
| `waitingActivity` | The ID of a different optional task worth checking during this wait. It must still be available in the active save. It is never required to resume. |
| `usesMissionStart` | Set to `false` for a phone call, transfer or preparation where the ordinary starting pin would send the player to the wrong place. |
| `guidePoints`, `trivia`, `character` | A step's own places, tips and playable character. Put later rewards and locations on the appropriate part. |
| `requires` on a part | The prerequisites for an early preparation. Keep the final requirements on the parent mission for older clients. |
| `afterPart` | An intermediate `part` of a direct prerequisite `mission` that is enough to start this particular job. The chapter finale must still require the complete mission. |
| `continuation` | An optional quest unlocked by the required visit. Its parts continue the numbering and retain their own completion and deadline. Set `amount` to 0 for an exercise that earns no separate credit. |

For example, the first visit to Halifax closes the story mission. The decision about the statue sets the instructions for part 2. At the motel, trusting Halifax pauses the guide again. Following him starts part 3 immediately. Both routes lead to the same optional completion. Translate all visible text in both branches and cite sources on the parent records.

## Glitches and fixes

Each entry in `glitches.json` has a stable `glitch-…` ID. Personal bookmarks and results in Leonida backups depend on it. Put `title`, `summary` and any `steps` or `remedy` inside both `en` and `de`. The two texts are published together. A correction belongs under the same ID.

| Field | How to use it |
|---|---|
| `kind` | `trick`, `bug` or `oddity` |
| `status` | `reported` for player reports, `documented` for an explained mechanic, `disputed` when sources disagree, `patched` for a dated Rockstar fix. Omit instructions for reproducing patched exploits. |
| `risk` | `low`, `progress` for a blocker, `missable` for a limited opportunity, `loss` for possible loss of items or money |
| `chapter`, `afterMission` | Optional earliest chapter and prerequisite. Use a prerequisite when an activity only becomes available after finishing a mission. |
| `targets`, `pins` | Lists of directly related IDs and exact map points. Leave them empty when the location is uncertain. These links never mark a task complete. |
| `topics` | Optional list of `loot`, `vehicles` and `equipment`. Overrides the subject inferred from targets. Use an empty list when the venue suggests the wrong reward, for example a bank that yields a collectible card. |
| `sources`, `sourceIDs` | Cite the HTTPS source and include the original IDs for Open GTA 6 Map locations. |
| `reportedOn`, `version` | Optional source date in YYYY-MM-DD format and an explicitly stated release number. PS5 package numbers use a different numbering scheme from Rockstar title updates. |
| `origin` | The automatic importer sets `support`, `map` or `guide`. Leave it out for manually written reports. |

The [daily refresh](../README.md#glitches-und-lösungen) preserves existing IDs. Test new recognition rules with `python3 tools/sync_glitches.py --test`. New or ambiguous submissions should cite the source and mention the patch level when known.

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
| `missables.json` | Time-limited / missable content: `before` is the mission that ends it. With `missionPickup` the linked guide pin can be collected during that mission. Otherwise act beforehand. `quests` identifies the entries that are the same thing (side quests, a meditation spot) |
| `knowledge.json` | Bilingual game articles and strategies linked to missions, objectives and locations |
| `speedrun.json` | Timing categories, challenge window, checked reference times and routes |
| `glitches.json` | Bilingual reports, remedies and dated fixes with source links |
| `trophies.json` | All 55 trophies/achievements |
| `places.json` | Names printed on the map: position, kind and the zoom level they appear at |
| `choices.json` | Story decisions, relationship/criminal profile systems, endings, per-chapter flowcharts |

Only change `schemaVersion` for incompatible file formats. The manifest lists every data file other than itself. Its optional `sha256` dictionary uses these exact paths and the hashes of the files as stored. The app can reuse matching bytes from an earlier download or bundle. A mismatch keeps the last working data. The main and map sync workflows refresh the stamp after content changes.

Raw research notes (German, with every source and conflict) live in `../research/`.

## Map (`data/map/`)

Generated daily from GTAVIMap (`tools/sync_gtavimap.py`) and the Open GTA 6 Map (`tools/sync_open_gta6_map.py`: `open-gta6-map.json`). Do not edit these files by hand; changes are overwritten by the next sync. Links to checklist entries live in `items/` (`points`, `layers`) and survive every sync. To link a map layer to a checklist category, edit the `CATEGORY` / `PREFIX_CATEGORY` tables in the first script or `LAYERS` in the second.

`own-places.json` is ours: where side quests start and where challenges can be done, one marker per entry. A marker has an id (`map-quest-<slug>` or `map-challenge-<slug>`), the title of its entry, `x`, `y` and the `anchor` they were copied from, and its entry lists the id under `points`. The next sync corrects `count` in `map/index.json`; a new layer needs its own entry there.
