"""Add bilingual single-player reports during the existing daily map refresh.

    python tools/sync_glitches.py --dry-run       # read current sources without writing
    python tools/sync_glitches.py --locations FILE  # reuse a successful Open GTA 6 Map download
    python tools/sync_glitches.py --test          # fully offline

One failing source must not empty the catalogue or undo a successful update from
another. No external service gets a player's profile, codes or map selections.
"""
import argparse
import http.client
import json
import os
from pathlib import Path
import tempfile
from urllib import request
from urllib.parse import urlparse
from xml.etree import ElementTree

import glitch_guides as guides
import glitch_map
import glitch_power as power
import glitch_support as support

ROOT = Path(__file__).resolve().parents[1] / "data"
ROCK = "https://support.rockstargames.com/sitemap.xml"
MAP = "https://gta6.fbritoferreira.com/data/locations.json"
HOSTS = {"support.rockstargames.com", "games.gg", "allthings.how", "gta6.fbritoferreira.com", "powerupgaming.co.uk"}
ERRORS = (OSError, ValueError, http.client.HTTPException, ElementTree.ParseError)


class SourceRedirect(request.HTTPRedirectHandler):
    # Rockstar redirects sitemap.xml and the en-US article paths to canonical URLs.
    # Keep the host, scheme and strict limit even if an external site changes its routing.
    max_redirections = 3

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        source, target = urlparse(req.full_url), urlparse(newurl)
        if target.scheme != "https" or target.netloc != source.netloc or target.query or target.fragment:
            return None
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def fetch(url):
    address = urlparse(url)
    if address.scheme != "https" or address.netloc not in HOSTS or address.query or address.fragment:
        raise ValueError("unexpected source")
    limit = (16 if url.endswith(".xml") else 8) * 1024 * 1024
    req = request.Request(url, headers={"User-Agent": "leonida100-data-sync/1.0 (+https://github.com/LopeKinz/leonida100-data)"})
    with request.build_opener(SourceRedirect).open(req, timeout=30) as reply:
        raw = reply.read(limit + 1)
    if not raw or len(raw) > limit:
        raise ValueError("unexpected source size")
    return raw.decode("utf-8-sig")


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def markers():
    index = read(ROOT / "map/index.json")
    files = {l["file"] for l in index["layers"] if not l["key"].startswith("wildlife")}
    return {p["id"]: p for name in sorted(files)
            for layer in read(ROOT / name)["layers"] for p in layer["points"]
            if p.get("id") and not p.get("kept")}


def collect(existing, missions, points, *, download=fetch, locations=None):
    """Keep edits and stable IDs. Retire only methods named in a later official fix."""
    current = {n["id"]: n for n in existing}
    known_links = {s for n in existing for s in n["sources"]}
    edits, warnings, review, updates = {}, [], [], {}

    def accept(records):
        for note in records:
            key = note["id"]
            if key not in current or (
                note.get("origin") == current[key].get("origin") == "support"
                and note.get("reportedOn", "") > current[key].get("reportedOn", "")
            ):
                current[key] = edits[key] = note

    def optional(label, fn):
        try:
            return fn()
        except ERRORS as exc:
            # No response body or arbitrary source text in an Actions command.
            warnings.append(f"{label} ({type(exc).__name__})")
            return None

    def patches():
        links = support.discover(download(ROCK))
        if not links:
            raise ValueError("no title updates in sitemap")
        return links

    articles = {}
    for url in (optional("Rockstar sitemap", patches) or [])[:24]:
        html = optional("Rockstar notes", lambda: download(url))
        if not html:
            continue
        article = optional("Rockstar notes", lambda: support.parse(html, url, missions, list(current.values())))
        if article is not None:
            articles[url] = html
            accept(article)

    def reports():
        raw = read(locations) if locations else json.loads(download(MAP))
        if not isinstance(raw, list) or len(raw) < 5000 or not all(isinstance(p, dict) for p in raw):
            raise ValueError("map source incomplete")
        return glitch_map.parse(raw, points, missions, list(current.values()))
    accept(optional("Open GTA 6 Map", reports) or [])

    pages = optional("GAMES.GG index", lambda: guides.recent_pages(download(guides.GAMES))) or []
    links = set()
    for page in [guides.HOW] + pages:
        links.update(optional(urlparse(page).netloc, lambda: guides.discover(download(page))) or [])
    # Keep a separate allowance for each index. A growing backlog on one site
    # cannot prevent discovery of a new report on another.
    def candidates(articles, parse):
        unknown = [url for url in articles if url not in known_links]
        for url in unknown[:16]:
            note = optional(urlparse(url).netloc, lambda: parse(download(url), url, list(current.values())))
            if note:
                accept([note])
            else:
                review.append(url)
        review.extend(unknown[16:32])

    candidates(sorted(links), guides.parse)
    pages = optional("Power Up Gaming index", lambda: power.recent_pages(download(power.INDEX))) or []
    dated = set()
    for page in pages:
        dated.update(optional("Power Up Gaming", lambda: power.discover(download(page))) or [])
    candidates(sorted(dated, reverse=True), power.parse)

    # Also handle a guide discovered for the first time *after* its fix.
    def evidence(note):
        return note["status"] == "patched", note["reportedOn"]

    for url, html in articles.items():
        for edit in support.retirements(html, url, list(current.values())):
            key = edit["id"]
            if key not in updates or evidence(edit) > evidence(updates[key]):
                updates[key] = edit
    edits.update(updates)
    return list(edits.values()), warnings, review


def publish(path, original, edits):
    if not edits:
        return
    reports = {n["id"]: n for n in original["glitches"]}
    reports.update((n["id"], n) for n in edits)
    merged = dict(original, glitches=list(reports.values()))
    with tempfile.NamedTemporaryFile("w", dir=path.parent, encoding="utf-8", delete=False) as tmp:
        json.dump(merged, tmp, ensure_ascii=False, indent=1)
        tmp.write("\n")
    os.replace(tmp.name, path)


def change_summary(changes, retained, unavailable):
    count = sum(note["id"] not in retained for note in changes)
    lines = [f"Glitch reports: {len(retained)} retained, {count} new, {len(changes)-count} updated, {unavailable} unavailable sources."]
    # A specific fix can cast doubt on an editorial report without confirming it.
    # Such changes keep the original attribution and do not have an origin field.
    lines += [f"- {n['id']} ({n.get('origin', 'related fix')}, {n['status']})" for n in changes]
    return lines


def main(args):
    path = ROOT / "glitches.json"
    old = read(path)
    missions = read(ROOT / "missions.json")["missions"]
    changes, warnings, review = collect(old["glitches"], missions, markers(), locations=args.locations)
    if not args.dry_run:
        publish(path, old, changes)
    for line in warnings:
        print(f"::warning::Glitch import skipped {line}. Last known reports kept.")
    before = {n["id"] for n in old["glitches"]}
    lines = change_summary(changes, before, len(warnings))
    if review:
        lines += ["", "Guide links needing review or already covered. No new instructions published for these."]
        lines += [f"- {url}" for url in review]
    report = "\n".join(lines)
    print(report)
    if not args.dry_run and os.environ.get("GITHUB_STEP_SUMMARY"):
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a", encoding="utf-8") as file:
            file.write("\n" + report + "\n")


def test():
    redirect = SourceRedirect()
    assert redirect.redirect_request(request.Request(ROCK), None, 308, "", {}, "https://support.rockstargames.com/sitemaps/en-US")
    for denied in ["http://support.rockstargames.com/", "https://example.com/", ROCK + "?to=foo"]:
        assert redirect.redirect_request(request.Request(ROCK), None, 308, "", {}, denied) is None
    guides.test()
    power.test()
    glitch_map.test()
    support.test()
    old = {"glitches": [{"id": "glitch-manual", "sources": [MAP]}]}

    def unavailable(url):
        raise TimeoutError()

    assert collect(old["glitches"], [], {}, download=unavailable)[0] == []
    url = "https://games.gg/grand-theft-auto-vi/guides/trunk-money-glitch/"
    sources = {guides.HOW: f"<urlset><url><loc>{url}</loc></url></urlset>",
               url: f'<link rel="canonical" href="{url}"><time datetime="2026-12-20">'
                    '<h1>GTA 6 trunk money glitch</h1><p>A glitch to double a stash bag in the trunk.</p>'}
    def partial(link):
        return sources[link] if link in sources else unavailable(link)
    new, warnings, review = collect(old["glitches"], [], {}, download=partial)
    assert len(new) == 1 and new[0]["id"] == "glitch-bag-trunk" and warnings and not review
    with tempfile.TemporaryDirectory() as directory:
        path = Path(directory) / "glitches.json"
        publish(path, old, new)
        before = path.read_bytes()
        saved = read(path)
        assert saved["glitches"] == old["glitches"] + new
        again = collect(saved["glitches"], [], {}, download=partial)[0]
        publish(path, saved, again)
        assert not again and path.read_bytes() == before
        patch = "https://support.rockstargames.com/en-US/articles/a1/gtavi-title-update-1-21-notes-ps5"
        sources[ROCK] = f"<urlset><url><loc>{patch}</loc></url></urlset>"
        sources[patch] = ("<article><h1>GTAVI Title Update 1.21 Notes</h1><p>[December 22, 2026]</p>"
                          "<p>Fixed an exploit that allowed players to double the value of a stash bag by placing the bag in the trunk.</p></article>")
        updated = collect(saved["glitches"], [], {}, download=partial)[0]
        assert len(updated) == 1 and updated[0]["status"] == "patched" and updated[0]["id"] == new[0]["id"]
        publish(path, saved, updated)
        assert len(read(path)["glitches"]) == 2 and not collect(read(path)["glitches"], [], {}, download=partial)[0]
        assert collect(old["glitches"], [], {}, download=partial)[0] == updated
        roof = dict(id="glitch-yasmani-rooftop-sale", status="reported", reportedOn="2026-12-01",
                    sources=[url], en={"steps": "Climb the ladder."}, de={"steps": "Steig die Leiter hoch."})
        sources[patch] = sources[patch].replace("by placing the bag in the trunk", "by climbing a ladder")
        risk = collect([roof], [], {}, download=partial)[0]
        assert len(risk) == 1 and risk[0]["status"] == "disputed"
        assert "related fix" in change_summary(risk, {roof["id"]}, len(warnings))[1]
        specific = patch.replace("a1/", "a2/")
        sources[specific] = sources[patch].replace("by climbing a ladder", "by climbing a ladder on Yasmani’s roof")
        for order in [[patch, specific], [specific, patch]]:
            sources[ROCK] = "<urlset>" + "".join(f"<url><loc>{u}</loc></url>" for u in order) + "</urlset>"
            resolved = collect([roof], [], {}, download=partial)[0]
            assert len(resolved) == 1 and resolved[0]["status"] == "patched"
            assert not collect(resolved, [], {}, download=partial)[0]
    print("Combined glitch import: outages, partial updates, editorial precedence and reruns OK")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--test", action="store_true")
    parser.add_argument("--locations", type=Path)
    args = parser.parse_args()
    if args.test:
        test()
    else:
        main(args)
