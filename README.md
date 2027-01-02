# leonida100-data

Content for the **Leonida 100%** iOS app (unofficial GTA VI 100% / trophy companion).
The app reads this repository at runtime via `raw.githubusercontent.com`, so editing a JSON file
here updates every installed app, without a server or an app release. **Keep this repository public.**

| Path | What |
|---|---|
| `data/` | Canonical app content: checklist, items, chapters, missions, missables, trophies, choices, place names, map. Editing rules: [`data/README.md`](data/README.md) |
| `data/map/` | Map markers, **generated** — do not edit by hand (overwritten daily). The one exception is `own-places.json`; a new layer there also needs its entry in `index.json` |
| `research/` | Raw research notes the content was compiled from |
| `tools/check_data.py` | Validator: field types the app decodes, links between files, map points, hosts, leftovers in texts. Runs on every push (`validate-data` workflow) |
| `tools/sync_gtavimap.py` | Pulls map markers from GTAVIMap |
| `tools/sync_open_gta6_map.py` | Adds what only the Open GTA 6 Map has |
| `tools/sync_glitches.py` | Adds bilingual reports and checks for explicit Rockstar fixes during the existing map refresh |
| `tools/sync_speedruns.py` | Manually checks dated runs against the corresponding Speedrun.com boards |
| `tools/check_guides.py` | Checks translations, sources, story and map links, split lists and timing references |
| `tools/safe_notes.json` | Reviewed names, clues and reported combinations for safes shared by both maps |
| `tools/marker_hints.json` | Reviewed access codes, requirements and nearby finds for map points outside safe layers |
| `tools/stamp_data.py` | Updates the manifest and SHA-256 checksums. Use `--check` to verify them |
| `tools/build_guide.py` | Builds the searchable offline guide and bilingual name index |
| `tools/map_changes.py` | Counts what a sync changed, for its commit message |

## Deutsch und Englisch

Der [Spielguide](research/GTA-VI-Spielguide.md) führt auf Deutsch durch die Kapitel. Das [zweisprachige Nachschlagewerk](research/Leonida-Guide.html) lässt sich herunterladen und offline im Browser öffnen. Über **English** bzw. **Deutsch** wechselst du die Sprache. In der iPhone-App findest du die Auswahl unter **Start → Spielstand & Einstellungen → Sprache**.

Im [Namensverzeichnis](research/DE-EN.md) stehen deutsche und englische Namen nebeneinander. Der [Quellenabgleich](research/Quellenabgleich.md) dokumentiert unterschiedliche Angaben, Lösungen und redaktionelle Übersetzungen. Er enthält Spoiler.

The English JSON files under [data](data/) are the source. [German translations](data/i18n/de.json) use exact English strings as keys. The app looks up player-facing fields only and displays the English original when the source changes. The language setting leaves IDs, map coordinates, combinations, rules and save keys intact. All 91 story missions and 94 optional entries have German display names. Some translations are editorial, including names that the game may show in English. Some descriptions were initially machine translated. Shop names, locations, brands and characters retain their in-game names.

To update a translation, edit its entry in `data/i18n/de.json` and run `python3 tools/stamp_data.py` followed by `python3 tools/check_data.py`. For the standalone guide, run `python3 tools/build_guide.py` and open `research/Leonida-Guide.html` in a browser. This file is a snapshot. The iPhone app uses the manifest for live updates.

## Speedrun und Spielwissen

Der [zweisprachige Offline-Guide](https://github.com/LopeKinz/leonida100-data/raw/refs/heads/main/research/Leonida-Guide.html) enthält **Spielwissen** und **Speedrun** mit eigenen Filtern. Lade die HTML-Datei herunter und öffne sie im Browser. Die Sprungmarken `#knowledge`, `#speedrun` und `#strategies` öffnen die jeweiligen Bereiche.

Stand 2. Januar 2027 enthält [knowledge.json](data/knowledge.json) 505 Beiträge in beiden Sprachen. Die 264 Speedrun-Beiträge decken alle 91 Hauptmissionen mit mindestens einem eigenen Lösungsweg ab. 32 Etappen verknüpfen alle 130 Stuntsprünge. 16 weitere führen durch die Betriebe von Street Sweeper. Die Etappen sind redaktionelle Vorschläge. Nummern in externen Karten können abweichen. Maßgeblich sind die hinterlegten Marker-IDs.

In [speedrun.json](data/speedrun.json) stehen Start, Ziel, Messregeln, Quellen und ausgewählte Vergleichszeiten für neun Ranglistenkategorien und den separaten Wettbewerb Street Sweeper. Acht Referenzläufe wurden bestätigt. Für Kapitel 4 war keine Zeit gelistet. Die Zeitmarken der Community weichen teils von der normalen Storyreihenfolge ab. So beendet „Willkommen in Vice City“ den gewerteten Lauf von Kapitel 2 und gehört im Storyverzeichnis bereits zu Kapitel 3.

23 Hinweise sind 61 Messpunkten in acht Vorlagen zugeordnet. Sie erklären zum Beispiel, warum die Missionen 24, 40, 46 und 86 trotz fehlender eigener Zwischenzeit in Any% relevant sein können. Unter **Hinweise unterwegs** stehen die Hinweise in der Reihenfolge des Laufs. Alle Startauflagen beziehen sich auf die jeweils ausgewählte Kategorie.

### LiveSplit · Deutsch und Englisch

[Vorlagen und Strategien herunterladen](https://github.com/LopeKinz/leonida100-data/raw/refs/heads/main/research/Leonida-LiveSplit-DE-EN.zip) · [Nur die Routenansicht](https://github.com/LopeKinz/leonida100-data/raw/refs/heads/main/research/Leonida-Routen-DE-EN.html)

Entpacke das Archiv. Wähle in LiveSplit unter **Open Splits → From File…** eine der elf leeren Vorlagen aus dem Ordner **DE**. Öffne die HTML-Datei im Browser. Wähle dieselbe Laufart und wechsle mit den Pfeiltasten zum nächsten oder vorherigen Hinweis. Du misst die Zeit in LiveSplit. Die Route enthält Missionsnamen und Lösungswege. Die Vorlagen enthalten keine Versuchszeiten. Die Trainingsroute durch alle 91 Hauptmissionen mit 103 Abschnitten ist ein persönliches Ziel.

Extract the archive. Load one of the eleven blank templates in **EN** using **Open Splits → From File…** in LiveSplit. Open the HTML file in a browser and select English and the matching run type. Use the arrow keys to navigate notes while timing in LiveSplit. The guide contains mission names and solutions. All templates start with zero attempts. The 103-segment route through all 91 main missions is for personal practice.

The LiveSplit pack is a dated snapshot from 2 January 2027. Its segment order and labels come from the app's run planner. The reference times and rules can change. Check the linked category before submitting.

**Sources and maintenance.** The offline guide combines routing ideas from individual walkthroughs, community techniques and [leaderboard rules](https://www.speedrun.com/gtavi). Each article carries its sources. A runner's trick may be patch-dependent. For [Street Sweeper](https://www.speedrun.com/challenges/l0yz9np8-gtavi-street-sweeper-speedrun-challenge), check the challenge window and category restrictions first. Timings are dated examples of verified runs. They are never presented as live world records.

Use `python3 tools/sync_speedruns.py` for a read-only comparison. Run `python3 tools/sync_speedruns.py --test` for offline tests. The explicit `--apply` option updates reference times after validating all categories. It leaves rules, routing advice and the challenge unchanged. After a change, refresh checksums, validate the data, and rebuild the offline guide. See [the schema notes](data/README.md#game-guide-and-speedrun).

## Missionsteile und Pausen

Im [Offline-Guide](research/Leonida-Guide.html) zeigt **Story → Mehrere Teile** alle zwölf mehrteiligen Missionen. Mit `#parts` am Ende der lokalen Adresse öffnet sich der Filter direkt. Die 27 Abschnitte enthalten drei freiwillige Teile. Der erste Besuch bei Halifax zählt für die Story. Die Suche nach der Statue und die Entscheidung im Motel bleiben separat offen. Bei **Safeword** kannst du dir die Übung am Tresor für später merken.

In the offline guide, choose **Story → Multiple parts**. Each step explains what opens it and which decisions change the next objective. The 27 steps belong to 12 of the 91 story missions. Three steps are optional. The practice safe is a reminder, so 93 of the 94 optional entries contribute to the counter. See the [data format](data/README.md#mission-parts) for the fields and save rules.

## Glitches und Lösungen

Im Offline-Guide bietet **Glitches & Tipps** die Filter **Neueste Tricks**, **Geld & Beute**, **Fahrzeuge** und **Waffen & Ausrüstung**. Die neueste Anleitung steht oben. Mit `#tricks` am Ende der lokalen Adresse öffnet sich die Liste direkt. Maßgeblich ist das Datum des Berichts. Ein eigener Speicherplatz im Spiel schützt deinen Fortschritt bei Fehlversuchen.

[Die Hinweise](data/glitches.json) verknüpfen Tricks, Fehler, verpassbare Funde und behobene Probleme mit den passenden Missionen und Kartenpunkten. Jeder Eintrag enthält beide Sprachen und Quellen. Der tägliche Kartenabgleich kann neue Hinweise übernehmen. Über die Suche bleiben auch umstrittene Methoden mit der passenden Einordnung zugänglich. Die App kennt deine installierte GTA-Version nicht.

The existing daily map job checks public [Rockstar Support updates](https://support.rockstargames.com/), the Open GTA 6 Map snapshot used for the pins, and recent indexes from [GAMES.GG](https://games.gg/), [All Things How](https://allthings.how/) and [Power Up Gaming](https://powerupgaming.co.uk/tag/gta-6/). Only recognised single-player situations with matching evidence receive local English and German descriptions. For the new methods the importer checks the article URL, date, headline, relevant details and order of actions. Unrecognised guide links go into the run summary for review. A failed download leaves previously published reports intact.

A later official fix that explicitly names a supported bag duplication method moves the report into patch history under its existing ID. A generic fix or a patch number alone cannot do so. If the ladder method is fixed, the related rooftop sale becomes disputed until there is specific evidence. A subsequent fix for the same issue updates its date and source list while keeping personal bookmarks intact.

Run `python3 tools/sync_glitches.py --test` offline, or `python3 tools/sync_glitches.py --dry-run` to preview live additions and updates. For local publication omit `--dry-run`, then follow the [validation and manifest steps](data/README.md#how-to-edit). Whenever the daily import adds or updates reports, it also rebuilds the downloadable HTML guide in the same commit. Downloaded copies remain offline snapshots. The app reads the current JSON via its normal data refresh.

## Safe codes

The sync reads the English spoiler attached to each safe in [GTAVIMap](https://jeanropke.github.io/GTAVIMap/locales/en.json).
It keeps leading zeroes in `code` and separates alternatives with ` / `. Check `codeStatus` before using a combination.

| Status | Meaning |
|---|---|
| `fixed` | One configured combination |
| `possible` | The game can choose from this list |
| `reported` | Player reports or suggestions, which can differ from your game |
| `dynamic` | The game supplies the code. Look for clues nearby |
| `none` | No code configured or needed. Other entry requirements can apply |
| `unknown` | The sources give no clear answer |

For overlapping markers, `tools/safe_notes.json` keys each reviewed note by its GTAVIMap marker and records
the corresponding [Open GTA 6 Map](https://gta6.fbritoferreira.com/data/locations.json) IDs in `ogm`.
Check the room and nearby landmarks before adding a report. Two safes can share a building or even the same map coordinates.
The notes also draw on nearby GTAVIMap markers and the checklist entries for cards, watches and optional jobs.
Configured combinations take priority over player reports. Run the GTAVIMap sync after editing these notes.

## Daily map sync

`.github/workflows/sync-map.yml` runs once a day (and on demand via *Run workflow*). It is due at 04:17 UTC, but GitHub usually starts scheduled runs several hours late. Two later attempts step in if no run has succeeded that day:
it downloads the current markers from [GTAVIMap](https://jeanropke.github.io/GTAVIMap/) and from the
[Open GTA 6 Map](https://gta6.fbritoferreira.com/), converts them to `data/map/`, validates everything and
commits only if something changed (bumping `manifest.json` → `updated`, which tells the apps to download).
The commit message counts what is new, gone and corrected.

- **A source is down, or a layer has lost more than a fifth of its markers:** its markers stay as they were, the other
  source is still published, and the run ends red so that you get a mail.
- **A marker moves:** entries follow it by themselves. Pins of missions, missables and `own-places.json` move along
  with the marker named in their `anchor`.
- **A marker that an entry or pin uses vanishes:** the last known place stays and the workflow opens an issue.
- **It jumps by more than 500 m:** entries follow, pins stay, and the workflow opens an issue so that somebody looks.
- **Something does not pass `check_data.py`:** nothing is published.

Which marker belongs to which checklist entry is decided by hand in `data/items/` (`points`, `layers`), and place
names are kept in `data/places.json`; the sync touches neither. GitHub pauses a schedule after 60 days without
any commit; *Enable workflow* on the Actions page starts it again.

## Sources

- **GTAVIMap** by Jean Ropke, reused under its terms: *"You may reuse the data collected by GTAVIMap, subject to the
  rights of the game's owners."* Map tiles and screenshots are not copied; the app loads them from GTAVIMap's CDN.
- **[Open GTA 6 Map](https://github.com/fbritoferreira/gta6)** by fbritoferreira, licensed under
  [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Changed: coordinates converted, markers that GTAVIMap has
  left out, texts tidied. Its screenshots are not used.

GTA VI is © Rockstar Games / Take-Two Interactive. This project is fan-made and not affiliated with them.

## Local

```
python tools/check_data.py
python tools/sync_gtavimap.py
python tools/sync_open_gta6_map.py      # always second: it leaves out what GTAVIMap has
```
