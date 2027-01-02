"""Adds what GTAVIMap does not have from the Open GTA 6 Map (https://gta6.fbritoferreira.com/) to data/map/.

Licence: CC BY 4.0, "Map data from Open GTA 6 Map (fbritoferreira)". It asks for credit, a link to the
licence and a note that the data was changed; CREDIT goes into map/index.json, which the app shows.

One file is written, data/map/open-gta6-map.json, plus its layers in index.json and the file list in
manifest.json. Marker ids are "map-ogm-<id of the source>", so ticks survive a sync. A marker that an entry in
data/items lists under "points" is always kept, whatever the filters say.

Run after sync_gtavimap.py, which this script takes its helpers from:
    python tools/sync_open_gta6_map.py [locations.json]   (a local copy instead of the download)
    python tools/sync_open_gta6_map.py --test             (checks the filters, touches nothing)
"""
import contextlib
import datetime
import io
import json
import math
import os
import pathlib
import re
import sys

import sync_gtavimap as base

SITE = "https://gta6.fbritoferreira.com/"
FILE = "map/open-gta6-map.json"
SOURCE = "Open GTA 6 Map (fbritoferreira)"
CREDIT = ("Map data from Open GTA 6 Map (fbritoferreira), https://github.com/fbritoferreira/gta6, licensed under CC BY 4.0, "
          "https://creativecommons.org/licenses/by/4.0/. Changed: coordinates converted, markers that GTAVIMap has left out, texts tidied.")
# Off on purpose: most of its screenshots are 320 x 180, and the licence does not cover them. To turn this on, add the
# host to Net.hosts and the privacy text in the app and to HOSTS in check_data.py.
PHOTOS = False

# Map units (1,024 to a side, y pointing south) to the unit square of our map.
SCALE, LEFT, TOP = 1 / 768, -0.021010, -0.124998
METRES = base.SIZE
NEAR, SHIFTED = 30, 100

CONTAINER = r"(?i)\A.*\b(lock ?box|cash ?box|money box|loot box|phone box|yellow (box|case)|tool ?box|crate|mailbox|first aid box)"
# Magazines that unlock a style (GTAVIMap has them all), brochures and log books do not count as reading.
LINKED = object()  # as `only`: just the markers that entries link to
STYLE_OR_PAPER = r"(?i)\A.*(tattoo|styl|dazzle|pout|make-?up|tee'd off|brochure|log ?book)|\n.*unlock"


def layer(key, name, group, icon, color, types, *, into=None, only="", without="", have="", names="far", category=None, collectible=True):
    """into: the GTAVIMap layer these markers join, so that the app shows one layer; name and the rest are for the day
    that layer is gone. only/without: regex on "name, line break, description" of the source.
    have: regex on "group/key" of the GTAVIMap layers that hold the same kind of thing.
    names: when two markers must share a word of their names to be the same thing: "always" (weapons, books and
    cars have names of their own), "far" (only beyond 30 m) or "never" (one loot box is like the other)."""
    return locals()


# First match wins, so the special layers come before the broad ones.
LAYERS = [
    layer("target_decks", "Bret's target decks", "activities", None, "#A3B18A", ["Target deck"], category="bret"),
    # Keep an encounter-specific combination on the cashier's own marker. A nearby shop's
    # free-roam safe and a second encounter with the same title need not use that code.
    layer("store_holdups", "Store Holdup", "random_encounters", "random_encounters_blip", None, ["Random event"],
          only=r"\AStaged Robbery Cashier\n.+\b\d{4,6}\b", into="random_encounter_hold_up", collectible=False),
    layer("rare_animals", "Rare and unique animals", "activities", None, "#6A994E", ["Hunting", "Animal Spawn"],
          have="^wildlife/.*(rare|legendary)", category="animals", collectible=False),
    layer("rare_animals", "Rare and unique animals", "activities", None, "#6A994E", ["Random event"], only=LINKED, category="animals", collectible=False),
    layer("side_missions", "More starts of side quests", "missions", "random_encounters_blip", None, ["Side Mission"],
          have="/side_quests|^random_encounters/|^easter_eggs/|no_flusher", category="optional", collectible=False),
    layer("scuba_gear", "Scuba gear", "exploration", "underwater_discoveries_blip", None, ["Clothing Pickups", "Hidden package"], only=r"(?i)\A.*scuba", collectible=False),
    layer("clothing", "Clothing pickups", "exploration", "casual_street_blip", None, ["Clothing Pickups", "Clothing Souvenir"]),
    layer("parachutes", "Parachutes", "exploration", "base_jumps_blip", None, ["Parachuting", "Hidden package"], only=r"(?i)\A.*parachut", collectible=False),
    layer("weapons", "Standard weapons lying around", "exploration", "blip_ambient_weapon", None, ["Weapon pickup"], only=LINKED, category="weapons"),
    layer("other_weapons", "Other weapons, armor and tools", "exploration", "blip_ambient_weapon", None, ["Weapon pickup", "Unique Weapon", "Armor Spawn"],
          have="unique_weapons", names="always"),
    layer("magazines", "More magazines, books and comics", "exploration", "magazines_blip", None, ["Magazine", "Comics"], into="native_reading_collectibles",
          without=STYLE_OR_PAPER, have="reading_collectibles|book_swaps", names="always", category="mags"),
    layer("watches", "More luxury watches", "exploration", "luxury_watches_blip", None, ["Luxury Watch"], into="native_luxury_watches",
          have="luxury_watches", names="never", category="styles"),
    layer("meteorites", "More meteorites", "exploration", "meteorites_blip", None, ["Meteorite"], into="native_meteorites", have="native_meteorites", names="never"),
    layer("loot_boxes", "More loot boxes", "exploration", "blip_ambient_treasure_chest", None, ["Yellow Loot Box"], into="native_yellow_loot_boxes", have="yellow_", names="never"),
    layer("scoop", "More SCOOP containers", "exploration", "scoop_containers_blip", None, ["Scoop Container"], into="native_scoop_containers", have="scoop_", names="never"),
    layer("stashes", "Stashes: drugs, cash, jewelry", "robberies", "blip_location_synthetic_lab", None, ["Hidden package"], only=CONTAINER,
          have="yellow_|scoop_crates|keypad_safes"),
    layer("stashes", "Stashes: drugs, cash, jewelry", "robberies", "blip_location_synthetic_lab", None, ["Hidden package"], without=r"(?i)flamingo|\bcard\b"),
    layer("safes", "More safes", "robberies", "safes_blip", None, ["Safe"], into="native_keypad_safes", have="keypad_safes", names="never"),
    layer("waink_scans", "Other WAiNK scans", "waink_locations", "curiosities_blip", None, ["WAiNK curiosity", "WAiNK landmark", "Waink Noflusher"], have="^waink_locations/"),
    layer("arcade", "More arcade machines", "activities", "arcade_machines_blip", None, ["Arcade"], into="native_world_arcade_machines",
          have="arcade_machines", names="never", collectible=False),
    layer("vehicle_requests", "Requested vehicles, other spots", "vehicles", "randy_vehicles_blip", None, ["Vehicle request"],
          have="randy_vehicles|moses_vehicles|wyman_cars"),
    layer("standout_vehicles", "Standout vehicles", "vehicles", "standout_vehicles_blip", None, ["Standout vehicle"], into="standout_vehicles", only=r"\nSet: ",
          have="standout_vehicles|vehicle_spawns|wyman_cars|randy_vehicles|moses_vehicles|^native_vehicle_unique/", names="always"),
    layer("vehicle_spots", "Spots of rare vehicles", "vehicles", "standout_vehicles_blip", None, ["Standout vehicle", "Vehicle spawn"], only=LINKED, category="vehicles"),
    layer("easter_eggs", "More easter eggs", "easter_eggs", "easter_eggs_blip", None, ["Easter Egg"],
          have="^easter_eggs/|^waink_locations/|kirk_effigy"),
    layer("gun_stores", "More gun stores", "locations", "ammu_nations_blip", None, ["Ammu-Nation"], into="native_gun_stores", have="native_gun_stores", names="never", collectible=False),
    layer("safehouses", "Safehouses", "points_of_interest", None, "#5ED9BE", ["Safehouse"], collectible=False),
    layer("police_stations", "Police stations", "points_of_interest", None, "#5B7CFA", ["Police station"], collectible=False),
]
# Markers that entries link to but no layer above takes.
REST = layer("linked", "More places", "points_of_interest", "landmarks_blip", None, [], collectible=False)
# Markers with a mistake: 913 m from the memorial that its text names.
WRONG = {"map-ogm-strangers-012"}
# Texts in another language, and texts and names that tell the story before the player gets there.
TEXTS = {
    "map-ogm-weapon-spawn-151": "In a crate at the far end of the garden.",
    "map-ogm-clothing-pickups-003": "The hat lies in the pig pen.",
    "map-ogm-clothing-pickups-004": "In the desk of the warehouse office, once “Sunset” is done.",
    "map-ogm-easter-egg-068": "Look inside after “The Final Flush”.",
    "map-ogm-easter-egg-227": "A small memorial that only appears later in the game.",
    "map-ogm-safehouse-001": "Jason's stilt house in Key Lento, lent to him by Brian. The first safehouse, for Chapter 1.",
    "map-ogm-vehicle-spawn-180": "After the chase in “Dubious Provenance”, check Halifax’s storage unit. You can keep or sell the 1932 Hustler.",
    "map-ogm-unique-weapon-093": "Unique machine gun, missable: pick it up from the ground next to the crashed truck during the Chapter 4 mission VCIA Takedown, before you finish Jason's part of it.",
    "map-ogm-unique-weapon-098": "Unique rifle from the main mission Sunset (Chapter 4): Jason takes it from the gun locker on the houseboat, together with Raul's Heist 556.",
    "map-ogm-unique-weapon-099": "Unique rifle from the main mission Sunset (Chapter 4): Jason takes it from the gun locker on the houseboat, together with Raul's CQB 556.",
}
NAMES = {"map-ogm-clothing-pickups-003": "Hat in a pig pen", "map-ogm-easter-egg-068": "Strange Bunker", "map-ogm-easter-egg-227": "Memorial"}
COMMON_WORDS = set("the and with for box magazine book comic comics issue pistol rifle shotgun revolver sniper longarm smg assault weapon".split())


def tidy(text):
    """"Set: Retro; Aging Slamvan.; Unlocked: Chapter 3" reads as sentences."""
    text = re.sub(r"\s*\bFound by u/\S+", "", re.sub(r"\s+", " ", str(text or ""))).strip()
    return re.sub(r"[.;]*\s*;\s+(?=[A-Z'\d])", ". ", text)


def words(title):
    return set(re.findall(r"\w[\w.:&]+\w", title.lower().replace("drive shaft", "driveshaft"))) - COMMON_WORDS


def metres(a, b):
    return math.hypot(a["x"] - b["x"], a["y"] - b["y"]) * METRES


def missing(new, have, names="never"):
    """The markers of `new` that `have` lacks. The two maps disagree by 6 m at the median, but some markers
    were placed by eye: one that is up to 100 m away from a marker nobody else matches is that same one."""
    # ponytail: compares every pair, a few million; a grid if the source grows tenfold
    pairs = [[(d, i) for i, h in enumerate(have) if abs(n["y"] - h["y"]) * METRES <= SHIFTED and (d := metres(n, h)) <= SHIFTED
              and (names == "never" or names == "far" and d <= NEAR or words(n["title"]) & words(h["title"]))] for n in new]
    taken = {i for near in pairs for d, i in near if d <= NEAR}
    return [n for n, near in zip(new, pairs) if not any(d <= NEAR or i not in taken for d, i in near)]


def spread(raw):
    """Bret's decks have up to three search areas, kilometres apart, but one marker in the first: one marker each."""
    for r in raw:
        areas = r.get("areas") if isinstance(r, dict) else None
        if not areas:
            yield r
            continue
        text = str(r.get("description") or "").split(" The circles are")[0]
        for i, (x, y, radius) in enumerate(areas, 1):
            yield {**r, "id": r["id"] if i == 1 else f"{r['id']}-{i}", "x": x, "y": y,
                   "description": f"{text} Search area {i} of {len(areas)}, about {round(radius * 32, -2):.0f} m around this spot. Bret marks the exact areas once he sends the deck."}


def convert(raw):
    """The source's entries as our points; what is broken or off the map is left out."""
    out = []
    for r in spread(raw):
        if not (isinstance(r, dict) and re.fullmatch(r"[a-z0-9-]+", str(r.get("id"))) and all(type(r.get(k)) in (int, float) for k in "xy")):
            continue
        x, y = round(r["x"] * SCALE + LEFT, 6), round(r["y"] * SCALE + TOP, 6)
        if not (0 <= x <= 1 and 0 <= y <= 1) or f"map-ogm-{r['id']}" in WRONG:
            continue
        kind = str(r.get("type") or "")
        p = {"id": f"map-ogm-{r['id']}", "title": re.sub(r"^Easter Egg: ", "", tidy(r.get("name"))) or kind, "x": x, "y": y}
        p["title"] = NAMES.get(p["id"], p["title"])
        desc = TEXTS.get(p["id"]) or tidy(r.get("description"))
        if kind == "Safe":
            # Community reports, including leading zeroes. A dollar amount is never a combination.
            if match := re.search(r"(?:^|(?<=\. ))(?:Safe )?Code:? ([0-9]{4,6})(?:\. *|$)", desc, re.I):
                p.update(codeStatus="reported", code=match[1])
                desc = (desc[:match.start()] + desc[match.end():]).strip()
            elif re.search(r"\b(no code needed|no key or code was required|unlocked cash box|it is unlocked)\b", desc, re.I):
                p["codeStatus"] = "none"
            else:
                p["codeStatus"] = "unknown"
        if r.get("edition") == "ultimate" and "ltimate" not in desc:
            desc = f"{desc} Ultimate Edition only.".strip()
        if desc and desc != p["title"]:
            p["desc"] = desc
        base.marker_hint(p)
        if PHOTOS and re.fullmatch(r"screenshots/[\w.-]+", str(r.get("screenshot"))):
            p["images"] = [SITE + r["screenshot"]]
        out.append((kind, p))
    return out


def takes(rule, kind, p, linked):
    if kind not in rule["types"] or rule["only"] is LINKED:
        return kind in rule["types"] and p["id"] in linked
    text = f"{p['title']}\n{p.get('desc', '')}"
    return bool(re.search(rule["only"], text)) and not (rule["without"] and re.search(rule["without"], text))


def build(places, theirs, linked):
    """places: [(type, point)], theirs: {"group/key" of a GTAVIMap layer: points}, linked: ids that must stay."""
    layers, used = {}, set()
    for rule in LAYERS:
        mine = [p for kind, p in places if p["id"] not in used and takes(rule, kind, p, linked)]
        used |= {p["id"] for p in mine}
        have = [p for k, ps in theirs.items() if rule["have"] and re.search(rule["have"], k) for p in ps]
        new = {p["id"] for p in missing(mine, have, rule["names"])} | linked
        layers.setdefault(rule["key"], (rule, []))[1].extend(p for p in mine if p["id"] in new)
        print(f"{rule['key']:18} {len(mine):5} in the source, {sum(p['id'] in new for p in mine):4} new")
        if not mine:
            print(f"WARN no entries of {rule['types']} any more: renamed?")
    layers["linked"] = (REST, [p for _, p in places if p["id"] in linked - used])
    return [(rule, points) for rule, points in layers.values() if points]


def main(path=None):
    raw = json.loads(pathlib.Path(path).read_text(encoding="utf-8") if path else base.fetch(SITE + "data/locations.json"))
    places = convert(raw)
    if len(places) < 5000:
        sys.exit(f"Refusing to sync: only {len(places)} places (source outage or new format?)")

    owners = {p: items for p, items in (base.guide_links() | base.item_links()).items() if p.startswith("map-ogm-")}
    before, today = {pid: found for pid, found in base.previous().items() if pid.startswith("map-ogm-")}, {p["id"]: p for _, p in places}
    base.refuse_losses(before, today)
    base.report_jumps(owners, before, today)

    index = json.loads((base.OUT / "index.json").read_text(encoding="utf-8"))
    own = [l for l in index["layers"] if l["file"] == FILE]
    index["layers"] = [l for l in index["layers"] if l["file"] != FILE]
    info = {l["key"]: l for l in index["layers"]}
    theirs = {}
    for f in {l["file"] for l in index["layers"]}:
        for l in json.loads((base.DATA / f).read_text(encoding="utf-8"))["layers"]:
            if l["key"] not in info:  # a new one in own-places.json, check_data.py will say so
                continue
            group, name = info[l["key"]]["group"], info[l["key"]]["name"]
            # Animals have no title and unique vehicles are called "Vehicle 0a90..."; their layer has the name.
            points = [{**p, "title": name} for p in l["points"]] if group in ("wildlife", "native_vehicle_unique") else l["points"]
            theirs.setdefault(f"{group}/{l['key']}", []).extend(points)

    linked = set(owners)
    dropped = base.kept(linked - set(today), owners)
    layers = build(places + [("kept", p) for _, p in dropped.values()], theirs, linked)
    total = sum(len(points) for _, points in layers)

    groups = {l["group"]: l["groupName"] for l in index["layers"]}
    icons = {l["icon"] for l in index["layers"]}
    key = {r["key"]: r["into"] if r["into"] in info else f"ogm_{r['key']}" for r, _ in layers}
    if empty := [l["key"] for l in own if l["count"] >= 20 and l["key"] not in key.values()]:
        sys.exit(f"Refusing to sync: nothing left in {', '.join(empty)}. Has the source renamed a type?")
    index["layers"] += [{**info[r["into"]], "file": FILE, "count": len(points)} if r["into"] in info else
                        {"key": key[r["key"]], "name": r["name"], "group": r["group"], "groupName": groups.get(r["group"], base.pretty(r["group"])),
                         "category": r["category"], "icon": r["icon"] if r["icon"] in icons else None, "color": r["color"],
                         "collectible": r["collectible"], "file": FILE, "count": len(points)} for r, points in layers]
    if SOURCE not in index["source"]:
        index["source"] += f" and {SOURCE}"
    if CREDIT not in index["license"]:
        index["license"] += f" {CREDIT}"

    changed = base.write(base.DATA / FILE, {"source": SITE, "license": CREDIT, "layers": [{"key": key[r["key"]], "points": points} for r, points in layers]})
    changed |= base.write(base.OUT / "index.json", index)
    changed |= base.follow(today, lambda pid: pid.startswith("map-ogm-"))
    manifest = json.loads((base.DATA / "manifest.json").read_text(encoding="utf-8"))
    maps = {f for f in manifest["files"] if f.startswith("map/")} - {"map/index.json"} | {FILE}
    listed = [f for f in manifest["files"] if not f.startswith("map/")] + ["map/index.json"] + sorted(maps)
    if changed or listed != manifest["files"]:
        manifest["files"] = listed
        manifest["updated"] = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        base.write(base.DATA / "manifest.json", manifest)
    print(f"{len(layers)} layers, {total} points, changed={changed}")
    # The report scanner needs the original IDs even for markers merged into another layer.
    if cache := os.environ.get("OPEN_GTA_LOCATIONS"):
        pathlib.Path(cache).write_text(json.dumps(raw, ensure_ascii=False), encoding="utf-8")


def test():
    def at(title, m, id="map-ogm-a-1"):
        return {"id": id, "title": title, "x": 0.5 + m / METRES, "y": 0.5}
    # 20 m away: the same. 60 m from a marker nobody matches: the same, placed by eye. 60 m from a matched one: new.
    assert missing([at("A", 20)], [at("B", 0)]) == [] and missing([at("A", 60)], [at("B", 0)]) == []
    assert [p["title"] for p in missing([at("A", 5), at("C", 60)], [at("B", 0)])] == ["C"]
    assert len(missing([at("A", 101)], [at("B", 0)])) == 1
    # A hammer next to a unique pistol is not that pistol.
    assert len(missing([at("Hammer", 3)], [at("Dumpster K17 MCD", 0)], names="always")) == 1
    assert missing([at("EJ's K17", 42)], [at("EJ's K17", 0)], names="always") == []
    assert tidy("Set: Retro; Aging van.; Unlocked: Chapter 3") == "Set: Retro. Aging van. Unlocked: Chapter 3"
    assert tidy("A rare spawn. Found by u/Some-body123") == "A rare spawn."
    raw = {"id": "safe-1", "type": "Safe", "name": "Safe", "x": 512, "y": 480}
    (kind, p), = convert([raw, {**raw, "id": "../x"}, {**raw, "x": None}, {**raw, "x": 5}, "?"])
    assert (kind, p["id"], p["x"], p["y"]) == ("Safe", "map-ogm-safe-1", 0.645657, 0.500002) and "images" not in p
    (_, p), = convert([{**raw, "description": "Code: 0347. Holds $1000."}])
    assert (p["codeStatus"], p["code"], p["desc"]) == ("reported", "0347", "Holds $1000.")
    for desc, status in [("Holds $1000.", "unknown"), ("No code needed.", "none")]:
        (_, p), = convert([{**raw, "description": desc}])
        assert p["codeStatus"] == status and "code" not in p
    (_, p), = convert([{**raw, "id": "easter-egg-227", "name": "Easter Egg: Who died", "description": "How"}])
    assert (p["title"], p["desc"]) == (NAMES[p["id"]], TEXTS[p["id"]])
    event = {**raw, "type": "Random event", "name": "Staged Robbery Cashier"}
    pair = convert([{**event, "id": "random-event-846"}, {**event, "id": "random-event-1159"}])
    with contextlib.redirect_stdout(io.StringIO()):
        (rule, [cashier]), = build(pair, {}, set())
    assert rule["into"] == "random_encounter_hold_up" and cashier["id"] == "map-ogm-random-event-846"
    assert cashier["hintCodes"] == ["6943"] and "code" not in cashier
    deck = convert([{**raw, "id": "deck", "description": "Two deer.", "areas": [[512, 480, 12], [600, 480, 12]]}])
    assert [p["id"] for _, p in deck] == ["map-ogm-deck", "map-ogm-deck-2"] and "area 2 of 2, about 400 m" in deck[1][1]["desc"]
    # A linked marker stays although GTAVIMap has it, also if no layer takes its type.
    near, other = ("Safe", at("Safe", 1, "map-ogm-safe-1")), ("Helipad", at("Pad", 9, "map-ogm-helipad-1"))
    with contextlib.redirect_stdout(io.StringIO()):
        car, plain = ("Standout vehicle", at("Rare car", 5, "map-ogm-vehicle-spawn-1")), ("Standout vehicle", at("Car", 7, "map-ogm-vehicle-spawn-2"))
        built = build([near, other, car, plain], {"robberies/native_keypad_safes": [at("S", 0)]}, {near[1]["id"], other[1]["id"], car[1]["id"]})
    assert [(r["key"], len(ps)) for r, ps in built] == [("safes", 1), ("vehicle_spots", 1), ("linked", 1)]
    # Halifax's car has a vehicle-spawn id but is a Standout vehicle without a set.
    # Only the guide-linked car belongs in vehicle_spots, not every Hustler.
    hustler = {**raw, "type": "Standout vehicle", "name": "Vapid Hustler", "x": 421, "y": 380.3125}
    pair = convert([{**hustler, "id": "vehicle-spawn-180"}, {**hustler, "id": "vehicle-spawn-999"}])
    with contextlib.redirect_stdout(io.StringIO()):
        (rule, [car]), = build(pair, {}, {"map-ogm-vehicle-spawn-180"})
    assert rule["key"] == "vehicle_spots" and car["id"] == "map-ogm-vehicle-spawn-180"
    assert (car["x"], car["y"], car["desc"]) == (0.527167, 0.370201, TEXTS[car["id"]])
    print("ok")


if __name__ == "__main__":
    if "--test" in sys.argv:
        test()
    else:
        main(*sys.argv[1:2])
