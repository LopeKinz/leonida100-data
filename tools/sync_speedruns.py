"""Compare dated console RTA references against the public speedrun.com boards.

    python3 tools/sync_speedruns.py          # read only
    python3 tools/sync_speedruns.py --test   # offline fixtures
    python3 tools/sync_speedruns.py --apply  # update data/speedrun.json

The rules, their review date, split lists and Street Sweeper challenge are
maintained separately. No leaderboard data is taken from player profiles.
"""
import argparse
import copy
import datetime as dt
import email.utils
import http.client
import json
import math
import os
from pathlib import Path
import re
import sys
import tempfile
from urllib import request
from urllib.parse import urlencode

PATH = Path(__file__).resolve().parents[1] / "data" / "speedrun.json"
GAME = "pdvgrm4d"
BASE = f"https://www.speedrun.com/api/v1/leaderboards/{GAME}/category/"
RUN = "https://www.speedrun.com/gtavi/runs/"
UTC = dt.timezone.utc
RELEASE = dt.date(2026, 11, 19)
LIMIT = 4 * 1024 * 1024

# Snapshot of /api/v1/games/pdvgrm4d/variables. Pin the meaning of each
# preset, so a swapped chapter, a PC filter or a new ruleset fails closed.
CONSOLE = {"9l7mz9ql": "ln8vvd0l"}
PRESETS = {
    "any-no-skips": ("vdowg91k", {**CONSOLE, "789m07qn": "qvv2856q"}),
    "any-skips": ("vdowg91k", {**CONSOLE, "789m07qn": "le2yj7kl"}),
    "ch1": ("7dgl3oxk", {**CONSOLE, "2lgx0wqn": "q5vwrj2l"}),
    "ch2": ("7dgl3oxk", {**CONSOLE, "2lgx0wqn": "lx52n741"}),
    "ch3": ("7dgl3oxk", {**CONSOLE, "2lgx0wqn": "lmo0wo01"}),
    "ch4": ("7dgl3oxk", {**CONSOLE, "2lgx0wqn": "1w4xr46q"}),
    "ch5": ("7dgl3oxk", {**CONSOLE, "2lgx0wqn": "q5vj752l"}),
    "lucia": ("9kv5g78d", CONSOLE),
    "jumps": ("xd19z8rk", CONSOLE),
}
# Accessibility is mandatory metadata, but does not partition the board.
ACCESS = "789qrk5l"
SETTINGS = {"qvv2n26q": True, "le2ywykl": False}
SYSTEMS = {"4p9zjrer", "gde35n6k", "nzelyv9q", "o7e2xj9w"}  # PS5, PS5 Pro, Series X/S


def board_url(row):
    category, variables = PRESETS[row["id"]]
    if row["category"] != category or row["variables"] != variables:
        raise ValueError("Kategorie oder Variablen weichen von der geprüften Zuordnung ab")
    return BASE + category + "?" + urlencode({"var-" + k: v for k, v in variables.items()})


class NoRedirect(request.HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None


def response_time(headers, now):
    stamp = email.utils.parsedate_to_datetime(headers.get("Date", ""))
    if not stamp.tzinfo or not -300 <= (now - stamp).total_seconds() <= 3600:
        raise ValueError("veralteter oder ungültiger HTTP-Zeitstempel")
    if not 0 <= int(headers.get("Age", "0")) <= 3600:
        raise ValueError("veraltete Cache-Antwort")
    return min(now, stamp.astimezone(UTC))


def download(url):
    req = request.Request(url, headers={
        "User-Agent": "leonida100-data/1.0 (+https://github.com/LopeKinz/leonida100-data)",
        "Accept": "application/json", "Cache-Control": "no-cache",
    })
    with request.build_opener(NoRedirect).open(req, timeout=15) as reply:
        if reply.status != 200 or reply.headers.get_content_type() != "application/json":
            raise ValueError("keine vollständige JSON-Antwort")
        observed = response_time(reply.headers, dt.datetime.now(UTC))
        raw = reply.read(LIMIT + 1)
        if len(raw) > LIMIT:
            raise ValueError("Antwort zu groß")
    return json.loads(raw)["data"], observed


def run_date(text):
    day = dt.date.fromisoformat(text)
    if day < RELEASE or day.isoformat() != text:
        raise ValueError("ungültiges Laufdatum")
    return day


def seconds(value):
    if type(value) not in (int, float) or not math.isfinite(value) or not 0 < value <= 1_000_000_000:
        raise ValueError("ungültige Zeit")
    return value


def display_time(value):
    total, millis = divmod(round(value * 1000), 1000)
    minutes, secs = divmod(total, 60)
    hours, minutes = divmod(minutes, 60)
    return f"{hours}:{minutes:02}:{secs:02}" + (f".{millis:03}" if millis else "")


def verified(run, category, filters, observed):
    if run["game"] != GAME or run["category"] != category or run["level"] is not None:
        raise ValueError("falsches Spiel oder falsche Kategorie")
    if run["status"]["status"] != "verified":
        raise ValueError("Lauf nicht verifiziert")
    system = run["system"]
    if system["platform"] not in SYSTEMS or system["emulated"] is not False:
        raise ValueError("keine unterstützte Konsole")
    values = run["values"]
    setting = values[ACCESS]
    if values != {**filters, ACCESS: setting} or setting not in SETTINGS:
        raise ValueError("falsche Laufvariante oder unbekannte Bedienungshilfen")
    time = seconds(run["times"]["realtime_t"])
    if time != seconds(run["times"]["primary_t"]):
        raise ValueError("gewertete Zeit ist keine Echtzeit mit Ladezeiten")
    if not re.fullmatch(r"[a-z0-9]{8}", run["id"]) or run["weblink"] != RUN + run["id"]:
        raise ValueError("kein passender Direktlink")
    if not any(v.get("uri") for v in run["videos"]["links"]):
        raise ValueError("kein Videobeleg")
    day = run_date(run["date"])
    checked = dt.datetime.fromisoformat(run["status"]["verify-date"].replace("Z", "+00:00"))
    if (not checked.tzinfo or day > checked.astimezone(UTC).date()
            or checked > observed or day > observed.date()):
        raise ValueError("unplausibles Lauf- oder Prüfdatum")
    return {"date": run["date"], "seconds": time, "source": run["weblink"],
            "checked": observed.date().isoformat(), "accessible": SETTINGS[setting]}


def reference(row, board, observed):
    """Only take a verified first place on the exact, unrestricted console board."""
    category, filters = PRESETS[row["id"]]
    if (board["game"] != GAME or board["category"] != category or board["values"] != filters
            or board["timing"] != "realtime" or board["level"] is not None
            or board["region"] is not None or board["platform"] is not None
            or board["emulators"] is not None or board["video-only"] is not False):
        raise ValueError("abweichende Bestenliste")
    runs = board["runs"]
    if not isinstance(runs, list):
        raise ValueError("ungültige Bestenliste")
    if not runs:
        return None
    leaders = [verified(r["run"], category, filters, observed)
               for r in runs if type(r["place"]) is int and r["place"] == 1]
    if len({r["seconds"] for r in leaders}) != 1:
        raise ValueError("kein eindeutiger erster Platz")
    old = row.get("reference")
    # Keep the existing attribution on a tie, even if the API reorders it.
    best = min(leaders, key=lambda x: (x["source"] != (old or {}).get("source"), x["date"], x["source"]))
    if old is not None:
        if (run_date(old["checked"]) > observed.date() or run_date(old["date"]) > run_date(best["date"])
                or seconds(old["seconds"]) < best["seconds"]):
            raise ValueError("älterer oder langsamerer Lauf, bitte manuell prüfen")
        if old["source"] == best["source"] and any(old[k] != best[k] for k in ("date", "seconds", "accessible") if k in old):
            raise ValueError("derselbe Lauf hat geänderte Metadaten")
    return best


def compare(original, fetch=download):
    updated = copy.deepcopy(original)
    categories = updated["categories"]
    keys = [r["id"] for r in categories]
    if len(set(keys)) != len(keys) or set(keys) != set(PRESETS) | {"street-sweeper"}:
        raise ValueError("unerwartete oder doppelte Kategorie")
    changes, messages, problems = 0, [], []
    for row in categories:
        key = row["id"]
        if key == "street-sweeper":
            continue
        try:
            candidate = reference(row, *fetch(board_url(row)))
            if candidate is None:
                if "reference" in row:
                    raise ValueError("bisherige Vergleichszeit fehlt auf leerer Liste")
                messages.append(f"{key} · noch kein gelisteter Lauf")
                continue
            old = row.get("reference")
            if old != candidate:
                row["reference"] = candidate
                changes += 1
            before = display_time(old["seconds"]) + " → " if old and old["seconds"] != candidate["seconds"] else ""
            access = "an" if candidate["accessible"] else "aus"
            messages.append(f"{key} · {before}{display_time(candidate['seconds'])} · {candidate['date']} · "
                            f"Bedienungshilfen {access} · "
                            f"geprüft {candidate['checked']} · {candidate['source']}"
                            + (" · neu" if not old else " · aktualisiert" if old != candidate else ""))
        except (OSError, http.client.HTTPException, ValueError, TypeError, KeyError, AttributeError, OverflowError) as exc:
            problems.append(f"{key} · {exc}")
    return updated, changes, messages, problems


def publish(path, original_bytes, updated):
    # A slow download must not clobber concurrent edits to the routes or rules.
    temp = None
    try:
        with tempfile.NamedTemporaryFile("w", dir=path.parent, encoding="utf-8", delete=False) as tmp:
            temp = Path(tmp.name)
            json.dump(updated, tmp, ensure_ascii=False, indent=1, allow_nan=False)
            tmp.write("\n")
        temp.chmod(path.stat().st_mode & 0o777)
        if path.read_bytes() != original_bytes:
            raise ValueError("speedrun.json wurde während des Abrufs geändert")
        os.replace(temp, path)
    finally:
        if temp:
            temp.unlink(missing_ok=True)


def sync(path, apply=False, fetch=download):
    raw = path.read_bytes()
    updated, count, messages, problems = compare(json.loads(raw), fetch)
    if apply and count and not problems:
        publish(path, raw, updated)
    return count, messages, problems


def test():
    """Network-independent v1 fixtures, including an empty category and ties."""
    now = dt.datetime(2027, 1, 2, 12, tzinfo=UTC)
    assert display_time(63540) == "17:39:00" and display_time(6754.125) == "1:52:34.125"
    rows, boards = [], {}
    for key, (category, filters) in PRESETS.items():
        row = {"id": key, "category": category, "variables": dict(filters), "en": {"title": key}}
        rows.append(row)
        run = {
            "id": "test0001", "weblink": RUN + "test0001", "game": GAME, "category": category,
            "level": None, "date": "2026-12-27", "values": {**filters, ACCESS: "le2ywykl"},
            "status": {"status": "verified", "verify-date": "2027-01-01T04:05:06Z"},
            "times": {"primary_t": 6754.125, "realtime_t": 6754.125, "realtime_noloads_t": 800},
            "system": {"platform": "gde35n6k", "emulated": False},
            "videos": {"links": [{"uri": "https://example.org/video"}]},
        }
        boards[board_url(row)] = {
            "game": GAME, "category": category, "values": dict(filters), "level": None,
            "platform": None, "region": None, "emulators": None, "video-only": False,
            "timing": "realtime", "runs": [] if key == "ch4" else [{"place": 1, "run": run}],
        }
    rows.append({"id": "street-sweeper", "stops": [{"item": "keep"}]})
    original = {"checked": "2026-12-31", "categories": rows}
    old = {"seconds": 7200, "source": RUN + "test0000", "accessible": True,
           "date": "2026-12-25", "checked": "2026-12-30"}
    rows[0]["reference"] = old
    url = board_url(rows[0])
    assert url == BASE + "vdowg91k?var-9l7mz9ql=ln8vvd0l&var-789m07qn=qvv2856q"
    assert len(boards) == 9

    def fetch(link):
        return boards[link], now

    updated, count, _, problems = compare(original, fetch)
    assert not problems and count == 8
    first = updated["categories"][0]["reference"]
    assert first["seconds"] == 6754.125 and first["accessible"] is False
    assert first["checked"] == "2027-01-02" and rows[0]["reference"] == old
    assert updated["checked"] == original["checked"] and updated["categories"][-1] == rows[-1]
    assert compare(updated, fetch)[1] == 0
    board = boards[url]
    run = board["runs"][0]["run"]
    for platform in SYSTEMS:
        enabled = dict(run, system={"platform": platform, "emulated": False},
                       values={**run["values"], ACCESS: "qvv2n26q"})
        assert verified(enabled, board["category"], board["values"], now)["accessible"] is True
    refreshed = reference(updated["categories"][0], board, now + dt.timedelta(days=1))
    assert refreshed == dict(first, checked="2027-01-03")
    tie = dict(run, id="aaaa0000", weblink=RUN + "aaaa0000")
    tied = dict(board, runs=[{"place": 1, "run": tie}, *board["runs"]])
    assert reference(updated["categories"][0], tied, now) == first

    def rejected(fn, *args):
        try:
            fn(*args)
        except (ValueError, KeyError, TypeError):
            return
        raise AssertionError("Ungültige Testdaten akzeptiert")

    for field, value in [("timing", "ingame"), ("game", "other"), ("category", "7dgl3oxk"),
                         ("values", CONSOLE), ("level", "level"), ("platform", "4p9zjrer")]:
        rejected(reference, rows[0], {**board, field: value}, now)
    for field, value in [
        ("game", "other"), ("category", "other"), ("level", "x"), ("date", None),
        ("date", "2027-01-03"), ("date", "2026-11-18"), ("weblink", RUN + "other123"),
        ("status", {**run["status"], "status": "new"}), ("videos", {"links": []}),
        ("system", {"platform": "pc", "emulated": False}),
        ("system", {**run["system"], "emulated": True}),
        ("values", {**run["values"], "9l7mz9ql": "10vnn0wl"}),
        ("values", {**run["values"], "789m07qn": "le2yj7kl"}),
        ("values", {**run["values"], ACCESS: "unknown"}), ("values", rows[0]["variables"]),
        ("times", {"realtime_t": 12, "primary_t": 10}),
        *(("times", {"realtime_t": v, "primary_t": v}) for v in (0, -1, True, math.nan, math.inf, 9999)),
    ]:
        wrong = {"place": 1, "run": {**run, field: value}}
        rejected(reference, rows[0], dict(board, runs=[wrong, {"place": 2, "run": run}]), now)
    rejected(board_url, dict(rows[0], variables=CONSOLE))
    rejected(board_url, dict(rows[2], variables=rows[3]["variables"]))
    rejected(board_url, dict(rows[0], category=rows[2]["category"]))
    rejected(reference, dict(rows[0], reference={**old, "checked": "2027-01-03"}), board, now)
    rejected(reference, dict(rows[0], reference={**old, "date": "2026-12-28"}), board, now)
    headers = {"Date": email.utils.format_datetime(now)}
    assert response_time(headers, now) == now
    rejected(response_time, headers, now + dt.timedelta(days=1))
    rejected(response_time, dict(headers, Age="9999"), now)
    rejected(response_time, {}, now)

    def offline(link):
        raise TimeoutError("offline")

    with tempfile.TemporaryDirectory() as directory:
        path = Path(directory) / "speedrun.json"
        raw = json.dumps(original).encode()
        path.write_bytes(raw)
        assert sync(path, False, fetch)[0] == 8 and path.read_bytes() == raw
        assert sync(path, True, offline)[2] and path.read_bytes() == raw
        boards[url] = dict(board, runs=[])
        assert sync(path, True, fetch)[2] and path.read_bytes() == raw
        boards[url] = board
        assert sync(path, True, fetch)[0] == 8 and json.loads(path.read_bytes()) == updated
        saved = path.read_bytes()
        assert sync(path, True, fetch)[0] == 0 and path.read_bytes() == saved
        rejected(publish, path, raw, original)
        assert path.read_bytes() == saved and list(path.parent.iterdir()) == [path]
    print("Offline-Tests bestanden. Kategorien, Filter, Zeiten, Quellen, Ausfälle und erneuter Abgleich geprüft.")


def main():
    parser = argparse.ArgumentParser(
        allow_abbrev=False,
        description="Vergleicht neun GTA-VI-Konsolenwertungen auf speedrun.com. Ohne Option nur lesen.",
        epilog="Street Sweeper ist eine separate Challenge. Regeln und Routen bleiben unverändert.")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--test", action="store_true", help="Lokale Beispieldaten ohne Netzwerk prüfen.")
    mode.add_argument("--apply", action="store_true", help="Nach fehlerfreier Prüfung die Vergleichszeiten speichern.")
    args = parser.parse_args()
    if args.test:
        test()
        return 0
    try:
        count, messages, problems = sync(PATH, args.apply)
    except (OSError, KeyError, TypeError, ValueError) as exc:
        print(f"Keine Änderung. {exc}", file=sys.stderr)
        return 1
    for message in messages:
        print(message)
    if problems:
        for problem in problems:
            print(problem, file=sys.stderr)
        print("Abgleich unvollständig. Keine Änderung gespeichert.", file=sys.stderr)
        return 1
    if args.apply:
        print(f"{count} Änderungen an Vergleichszeiten gespeichert.")
    else:
        print(f"Nur gelesen. {count} mögliche Änderungen an Vergleichszeiten.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
