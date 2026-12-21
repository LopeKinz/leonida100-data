# leonida100-data

Content for the **Leonida 100%** iOS app (unofficial GTA VI 100% / trophy companion).
The app reads this repository at runtime via `raw.githubusercontent.com`, so editing a JSON file
here updates every installed app — no server, no app release. **Keep this repository public.**

| Path | What |
|---|---|
| `data/` | Canonical app content: checklist, items, chapters, missions, missables, trophies, choices, map. Editing rules: [`data/README.md`](data/README.md) |
| `data/map/` | Map markers, **generated** — do not edit by hand (overwritten daily) |
| `research/` | Raw research notes the content was compiled from |
| `tools/check_data.py` | Validator; runs on every push (`validate-data` workflow) |
| `tools/sync_gtavimap.py` | Pulls map markers from GTAVIMap |

## Daily map sync

`.github/workflows/sync-map.yml` runs every day at 04:17 UTC (and on demand via *Run workflow*):
it downloads the current marker data from [GTAVIMap](https://jeanropke.github.io/GTAVIMap/),
converts it to `data/map/`, validates everything and commits only if something changed
(bumping `manifest.json` → `updated`, which tells the apps to download). If the source returns
far fewer markers than before, the sync aborts instead of wiping data.

Map data © GTAVIMap by Jean Ropke, reused under its terms: *"You may reuse the data collected by
GTAVIMap, subject to the rights of the game's owners."* Map tiles and screenshots are not copied;
the app loads them from GTAVIMap's CDN.

GTA VI is © Rockstar Games / Take-Two Interactive. This project is fan-made and not affiliated with them.

## Local

```
python tools/check_data.py
python tools/sync_gtavimap.py
```
