"""Pulls the public marker data of GTAVIMap (https://jeanropke.github.io/GTAVIMap/) into data/map/.

GTAVIMap states: "You may reuse the data collected by GTAVIMap, subject to the rights of the
game's owners." Only data is copied; images and map tiles stay on GTAVIMap's CDN and are
loaded by the app on demand.

Coordinates are converted to the unit square of the map: the whole world is one zoom-8 tile
(127, 127) of the PMTiles pyramid, covering game x -15872..8704 and y 13312..-11264.

Written are data/map/, the file list in manifest.json and the pins of missions, missables and our own places, which
move along with the marker they were copied from. If the source drops a marker that an entry points to, its last
known state stays, marked "kept", and the workflow opens an issue about it.

Run: python tools/sync_gtavimap.py   (stdlib only; used by .github/workflows/sync-map.yml)
     python tools/sync_gtavimap.py --test   (checks what happens to markers that vanish or move, touches nothing)
"""
import collections
import datetime
import http.client
import json
import math
import os
import pathlib
import re
import sys
import tempfile
import time
import urllib.error
import urllib.request

SITE = "https://jeanropke.github.io/GTAVIMap/"
MEDIA = "https://map-tiles.b-cdn.net/"
ROOT = pathlib.Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
OUT = DATA / "map"
LEFT, TOP, SIZE = -15872, 13312, 24576
# Starts of side quests and places for challenges: written by hand, one marker per entry.
OWN = "map/own-places.json"
# Not from this source: their files, layers and credit stay as they are here (sync_open_gta6_map.py runs next).
OTHERS = {"map/open-gta6-map.json", OWN}
# Texts that tell the story before the player gets there.
TEXTS = {"map-native_unique_weapons-weapon_donnies_knife": "Sharp multipurpose knife that once belonged to Donnie, at the Big Pine farm."}
FOREIGN_IDS = ("map-ogm-", "map-quest-", "map-challenge-")
# Reviewed clues and player reports for overlapping OGM safes. A nearby safe can be on a different floor.
SAFE_NOTES = json.loads((ROOT / "tools/safe_notes.json").read_text(encoding="utf-8"))
MARKER_HINTS = json.loads((ROOT / "tools/marker_hints.json").read_text(encoding="utf-8"))
DOOR_NAMES = {
    "door_ac27a12965155bd9": "Lab Fees back room",
    "door_b64bddf4d4646d19": "Black Eagle warehouse office",
    "door_1aa9fac249fb8c7f": "Cigar Import",
    "door_00a91b1fc3840bf9": "Cigar Import",
}

# GTAVIMap layer key -> our checklist category (None = not part of the 100% checklist, or only some of its markers are).
CATEGORY = {
    "native_cocaine_flamingos": "flamingos",
    "native_underwater_discoveries": "underwater",
    "native_kenton_relics": "kenton",
    "native_kentons_treasures": "kenton",
    "native_unique_playlists": "playlists",
    "native_meditations": "meditation",
    "native_style_magazines": "styles",
    "native_tattoo_magazines": "styles",
    "native_luxury_watches": "styles",
    "native_reading_collectibles": "mags",
    "native_stunt_jumps": "stunts",
    "native_knife_flights": "stunts",
    "native_under_bridges": "stunts",
    "native_base_jumps": "stunts",
    "challenge_helipads": "challenges",
    "challenge_skyscrapers": "challenges",
    "native_world_basketball_hoops": "hoops",
    "native_world_pool_tables": "pool",
    "top_fun_drones": "drones",
    "racing_challenges": "racegold",
    "animal_crackers": "races",
    "hit_n_run_vc": "races",
    "racing_introductions": "races",
    "native_book_swaps": "mags",
    "criminals": "gangops",
    "native_region_banks": "bankjobs",
    "big_banks": "vaults",
    "native_region_payday_loans": "payday",
    "native_low_end_jewelry_stores": "smash",
    "native_high_end_jewelry_stores": "smash",
    "native_jewelry_stores_unclassified": "smash",
    "native_region_convenience_stores": "stickups",
    "native_region_liquor_stores": "stickups",
    "native_region_shooting_ranges": "shooting",
    "native_minigolf_venues": "minigolf",
    "native_golf_courses": "minigolf",
}
PREFIX_CATEGORY = {
    "native_cards_": "cards",
    "native_waink_": "waink-loc",
    "native_operation_": "gangops",
    "native_racing_venue_": "races",
}


def request(url, method="GET"):
    """The host answers 503 now and then, so server errors and dropped connections get two more tries."""
    req = urllib.request.Request(url, method=method, headers={"User-Agent": "leonida100-data-sync"})
    for wait in (5, 20, None):
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                return r.headers.get("Content-Type", ""), r.read()
        except urllib.error.HTTPError as e:
            if e.code < 500 or wait is None:
                raise
        except (urllib.error.URLError, http.client.HTTPException, TimeoutError, ConnectionError):
            if wait is None:
                raise
        time.sleep(wait)


def fetch(path):
    return request(path if path.startswith("http") else SITE + path)[1]


def icon_exists(name):
    try:
        return request(SITE + f"images/icons/{name}.png", "HEAD")[0].startswith("image/")
    except urllib.error.HTTPError as e:
        if e.code == 404:
            return False
        raise


def fetch_json(path):
    return json.loads(fetch(path))


def flatten(d, prefix=""):
    for k, v in d.items():
        if isinstance(v, dict):
            yield from flatten(v, prefix + k + ".")
        else:
            yield prefix + k, v


def norm(x, y):
    return round((x - LEFT) / SIZE, 6), round((TOP - y) / SIZE, 6)


def spot(place):
    """Where a marker is on our map; nothing if it has no coordinates or lies beside the map."""
    x, y = (place.get("x"), place.get("y")) if isinstance(place, dict) else (None, None)
    if type(x) in (int, float) and type(y) in (int, float):
        x, y = norm(x, y)
        if 0 <= x <= 1 and 0 <= y <= 1:
            return x, y


def category_for(key):
    if key in CATEGORY:
        return CATEGORY[key]
    return next((c for p, c in PREFIX_CATEGORY.items() if key.startswith(p)), None)


def pretty(key):
    return re.sub(r"^native_", "", key).replace("_", " ").strip().capitalize()


def marker_hint(p):
    """Keep context-only numbers out of the marker's actual unlock code."""
    if note := MARKER_HINTS.get(p["id"]):
        p.update(desc=note["desc"], hintCodes=note["hintCodes"])


def safe_details(p, marker, text):
    key = marker["key"]
    ref = marker.get("descriptionI18nKey") or key
    spoiler = text.get(f"base.{ref}.spoiler", "")
    note = SAFE_NOTES.get(key, {})
    # Many markers have no localised name. Do not display their internal hex id.
    p["title"] = note.get("title") or text.get(f"base.{key}.name") or "Safe"
    if note.get("desc"):
        p["desc"] = note["desc"]
    if note.get("hintCodes"):
        p["hintCodes"] = note["hintCodes"]
    if match := re.match(r"Configured code: ([0-9]{4,6})\.", spoiler):
        p.update(codeStatus="fixed", code=match[1])
    elif match := re.match(r"Possible codes: ([0-9]{4,6}(?: / [0-9]{4,6})+)\.", spoiler):
        p.update(codeStatus="possible", code=match[1])
    elif ref.startswith("native_safe_code_"):
        # A locale or formatting change must not silently erase the published codes.
        sys.exit(f"Unrecognised code for {key}: {spoiler!r}")
    elif ref == "native_safe_no_code":
        p["codeStatus"] = "none"
    else:
        reports = re.findall(r"^Try ([0-9]{4,6})\.", spoiler)
        if note.get("reported"):
            reports.extend(note["reported"].split(" / "))
        if reports:
            p.update(codeStatus="reported", code=" / ".join(dict.fromkeys(reports)))
        else:
            p["codeStatus"] = "dynamic" if ref == "native_safe_runtime_code" else "unknown"


def media_urls(value):
    shots = value if isinstance(value, list) else [value] if value else []
    return [MEDIA + s for s in shots if isinstance(s, str)]


def item_links():
    """Map id -> checklist entry. The links are kept by hand in data/items ("points"), never guessed
    from titles. A marker that belongs to several entries (a shooting range) gets none."""
    owners = {}
    for f in sorted((DATA / "items").glob("*.json")):
        for it in json.loads(f.read_text(encoding="utf-8"))["items"]:
            for pid in it.get("points") or []:
                owners.setdefault(pid, []).append(it["id"])
    return owners


def guide_links():
    """Guide references keep a marker alive without sharing a checklist tick with it."""
    links = {}
    for name, field in [("knowledge", "entries"), ("speedrun", "categories")]:
        path = DATA / (name + ".json")
        if not path.exists():
            continue
        for entry in json.loads(path.read_text(encoding="utf-8"))[field]:
            pins = list(entry.get("pins") or [])
            pins.extend(stop["safe"] for stop in entry.get("stops", []) if stop.get("safe"))
            for pid in pins:
                links.setdefault(pid, []).append(entry["id"])
    reports = DATA / "glitches.json"
    if reports.exists():
        for report in json.loads(reports.read_text(encoding="utf-8"))["glitches"]:
            for pid in report["pins"]:
                links.setdefault(pid, []).append(report["id"])
    for path in [DATA / "missions.json", *sorted((DATA / "items").glob("*.json"))]:
        file = json.loads(path.read_text(encoding="utf-8"))
        for old in file.get("movedMarkers", []):
            links.setdefault(old["marker"], []).append(old["id"])
        for entry in file.get("missions", []) + file.get("items", []):
            for section in [entry, *(entry.get("parts") or [])]:
                for pid in section.get("guidePoints") or []:
                    owners = links.setdefault(pid, [])
                    if entry["id"] not in owners:
                        owners.append(entry["id"])
    return links


def previous():
    """The markers as they are in data/map/ now: id -> (index entry of the layer, marker)."""
    index = OUT / "index.json"
    if not index.exists():
        return {}
    info = {(l["file"], l["key"]): l for l in json.loads(index.read_text(encoding="utf-8"))["layers"]}
    return {p["id"]: (info[f, l["key"]], p) for f in {f for f, _ in info} for l in json.loads((DATA / f).read_text(encoding="utf-8"))["layers"]
            for p in l["points"] if "id" in p}


def kept(ids, owners):
    """An entry must not lose its place because a source dropped a marker: the last known one stays."""
    old, today = previous(), datetime.date.today().isoformat()
    # Sorted, or the file would differ every day and every app download it again.
    found = {pid: (old[pid][0], {**old[pid][1], "kept": old[pid][1].get("kept", today)}) for pid in sorted(ids) if pid in old}
    report([f"- `{pid}` ({p['title']}), used by {', '.join(owners[pid])}, is gone from its source" for pid, (_, p) in found.items() if "kept" not in old[pid][1]])
    return found


def refuse_losses(old, now):
    """A source that is broken by half must not wipe markers: stops if a layer has lost a fifth of them since the last sync.
    old: id -> (index entry of the layer, marker) as they are here, now: the ids the source has today."""
    had = collections.Counter(info["key"] for info, _ in old.values())
    lost = collections.Counter(info["key"] for pid, (info, p) in old.items() if pid not in now and "kept" not in p)
    broken = [f"{key} ({n} of {had[key]})" for key, n in lost.items() if n >= 20 and n > had[key] / 5]
    if broken:
        sys.exit(f"Refusing to sync, too many markers are gone: {', '.join(broken)}")


def report_jumps(owners, old, now):
    """An entry follows its marker. More than 500 m is no correction, so somebody should look."""
    ways = {pid: math.hypot(now[pid]["x"] - old[pid][1]["x"], now[pid]["y"] - old[pid][1]["y"]) * SIZE for pid in owners if pid in old and pid in now}
    report([f"- `{pid}` ({now[pid]['title']}), used by {', '.join(owners[pid])}, moved {way:.0f} m" for pid, way in sorted(ways.items()) if way > 500])


def report(lines):
    """For a human: into the log and, in the workflow, into an issue."""
    for line in lines:
        print("WARN", line)
    if lines and os.environ.get("SYNC_REPORT"):
        with open(os.environ["SYNC_REPORT"], "a", encoding="utf-8") as f:
            f.write("\n".join(lines) + "\n")


def follow(today, is_mine):
    """Pins of missions, missables and our own places are copies of a marker (its id is their "anchor") and move with it.
    A jump of more than 500 m means the source now uses the id for something else: the pin stays, a human looks.
    is_mine: tells the ids of this source, to notice those that are gone."""
    changed, notes = False, set()
    for name in ("missions.json", "missables.json", OWN):
        d = json.loads((DATA / name).read_text(encoding="utf-8"))
        pins = [r["location"] for r in d.get("missions", []) + d.get("missables", []) if r.get("location")] + [p for l in d.get("layers", []) for p in l["points"]]
        for pin in pins:
            anchor = pin.get("anchor") or ""
            p = today.get(anchor)
            if not p:
                if is_mine(anchor):
                    notes.add(f"- `{anchor}` is gone from its source, the pin in {name} stays")
                continue
            if (way := math.hypot(p["x"] - pin["x"], p["y"] - pin["y"]) * SIZE) > 500:
                notes.add(f"- `{anchor}` moved {way:.0f} m, the pin in {name} stays where it was")
            else:
                pin["x"], pin["y"] = p["x"], p["y"]
        changed |= write(DATA / name, d)
    report(sorted(notes))
    return changed


def main():
    text = {k: v for k, v in flatten(fetch_json("locales/en.json")) if isinstance(v, str)}

    def name(key):
        return text.get(f"base.{key}.name") or text.get(f"base.{key}") or pretty(key)

    datasets = fetch_json("data/datasets.json")["datasets"]
    tiles = fetch_json("data/tile-versions.json")
    latest = tiles["versions"][tiles["latest"]]

    owners = item_links()
    before = {pid: found for pid, found in previous().items() if not pid.startswith(FOREIGN_IDS)}
    linked = 0
    layers, seen = [], set()
    for ds in datasets:
        groups = fetch_json(ds["path"])
        if not isinstance(groups, list):
            if (OUT / f"{ds['id']}.json").exists():
                sys.exit(f"Refusing to sync: {ds['path']} is no list of layers any more")
            continue
        for g in groups:
            if not isinstance(g, dict) or not g.get("markers"):
                continue
            key = g["key"]
            points = []
            for m in g["markers"]:
                pid = f"map-{key}-{m['key']}"
                place = spot(m.get("mapAnchor") or m)
                if pid in seen or not place:
                    continue
                seen.add(pid)
                x, y = place
                p = {"id": pid, "title": name(m["key"]), "x": x, "y": y}
                desc = text.get(f"base.{m['descriptionI18nKey']}") if m.get("descriptionI18nKey") else None
                desc = TEXTS.get(pid) or desc or text.get(f"base.{m['key']}.desc") or text.get(f"base.{m['key']}.description")
                if desc:
                    p["desc"] = re.sub(r"\[\[(.+?)\]\]", r"\1", desc)  # links to other markers of the site
                if m.get("doorCode"):
                    p["code"] = str(m["doorCode"])
                    p["title"] = DOOR_NAMES.get(m["key"], p["title"])
                if key == "native_keypad_safes":
                    safe_details(p, m, text)
                marker_hint(p)
                # Only app versions before the redesign read this; newer ones use the entry's "points".
                if len(owners.get(pid, [])) == 1:
                    p["item"] = owners[pid][0]
                    linked += 1
                imgs = media_urls(m.get("screenshot"))
                if imgs:
                    p["images"] = imgs
                points.append(p)
            if points:
                layers.append({
                    "key": key,
                    "name": name(key),
                    "group": g.get("group") or "other",
                    "icon": g.get("icon"),
                    # The site tints some icons (e.g. magazine kinds) with a per-layer color.
                    "color": g["color"] if re.fullmatch(r"#[0-9a-fA-F]{6}", str(g.get("color", ""))) else None,
                    "category": category_for(key),
                    "collectible": bool(g.get("collectible")),
                    "file": f"map/{ds['id']}.json",
                    "points": points,
                })

    refuse_losses(before, seen)
    owners = guide_links() | owners
    report_jumps(owners, before, {p["id"]: p for l in layers for p in l["points"]})
    where = {(l["file"], l["key"]): l for l in layers}
    for info, p in kept([p for p in owners.keys() - seen if not p.startswith(FOREIGN_IDS)], owners).values():
        if (info["file"], info["key"]) not in where:
            where[info["file"], info["key"]] = {**{k: info[k] for k in ("key", "name", "group", "icon", "color", "category", "collectible", "file")}, "points": []}
            layers.append(where[info["file"], info["key"]])
        where[info["file"], info["key"]]["points"].append(p)

    # Wildlife: one file per species, listed only in the site's JS bundle.
    html = fetch("").decode("utf-8")
    bundle = re.search(r'src="\./(assets/index-[^"]+\.js)"', html).group(1)
    species = sorted(set(re.findall(r"data/gtavi/wildlife/([a-z0-9_]+)\.json", fetch(bundle).decode("utf-8"))))
    wildlife = OUT / "wildlife.json"
    yesterday = {l["key"]: l["points"] for l in json.loads(wildlife.read_text(encoding="utf-8"))["layers"]} if wildlife.exists() else {}
    for sp in species:
        try:
            spots = [spot({"x": px, "y": py}) for px, py, *_ in fetch_json(f"data/gtavi/wildlife/{sp}.json")["positions"]]
            pts = [{"x": s[0], "y": s[1]} for s in spots if s]
        except Exception as e:  # one broken species must not stop the daily sync, and entries need its layer
            print("WARN wildlife", sp, "as before:", e)
            pts = yesterday.get(f"wildlife_{sp}", [])
        if pts:
            layers.append({
                "key": f"wildlife_{sp}",
                "name": name(sp),
                "group": "wildlife",
                "icon": None,
                "color": None,
                "category": "animals",
                "collectible": False,
                "file": "map/wildlife.json",
                "points": pts,
            })

    total = sum(len(l["points"]) for l in layers)
    old_index, old = OUT / "index.json", {"source": "", "license": "", "layers": []}
    if old_index.exists():
        old = json.loads(old_index.read_text(encoding="utf-8"))
        old_total = sum(l["count"] for l in old["layers"] if l["file"] not in OTHERS)
        if total < old_total * 0.5:
            sys.exit(f"Refusing to sync: {total} points vs {old_total} before (source outage?)")

    files = {}
    for l in layers:
        files.setdefault(l["file"], []).append({k: v for k, v in l.items() if k != "file"})
    # Icons stay on GTAVIMap like the screenshots; keep only names that actually resolve.
    icons = {l["icon"] for l in layers if l["icon"]}
    ok = {i for i in icons if icon_exists(i)}
    print(f"icons: {len(ok)}/{len(icons)} resolve")
    index = {
        "source": "GTAVIMap by Jean Ropke",
        "iconBase": SITE + "images/icons/",
        "sourceUrl": SITE,
        "license": "Data reused under GTAVIMap's terms: \"You may reuse the data collected by GTAVIMap, subject to the rights of the game's owners.\" Map tiles and images are loaded from GTAVIMap's CDN.",
        "tiles": {"day": latest["day"], "night": latest["night"]},
        "layers": [{"key": l["key"], "name": l["name"], "group": l["group"], "groupName": name(l["group"]), "category": l["category"],
                    "icon": l["icon"] if l["icon"] in ok else None, "color": l["color"], "collectible": l["collectible"], "file": l["file"], "count": len(l["points"])} for l in layers],
    }
    own = {l["key"]: len(l["points"]) for l in json.loads((DATA / OWN).read_text(encoding="utf-8"))["layers"]}
    index["layers"] += [{**l, "count": own[l["key"]]} if l["file"] == OWN else l for l in old["layers"]
                        if l["file"] in OTHERS and (l["file"] != OWN or l["key"] in own)]
    for text in ("source", "license"):
        if old[text].startswith(index[text]):  # with the credit of the other source behind it
            index[text] = old[text]

    changed = write(OUT / "index.json", index)
    for f, ls in files.items():
        changed |= write(DATA / f, {"layers": ls})
    for stale in set(p.relative_to(DATA).as_posix() for p in OUT.glob("*.json")) - set(files) - OTHERS - {"map/index.json"}:
        (DATA / stale).unlink()
        changed = True
    changed |= follow({p["id"]: p for l in layers for p in l["points"] if "id" in p and "kept" not in p}, lambda pid: not pid.startswith(FOREIGN_IDS))

    manifest_path = DATA / "manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    listed = [f for f in manifest["files"] if not f.startswith("map/")] + ["map/index.json"] + sorted({*files, *(l["file"] for l in index["layers"])})
    if changed or listed != manifest["files"]:
        manifest["files"] = listed
        manifest["updated"] = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        write(manifest_path, manifest)
    print(f"{len(layers)} layers, {total} points ({linked} linked to checklist items), {len(files)} files, changed={changed}")


def write(path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    markers = path.parent == OUT and path.name != "index.json"  # thousands of them: no line breaks
    body = json.dumps(obj, ensure_ascii=False, indent=None if markers else 1, separators=(",", ":") if markers else None) + "\n"
    if path.exists() and path.read_text(encoding="utf-8") == body:
        return False
    path.write_text(body, encoding="utf-8", newline="\n")
    return True


def test():
    global DATA, OUT
    marker = {"key": "native_safe_test", "descriptionI18nKey": "native_safe_code_test"}
    for spoiler, status, code in [("Configured code: 0072.", "fixed", "0072"),
                                  ("Possible codes: 0123 / 4321. The active code may vary.", "possible", "0123 / 4321")]:
        p = {}
        safe_details(p, marker, {"base.native_safe_code_test.spoiler": spoiler})
        assert (p["codeStatus"], p["code"]) == (status, code)
    for ref, status in [("native_safe_no_code", "none"), ("native_safe_runtime_code", "dynamic"), ("native_safe_missing_reference", "unknown")]:
        p = {}
        safe_details(p, {**marker, "descriptionI18nKey": ref}, {})
        assert p["codeStatus"] == status and "code" not in p
    p = {}
    safe_details(p, {"key": "native_safe_test"}, {"base.native_safe_test.spoiler": "Try 0695."})
    assert (p["codeStatus"], p["code"]) == ("reported", "0695")
    with tempfile.TemporaryDirectory() as folder:
        DATA, OUT = pathlib.Path(folder), pathlib.Path(folder) / "map"
        near, far, gone = ({"id": f"map-a-{n}", "title": n, "x": 0.5, "y": 0.5} for n in ("near", "far", "gone"))
        write(OUT / "index.json", {"layers": [{"key": "a", "file": "map/a.json"}]})
        write(OUT / "a.json", {"layers": [{"key": "a", "points": [near, far, gone]}]})
        write(DATA / "missions.json", {"missions": [{"id": "m1", "location": {**near, "anchor": near["id"]}}, {"id": "m2", "location": {**far, "anchor": far["id"]}}, {"id": "m3"}]})
        write(DATA / "missables.json", {"missables": []})
        write(DATA / OWN, {"layers": [{"key": "side_quests", "points": [{**gone, "anchor": gone["id"]}]}]})
        # A report alone must protect its pin, without giving it a checklist tick.
        write(DATA / "glitches.json", {"glitches": [{"id": "glitch-test", "pins": [gone["id"]]}]})
        owners = guide_links()
        assert owners[gone["id"]] == ["glitch-test"] and gone["id"] not in item_links()
        # A pin only shown in a later part survives sync without ticking the whole side quest.
        write(DATA / "items/optional.json", {"items": [{"id": "quest", "parts": [
            {"id": "start"}, {"id": "chase", "guidePoints": [near["id"]]}]}]})
        assert guide_links()[near["id"]] == ["quest"] and near["id"] not in item_links()
        # Dropped by the source: the last known state stays, with the day it vanished; that day does not change later.
        found = kept(owners, owners)
        assert found[gone["id"]][1] == {**gone, "kept": datetime.date.today().isoformat()}
        write(OUT / "a.json", {"layers": [{"key": "a", "points": [{**gone, "kept": "2020-01-01"}]}]})
        assert kept([gone["id"], "map-a-new"], {})[gone["id"]][1]["kept"] == "2020-01-01"
        # 100 m: the pin moves along. 10 km: it stays. No marker any more: it stays.
        today = {near["id"]: {"x": 0.5 + 100 / SIZE, "y": 0.5}, far["id"]: {"x": 0.9, "y": 0.5}}
        assert follow(today, lambda pid: True) and not follow(today, lambda pid: True)
        pins = [m.get("location") for m in json.loads((DATA / "missions.json").read_text(encoding="utf-8"))["missions"]]
        assert pins[0]["x"] == today[near["id"]]["x"] and pins[1]["x"] == 0.5 and pins[2] is None
        # Half of a layer gone: stop. A few, or a small layer: go on.
        many = {f"map-b-{n}": ({"key": "b"}, {}) for n in range(100)} | {f"map-c-{n}": ({"key": "c"}, {}) for n in range(10)}
        refuse_losses(many, set(list(many)[:85]))
        try:
            refuse_losses(many, set(list(many)[:50]))
        except SystemExit as stop:
            assert "b (50 of 100)" in str(stop) and "c (" not in str(stop)
        else:
            raise AssertionError("a lost half must stop the sync")
        assert spot({"x": LEFT, "y": TOP}) == (0, 0) and spot({"x": 9000, "y": 0}) is None and spot({"x": None, "y": 0}) is None and spot("x") is None
    print("ok")


if __name__ == "__main__":
    test() if "--test" in sys.argv else main()
