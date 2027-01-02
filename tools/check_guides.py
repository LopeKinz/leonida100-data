"""Cross-file rules for the companion's bilingual guide and speedrun presets."""
import datetime
import math
import re
from urllib.parse import urlparse


def validate(files, missions, items, categories, pins, unique, err):
    guide, runs = files["knowledge.json"], files["speedrun.json"]

    def date(value, at):
        try:
            return datetime.date.fromisoformat(value)
        except (ValueError, TypeError):
            err(f"{at}: invalid date {value!r}")
            return datetime.date.min

    def links(urls, at, speed=False):
        if not urls or len(set(urls)) != len(urls):
            err(f"{at}: missing or repeated sources")
        for url in urls:
            u = urlparse(url)
            if (u.scheme != "https" or not u.hostname or u.username or re.search(r"\s", url)
                    or speed and u.hostname not in {"speedrun.com", "www.speedrun.com"}):
                err(f"{at}: invalid source {url!r}")

    def references(values, valid, at):
        if len(set(values)) != len(values):
            err(f"{at}: repeated reference")
        for key in values:
            if key not in valid:
                err(f"{at}: unknown {key}")

    date(guide["checked"], "knowledge.json")
    date(runs["checked"], "speedrun.json")
    sections = {"basics", "money", "combat", "vehicles", "activities", "completion", "people",
                "regions", "culture", "technical", "secrets", "speed", "controls"}
    articles = set()
    covered = set()
    if not guide["entries"]:
        err("knowledge.json: would replace the guide with an empty file")
    for row in guide["entries"]:
        key = row["id"]
        unique(key, "knowledge.json")
        articles.add(key)
        if not re.fullmatch(r"[a-z][a-z0-9]*(?:-[a-z0-9]+)+", key) or len(key) > 160:
            err(f"{key}: invalid saved article id")
        if row["group"] not in sections:
            err(f"{key}: unknown section {row['group']}")
        if row["group"] == "speed":
            if row.get("strategy") not in {"rules", "mission", "technique", "street", "jumps"}:
                err(f"{key}: missing or unknown strategy type")
            if row["strategy"] == "mission" and len(row.get("missions", [])) == 1:
                covered.update(row["missions"])
        elif "strategy" in row:
            err(f"{key}: strategies belong in the speedrun section")
        if "chapter" in row and not 0 <= row["chapter"] <= 5:
            err(f"{key}: unknown chapter")
        for lang in ("de", "en"):
            if not row[lang]["steps"]:
                err(f"{key}: missing {lang} details")
        if len(row["de"]["steps"]) != len(row["en"]["steps"]) or bool(row["de"].get("note")) != bool(row["en"].get("note")):
            err(f"{key}: unmatched languages")
        if row["de"]["summary"] == row["en"]["summary"]:
            err(f"{key}: summaries must be translated")
        links(row["sources"], key)
        for field, pool in [("missions", missions), ("items", items), ("categories", categories), ("pins", pins)]:
            references(row.get(field) or [], pool, f"{key}.{field}")

    for key in sorted(set(missions) - covered):
        err(f"{key}: no dedicated mission strategy")
    expected = {"any-no-skips", "any-skips", "lucia", "jumps", "street-sweeper"} | {f"ch{i}" for i in range(1, 6)}
    modes = {r["id"] for r in runs["categories"]}
    if modes != expected or len(modes) != len(runs["categories"]):
        err("speedrun.json: expected a unique entry for each supported category")
    checkpoints = {row["id"]: set(row.get("missions", [])) for row in runs["categories"]}
    shown = set()
    for cue in runs.get("cues", []):
        mission = cue["mission"]
        if not cue.get("modes") or not all(cue.get(lang, "").strip() for lang in ("de", "en")):
            err(f"{mission}: a route reminder needs categories and both languages")
        for mode in cue.get("modes", []):
            if mission not in checkpoints.get(mode, set()):
                err(f"{mode}: no checkpoint for reminder {mission}")
            if (mode, mission) in shown:
                err(f"{mode}: multiple reminders for the same checkpoint {mission}")
            shown.add((mode, mission))
        links(cue["sources"], mission)
    for row in runs["categories"]:
        key = row["id"]
        links([row["source"]], key, speed=True)
        if key in {"street-sweeper", "jumps"}:
            path = row.get("itinerary", [])
            references(path, items, key)
            kind, count = ("sweep", 16) if key == "street-sweeper" else ("jumps", 32)
            legs = {a["id"]: a for a in guide["entries"]}
            ordered = [item for i in range(1, count+1) for item in legs.get(f"speed-tour-{kind}-{i:02}", {}).get("items", [])]
            pool = ({s["item"] for s in row.get("stops", [])} if kind == "sweep"
                    else {k for k in items if k.startswith("stunts-stunt-jump-")})
            if path != ordered or set(path) != pool:
                err(f"{key}: itinerary must match all guide legs in order")
        if row.get("routeSource"):
            links([row["routeSource"]], key, speed=True)
        if row.get("article") and row["article"] not in articles:
            err(f"{key}: unknown guide entry")
        for field in ("start", "finish"):
            if row.get(field) and row[field] not in missions:
                err(f"{key}: unknown {field} mission")
        sequence = row.get("missions") or []
        references(sequence, missions, key)
        if key not in ("street-sweeper", "jumps"):
            if (not sequence or len(sequence) > 256 or sequence[-1] != row.get("finish")
                    or not row.get("routeSource")):
                err(f"{key}: checkpoints must have a source and end at the finish")
        reference = row.get("reference")
        if reference:
            seconds = reference["seconds"]
            if not math.isfinite(seconds) or not 0 < seconds <= 1_000_000_000:
                err(f"{key}: invalid reference time")
            links([reference["source"]], key, speed=True)
            if not re.fullmatch(r"/gtavi/runs/[a-z0-9]+/?", urlparse(reference["source"]).path):
                err(f"{key}: link directly to the verified run")
            if date(reference["date"], key) > date(reference["checked"], key):
                err(f"{key}: a run cannot have taken place after the source check")
        if key == "street-sweeper":
            try:
                begin, end = [datetime.datetime.fromisoformat(row[t].replace("Z", "+00:00"))
                              for t in ("startsAt", "endsAt")]
                if not begin.tzinfo or not end.tzinfo or end <= begin:
                    raise ValueError()
            except (KeyError, ValueError, TypeError):
                err(f"{key}: invalid UTC competition window")
            stops = row.get("stops") or []
            references([s["pin"] for s in stops], pins, key)
            references([s["item"] for s in stops], items, key)
            references([s["safe"] for s in stops if s.get("safe")], pins, key)
            if len(stops) != 16 or [s["pin"] for s in stops] != row.get("pins"):
                err(f"{key}: the route requires all 16 operations")
            for stop in stops:
                doors = stop.get("doors", [])
                references(doors, pins, key)
                if doors and (any(not pins.get(door, {}).get("code") or not door.startswith("map-keypad_doors-") for door in doors)
                              or len({pins.get(door, {}).get("code") for door in doors}) != 1):
                    err(f"{key}: supply the linked door pins for one combination")
                if stop.get("bonus") and not stop.get("safe"):
                    err(f"{key}: optional safe marking without a safe")
                if stop["pin"] not in items.get(stop["item"], {}).get("points", []):
                    err(f"{key}: pin belongs to another operation {stop['item']}")
                if stop.get("safe"):
                    safe = pins.get(stop["safe"], {})
                    if not safe.get("code") or safe.get("codeStatus") not in {"fixed", "reported", "possible"}:
                        err(f"{key}: missing safe combination for {stop['item']}")
        if key == "jumps":
            jumps = [k for k in items if k.startswith("stunts-stunt-jump-")]
            if len(jumps) != 130 or any(not items[k].get("points") for k in jumps):
                err(f"{key}: need 130 jumps with known points")
