"""Validate data/ before it reaches the app. Run: python tools/check_data.py
Exit code 1 on errors (CI blocks the push); German-text hits are only warnings."""
import json, pathlib, re, sys

DATA = pathlib.Path(__file__).resolve().parent.parent / "data"
errors, warnings = [], []
ids = {}

def err(msg): errors.append(msg)

def load(rel):
    try:
        return json.loads((DATA / rel).read_text(encoding="utf-8"))
    except Exception as e:
        err(f"{rel}: cannot parse ({e})")
        return None

def chapter_ok(v): return v is None or (isinstance(v, int) and 0 <= v <= 5)

def unique(i, where):
    if i in ids:
        err(f"{where}: duplicate id '{i}' (also in {ids[i]})")
    ids[i] = where

def urls_ok(lst, where):
    for u in lst or []:
        if not isinstance(u, str) or not u.startswith("https://"):
            err(f"{where}: source is not an https URL: {u!r}")

GERMAN = re.compile(r"[äöüßÄÖÜ]|\b(und|nicht|oder|nach|beim|wird|sind|Kapitel|Quelle)\b")
def scan_language(obj, where):
    if isinstance(obj, dict):
        for k, v in obj.items():
            if k not in ("sources", "video", "source", "id"):
                scan_language(v, where)
    elif isinstance(obj, list):
        for v in obj: scan_language(v, where)
    elif isinstance(obj, str) and GERMAN.search(obj):
        warnings.append(f"{where}: possibly untranslated: {obj[:80]!r}")

manifest = load("manifest.json") or {}
if not isinstance(manifest.get("schemaVersion"), int):
    err("manifest.json: schemaVersion must be an integer")
listed = set(manifest.get("files", []))
on_disk = {p.relative_to(DATA).as_posix() for p in DATA.rglob("*.json")} - {"manifest.json"}
for f in sorted(on_disk - listed): err(f"{f}: exists but is not listed in manifest.json")
for f in sorted(listed - on_disk): err(f"manifest.json lists missing file {f}")

checklist = load("checklist.json") or {}
cats = checklist.get("categories", [])
cat_ids = {c["id"] for c in cats}
group_ids = {g["id"] for g in checklist.get("groups", [])}
if len(cats) != 35: err(f"checklist.json: expected 35 categories, got {len(cats)}")
if sum(c.get("weight", 0) for c in cats) != 100: err("checklist.json: weights must sum to 100")
for c in cats:
    w = f"checklist.json:{c.get('id')}"
    unique(c["id"], "checklist.json")
    for k in ("name", "group", "required", "unit", "weight", "mandatory", "hours", "tip", "video"):
        if k not in c: err(f"{w}: missing '{k}'")
    if c.get("group") not in group_ids: err(f"{w}: unknown group {c.get('group')}")
    if c.get("unit") not in ("count", "usd"): err(f"{w}: unit must be count or usd")
    if "total" in c and c["total"] < c["required"]: err(f"{w}: total < required")
    if c.get("mandatory") and c.get("total") != c.get("required"): err(f"{w}: mandatory but total != required")
    if not chapter_ok(c.get("unlockChapter")): err(f"{w}: unlockChapter must be null or 0-5")
    for t in c.get("countsTowards", []):
        if t not in cat_ids: err(f"{w}: countsTowards unknown category {t}")
    urls_ok(c.get("sources"), w)
scan_language(checklist, "checklist.json")

unlocked_by, located = [], []
for f in sorted(x for x in listed if x.startswith("items/")):
    d = load(f)
    if not d: continue
    if d.get("category") not in cat_ids: err(f"{f}: unknown category {d.get('category')}")
    for it in d.get("items", []):
        w = f"{f}:{it.get('id')}"
        if not it.get("id") or not it.get("title"): err(f"{w}: item needs id and title")
        unique(it.get("id"), f)
        if not chapter_ok(it.get("chapter")): err(f"{w}: chapter must be null or 0-5")
        if it.get("status") not in (None, "confirmed", "disputed", "unverified"): err(f"{w}: bad status")
        urls_ok(it.get("sources"), w)
        for k in ("unlockedBy", "availableUntil"):
            if k in it: unlocked_by.append((w, it[k]))
        if "after" in it and (it["after"] == it["id"] or it["after"] not in {x.get("id") for x in d.get("items", [])}):
            err(f"{w}: after must name another entry in the same file")
    scan_language(d, f)

missions = (load("missions.json") or {}).get("missions", [])
mission_ids = {m.get("id") for m in missions}
for w, mid in unlocked_by:
    if mid not in mission_ids: err(f"{w}: unlockedBy/availableUntil unknown mission {mid}")
for m in missions:
    w = f"missions.json:{m.get('number')}"
    unique(m.get("id"), "missions.json")
    if "location" in m: located.append((w, m["location"]))
    if "description" in m and not m["description"].strip(): err(f"{w}: empty description")
    for req in m.get("requires", []):
        if req not in mission_ids or req == m.get("id"): err(f"{w}: requires unknown mission {req}")
    if m.get("triggerType") not in (None, "call", "text", "marker", "auto", "time"): err(f"{w}: bad triggerType")
    if not chapter_ok(m.get("chapter")): err(f"{w}: chapter must be 0-5")
    urls_ok(m.get("sources"), w)

for m in (load("missables.json") or {}).get("missables", []):
    w = f"missables.json:{m.get('id')}"
    unique(m.get("id"), "missables.json")
    if "location" in m: located.append((w, m["location"]))
    if not chapter_ok(m.get("chapter")): err(f"{w}: chapter must be null or 0-5")
    if m.get("status") not in ("confirmed", "disputed", "unverified"): err(f"{w}: status must be confirmed/disputed/unverified")
    urls_ok(m.get("sources"), w)

trophies = (load("trophies.json") or {}).get("trophies", [])
if len(trophies) != 55: err(f"trophies.json: expected 55 trophies, got {len(trophies)}")
if sum(t.get("gamerscore", 0) for t in trophies) != 1000: err("trophies.json: gamerscore must sum to 1000")
for t in trophies:
    unique(t.get("id"), "trophies.json")
    if t.get("grade") not in ("Platinum", "Gold", "Silver", "Bronze"): err(f"trophies.json:{t.get('id')}: bad grade")
    ae, w = t.get("autoEarn"), f"trophies.json:{t.get('id')}"
    if ae is not None:
        if not any(k in ae for k in ("missions", "category", "rule")): err(f"{w}: autoEarn has no condition")
        for mid in ae.get("missions", []):
            if not mid.startswith("m") or mid not in ids: err(f"{w}: autoEarn unknown mission {mid}")
        if "category" in ae and (ae["category"] not in cat_ids or not isinstance(ae.get("count"), int)):
            err(f"{w}: autoEarn needs a known category and an int count")
        if ae.get("rule") not in (None, "100%", "platinum"): err(f"{w}: unknown autoEarn rule {ae['rule']}")

choices = load("choices.json") or {}
for fc in choices.get("flowcharts", []):
    nodes = {n["id"] for n in fc.get("nodes", [])}
    for e in fc.get("edges", []):
        if e.get("from") not in nodes or e.get("to") not in nodes:
            err(f"choices.json: flowchart {fc.get('chapter')} edge {e} points to a missing node")

map_index = load("map/index.json") if "map/index.json" in listed else None
if map_index:
    map_icons = {l.get("icon") for l in map_index.get("layers", [])}
    for c in cats:
        if c.get("icon") and c["icon"] not in map_icons: err(f"checklist.json:{c['id']}: icon {c['icon']} is not a map icon")
    layer_keys = {l["key"] for l in map_index.get("layers", [])}
    for l in map_index.get("layers", []):
        if l.get("category") is not None and l["category"] not in cat_ids:
            err(f"map/index.json: layer {l['key']} has unknown category {l['category']}")
        if l.get("file") not in listed: err(f"map/index.json: layer {l['key']} file {l.get('file')} not in manifest")
    spots = set()
    for f in sorted(x for x in listed if x.startswith("map/") and x != "map/index.json"):
        for l in (load(f) or {}).get("layers", []):
            if l.get("key") not in layer_keys: err(f"{f}: layer {l.get('key')} missing from map/index.json")
            for p in l.get("points", []):
                if not (0 <= p.get("x", -1) <= 1 and 0 <= p.get("y", -1) <= 1): err(f"{f}: point outside map {p}")
                spots.add((p.get("x"), p.get("y")))
                if "item" in p and p["item"] not in ids: err(f"{f}: point links to unknown item {p['item']}")
                if "id" in p:
                    if not p["id"].startswith("map-"): err(f"{f}: map id must start with 'map-': {p['id']}")
                    unique(p["id"], f)

    # Locations must be copied from a real map point, never invented.
    for w, loc in located:
        if (loc.get("x"), loc.get("y")) not in spots or not loc.get("label"): err(f"{w}: location is not an existing map point (or has no label)")

for f in ("chapters.json", "missions.json", "missables.json", "trophies.json", "choices.json"):
    scan_language(load(f), f)

for w in warnings[:40]: print("WARN", w)
if len(warnings) > 40: print(f"WARN ... {len(warnings) - 40} more")
for e in errors: print("ERROR", e)
print(f"{len(errors)} errors, {len(warnings)} warnings, {len(ids)} ids")
sys.exit(1 if errors else 0)
