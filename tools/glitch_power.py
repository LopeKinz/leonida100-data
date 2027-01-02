"""Conservative Power Up Gaming discovery for the single-player glitch catalogue.

Only the article's own prose and actions can qualify a local bilingual template.
Unknown subjects remain candidates for human review in the daily sync.
"""
from copy import deepcopy
import datetime
from html.parser import HTMLParser
import re
from xml.etree import ElementTree

INDEX = "https://powerupgaming.co.uk/sitemap.xml"
PAGE = re.compile(r"https://powerupgaming\.co\.uk/post-sitemap([1-9][0-9]{0,4})?\.xml")
ARTICLE = re.compile(r"https://powerupgaming\.co\.uk/([0-9]{4}/[0-9]{2}/[0-9]{2})/gta-6-([a-z0-9-]{4,140})/")
SIGNAL = re.compile(r"\b(?:glitch(?:es)?|exploits?|duplication|dupe)\b")
SUBJECT = re.compile(r"\b(?:money|stash bag|loot|vaults?|banks?|weapon\w*|car\w*|vehicles?|thrax|"
                     r"boat|death|character switching|repair|collectible\w*|trophies|missions?)\b")
IGNORE = re.compile(r"\b(?:online|multiplayer|servers?|fivem|mods?|modded|modding|trainers?|cheats?|"
                    r"download\w*|hackers?|giveaway|rumou?rs?|leaks?|gta (?:5|v)|nsfw|nude\w*|nudity|"
                    r"naked|topless|bottomless|undress\w*|underwear|explicit|porn\w*|sex\w*|adult)\b")
RETIRED = re.compile(r"\b(?:patched|fixed|hotfix\w*|removed|disabled|debunk\w*|fake|hoax|false|"
                     r"no longer|not working|stopped working|never work(?:s|ed)?|not a glitch|"
                     r"(?:doesn'?t|does not|won'?t|will not|cannot|can'?t|didn'?t|did not) "
                     r"(?:work|use|duplicate|increase|retain|survive|apply)|not possible|disproven|unusable)\b")


def locations(xml, root_tag, row):
    root = ElementTree.fromstring(xml)
    if root.tag.split("}")[-1] != root_tag:
        raise ValueError("unexpected Power Up Gaming sitemap")
    urls = [e.text.strip() for e in root.findall(f"./{{*}}{row}/{{*}}loc") if e.text]
    if not urls:
        raise ValueError("empty Power Up Gaming sitemap")
    return urls


def recent_pages(xml):
    pages = {int(m[1] or "1"): url for url in locations(xml, "sitemapindex", "sitemap")
             if (m := PAGE.fullmatch(url))}
    if not pages:
        raise ValueError("missing Power Up Gaming post sitemaps")
    return [pages[n] for n in sorted(pages, reverse=True)[:2]]


def topic(url):
    m = ARTICLE.fullmatch(url)
    if not m:
        return None
    slug = m[2].replace("-", " ")
    if not SIGNAL.search(slug) or not SUBJECT.search(slug) or IGNORE.search(slug) or RETIRED.search(slug):
        return None
    try:
        day = datetime.date.fromisoformat(m[1].replace("/", "-"))
    except ValueError:
        return None
    if datetime.date(2026, 11, 19) <= day <= datetime.datetime.now(datetime.timezone.utc).date():
        return day.isoformat(), slug
    return None


def discover(xml):
    # Fixed-width dates precede each slug. Ignore query strings and other hosts.
    return sorted({url for url in locations(xml, "urlset", "url") if topic(url)}, reverse=True)


def words(parts):
    normalized = " ".join(parts).lower().replace("’", "'")
    return " ".join(re.sub(r"[-‐–—]", " ", normalized).split())


class Report(HTMLParser):
    """Exclude suggested articles, sidebars, scripts and author profiles."""

    def __init__(self, html):
        super().__init__()
        self.canonicals, self.published, self.descriptions = [], [], []
        self.title, self.body, self.actions = [], [], []
        self.depth, self.blocks, self.headings = 0, 0, 0
        self.section = self.skip = None
        self.feed(html)
        self.close()

    def handle_starttag(self, tag, attrs):
        values = dict(attrs)
        if self.skip:
            return
        if tag in ("aside", "nav", "script", "style", "template", "noscript", "footer"):
            self.skip = tag
        elif tag == "link" and values.get("rel") == "canonical":
            self.canonicals.append(values.get("href"))
        elif tag == "meta":
            content = values.get("content") or ""
            if values.get("property") == "article:published_time":
                self.published.append(content)
            if values.get("name") == "description" or values.get("property") == "og:description":
                self.descriptions.append(content)
        elif tag == "div":
            if self.depth:
                self.depth += 1
            elif "pug-prose" in (values.get("class") or "").split():
                self.depth, self.blocks = 1, self.blocks + 1
        elif tag == "h1":
            self.headings += 1
            self.section = tag
        elif self.depth and tag in ("p", "h2", "li"):
            self.section = tag
        elif tag == "p" and "pug-standfirst" in (values.get("class") or "").split():
            self.section = tag

    def handle_endtag(self, tag):
        if self.skip:
            if tag == self.skip:
                self.skip = None
        elif tag == "div" and self.depth:
            self.depth -= 1
        elif tag == self.section:
            self.section = None

    def handle_data(self, text):
        if self.skip:
            return
        if self.section == "h1":
            self.title.append(text)
        elif self.section and self.depth:
            self.body.append(text)
            if self.section == "li":
                self.actions.append(text)
        elif self.section == "p":
            self.descriptions.append(text)


# Require a matching subject in the URL and headline, the mechanism in the
# prose, then the operation in the actual instruction list, in order. The
# switch report describes two observations in prose and has no numbered list.
RULES = {
    "bag-soda": (
        ("stash bag", "soda cans"),
        ("little cuba", "filled stash bag", "jewelry", "marked bills", "change your angle"),
        ("yasmani", "buy two soda cans", "pulpo rojo", "roof", "air conditioner", "metal duct",
         "back is to the air conditioner", "drop the stash bag", "don't move", "pick up the stash bag",
         "without the character bending", "outside yasmani", "sell", "collect your stash bag")),
    "bag-porta-potty": (
        ("stash bag", "porta potty"),
        ("djb shipyard", "increase the value", "strap may reset"),
        ("two porta potties", "climb onto the right", "face the wall", "edge", "dropping the stash bag",
         "gap between the two", "bag flips", "pick up the bag without moving or looking", "increased")),
    "bag-boat": (
        ("boat", "stash bag"),
        ("pump shotgun on your back", "loot value should increase"),
        ("trailered boat", "djb shipyard in salton", "down on the d pad", "camera 3", "left foot on the ledge",
         "right shoulder", "steering wheel", "drop the stash bag", "under you on the ledge", "pick up the stash bag",
         "without you bending", "tyrone", "narcotics", "yasmani", "jewelry", "marked bills", "outside the door",
         "sell the loot", "pick up the bag")),
    "legendary-customization": (
        ("customize", "legendary weapons"),
        ("base variant", "even if you die", "close the game", "launch it again"),
        ("regular version", "install the attachments", "ammu nation", "weapon locker", "select the regular",
         "variants menu", "select the legendary", "previous menu", "unequip", "exit the weapon locker",
         "ammu nation clerk", "regular version", "equip it", "retain the attachments", "look like the legendary")),
    "switch-survival": (
        ("character switching", "avoid death"),
        ("switched to jason as soon as lucia was lethally injured", "wasted screen appeared", "control jason",
         "switched to lucia", "couldn't switch characters", "reloaded a save"), ()),
}


def ordered(text, fragments):
    pos = 0
    for part in fragments:
        start = text.find(part, pos)
        if start < 0:
            return False
        pos = start + len(part)
    return True


def parse(html, url, existing):
    candidate = topic(url)
    if not candidate or any(url in n.get("sources", []) for n in existing):
        return None
    day, slug = candidate
    r = Report(html)
    if (r.canonicals != [url] or len(r.published) != 1 or r.headings != 1
            or r.blocks != 1 or r.depth or not r.body):
        return None
    try:
        publication = datetime.datetime.fromisoformat(r.published[0].replace("Z", "+00:00"))
    except ValueError:
        return None
    if publication.date().isoformat() != day:
        return None
    title, summary, body, actions = map(words, (r.title, r.descriptions, r.body, r.actions))
    if not re.search(r"\bgta 6\b", title) or not SIGNAL.search(title) or not SIGNAL.search(body):
        return None
    evidence = " ".join((title, summary, body))
    if IGNORE.search(evidence) or RETIRED.search(evidence):
        return None
    matches = [key for key, (terms, signals, steps) in RULES.items()
               if all(t in slug and t in title for t in terms)
               and all(s in body for s in signals) and ordered(actions, steps)]
    if len(matches) != 1:
        return None
    key = matches[0]
    if any(n["id"] == "glitch-" + key for n in existing):
        return None
    return dict(id="glitch-" + key, status="reported", origin="guide", reportedOn=day,
                pins=[], sources=[url], **deepcopy(TEMPLATES[key]))


# Hand-authored bilingual content. No source prose, markup or unverified patch
# number is copied onto the device.
TEMPLATES = {
    "bag-soda": dict(
        kind="trick", risk="loss", targets=["fence-bills", "fence-jewel"],
        chapter=3, afterMission="m44-boobie-time",
        en=dict(
            title="A stash bag and two soda cans in Little Cuba",
            summary="Players report increasing the value of a full bag on the Pulpo Rojo roof across from "
                    "Yasmani’s shop. The angle matters and the trick can fail.",
            steps="Save separately. Bring jewelry or marked bills and buy two sodas at Yasmani’s. On the "
                  "roof, squeeze between the large air conditioner and the metal duct, back to the unit. "
                  "Drop the bag and pick it up without moving.",
            remedy="If you bend down, adjust your angle. Check the value, leave the bag outside Yasmani’s "
                   "shop and sell only what he offers. Retrieve the bag or reload if loot is missing.",
        ),
        de=dict(
            title="Beutetasche und zwei Getränkedosen in Little Cuba",
            summary="Auf dem Dach des Pulpo Rojo gegenüber von Yasmanis Laden soll der Wert einer vollen "
                    "Tasche steigen können. Der Winkel ist entscheidend und der Trick klappt nicht immer.",
            steps="Speichere separat. Nimm Schmuck oder markierte Scheine mit und kaufe bei Yasmani zwei "
                  "Dosen Limo. Stell dich auf dem Dach zwischen das große Klimagerät und den Metallkanal, "
                  "mit dem Rücken zum Gerät. Leg die Tasche ab und heb sie auf, ohne dich zu bewegen.",
            remedy="Bückt sich die Figur, ändere den Winkel. Prüfe den Wert, lass die Tasche vor Yasmanis "
                   "Laden und verkaufe die angezeigte Beute. Hol die Tasche zurück. Fehlt etwas, lade neu.",
        ),
    ),
    "bag-porta-potty": dict(
        kind="trick", risk="loss", targets=["fence-bills", "fence-jewel", "fence-narc"],
        en=dict(
            title="Stash bag between the portable toilets",
            summary="At DJB Shipyard, players report increasing the value of a filled bag by dropping it "
                    "into the gap between two portable toilets.",
            steps="Save separately. Find the pair on the right of the shipyard and climb onto the right "
                  "one. Face the wall and stand at the edge so the bag lands in the gap. If the bag flips "
                  "or its strap resets, pick it up without moving or looking down.",
            remedy="Check the value after each try. Adjust your position if the bag misses the gap. Reload "
                   "if it gets stuck or loses value.",
        ),
        de=dict(
            title="Beutetasche zwischen den mobilen Toiletten",
            summary="Bei DJB Shipyard soll der Wert einer gefüllten Beutetasche steigen können, wenn sie "
                    "zwischen zwei mobile Toiletten fällt.",
            steps="Speichere separat. Such rechts auf dem Werftgelände die beiden Kabinen. Klettere auf "
                  "die rechte, schau zur Wand und stell dich so an den Rand, dass die Tasche beim Ablegen "
                  "in den Spalt fällt. Kippt sie um oder springt der Gurt zurück, heb sie auf, ohne dich "
                  "zu bewegen oder hinzusehen.",
            remedy="Prüfe nach jedem Versuch den Wert. Verfehlst du den Spalt, ändere deine Position. "
                   "Bleibt die Tasche stecken oder sinkt der Wert, lade neu.",
        ),
    ),
    "legendary-customization": dict(
        kind="trick", risk="low", targets=["weapons"],
        en=dict(
            title="Legendary look with regular weapon attachments",
            summary="Players report that the regular weapon can keep its attachments while taking on the "
                    "legendary variant’s appearance. You need both versions and an Ammu-Nation with a "
                    "weapon locker.",
            steps="Install your attachments on the regular weapon. In the locker select that weapon, open "
                  "Variants and select the legendary version. Go back one menu, unequip the weapon and "
                  "leave the locker. Equip the regular version again at the counter.",
            remedy="Check the attachments before leaving. The appearance reportedly survives character "
                   "death but resets when you restart the game. Repeat the locker steps to restore it.",
        ),
        de=dict(
            title="Legendärer Look mit eigenen Waffenaufsätzen",
            summary="Die Standardwaffe soll ihre Aufsätze behalten und das Aussehen der legendären "
                    "Variante übernehmen können. Du brauchst beide Varianten und eine Ammu-Nation-Filiale "
                    "mit Waffenschrank.",
            steps="Montiere die Aufsätze an der Standardwaffe. Wähle sie im Schrank aus und wechsle unter "
                  "„Varianten“ zur legendären Ausführung. Geh ein Menü zurück, lege die Waffe ab und "
                  "verlasse den Schrank. Rüste am Verkaufstresen die Standardwaffe wieder aus.",
            remedy="Prüfe die Aufsätze. Der Look soll nach dem Tod deiner Figur erhalten bleiben, beim "
                   "Neustart des Spiels aber verschwinden. Wiederhole dann die Schritte am Schrank.",
        ),
    ),
    "switch-survival": dict(
        kind="bug", risk="progress", targets=[],
        chapter=2, afterMission="m31-coffee-break",
        en=dict(
            title="Character switch can skip the Wasted screen",
            summary="Players report briefly seeing Wasted and then walking away as the surviving partner. "
                    "Further character switches can stop working.",
            steps="Save separately before trying this. With Jason and Lucia together, switch to the other "
                  "character just as the one you control takes lethal damage.",
            remedy="If the fallen partner stays down or you cannot switch back, load the earlier save. "
                   "Keep that save until both characters are playable again.",
        ),
        de=dict(
            title="Figurenwechsel kann den Todesbildschirm überspringen",
            summary="Manche Spieler sehen kurz „Wasted“ und können mit der überlebenden Figur "
                    "weiterlaufen. Danach kann der Figurenwechsel gesperrt bleiben.",
            steps="Speichere vorher separat. Wenn Jason und Lucia zusammen unterwegs sind, wechsle genau "
                  "dann zur anderen Figur, wenn deine aktuelle Figur tödlich getroffen wird.",
            remedy="Bleibt die andere Figur liegen oder kannst du nicht zurückwechseln, lade den früheren "
                   "Spielstand. Behalte ihn, bis beide Figuren wieder spielbar sind.",
        ),
    ),
    "bag-boat": dict(
        kind="trick", risk="loss", targets=["fence-bills", "fence-jewel", "fence-narc"],
        en=dict(
            title="Stash bag on the boat trailer at DJB Shipyard",
            summary="Players report raising a filled bag’s value aboard the boat on a trailer at DJB "
                    "Shipyard in Salton. The reported setup uses a pump shotgun on your back.",
            steps="Save separately. Climb aboard and press down on the D-pad until you reach Camera 3. Put "
                  "your left foot on the ledge, right shoulder toward the wheel. Drop the bag onto the "
                  "ledge under you and pick it up. Check whether it snaps onto your back without bending "
                  "down.",
            remedy="Check the value. Leave the bag outside a suitable fence you have already unlocked. "
                   "Sell what appears, then retrieve the bag. Reload if loot is missing.",
        ),
        de=dict(
            title="Beutetasche auf dem Boot bei DJB Shipyard",
            summary="In der Werft in Salton soll sich der Wert der Beute auf einem Boot erhöhen lassen. "
                    "Such das Boot auf dem Anhänger. Im Bericht trägt die Figur eine Pumpgun auf dem "
                    "Rücken.",
            steps="Speichere separat. Steig mit gefüllter Tasche ins Boot. Drücke am Steuerkreuz nach "
                  "unten bis zu Kamera 3. Stell den linken Fuß auf den Vorsprung und dreh die rechte "
                  "Schulter zum Lenkrad. Leg die Tasche auf dem Vorsprung ab. Sie sollte beim Aufheben "
                  "ohne Bücken auf dem Rücken landen.",
            remedy="Prüfe den Wert. Lass die Tasche vor dem Laden eines passenden, bereits freigeschalteten "
                   "Hehlers liegen. Verkaufe die angezeigte Beute und hol die "
                   "Tasche zurück. Fehlt etwas, lade neu.",
        ),
    ),
}


def test():
    def sitemap(root, row, urls):
        rows = "".join(f"<{row}><loc>{url}</loc></{row}>" for url in urls)
        return f'<{root} xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{rows}</{root}>'

    site = "https://powerupgaming.co.uk/"
    pages = [site + f"post-sitemap{n}.xml" for n in ("", "9", "11", "10")]
    invalid = ["https://example.org/post-sitemap99.xml", site + "page-sitemap12.xml"]
    assert recent_pages(sitemap("sitemapindex", "sitemap", pages + invalid)) == pages[2:]
    assert recent_pages(sitemap("sitemapindex", "sitemap", pages[:2])) == pages[1::-1]
    url = site + "2026/12/29/gta-6-character-switching-glitch-avoid-death/"
    newer = site + "2026/12/30/gta-6-stash-bag-money-glitch-soda-cans/"
    excluded = [url.replace("gta-6", f"gta-6-{t}") for t in
                ("online", "nude", "topless", "mod", "mods", "multiplayer", "trainer", "patched")]
    excluded.extend((url.replace("co.uk", "co.uk.invalid"), url + "?next=abc",
                     url.replace("https:", "http:"), url.replace("2026", "2999"),
                     url.replace("12/29", "02/31"), url.replace("gta-6", "gta-5")))
    assert discover(sitemap("urlset", "url", [url, newer, newer] + excluded)) == [newer, url]
    html = (f'<link rel="canonical" href="{url}">'
            '<meta property="article:published_time" content="2026-12-29T13:00:00Z">'
            '<h1>GTA 6 character switching glitch to avoid death</h1>'
            '<div class="pug-prose post-entry"><p>A glitch report. A player switched to Jason '
            'as soon as Lucia was lethally injured. The Wasted screen appeared. They could control Jason '
            'but couldn’t switch characters until they reloaded a save. Others switched to Lucia.</p>'
            '<aside>GTA Online and unrelated patched bugs</aside></div>')
    n = parse(html, url, [])
    assert n["id"] == "glitch-switch-survival" and n["kind"] == "bug" and n["risk"] == "progress"
    assert n["chapter"] == 2 and n["afterMission"] == "m31-coffee-break"
    assert n["origin"] == "guide" and n["status"] == "reported" and n["reportedOn"] == "2026-12-29"
    assert n["sources"] == [url] and n["de"]["steps"] and n["en"]["remedy"]
    assert not parse(html, url, [n]) and not parse(html, url, [dict(n, sources=[])])
    assert not parse(html, url, [dict(n, id="glitch-manual")])
    for old, new in ((url, newer), ("2026-12-29", "2026-12-30"), ("13:00", "37:00"),
                     ("GTA 6", "GTA 6 Online"), ("GTA 6", "GTA 5"), ("characters", "games"),
                     ("reloaded a save", "<aside>reloaded a save</aside>"), ("pug-prose", "pug-more")):
        assert not parse(html.replace(old, new), url, [])
    for negative in ("This no longer works", "The glitch was fixed", "Patched", "This doesn't work",
                     "This never works", "This does not increase the value"):
        assert not parse(html.replace("A glitch", negative + ". A glitch"), url, [])
    # Synthetic fragments exercise the other subjects without storing live HTML.
    # Reversed steps or actions mentioned only in a related link must not qualify.
    assert RULES.keys() == TEMPLATES.keys()
    for key, (terms, signals, actions) in RULES.items():
        slug = "-".join(terms).replace(" ", "-")
        link = site + "2026/12/29/gta-6-glitch-" + slug + "/"
        title = "GTA 6 glitch " + " ".join(terms)
        items = "".join(f"<li>{part}</li>" for part in actions)
        fixture = (f'<link rel="canonical" href="{link}">'
                   '<meta property="article:published_time" content="2026-12-29">'
                   f'<h1>{title}</h1><div class="pug-prose"><p>Glitch. {" ".join(signals)}.</p>'
                   f'<ol>{items}</ol></div>')
        note = parse(fixture, link, [])
        assert note and note["id"] == "glitch-" + key and not note["pins"]
        assert not parse(fixture.replace(signals[0], ""), link, [])
        if actions:
            assert not parse(fixture.replace(items, "<aside>" + items + "</aside>"), link, [])
            backwards = "".join(f"<li>{part}</li>" for part in reversed(actions))
            assert not parse(fixture.replace(items, backwards), link, [])
    print("Power Up Gaming: five bilingual rules, chronology, exclusions and evidence checks OK")
