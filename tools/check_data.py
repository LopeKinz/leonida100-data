"""Validate data/ before it reaches the app. Run: python tools/check_data.py
Exit code 1 on errors (CI blocks the push); warnings are only printed."""
import collections, datetime, json, math, pathlib, re, sys
from urllib.parse import urlparse
import check_guides

DATA = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else pathlib.Path(__file__).resolve().parent.parent / "data")
errors, warnings, ids = [], [], {}
err = errors.append

# The app loads tiles, symbols and photos from these hosts only (Net.hosts in the app).
HOSTS = {"raw.githubusercontent.com", "jeanropke.github.io", "map-tiles.b-cdn.net"}

# What the app decodes (Model/Content.swift): "?" = may be missing or null, "*" = list. One wrong
# type makes the app reject the whole download, so every field it reads is listed here.
SCHEMA = {
    "Group": "id:str name:str",
    "Category": "id:str group:str name:str summary:str? icon:str? required:int total:int? unit:str weight:int mandatory:bool hours:num "
                "unlockChapter:int? unlockedBy:str? unlockNote:str trigger:str? beforeContinuing:str? howItWorks:str? tools:str? tracking:str? tip:str "
                "video:str? notes:str? sources:str* countsTowards:str*?",
    "Fence": "id:str title:str region:str? location:str? chapter:int? tip:str sources:str*",
    "Checklist": "groups:Group* quickTips:str* categories:Category* fences:Fence* fencingHowItWorks:str",
    "Item": "id:str title:str group:str? kind:str? region:str? location:str? chapter:int? chapterNote:str? trigger:str? goal:str? reward:str? "
            "price:str? tip:str? character:str? status:str? video:str? sources:str* amount:int? unlockedBy:str? availableUntil:str? after:str? alsoAfter:str*? afterEvent:str? timing:str? requiresDiscovery:bool? "
            "points:str*? layers:str*? guidePoints:str*? guideCodes:str*? trivia:str*? parts:MissionPart*?",
    "MovedMarker": "id:str marker:str",
    "Items": "category:str items:Item* movedMarkers:MovedMarker*?",
    "Spot": "x:num y:num label:str anchor:str?",
    "Chapter": "number:int name:str pointOfNoReturn:str? freeRoamReturnsAfter:str? note:str? place:Spot? route:xy*?",
    "Chapters": "chapters:Chapter* regionNote:str characterNotes:str",
    "FinishReminder": "hint:str pin:str?",
    "MissionPath": "id:str title:str wait:str? trigger:str?",
    "MissionPart": "id:str title:str trigger:str wait:str? character:str? requires:str*? question:str? paths:MissionPath*? guidePoints:str*? trivia:str*? usesMissionStart:bool? waitingActivity:str?",
    "AfterPart": "mission:str part:str",
    "Mission": "number:int id:str name:str chapter:int character:str region:str area:str? giver:str? trigger:str triggerType:str? wait:str? finishReminders:FinishReminder*? "
               "needs:str? description:str? rewards:str*? unlocks:str*? missables:str*? loses:str*? keeps:str*? guidePoints:str*? guideCodes:str*? trivia:str*? location:Spot? requires:str*? sources:str* "
               "parts:MissionPart*? continuation:str? afterPart:AfterPart?",
    "CodeReport": "id:str name:str codes:str* note:str sources:str*",
    "GlitchText": "title:str summary:str steps:str? remedy:str?",
    "Glitch": "id:str kind:str status:str risk:str targets:str* pins:str* sources:str* sourceIDs:str*? topics:str*? chapter:int? afterMission:str? "
              "origin:str? version:str? reportedOn:str? en:GlitchText de:GlitchText",
    "Glitches": "glitches:Glitch*",
    "Handbook": "checked:str entries:Article*",
    "Article": "id:str group:str de:ArticleText en:ArticleText sources:str* chapter:int? spoiler:bool? keywords:str*? missions:str*? pins:str*? items:str*? categories:str*? strategy:str?",
    "ArticleText": "title:str summary:str steps:str* note:str?",
    "RunCatalog": "checked:str categories:RunCategory* cues:RunCue*?",
    "RunCue": "modes:str* mission:str de:str en:str sources:str*",
    "RunCategory": "id:str category:str source:str de:RunText en:RunText start:str? finish:str? routeSource:str? missions:str*? reference:Reference? "
                   "startsAt:str? endsAt:str? stops:Operation*? pins:str*? article:str? itinerary:str*?",
    "Operation": "pin:str item:str safe:str? bonus:bool? doors:str*?",
    "RunText": "title:str start:str finish:str notes:str",
    "Reference": "date:str seconds:num source:str checked:str accessible:bool?",
    "Missions": "missions:Mission* countNote:str codeReports:CodeReport*?",
    "Missable": "id:str title:str chapter:int? character:str? deadline:str before:str? missionPickup:str? alsoBefore:str*? unlockedBy:str? resolvedBy:str? trigger:str? consequence:str blocks100:bool? "
                "trophyRisk:str? status:str note:str? location:Spot? quests:str*? sources:str*",
    "Missables": "missables:Missable*",
    "Step": "title:str text:str hours:str?",
    "AutoEarn": "missions:str*? category:str? count:int? distinctGroups:int? rule:str?",
    "Trophy": "id:str name:str grade:str gamerscore:int description:str hidden:bool howToGet:str chapter:int? chapterNote:str? missable:bool? "
              "missableReason:str? tips:str? comesWith100:bool? autoEarn:AutoEarn? sources:str*",
    "Trophies": "trophies:Trophy* steps:Step* notes:str",
    "System": "name:str summary:str? raises:str*? lowers:str*? howItChanges:str effects:str sources:str*",
    "Level": "level:int name:str note:str?",
    "Option": "choice:str immediate:str longTerm:str effects:str*? best:bool?",
    "Decision": "mission:str missionId:str? title:str? chapter:int options:Option* sources:str*",
    "Ending": "name:str outcome:str? requirements:str trophies:str sources:str*",
    "BestEnding": "jason:str lucia:str relationship:str mendez:str bridge:str savings:int deadline:str note:str sources:str*",
    "Node": "id:str label:str kind:str mission:str?",
    "Edge": "from:str to:str label:str?",
    "Flowchart": "chapter:int nodes:Node* edges:Edge*",
    "Choices": "systems:System* relationshipLevels:Level* criminalProfiles:str* profileNote:str decisions:Decision* endings:Ending* "
               "endingsNote:str bestEnding:BestEnding flowcharts:Flowchart*",
    "Place": "name:str x:num y:num kind:str zoom:num",
    "Places": "places:Place*",
    "Tiles": "day:str night:str",
    "Layer": "key:str name:str group:str groupName:str icon:str? color:str? category:str? collectible:bool file:str count:int",
    "MapIndex": "source:str sourceUrl:str license:str iconBase:str? tiles:Tiles layers:Layer*",
    "Point": "id:str? title:str? x:num y:num desc:str? code:str? codeStatus:str? hintCodes:str*? images:str*? anchor:str? kept:str?",
    "PointLayer": "key:str points:Point*",
    "MapFile": "layers:PointLayer*",
    "Manifest": "schemaVersion:int updated:str files:str*",
}
SCHEMA = {t: [re.fullmatch(r"(\w+):(\w+)(\*?)(\??)", f).groups() for f in fields.split()] for t, fields in SCHEMA.items()}


def is_type(v, kind):
    number = isinstance(v, (int, float)) and not isinstance(v, bool)
    if kind == "str": return isinstance(v, str)
    if kind == "bool": return isinstance(v, bool)
    if kind == "int": return number and isinstance(v, int)
    if kind == "num": return number
    return isinstance(v, list) and len(v) == 2 and all(is_type(n, "num") for n in v)  # xy


def check_shape(obj, kind, where):
    if kind not in SCHEMA:
        if not is_type(obj, kind): err(f"{where}: must be {kind}, got {str(obj)[:60]!r}")
        elif kind == "str" and not obj.strip() and not where.endswith((".immediate", ".longTerm")): err(f"{where}: empty text")
        return
    if not isinstance(obj, dict): return err(f"{where}: must be an object")
    for name, sub, many, optional in SCHEMA[kind]:
        v = obj.get(name)
        if v is None:
            if not optional: err(f"{where}: missing '{name}'")
        elif many and not isinstance(v, list): err(f"{where}.{name}: must be a list")
        elif many:
            for i, e in enumerate(v):
                check_shape(e, sub, f"{where}.{name}[{(e.get('id') or i) if isinstance(e, dict) else i}]")
        else: check_shape(v, sub, f"{where}.{name}")


def load(rel, kind):
    try:
        d = json.loads((DATA / rel).read_text(encoding="utf-8"))
    except Exception as e:
        return err(f"{rel}: cannot read ({e})")
    check_shape(d, kind, rel)
    return d


def finish():
    for w in warnings[:40]: print("WARN", w)
    if len(warnings) > 40: print(f"WARN ... {len(warnings) - 40} more")
    for e in errors[:200]: print("ERROR", e)
    print(f"{len(errors)} errors, {len(warnings)} warnings, {len(ids)} ids")
    sys.exit(1 if errors else 0)


# ---- Files and field types. Everything after this block may rely on them.
manifest = load("manifest.json", "Manifest")
if errors: finish()
listed = set(manifest["files"])
on_disk = {p.relative_to(DATA).as_posix() for p in DATA.rglob("*.json")} - {"manifest.json"}
for f in sorted(on_disk - listed): err(f"{f}: exists but is not listed in manifest.json")
for f in sorted(listed - on_disk): err(f"manifest.json lists missing file {f}")
for f in sorted(listed):
    if not re.fullmatch(r"[A-Za-z0-9_\-./]+\.json", f) or ".." in f or f.startswith("/"): err(f"manifest.json: unsafe file name {f}")
if len(manifest["files"]) != len(listed): err("manifest.json: a file is listed twice")
if len(listed) > 400: err("manifest.json: the app accepts at most 400 files")

KINDS = {"checklist.json": "Checklist", "chapters.json": "Chapters", "missions.json": "Missions", "missables.json": "Missables", "glitches.json": "Glitches",
         "trophies.json": "Trophies", "choices.json": "Choices", "places.json": "Places", "map/index.json": "MapIndex",
         "knowledge.json": "Handbook", "speedrun.json": "RunCatalog"}
for f in sorted(KINDS.keys() - listed): err(f"manifest.json: {f} is missing")
files = {}
translations = {}
for f in sorted(listed & on_disk):
    if f == "i18n/de.json":
        try:
            translations = json.loads((DATA / f).read_text(encoding="utf-8"))
            if not isinstance(translations, dict) or not translations or not all(
                    k.strip() and isinstance(v, str) and v.strip() for k, v in translations.items()):
                err(f"{f}: expected a dictionary of English text to German text")
        except (ValueError, OSError) as exc:
            err(f"{f}: {exc}")
        continue
    kind = KINDS.get(f) or ("Items" if f.startswith("items/") else "MapFile" if f.startswith("map/") else None)
    if kind: files[f] = load(f, kind)
    else: err(f"{f}: the app does not know this file")
if errors: finish()

checklist, choices, index = files["checklist.json"], files["choices.json"], files["map/index.json"]
cats, missions, chapters = checklist["categories"], files["missions.json"]["missions"], files["chapters.json"]["chapters"]
missables, trophies = files["missables.json"]["missables"], files["trophies.json"]["trophies"]
item_files = {f: d for f, d in files.items() if f.startswith("items/")}
map_files = {f: d for f, d in files.items() if f.startswith("map/") and f != "map/index.json"}

# Keep proper names as explicit identity entries. Missing keys silently fall back to English on iOS.
for rows, field in [(missions, "name"), (chapters, "name"), (trophies, "name"), (cats, "name"),
                    (missables, "title"), (item_files["items/optional.json"]["items"], "title"),
                    (item_files["items/challenges.json"]["items"], "title")]:
    for row in rows:
        if row[field] not in translations:
            err(f"i18n/de.json: missing title {row[field]!r}")
# Cover descriptions as well as titles, including compound locations and numbered activities.
for row in [*missions, *(item for group in item_files.values() for item in group["items"])]:
    for field in ("title", "region", "trigger", "timing", "guideCodes", "trivia", "missables", "goal",
                  "description", "reward", "rewards", "wait", "needs", "unlocks", "loses", "keeps",
                  "group", "kind", "location", "tip", "chapterNote"):
        value = row.get(field)
        if not value: continue
        if isinstance(value, dict): value = value["label"]
        for line in value if isinstance(value, list) else [value]:
            if line not in translations:
                err(f"i18n/de.json: missing {row['id']}.{field}: {line!r}")

# ---- Ids: one namespace, because ticks are stored by id.
def unique(i, where):
    if i in ids: err(f"{where}: duplicate id '{i}' (also in {ids[i]})")
    ids[i] = where

for where, rows in [("checklist.json", cats), ("missions.json", missions), ("missables.json", missables), ("trophies.json", trophies),
                    *((f, d["items"]) for f, d in item_files.items())]:
    for row in rows: unique(row["id"], where)
points = {}
for report in files["missions.json"].get("codeReports", []):
    unique(report["id"], "missions.json: codeReports")
    if not report["sources"] or report["name"] not in translations or report["note"] not in translations:
        err(f"{report['id']}: a report needs sources and German text")
    if not report["codes"] or not all(re.fullmatch(r"[0-9]{4,6}", code) for code in report["codes"]):
        err(f"{report['id']}: invalid code report")
for f, d in map_files.items():
    for layer in d["layers"]:
        for p in layer["points"]:
            if not (0 <= p["x"] <= 1 and 0 <= p["y"] <= 1): err(f"{f}: point outside the map {p}")
            for clue in p.get("hintCodes") or []:
                body = p.get("desc", "")
                # Puzzle clues include the eight-digit HQ PIN and a seven-digit player report.
                # Combinations on actual safes and safe reports stay at four to six digits.
                if not re.fullmatch(r"[0-9]{4,8}", clue) or any(
                        clue not in re.findall(r"[0-9]+", text) for text in (body, translations.get(body, ""))):
                    err(f"{f}: {clue} must be present in both descriptions of {p.get('id')}")
            if layer["key"] in ("native_keypad_safes", "ogm_safes"):
                status, code = p.get("codeStatus"), p.get("code")
                if status in ("fixed", "possible", "reported"):
                    codes = (code or "").split(" / ")
                    if (not all(re.fullmatch(r"[0-9]{4,6}", c) for c in codes) or len(set(codes)) != len(codes)
                            or status == "fixed" and len(codes) != 1 or status == "possible" and len(codes) < 2):
                        err(f"{f}: invalid {status} safe code: {p}")
                elif status not in ("none", "dynamic", "unknown") or code is not None:
                    err(f"{f}: invalid safe code status: {p}")
            if p.get("id"):
                if not p["id"].startswith("map-"): err(f"{f}: map id must start with 'map-': {p['id']}")
                unique(p["id"], f)
                points[p["id"]] = p
for name, rows, key in [("checklist.json fences", checklist["fences"], "id"), ("checklist.json groups", checklist["groups"], "id"),
                        ("chapters.json", chapters, "number"), ("missions.json numbers", missions, "number"), ("choices.json endings", choices["endings"], "name"),
                        ("choices.json systems", choices["systems"], "name"), ("choices.json levels", choices["relationshipLevels"], "level"),
                        ("choices.json flowcharts", choices["flowcharts"], "chapter"), ("trophies.json steps", files["trophies.json"]["steps"], "title"),
                        ("places.json", files["places.json"]["places"], "name")]:
    for v, n in collections.Counter(r[key] for r in rows).items():
        if n > 1: err(f"{name}: '{v}' appears {n} times")

cat_ids, mission_by_id = {c["id"] for c in cats}, {m["id"]: m for m in missions}
items = {i["id"]: i for d in item_files.values() for i in d["items"]}
layer_keys = {l["key"] for l in index["layers"]}

# ---- Rules shared by several files
def known(value, pool, where):
    if value is not None and value not in pool: err(f"{where}: unknown '{value}'")

def chapter_ok(v, where):
    if v is not None and not 0 <= v <= 5: err(f"{where}: chapter must be null or 0-5")

def link_ok(url, where, hosts=None):
    u = urlparse(url)
    if u.scheme != "https" or not u.netloc or re.search(r"\s", url): err(f"{where}: not an https link: {url!r}")
    elif hosts and u.netloc not in hosts: err(f"{where}: the app does not load anything from {u.netloc}")


check_guides.validate(files, mission_by_id, items, cat_ids, points, unique, err)

# Reports never introduce checklist ids or new progress requirements.
targets = cat_ids | mission_by_id.keys() | items.keys() | {r["id"] for r in missables + trophies + checklist["fences"]}
glitches = files["glitches.json"]["glitches"]
if not glitches: err("glitches.json: refusing to publish an empty feed")
for note in glitches:
    w = "glitches.json:" + note["id"]
    unique(note["id"], w)
    if not re.fullmatch(r"glitch-[a-z0-9-]+", note["id"]): err(f"{w}: invalid id")
    known(note["kind"], {"bug", "trick", "oddity"}, w)
    known(note["risk"], {"low", "progress", "loss", "missable"}, w)
    known(note["status"], {"reported", "disputed", "documented", "patched"}, w)
    known(note.get("origin"), {"map", "guide", "support"}, w)
    known(note.get("afterMission"), mission_by_id, w)
    chapter_ok(note.get("chapter"), w)
    for field in ("pins", "targets", "sources", "sourceIDs", "topics"):
        values = note.get(field) or []
        if len(values) != len(set(values)): err(f"{w}: duplicate {field}")
    for key in note.get("topics") or []: known(key, {"loot", "vehicles", "equipment"}, w)
    for key in note["targets"]: known(key, targets, w)
    for key in note["pins"]: known(key, points, w)
    if not note["sources"]: err(f"{w}: missing source")
    for source in note["sources"]: link_ok(source, w)
    if note.get("version") and not re.fullmatch(r"[0-9]+(?:\.[0-9]+){1,3}", note["version"]):
        err(f"{w}: expected numeric game version")
    if note.get("reportedOn"):
        try:
            if datetime.date.fromisoformat(note["reportedOn"]).isoformat() != note["reportedOn"]: raise ValueError()
        except ValueError: err(f"{w}: expected YYYY-MM-DD")
    official = any(urlparse(s).netloc == "support.rockstargames.com" for s in note["sources"])
    if note["status"] == "patched" and (not official or not note.get("reportedOn") or note["en"].get("steps")):
        err(f"{w}: patch notes need a date and Rockstar source and cannot advertise steps")
    if note.get("origin") == "support" and note["status"] != "patched": err(f"{w}: invalid official fix")
    if note.get("origin") in {"map", "guide"} and note["status"] not in {"reported", "disputed"}:
        err(f"{w}: automatic community imports are unconfirmed")
    if note.get("origin") == "map" and not (note["pins"] and note.get("sourceIDs")):
        err(f"{w}: map reports need an exact point and source id")
    if note["en"].keys() != note["de"].keys() or note["en"]["summary"] == note["de"]["summary"]:
        err(f"{w}: incomplete translation")
    if note["status"] != "patched" and note["risk"] != "low" and not (note["en"].get("remedy") or note["en"].get("steps")):
        err(f"{w}: add a precaution or a way back")

def inside(x, y, where):
    if not (0 <= x <= 1 and 0 <= y <= 1): err(f"{where}: outside the map")

def pin_ok(pin, where):
    """Pins are copied from a marker of a map source, never invented; the daily sync moves them along with it."""
    anchor = pin.get("anchor") or ""
    marker = points.get(anchor)
    if not re.fullmatch(r"map-[\w.-]+", anchor): err(f"{where}: needs 'anchor', the id of the marker it was copied from")
    # No error, or a marker that jumps at its source would stop the daily sync (which keeps the pin and opens an issue).
    elif marker and math.hypot(pin["x"] - marker["x"], pin["y"] - marker["y"]) > 0.0204: warnings.append(f"{where}: more than 500 m from its marker {anchor}")
    elif not marker and not anchor.startswith("map-ogm-"): warnings.append(f"{where}: its marker {anchor} is gone from the map")

STATUS = {"confirmed", "disputed", "unverified"}
def common(row, where):
    for u in row["sources"]: link_ok(u, f"{where}.sources")
    if row.get("video"): link_ok(row["video"], f"{where}.video")
    chapter_ok(row.get("chapter"), where)
    known(row.get("status"), STATUS, f"{where}.status")
    if isinstance(row.get("location"), dict): pin_ok(row["location"], f"{where}.location")

# ---- Checklist and entries
if len(cats) != 35: err(f"checklist.json: expected 35 categories, got {len(cats)}")
if sum(c["weight"] for c in cats) != 100: err("checklist.json: weights must add up to 100")
if not {"story", "optional"} <= cat_ids: err("checklist.json: the app needs the categories 'story' and 'optional'")
icons = {l.get("icon") for l in index["layers"]}
for c in cats:
    w = f"checklist.json:{c['id']}"
    common(c, w)
    chapter_ok(c.get("unlockChapter"), w)
    known(c.get("unlockedBy"), mission_by_id, f"{w}.unlockedBy")
    known(c["group"], {g["id"] for g in checklist["groups"]}, f"{w}.group")
    known(c["unit"], {"count", "usd"}, f"{w}.unit")
    known(c.get("icon"), icons, f"{w}.icon")
    for t in c.get("countsTowards") or []: known(t, cat_ids - {c["id"]}, f"{w}.countsTowards")
    if c["required"] < 1 or c["weight"] < 0 or c["hours"] < 0: err(f"{w}: required, weight and hours must be positive")
    if c.get("total") is not None and c["total"] < c["required"]: err(f"{w}: total < required")
    if c["mandatory"] and c.get("total") != c["required"]: err(f"{w}: mandatory but total != required")
for f in checklist["fences"]: common(f, f"checklist.json:{f['id']}")

listed_amount = collections.Counter()
linked = {p for d in item_files.values() for i in d["items"] for p in i.get("points") or []}
reserved_pins = linked | {m["missionPickup"] for m in missables if m.get("missionPickup")}
sets = {key for item in items.values() for key in item.get("layers") or []}
reserved_pins.update(p["id"] for d in map_files.values() for layer in d["layers"] if layer["key"] in sets
                     for p in layer["points"] if p.get("id"))
for entry in [*missions, *items.values()]:
    pins = entry.get("guidePoints") or []
    for pin in pins: known(pin, points, f"{entry['id']}.guidePoints")
    if len(set(pins)) != len(pins): err(f"{entry['id']}: duplicate guide point")
    linked.update(pins)
    for code in entry.get("guideCodes") or []:
        # Keep leading zeroes, alternatives and mission-only numbers intact.
        if re.findall(r"\d+", code) != re.findall(r"\d+", translations.get(code, code)):
            err(f"{entry['id']}: German translation changed the digits in {code}")
for f, d in item_files.items():
    known(d["category"], cat_ids, f"{f}: category")
    if f != f"items/{d['category']}.json": err(f"{f}: file name and category differ")
    own = {i["id"] for i in d["items"]} | {i["id"] for i in item_files["items/optional.json"]["items"]}
    for i in d["items"]:
        w = f"{f}:{i['id']}"
        common(i, w)
        known(i.get("unlockedBy"), mission_by_id, f"{w}.unlockedBy")
        known(i.get("availableUntil"), mission_by_id, f"{w}.availableUntil")
        if i.get("afterEvent"):
            known(i["afterEvent"], {event["id"] for event in missables if not event.get("quests")}, f"{w}.afterEvent")
        deps = ([i["after"]] if i.get("after") else []) + (i.get("alsoAfter") or [])
        for req in deps: known(req, own - {i["id"]}, f"{w}.after")
        if len(set(deps)) < len(deps): err(f"{w}: repeated prerequisite")
        if i.get("timing") and i["timing"] not in translations: err(f"{w}.timing: missing translation")
        if i.get("requiresDiscovery") and i.get("chapter") is not None: err(f"{w}: discovery-only with a fixed chapter")
        for p in i.get("points") or []: known(p, points, f"{w}.points")
        for l in i.get("layers") or []: known(l, layer_keys, f"{w}.layers")
        if len(set(i.get("points") or [])) != len(i.get("points") or []): err(f"{w}: a point is listed twice")
        amount = 1 if i.get("amount") is None else i["amount"]
        if amount < 0: err(f"{w}: amount must not be negative")
        listed_amount[d["category"]] += amount
    for old in d.get("movedMarkers") or []:
        unique(old["id"], f)
        known(old["marker"], points, f"{f}.movedMarkers")
        if old["marker"] in points and points[old["marker"]].get("item"):
            err(f"{f}: retired marker still linked to an item")
        if any(old["marker"] in (i.get("points") or []) for i in items.values()):
            err(f"{f}: retired marker still owned by an item")
# Parallel branches must converge without cycles, even if a loop uses only alsoAfter edges.
deps = {i["id"]: set(([i["after"]] if i.get("after") else []) + (i.get("alsoAfter") or [])) for i in items.values()}
complete = set()
while ready := [i for i, reqs in deps.items() if i not in complete and complete.issuperset(reqs)]: complete.update(ready)
for i in deps.keys() - complete: err(f"item {i}: prerequisites can never be met")
for c in cats:
    if c.get("total") and listed_amount[c["id"]] > c["total"]:
        warnings.append(f"items/{c['id']}.json: entries add up to {listed_amount[c['id']]}, but only {c['total']} exist (amount 0 = does not count)")

# ---- Chapters and story
if [c["number"] for c in chapters] != list(range(6)): err("chapters.json: expected chapters 0 to 5 in order")
for c in chapters:
    w = f"chapters.json:{c['number']}"
    if not c.get("place"): err(f"{w}: place is missing")
    else: inside(c["place"]["x"], c["place"]["y"], f"{w}.place")
    if c["number"] < 5 and len(c.get("route") or []) < 2: err(f"{w}: route to the next chapter is missing")
    for x, y in c.get("route") or []: inside(x, y, f"{w}.route")
    gate = next((m for m in missions if m["chapter"] == c["number"] and m["name"] == c.get("pointOfNoReturn")), None)
    if c.get("pointOfNoReturn") and not gate:
        err(f"{w}: pointOfNoReturn is not a mission of this chapter")
    if c.get("freeRoamReturnsAfter"):
        resume = mission_by_id.get(c["freeRoamReturnsAfter"])
        if not gate or not resume or resume["number"] <= gate["number"]:
            err(f"{w}: freeRoamReturnsAfter must name a mission after the point of no return")

if sorted(m["number"] for m in missions) != list(range(1, 92)): err("missions.json: expected missions 1 to 91")
missions.sort(key=lambda m: m["number"])
if [m["chapter"] for m in missions] != sorted(m["chapter"] for m in missions): err("missions.json: chapters must go up with the mission number")
CHARACTERS = {"Jason", "Lucia", "Jason & Lucia"}
for m in missions:
    w = f"missions.json:{m['id']}"
    common(m, w)
    if "hintKeys" in m:
        keys = m["hintKeys"]
        rows = m.get("missables") or []
        if (not isinstance(keys, dict) or not set(keys).issubset(rows)
                or not all(isinstance(value, str) and value.strip() for value in keys.values())
                or len({keys.get(row, row) for row in rows}) != len(rows)):
            err(f"{w}: invalid or duplicate hint save keys")
    seen_hints = set()
    for reminder in m.get("finishReminders") or []:
        hint, pin = reminder["hint"], reminder.get("pin")
        known(hint, m.get("missables") or [], f"{w}.finishReminders.hint")
        if hint in seen_hints: err(f"{w}: duplicate finish reminder")
        seen_hints.add(hint)
        if pin:
            known(pin, m.get("guidePoints") or [], f"{w}.finishReminders.pin")
            if pin in reserved_pins: err(f"{w}: {pin} already tracks a different task")
            reserved_pins.add(pin)
    known(m["character"], CHARACTERS, f"{w}.character")
    known(m.get("triggerType"), {"call", "text", "marker", "auto", "time"}, f"{w}.triggerType")
    for r in m.get("requires") or []: known(r, mission_by_id.keys() - {m["id"]}, f"{w}.requires")
# Play the story: without "requires" a mission needs the one before it.
needs = {m["id"]: m["requires"] if m.get("requires") is not None else [b["id"]] if b else [] for b, m in zip([None, *missions], missions)}
prerequisites = {}
while ready := [m for m, r in needs.items() if m not in prerequisites and all(dep in prerequisites for dep in r)]:
    for m in ready:
        prerequisites[m] = set(needs[m]).union(*(prerequisites[dep] for dep in needs[m]))
for m in needs.keys() - prerequisites.keys(): err(f"missions.json:{m}: can never be started, its requirements wait for each other")

# A part can start earlier, but the full story gate remains authoritative for older clients.
# Its save key includes the parent, so part ids must be stable and unique within that parent.
optional = {item["id"]: item for item in item_files["items/optional.json"]["items"]}
for row in [*missions, *items.values()]:
    parent, parts, continuation = row["id"], row.get("parts"), row.get("continuation")
    story = parent in mission_by_id
    if continuation is not None:
        if not story or not parts:
            err(f"{parent}: only a story mission with parts can have a continuation")
        else:
            follow = optional.get(continuation)
            if not follow or not follow.get("parts") or follow.get("unlockedBy") != parent:
                err(f"{parent}: continuation must be an optional quest with parts unlocked by this mission")
    gate = row.get("afterPart")
    if gate is not None:
        required = gate["mission"]
        earlier = mission_by_id.get(required, {}).get("parts") or []
        if not story or required not in needs.get(parent, []) or not any(p["id"] == gate["part"] for p in earlier[:-1]):
            err(f"{parent}: afterPart must be an intermediate part of a direct prerequisite")
        # An alternative start must not remove the remaining parts from the main path.
        end = next((m for m in reversed(missions) if m["chapter"] == row.get("chapter")), None)
        if not end or required not in needs.get(end["id"], []):
            err(f"{parent}: the chapter finale must still require the complete mission")
    if parts is None: continue
    if not story and parent not in optional: err(f"{parent}: only story missions and optional quests can have parts")
    follows = not story and mission_by_id.get(row.get("unlockedBy"), {}).get("continuation") == parent
    if not parts or (len(parts) < 2 and not continuation and not follows): err(f"{parent}: expected at least two parts unless the mission continues")
    # MissionStageSave accepts zero-based indices through 98 and ids up to 120 bytes.
    if len(parts) > 99: err(f"{parent}: too many parts for a save")
    if not row["sources"]: err(f"{parent}: mission parts need a source")
    part_ids = set()
    for part in parts:
        w = f"{parent}.parts[{part['id']}]"
        if len(part["id"]) > 120 or not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", part["id"]):
            err(f"{w}: invalid part id")
        if part["id"] in part_ids: err(f"{w}: duplicate part id")
        part_ids.add(part["id"])
        known(part.get("character"), CHARACTERS, f"{w}.character")
        activity = part.get("waitingActivity")
        if activity is not None and (activity == parent or activity not in optional or not part.get("wait")):
            err(f"{w}: waitingActivity needs a wait and a different optional task")
        for pin in part.get("guidePoints") or []: known(pin, points, f"{w}.guidePoints")
        pins = (row.get("guidePoints") or []) + (part.get("guidePoints") or [])
        if len(pins) != len(set(pins)): err(f"{w}: repeated guide point")
        for tip in part.get("trivia") or []:
            if tip not in translations: err(f"i18n/de.json: missing {w}.trivia: {tip!r}")
        for field in ("title", "trigger", "wait", "question"):
            if part.get(field) and part[field] not in translations:
                err(f"i18n/de.json: missing {w}.{field}: {part[field]!r}")
        paths = part.get("paths")
        if (part.get("question") is not None) != (paths is not None):
            err(f"{w}: a choice needs both a question and its answers")
        if paths is not None:
            if len(paths) < 2 or not part.get("wait") or (part is parts[0] and not follows):
                err(f"{w}: choices need two or more paths after a previous part and a fallback wait")
            seen = set()
            for answer in paths:
                aid = answer["id"]
                if aid in seen or len(aid)>120 or not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", aid):
                    err(f"{w}: bad or duplicate path id")
                seen.add(aid)
                if not answer.get("wait") and not answer.get("trigger"):
                    err(f"{w}: expected a wait condition or an immediate next step")
                for key in ("title", "trigger", "wait"):
                    if answer.get(key) and answer[key] not in translations:
                        err(f"i18n/de.json: missing {w}.paths[{aid}].{key}")
        reqs = part.get("requires")
        if reqs is None: continue
        if not reqs or len(set(reqs)) != len(reqs): err(f"{w}: empty or repeated prerequisites")
        for req in reqs:
            if story:
                known(req, prerequisites.get(parent, set()), f"{w}.requires (expected an existing mission prerequisite)")
            else:
                known(req, mission_by_id, f"{w}.requires")
                stop = row.get("availableUntil")
                if stop == req or stop in prerequisites.get(req, set()):
                    err(f"{w}: {req} cannot be completed before the quest expires at {stop}")

for m in missables:
    w = f"missables.json:{m['id']}"
    common(m, w)
    for key in ["unlockedBy", "resolvedBy", "before"]: known(m.get(key), mission_by_id, f"{w}.{key}")
    stops = ([m["before"]] if m.get("before") else []) + (m.get("alsoBefore") or [])
    for stop in stops: known(stop, mission_by_id, f"{w}.before")
    if len(set(stops)) != len(stops) or m.get("unlockedBy") in stops: err(f"{w}: contradictory deadlines")
    if pin := m.get("missionPickup"):
        known(pin, points, f"{w}.missionPickup")
        mission = mission_by_id.get(m.get("before"), {})
        if pin not in (mission.get("guidePoints") or []) or m.get("quests") or len(stops) != 1:
            err(f"{w}: a mission pickup must be a guide pin of one mission")
    for q in m.get("quests") or []: known(q, items, f"{w}.quests")

# ---- Trophies
if len(trophies) != 55: err(f"trophies.json: expected 55 trophies, got {len(trophies)}")
if sum(t["gamerscore"] for t in trophies) != 1000: err("trophies.json: gamerscore must add up to 1000")
for t in trophies:
    w, auto = f"trophies.json:{t['id']}", t.get("autoEarn")
    common(t, w)
    known(t["grade"], {"Platinum", "Gold", "Silver", "Bronze"}, f"{w}.grade")
    if auto is None: continue
    if not (auto.get("missions") or auto.get("category") or auto.get("rule")): err(f"{w}: autoEarn has no condition")
    for m in auto.get("missions") or []: known(m, mission_by_id, f"{w}.autoEarn")
    known(auto.get("category"), cat_ids, f"{w}.autoEarn")
    if (auto.get("category") is None) != (auto.get("count") is None): err(f"{w}: autoEarn needs category and count together")
    if (count := auto.get("distinctGroups")) is not None:
        entries = item_files.get(f"items/{auto.get('category')}.json", {}).get("items", [])
        groups = {i["group"] for i in entries if i.get("group")}
        if not 0 < count <= len(groups): err(f"{w}: {count} groups required, only {len(groups)} present")
    known(auto.get("rule"), {"100%", "platinum"}, f"{w}.autoEarn")

# ---- Choices
EFFECTS = {"relationshipUp", "relationshipDown", "profileRestrained", "profileRuthless", "money", "item", "cosmetic", "story"}
decision_ids = collections.Counter()
for d in choices["decisions"]:
    w = f"choices.json:{d['mission']}"
    common(d, w)
    known(d.get("missionId"), mission_by_id, w)
    decision_ids[(d["chapter"], d.get("missionId") or d["mission"], d.get("title"))] += 1
    if len({o["choice"] for o in d["options"]}) != len(d["options"]) or not d["options"]: err(f"{w}: needs options that differ")
    for o in d["options"]:
        if not (o["immediate"] or o["longTerm"]): err(f"{w}: '{o['choice']}' says neither what happens now nor later")
        for e in o.get("effects") or []: known(e, EFFECTS, f"{w}.effects")
for k, n in decision_ids.items():
    if n > 1: err(f"choices.json: decision {k} needs its own title")
for row in [*choices["systems"], *choices["endings"], choices["bestEnding"]]: common(row, f"choices.json:{row.get('name', 'bestEnding')}")
for fc in choices["flowcharts"]:
    w, nodes = f"choices.json: flowchart {fc['chapter']}", [n["id"] for n in fc["nodes"]]
    chapter_ok(fc["chapter"], w)
    if len(set(nodes)) != len(nodes): err(f"{w}: duplicate node id")
    for n in fc["nodes"]:
        known(n["kind"], {"step", "decision"}, f"{w}.kind")
        known(n.get("mission"), mission_by_id, f"{w}: {n['id']}")
        # The app covers what is still ahead, so it has to know when a sign may be read.
        number = re.match(r"[MDRP](\d+)", n["id"])
        if number and int(number[1]) not in {m["number"] for m in missions}: err(f"{w}: {n['id']} names no mission")
        if not number and not n.get("mission"): err(f"{w}: {n['id']} needs 'mission', its id has no mission number")
    for e in fc["edges"]:
        known(e["from"], nodes, f"{w} edge")
        known(e["to"], nodes, f"{w} edge")

# ---- Map
for p in files["places.json"]["places"]:
    inside(p["x"], p["y"], f"places.json:{p['name']}")
    known(p["kind"], {"city", "town", "district", "nature", "water", "place"}, f"places.json:{p['name']}.kind")
    if not 0 <= p["zoom"] <= 20: err(f"places.json:{p['name']}: zoom must be 0-20")
for url in [index["iconBase"] or "", *index["tiles"].values()]: link_ok(url, "map/index.json", HOSTS)
link_ok(index["sourceUrl"], "map/index.json")
for p in points.values():
    for u in p.get("images") or []: link_ok(u, p["id"], HOSTS)
for l in map_files.get("map/own-places.json", {"layers": []})["layers"]:
    for p in l["points"]:
        pin_ok(p, f"map/own-places.json:{p.get('id')}")
        if p.get("id") not in linked: err(f"map/own-places.json:{p.get('id')}: no entry lists it under 'points'")
in_file = {(f, l["key"]): len(l["points"]) for f, d in map_files.items() for l in d["layers"]}
in_index = {(l["file"], l["key"]): l["count"] for l in index["layers"]}
for k in in_file.keys() ^ in_index.keys(): err(f"map: {k} is only in one of map/index.json and its file")
for k in in_file.keys() & in_index.keys():
    if in_file[k] != in_index[k] and k[0] != "map/own-places.json": err(f"map: {k} has {in_file[k]} points, the index says {in_index[k]}")
for l in index["layers"]:
    known(l.get("category"), cat_ids, f"map/index.json:{l['key']}.category")
    if l.get("color") and not re.fullmatch(r"#[0-9a-fA-F]{6}", l["color"]): err(f"map/index.json:{l['key']}: bad color {l['color']}")

# ---- Leftovers in texts people read (markers keep the wording of their source)
BANNED = re.compile(r"\b(TODO|FIXME|TBD|XXX|lorem|ipsum|undefined|null|NaN)\b|https?:|www\.|[—→·]|</?[a-z]+>|\*\*[^*]+\*\*"
                    r"|\b(PowerPyx|KeenGamer|GTABoss|Nexzy|gtaculture|theclick|finalboss|allthings|single source)\b|gta\.wiki|games\.gg", re.I)
GERMAN = re.compile(r"[äöüß]|\b(und|nicht|oder|nach|beim|wird|sind|Kapitel|Quelle)\b", re.I)
def scan(obj, where):
    if isinstance(obj, dict):
        for k, v in obj.items():
            if where.startswith("speedrun.json.") and k in ("source", "routeSource"):
                continue  # check_guides validates the URL and host.
            if k not in ("id", "sources", "video", "anchor", "points", "layers", "quests", "sourceIDs", "pins", "targets", "afterMission"): scan(v, f"{where}.{k}")
    elif isinstance(obj, list):
        for v in obj: scan(v, where)
    elif isinstance(obj, str):
        prose = obj
        if where.startswith(("knowledge.json.", "speedrun.json.")):
            # German digits and the short location labels on guide cards are intentional.
            if ".de." in where: prose = re.sub(r"\b(führende[nr]?) Null\b", r"\1 0", prose)
            if where.endswith(".title"): prose = prose.replace(" · ", " ")
        if hit := BANNED.search(prose): err(f"{where}: leftover {hit.group()!r} in {obj[:80]!r}")
        if (".de." not in where and where not in {"speedrun.json.cues.de", "knowledge.json.entries.keywords", "knowledge.json.entries.items",
                                                    "knowledge.json.entries.missions", "knowledge.json.entries.categories",
                                                    "knowledge.json.entries.pins"} and GERMAN.search(obj)):
            warnings.append(f"{where}: possibly untranslated: {obj[:80]!r}")
        if obj != obj.strip() or "  " in obj: err(f"{where}: stray spaces in {obj[:80]!r}")
for f, d in files.items():
    if not f.startswith("map/"): scan(d, f)

finish()
