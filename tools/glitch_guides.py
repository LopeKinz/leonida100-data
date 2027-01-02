"""Recognise a small vocabulary of confirmed *subjects* in public single-player guides.

Only local text templates can reach a phone. An unfamiliar headline, a post about
Online, a listicle or an unconfirmed procedure belongs in the run summary instead.
"""
import datetime
import re
from html.parser import HTMLParser
from xml.etree import ElementTree

GAMES = "https://games.gg/sitemap.xml"
HOW = "https://allthings.how/sitemap-posts-1.xml"
PAGES = re.compile(r"https://games\.gg/guides/sitemap-([0-9]{1,5})\.xml")
ARTICLE = re.compile(r"https://(?:games\.gg/grand-theft-auto-vi/guides/|allthings\.how/gta-6-)([a-z0-9-]{4,150})/")
SIGNAL = re.compile(r"\b(?:glitch|exploit|duplication|dupe|softlock|workaround|stuck|bug)\b")
IGNORE = re.compile(r"\b(?:online|modded|mod menu|mods|cheat|hack|download|trainer|giveaway|multiplayer|servers?|fivem|rumor|leak)\b")
RETIRED = re.compile(r"\b(?:no longer works?|stopped working|removed (?:this|the) (?:glitch|exploit)|debunked|fake|patched (?:out|in|by)|fixed (?:in|by)|has been patched)\b")


def locations(xml):
    # Only the main loc, not images, hreflang, translated mirrors or unrelated games.
    root = ElementTree.fromstring(xml)
    if root.tag.split("}")[-1] not in ("sitemapindex", "urlset"):
        raise ValueError("unrecognised guide sitemap")
    urls = [e.text.strip() for e in root.findall("./*/{*}loc") if e.text]
    if not urls:
        raise ValueError("empty guide sitemap")
    return urls


def recent_pages(xml):
    pages = {int(m[1]): m[0] for url in locations(xml) if (m := PAGES.fullmatch(url))}
    if not pages:
        raise ValueError("guide index changed")
    # Keep the trailing page after an index rolls over.
    return [pages[n] for n in sorted(pages, reverse=True)[:2]]


def discover(xml):
    result = set()
    for url in locations(xml):
        if not (match := ARTICLE.fullmatch(url)):
            continue
        slug = match[1].replace("-", " ")
        if SIGNAL.search(slug) and not IGNORE.search(slug):
            result.add(url)
    return sorted(result)


class Article(HTMLParser):
    def __init__(self, html):
        super().__init__()
        self.canonical, self.date = "", ""
        self.title, self.body = [], []
        self.description = ""
        self.section = None
        self.feed(html)
        self.close()

    def handle_starttag(self, tag, attrs):
        values = dict(attrs)
        if tag in ("p", "h1"):
            self.section = tag
        if tag == "link" and values.get("rel") == "canonical":
            self.canonical = values.get("href") or ""
        if tag == "meta" and values.get("name") == "description":
            self.description = values.get("content") or ""
        if tag == "meta" and values.get("property") == "article:published_time":
            self.date = values.get("content") or ""
        if tag == "time" and not self.date:
            self.date = values.get("datetime") or ""

    def handle_endtag(self, tag):
        if tag == self.section:
            self.section = None

    def handle_data(self, text):
        if self.section == "h1":
            self.title.append(text)
        elif self.section == "p":
            self.body.append(text)


def words(s):
    return " ".join(re.sub(r"[-‐–—]", " ", s.lower()).replace("’", "'").split())


def classify(title, evidence):
    """Return a stable topic and conservative bilingual summary. Never infer a payout or a pin."""
    # The controls are specific to PS5 and the second action requires an on-screen prompt.
    if ("flip a car" in title and "reset" in evidence and "hold square" in evidence
            and "hold the touch pad" in evidence and "ps5" in evidence and "roof" in evidence):
        return ("vehicle-reset", "low", ["vehicles"],
                dict(title="Flip a car or reset a stranded boat on PS5",
                     summary="The button depends on whether the vehicle is on its roof or showing a reset prompt.",
                     steps="With the default controls, get out, stand next to the overturned car and hold Square. If a stranded boat shows RESET, hold the touch pad until the picture fades."),
                dict(title="Auto aufrichten oder Boot befreien auf der PS5",
                     summary="Bei einem umgekippten Auto und einem festgefahrenen Boot helfen unterschiedliche Tasteneingaben.",
                     steps="Steig bei Standardsteuerung aus, stell dich neben das umgekippte Auto und halte Quadrat gedrückt. Erscheint beim gestrandeten Boot RESET, halte das Touchpad gedrückt, bis das Bild ausblendet."))
    if not SIGNAL.search(title) or not re.search(r"\b(?:glitch|exploit|dupe|duplicat\w*)\b", evidence):
        return None

    # Require both a specific mechanic and an independently named action in the body.
    # A title alone, or text saying that a method does not work, never qualifies.
    if not re.search(r"\b(?:money|cash|stash bag|loot|duplication|dupe)\b", title):
        return None
    if not re.search(r"\b(?:duplicates?|doubles?|duplication|duplicating|dupe|multiply)\b", evidence):
        return None
    if not re.search(r"\b(?:stash bags?|loot bags?|bag contents|bag's value)\b", evidence):
        return None
    for term, topic, en, de in [
        (r"\b(?:ladder|climb)\b", "ladder-stash", "Climbing a ladder", "Klettern auf einer Leiter"),
        (r"\bhot dog\b", "emerald-springs-hot-dogs", "Buying a hot dog", "Kauf eines Hotdogs"),
        (r"\b(?:crouch|crouching)\b", "bag-crouch-handoff", "Crouching", "Ducken"),
        (r"\b(?:switching characters|character switch|character swap)\b", "bag-character-switch", "Switching characters", "Figurenwechsel"),
        (r"\b(?:trunk|boot of the car)\b", "bag-trunk", "Moving a bag into the trunk", "Verstauen im Kofferraum"),
        (r"\b(?:elevator|lift)\b", "bag-elevator", "Using an elevator", "Fahren mit dem Aufzug"),
    ]:
        if not re.search(term, evidence) or not re.search(term, title):
            continue
        return (topic, "loss", ["fence-narc", "fence-jewel", "fence-bills"],
                dict(title=f"{en} with a stash bag",
                     summary="A guide reports that this can duplicate the contents of a bag. The value may also drop. Check the linked procedure for your version.",
                     remedy="Keep a separate in-game save and compare the value before selling. Reload the previous save if items are missing."),
                dict(title=f"{de} mit einer Beutetasche",
                     summary="Laut einem Guide lässt sich so der Tascheninhalt verdoppeln. Der Wert kann auch sinken. Prüfe in der verlinkten Anleitung, ob der Ablauf zu deiner Version passt.",
                     remedy="Speichere vorher im Spiel auf einem freien Platz und vergleiche vor dem Verkauf den Wert. Fehlt etwas, lade den alten Spielstand."))
    return None


def parse(html, url, existing):
    if not ARTICLE.fullmatch(url):
        return None
    article = Article(html)
    if article.canonical != url or not article.title or not article.body:
        raise ValueError("unexpected guide page or canonical URL")
    title = words(" ".join(article.title))
    summary = words(article.description)
    evidence = words(" ".join(article.body))
    if not re.search(r"\b(?:gta|grand theft auto) (?:6|vi)\b", title):
        return None
    if IGNORE.search(title + " " + summary) or RETIRED.search(title + " " + summary + " " + evidence):
        return None
    if re.search(r"\b(?:never|cannot|can't|will not|does not|doesn't|won't) (?:double|dupe|duplicate|work)\b", evidence):
        return None
    hint = classify(title, evidence)
    if not hint:
        return None
    topic, risk, targets, en, de = hint
    key = "glitch-" + topic
    if any(n["id"] == key or url in n["sources"] for n in existing):
        return None
    date = datetime.date.fromisoformat(article.date[:10])
    record = dict(id=key, kind="trick", status="reported", origin="guide", risk=risk,
                  reportedOn=date.isoformat(), targets=targets, pins=[], sources=[url], en=en, de=de)
    if topic in ("bag-character-switch", "bag-crouch-handoff"):
        record.update(chapter=2, afterMission="m31-coffee-break")
    return record


def test():
    def sitemap(*links):
        return "<urlset>" + "".join(f"<url><loc>{url}</loc></url>" for url in links) + "</urlset>"
    good = "https://games.gg/grand-theft-auto-vi/guides/elevator-money-glitch/"
    assert discover(sitemap(good, good, good.replace("money", "online"), good.replace("games.gg", "games.gg.bad"),
                            good.replace("glitch", "buggy"), good.replace("auto-vi", "auto-v"))) == [good]
    pages = [f"https://games.gg/guides/sitemap-{i}.xml" for i in [3, 10, 9]]
    assert recent_pages(sitemap(*pages)) == pages[1:]
    xml = '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9"><url><loc>' + good + "</loc></url></urlset>"
    assert discover(xml) == [good]
    html = (f'<link rel="canonical" href="{good}"><time datetime="2026-12-27T18:00:00Z">'
            '<h1>GTA 6 elevator money glitch</h1><p>Use an elevator to duplicate a stash bag in this glitch.</p>')
    first = parse(html, good, [])
    assert first["en"]["summary"] and first["de"]["summary"] and first["status"] == "reported"
    assert first["risk"] == "loss" and not first["pins"] and first["reportedOn"] == "2026-12-27"
    assert not parse(html, good, [first])
    for text in ["patched out", "no longer works", "does not work", "fixed in December"]:
        assert not parse(html + f"<p>{text}</p>", good, [])
    for change in (("GTA 6", "GTA 5"), ("a stash bag", "a person"), ("duplicate", "look at"), ("GTA 6", "GTA 6 Online")):
        assert not parse(html.replace(*change), good, [])
    try:
        parse(html.replace(good, "https://example.com/"), good, [])
        raise AssertionError("accepted wrong canonical link")
    except ValueError:
        pass
    print("Guide import: discovery, bilingual reports, evidence, deduplication and exclusions OK")
