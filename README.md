# leonida100-data

Content for the **Leonida 100%** iOS app (unofficial GTA VI 100% / trophy companion).
The app reads this repository at runtime via `raw.githubusercontent.com`, so editing a JSON file
here updates every installed app, without a server or an app release. **Keep this repository public.**

| Path | What |
|---|---|
| `data/` | Canonical app content: checklist, items, chapters, missions, missables, trophies, choices, place names, map. Editing rules: [`data/README.md`](data/README.md) |
| `data/map/` | Map markers, **generated** — do not edit by hand (overwritten daily) |
| `research/` | Raw research notes the content was compiled from |
| `tools/check_data.py` | Validator: field types the app decodes, links between files, map points, hosts, leftovers in texts. Runs on every push (`validate-data` workflow) |
| `tools/sync_gtavimap.py` | Pulls map markers from GTAVIMap |

## Daily map sync

`.github/workflows/sync-map.yml` runs every day at 04:17 UTC (and on demand via *Run workflow*):
it downloads the current marker data from [GTAVIMap](https://jeanropke.github.io/GTAVIMap/),
converts it to `data/map/`, validates everything and commits only if something changed
(bumping `manifest.json` → `updated`, which tells the apps to download). If the source returns
far fewer markers than before, the sync aborts instead of wiping data.

The sync writes only `data/map/` and the file list in `manifest.json`. Which marker belongs to which
checklist entry is decided by hand in `data/items/` (`points`, `layers`), and place names are kept in
`data/places.json`; the sync never touches either. If the source removes or moves a marker that an entry
or mission uses, the validator names it, the workflow fails and nothing is published until the link is fixed.

Map data © GTAVIMap by Jean Ropke, reused under its terms: *"You may reuse the data collected by
GTAVIMap, subject to the rights of the game's owners."* Map tiles and screenshots are not copied;
the app loads them from GTAVIMap's CDN.

GTA VI is © Rockstar Games / Take-Two Interactive. This project is fan-made and not affiliated with them.

## Local

```
python tools/check_data.py
python tools/sync_gtavimap.py
```
