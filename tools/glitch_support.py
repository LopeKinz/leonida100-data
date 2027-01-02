"""Read Rockstar's public English GTA VI update notes offline.

Only a dated, affirmative fix can produce a record. Descriptions come from a
small bilingual vocabulary, never from unreviewed web text.
"""
from datetime import datetime
from html.parser import HTMLParser
import re
from typing import NamedTuple
from xml.etree import ElementTree


_ARTICLE = re.compile(
    r"https://support\.rockstargames\.com/(?:en-US/)?articles/[A-Za-z0-9_-]+/"
    r"(?:gtavi|gta-vi|gta-6|grand-theft-auto-vi)-"
    r"(?:title-update(?:-[a-z0-9]+)*-notes|launch-updates?)(?:-[a-z0-9]+)*/?"
)
_TITLE = re.compile(
    r"^(?:GTA\s*(?:VI|6)|Grand Theft Auto VI)\s+"
    r"(?:Title Update(?:\s+(\d+(?:\.\d+){1,3}))? Notes|Launch Updates?)\b", re.I
)


def discover(sitemap: str) -> list[str]:
    """Accept only game-specific English support articles, in sitemap order."""
    try:
        root = ElementTree.fromstring(sitemap)
    except ElementTree.ParseError as exc:
        raise ValueError("Invalid Rockstar sitemap") from exc
    if root.tag.rsplit("}", 1)[-1] != "urlset":
        raise ValueError("Expected a Rockstar URL sitemap")
    locations = root.findall("{*}url/{*}loc")
    if not any((loc.text or "").strip() for loc in locations):
        raise ValueError("Empty Rockstar sitemap")
    links = {}
    for loc in locations:
        url = (loc.text or "").strip()
        if _ARTICLE.fullmatch(url):
            links.setdefault(url.split("/articles/")[1].split("/")[0], url)
    return list(links.values())


class _Article(HTMLParser):
    """Keep list items and paragraphs separate, ignoring navigation and scripts."""
    blocks = {"li", "p", "h1", "h2", "h3", "h4", "h5", "h6", "br"}
    skip = {"script", "style", "template", "nav", "aside", "footer"}

    def __init__(self):
        super().__init__()
        self.rows = []
        self.line = []
        self.inside = self.closed = False
        self.hidden = None

    def flush(self):
        text = " ".join("".join(self.line).split())
        if text:
            self.rows.append(text)
        self.line.clear()

    def handle_starttag(self, tag, attrs):
        if tag == "article":
            if self.inside or self.closed:
                raise ValueError("Ambiguous Rockstar article")
            self.inside = True
        if self.inside and not self.hidden:
            if tag in self.skip:
                self.hidden = tag
            elif tag in self.blocks:
                self.flush()

    def handle_data(self, data):
        if self.inside and not self.hidden:
            self.line.append(data)

    def handle_endtag(self, tag):
        if self.hidden:
            if tag == self.hidden:
                self.hidden = None
        elif self.inside:
            if tag == "article":
                self.flush()
                self.inside, self.closed = False, True
            elif tag in self.blocks:
                self.flush()


def _sections(html, url):
    article = _Article()
    article.feed(html)
    article.close()
    title = _TITLE.match(article.rows[0]) if article.rows else None
    if not article.closed or not title:
        raise ValueError("Missing or unexpected Rockstar update article")
    if ("-launch-" in url) != ("launch" in title[0].lower()):
        raise ValueError("Rockstar article does not match the requested update")
    if re.search(r"\b(?:online|multiplayer)\b", article.rows[0], re.I):
        raise ValueError("Not a single-player update")
    sections = {}
    day = None
    multiplayer = False
    for line in article.rows[1:]:
        if line.startswith("["):
            date = re.match(r"^\[([A-Za-z]+ \d{1,2}, \d{4})\]", line)
            if not date:
                raise ValueError("Unrecognised Rockstar section date")
            day = datetime.strptime(date[1], "%B %d, %Y").date().isoformat()
            sections.setdefault(day, [])
            multiplayer = bool(re.search(r"\b(?:online|multiplayer)\b", line, re.I))
        elif day:
            if re.match(r"^(?:(?:GTA|Grand Theft Auto)(?:\s*(?:VI|6))?\s+)?(?:online|multiplayer)\b", line, re.I):
                multiplayer = True
            elif re.match(r"^(?:(?:GTA|Grand Theft Auto)(?:\s*(?:VI|6))?\s+)?(?:story mode|single[- ]player)\b", line, re.I):
                multiplayer = False
            # Keep the date even if every entry was multiplayer-only. Otherwise
            # a newer build number could be attributed to an older story fix.
            if multiplayer or re.search(r"\b(?:online|multiplayer)\b", line, re.I):
                sections[day].append("")
            else:
                sections[day].append(line)
    if not sections or not all(sections.values()):
        raise ValueError("No complete dated Rockstar patch sections")
    # Rockstar appends older updates to the same article. Its title does not
    # tell us the version of any historical section.
    latest = max(sections)
    for day in sorted(sections, reverse=True):
        yield day, title[1] if day == latest else None, sections[day]


class _Issue(NamedTuple):
    key: str
    pattern: str
    en: tuple[str, str]
    de: tuple[str, str]
    risk: str = "low"
    targets: tuple[str, ...] = ()


# Match the symptom, not just the subject. A vehicle with incorrect weight,
# for example, is not evidence that a vehicle disappeared.
_ISSUES = (
    _Issue("autosave", r"\b(?:not autosaving|autosaves? (?:not working|fail(?:ing|ed))|unable to autosave)\b",
           ("Autosave failed", "Rockstar corrected a problem with automatic saves."),
           ("Automatisches Speichern schlug fehl", "Rockstar behob einen Fehler beim automatischen Speichern."), "loss"),
    _Issue("game-crash", r"\b(?:the game (?:to crash|crash(?:ed|ing)|could crash|would crash)|a game crash|a crash (?:when|during|while))\b",
           ("Game crashes", "Several errors could cause the game to close unexpectedly."),
           ("Spielabstürze", "Mehrere Fehler konnten dazu führen, dass das Spiel plötzlich abstürzte."), "progress"),
    _Issue("black-screen", r"\bstuck on a black screen\b",
           ("Screen stayed black", "The screen could remain black and leave you unable to continue."),
           ("Bildschirm blieb schwarz", "Bei einem schwarzen Bildschirm konnte das Spiel hängen bleiben."), "progress"),
    _Issue("optional-progress", r"optional mission progress becoming (?:stuck|blocked)",
           ("Side quests stalled", "Some optional missions could stop progressing."),
           ("Nebenaufträge stockten", "Einige optionale Missionen ließen sich nicht fortsetzen."), "progress", ("optional",)),
    _Issue("story-unavailable", r"story missions not being available",
           ("Story missions were unavailable", "A bug could keep story missions from becoming available."),
           ("Storymissionen fehlten", "Ein Fehler konnte die Freischaltung von Storymissionen verhindern."), "progress", ("story",)),
    _Issue("progress-menu", r"progress menu entries being (?:incorrect|out of date|[^.]{0,35}not updating)",
           ("Inaccurate progress screen", "The progress menu could show incorrect or outdated entries."),
           ("Falsche Fortschrittsanzeige", "Das Fortschrittsmenü konnte falsche oder veraltete Einträge anzeigen."), "low", ("t-a-long-road",)),
    _Issue("character-invisible", r"\b(?:player models appearing|player or partner becoming) invisible\b",
           ("Invisible characters", "A character could become invisible during play."),
           ("Unsichtbare Figuren", "Eine Figur konnte im Spiel unsichtbar werden.")),
    _Issue("clothes-bag", r"jason (?:sometimes )?losing the bag containing lucia.s clothes",
           ("Lucia’s clothing bag went missing", "Jason could unexpectedly lose the bag with Lucia’s clothes."),
           ("Lucias Kleiderbeutel fehlte", "Jason konnte den Beutel mit Lucias Kleidung verlieren."), "loss"),
    _Issue("character-switch-death", r"player dying on character swap",
           ("Death on character switch", "Changing characters could cause your character to die."),
           ("Tod beim Figurenwechsel", "Beim Wechsel zwischen den Figuren konnte deine Spielfigur sterben."), "progress"),
    _Issue("character-switch-prompts", r"prompts becoming unavailable after character swaps?",
           ("Prompts vanished after a switch", "Some action prompts could disappear after changing characters."),
           ("Hinweise nach dem Wechsel verschwunden", "Nach einem Figurenwechsel konnten Eingabehinweise fehlen.")),
    _Issue("phone-apps", r"all the apps displaying as .unavailable.",
           ("Phone apps unavailable", "The in-game phone could mark every app as unavailable."),
           ("Handy-Apps nicht verfügbar", "Das Handy im Spiel konnte alle Apps als nicht verfügbar anzeigen.")),
    _Issue("phone-access", r"player being unable to take out their phone",
           ("Phone could not be opened", "A bug could prevent access to the in-game phone."),
           ("Handy ließ sich nicht öffnen", "Ein Fehler konnte den Zugriff auf das Handy im Spiel verhindern.")),
    _Issue("wanted-stuck", r"(?:unable to lose (?:their|the|a) wanted level|wanted level (?:would not clear|not clearing))",
           ("Wanted level would not clear", "A bug could keep the police search active."),
           ("Fahndung endete nicht", "Ein Fehler konnte verhindern, dass du die Polizei abschüttelst."), "progress"),
    _Issue("deadlift", r"unable to use the deadlift bar",
           ("Gym equipment unavailable", "The bar for deadlifts could stop working at the gym."),
           ("Kreuzheben im Studio blockiert", "Die Hantel für das Kreuzheben ließ sich manchmal nicht benutzen.")),
    _Issue("missing-clerks", r"store clerks? (?:not appearing|failing to spawn)",
           ("Missing shop staff", "Shop clerks could be missing from stores."),
           ("Verkaufspersonal fehlte", "In Läden konnte das Personal fehlen."), "low", ("stickups",)),
    _Issue("store-closure", r"stores where after being robbed they were either closing for too long or not closing at all",
           ("Shop hours after a robbery", "Robbed shops could stay closed too long or never close."),
           ("Öffnungszeiten nach Überfällen", "Überfallene Läden blieben teils zu lange geschlossen oder schlossen gar nicht."), "low", ("stickups",)),
    _Issue("wardrobe", r"owned clothing items disappearing from the wardrobe",
           ("Clothes missing from the wardrobe", "Clothing you already owned could disappear from the wardrobe."),
           ("Kleidung im Schrank fehlte", "Bereits erworbene Kleidung konnte aus dem Kleiderschrank verschwinden."), "loss"),
    _Issue("custom-weapons", r"not being able to take custom weapons into missions",
           ("Custom weapons left behind", "You could be prevented from taking a modified weapon into a mission."),
           ("Modifizierte Waffen blieben zurück", "Manchmal konntest du eine angepasste Waffe nicht in eine Mission mitnehmen."), "low", ("weapons",)),
    _Issue("distant-shots", r"attacks not causing damage if shooting from a long distance",
           ("Distant shots did no damage", "A hit at long range could deal no damage."),
           ("Fernschüsse ohne Schaden", "Treffer aus großer Entfernung konnten ohne Schaden bleiben."), "low", ("challenges-long-range-sniping",)),
    _Issue("fishing-overboard", r"player falling off the boat while fishing",
           ("Falling overboard", "A bug could make your character fall out of the boat while fishing."),
           ("Beim Angeln über Bord", "Ein Fehler konnte deine Figur beim Angeln vom Boot fallen lassen."), "low", ("challenges-angler", "challenges-pro-angler")),
    _Issue("joysystem", r"issues with the games available on the joysystem",
           ("JoySystem games", "Several games on the JoySystem console had issues. The patch notes do not identify individual games."),
           ("JoySystem-Spiele", "Mehrere Spiele auf der JoySystem-Konsole hatten Probleme. Die Patchnotes nennen keine einzelnen Spiele."), "low", ("videogames",)),
    _Issue("missing-vehicle", r"\bvehicles? (?:that resulted in them )?disappearing in front of (?:the player|players)\b",
           ("Vehicle disappeared", "A vehicle could vanish right in front of you."),
           ("Fahrzeug verschwand", "Fahrzeuge konnten direkt vor deinen Augen verschwinden.")),
    _Issue("vehicle-fall", r"vehicles (?:that resulted in them )?falling through the ground",
           ("Vehicles fell through the ground", "A vehicle could drop through the surface beneath it."),
           ("Fahrzeuge fielen durch den Boden", "Fahrzeuge konnten durch den Untergrund fallen.")),
    _Issue("missing-vehicle", r"\b(?:vehicles?|cars?|trucks?) (?:that resulted in them )?(?:disappearing|not (?:appearing|spawning)|failing to (?:spawn|appear)|being missing|would not spawn|(?:failed|would fail) to spawn)\b",
           ("Vehicle missing", "A vehicle could be missing from the game world."),
           ("Fahrzeug fehlte", "Ein Fahrzeug konnte in der Spielwelt fehlen.")),
    _Issue("missing-npc", r"\b(?:npcs?|mission characters?|quest givers?) (?:being missing|not (?:appearing|spawning)|failing to (?:spawn|appear)|would not spawn|(?:failed|would fail) to spawn|disappearing)\b",
           ("Missing character", "A character could be missing from the game world."),
           ("Figur fehlte", "Eine Figur konnte in der Spielwelt fehlen.")),
    _Issue("mission-trigger", r"\b(?:missions?|mission triggers?|objectives?|triggers?) (?:not (?:starting|triggering|activating)|failing to (?:start|trigger|activate)|would not (?:start|trigger|activate)|failed to (?:start|trigger|activate))\b",
           ("Mission or objective failed to start", "Rockstar fixed a problem that could stop a mission or objective from starting."),
           ("Start blieb aus", "Ein Fehler konnte den Start einer Mission oder eines Ziels verhindern."), "progress"),
)

# These symptoms are meaningful only when the game explicitly identifies the
# mission. Do not assign a generic fix to every mission in the same chapter.
_NAMED = (
    _Issue("duplicate", r"\bmission appearing twice\b",
           ("Duplicate mission", "The mission could be listed twice."),
           ("Doppelter Eintrag", "Die Mission konnte zweimal in der Liste stehen."), "progress"),
    _Issue("completion-crash", r"\bcrash(?:ed|ing)? (?:on|upon) completion\b",
           ("Crash on completion", "Finishing this mission could cause a crash."),
           ("Absturz beim Abschluss", "Am Ende dieser Mission konnte das Spiel abstürzen."), "progress"),
    _Issue("mission-trigger", r"\b(?:unable to start (?:the |this )?mission|prevented (?:players|the player) from starting (?:the |this )?mission|mission (?:would not start|failed to start))\b",
           ("Mission did not start", "A bug could block the start of this mission."),
           ("Mission startete nicht", "Ein Fehler konnte den Start dieser Mission verhindern."), "progress"),
    _Issue("progress", r"\b(?:mission (?:not progressing|progress (?:becoming )?(?:blocked|stuck))|prevent(?:ed|ing) (?:mission )?(?:progression|progress|completion)|(?:unable to|could not) (?:complete the mission|progress)|prevented (?:players|the player) from (?:progressing|completing the mission))\b",
           ("Mission progress blocked", "An error could prevent you from progressing in this mission."),
           ("Missionsfortschritt blockiert", "Ein Fehler konnte dich daran hindern, die Mission fortzusetzen."), "progress"),
)


def _normalize(text):
    return " ".join(re.sub(r"[^a-z0-9]+", " ", text.lower()).split())


def _match(line, names):
    # A list entry is either "Mission – fixed …" or "Fixed …". A heading
    # followed by unqualified observations must never confer fixed status.
    match = re.fullmatch(r"(?:(.{1,120}?)(?:\s+[-–—]\s+|:\s+))?((?:fixed|resolved)\s+.+)", line, re.I)
    if not match:
        return None
    name, fix = match.groups()
    if name and _normalize(name) not in names:
        return None
    if not name:
        named = re.search(r"\b(mission|during|completing|starting)\s+['‘“\"](.+?)['’”\"](?=\s|[.,]|$)", fix, re.I)
        if named:
            name = named[2]
            if named[1].lower() in ("completing", "starting"):
                fix = fix[:named.start()] + named[1] + " the mission" + fix[named.end():]
    mission = names.get(_normalize(name)) if name else None
    if name and not mission:
        return None
    # Do not attribute a separate sentence or an unresolved problem to the fix.
    fix = re.split(r"[.;!?]\s+|\b(?:but|however)\b", fix.lower(), 1)[0]
    if re.search(r"\b(?:not fixed|not resolved|known issue|unresolved|still occurs|will be fixed|"
                 r"warning|error message|notification|typo|description|incorrectly reported)\b", fix):
        return None
    rules = _NAMED + _ISSUES if mission else _ISSUES
    for issue in rules:
        if re.search(issue.pattern, fix):
            return issue, mission
    return None


def parse(html: str, url: str, missions: list[dict], existing: list[dict]) -> list[dict]:
    """Return new fixes and later dated recurrences, without rewriting editorial copy."""
    if not _ARTICLE.fullmatch(url):
        raise ValueError("Unexpected GTA VI support article URL")
    names = {_normalize(m["name"]): m for m in missions}
    previous = {row["id"]: row for row in existing}
    seen = {key for key, row in previous.items()
            if row.get("origin") != "support" or row.get("status") != "patched"
            or not row.get("reportedOn")}
    # Known hand-written entries predate automatic IDs. A new fix in the
    # same mission with a different symptom must remain eligible.
    if "glitch-autosave" in seen:
        seen.add("glitch-support-autosave")
    if "glitch-fully-catered-duplicate" in seen:
        seen.add("glitch-support-m81-fully-catered-duplicate")
        seen.add("glitch-support-m81-fully-catered-completion-crash")
    result = []
    for day, version, lines in _sections(html, url):
        for line in lines:
            match = _match(line, names)
            if not match:
                continue
            issue, mission = match
            prefix = mission["id"] + "-" if mission else ""
            key = "glitch-support-" + prefix + issue.key
            if key in seen:
                continue
            seen.add(key)
            if earlier := previous.get(key):
                # The same symptom may be fixed again in a later update. Keep
                # its ID, any added map pins and the earlier source references.
                if day <= earlier["reportedOn"]:
                    continue
                changed = dict(earlier, reportedOn=day,
                               sources=list(dict.fromkeys([url] + earlier["sources"])))
                changed.pop("version", None)
                if version:
                    changed["version"] = version
                result.append(changed)
                continue
            note = dict(id=key, origin="support", kind="bug", status="patched", risk=issue.risk,
                        targets=[mission["id"]] if mission else list(issue.targets),
                        pins=[], sources=[url], reportedOn=day)
            if version:
                note["version"] = version
            if mission:
                note["chapter"] = mission["chapter"]
            for lang, (title, summary) in (("en", issue.en), ("de", issue.de)):
                if mission:
                    title = f"Mission {mission['number']} ({title})"
                note[lang] = dict(title=title, summary=summary)
            result.append(note)
    return result


# An explicit patch may retire an older report. Each method needs its own
# trigger: "fixed an exploit involving bags" is ambiguous and must do nothing.
_LADDER = "glitch-ladder-stash"
_ROOF = "glitch-yasmani-rooftop-sale"
_BAG = r"(?:the (?:contents|value) of )?(?:a |their |the )?stash bags?"
_DUPLICATION = re.compile(
    rf"\b(?:(?:duplicate|duplicating|double|doubling) {_BAG}|"
    rf"{_BAG} (?:being|were|was|(?:could|would|to) be) (?:duplicated|doubled))\b"
)
_SHOP = r"(?:yasmani(?:'s)?|tropik haze)(?: shop| store)?"
_NAMED_ROOF = re.compile(rf"\b(?:{_SHOP} roof(?:top)?|roof(?:top)? (?:of|at|above) {_SHOP})\b")
_ROOF_TITLE = ("Yasmani’s rooftop sale", "Verkauf bei Yasmani mit der Tasche auf dem Dach")
_BAG_METHODS = {
    _LADDER: (r"(?:climbing|using) (?:a |the )?(?:roof(?:top)? )?ladders?",
              "Bag duplication on ladders", "Beutetaschen an Leitern verdoppeln"),
    "glitch-emerald-springs-hot-dogs": (r"(?:buying|holding|eating|purchasing) (?:a |two )?hot ?dogs?",
                                       "Hot dog money glitch", "Hotdog-Geldtrick"),
    "glitch-bag-crouch-handoff": (r"(?:handing|passing|transferring) (?:a |the )?(?:stash )?bag (?:over )?twice",
                                  "Duplicate bag on a double handoff", "Doppelte Übergabe der Beutetasche"),
    "glitch-bag-character-switch": (r"(?:swapping|switching) characters",
                                    "Bag duplication on character switch", "Beute beim Figurenwechsel verdoppeln"),
    "glitch-bag-soda": (r"(?:purchasing|holding|buying) two (?:soda cans|cans of soda)",
                         "Bag duplication with soda cans", "Beutetasche mit zwei Getränkedosen verdoppeln"),
    "glitch-bag-porta-potty": (r"dropping (?:a |the )?(?:stash )?bag between (?:two )?(?:porta-potties|portable toilets)",
                                "Bag duplication between portable toilets", "Beutetasche zwischen mobilen Toiletten verdoppeln"),
    "glitch-bag-boat": (r"(?:standing|dropping (?:a |the )?(?:stash )?bag) (?:on|in) (?:a |the )?trailered boat",
                         "Bag duplication on a boat trailer", "Beutetasche auf einem Bootstrailer verdoppeln"),
    "glitch-bag-trunk": (r"(?:putting|placing|storing) (?:a |the )?(?:stash )?bag (?:into|in) (?:a |the )?trunk",
                          "Bag duplication in a trunk", "Beute im Kofferraum verdoppeln"),
    "glitch-bag-elevator": (r"(?:using|riding) (?:an |the )?(?:lift|elevator)",
                             "Bag duplication in an elevator", "Beute im Aufzug verdoppeln"),
}


def _uncertain_roof(row, url, day):
    """A general ladder fix casts doubt on the sale, but does not confirm a fix for it."""
    updated = dict(row, status="disputed", reportedOn=day,
                   sources=list(dict.fromkeys([url] + row["sources"])),
                   en=dict(title=_ROOF_TITLE[0],
                           summary="This sale relied on duplicating loot at a ladder. Rockstar fixed ladder duplication. The effect on this sale is unclear.",
                           remedy="Keep your original in-game save and check for a report for your version."),
                   de=dict(title=_ROOF_TITLE[1],
                           summary="Für diesen Verkauf musste man Beute an einer Leiter verdoppeln. Rockstar hat den Leitertrick behoben. Ob der Verkauf noch funktioniert, ist offen.",
                           remedy="Behalte deinen ursprünglichen Spielstand in GTA VI und prüfe Berichte zu deiner Version."))
    updated.pop("version", None)
    return updated


def retirements(html, url, records):
    """Keep the original id for personal marks. Require a later, dated, specific fix."""
    if not _ARTICLE.fullmatch(url):
        raise ValueError("Unexpected patch URL")
    current = {row["id"]: row for row in records if row.get("status") in ("reported", "disputed") and row.get("reportedOn")}
    changes = {}
    for day, version, lines in _sections(html, url):
        for line in lines:
            fix = line.lower().strip().rstrip(".").replace("’", "'")
            if not re.fullmatch(r"(?:fixed|resolved) (?:an? |the )?(?:issue|exploit|bug|glitch) .{1,260}", fix):
                continue
            if re.search(r"[.;!?]|\b(?:not|never|might|unrelated|unless|but|or|instead|warning|incorrectly|prevented|"
                         r"couldn't|unable|online|visual|appeared|appearing|displayed|displaying|trying|attempting|"
                         r"crash(?:es|ed|ing)?|freeze|freezing|stuck|animation)\b", fix):
                continue
            if not _DUPLICATION.search(fix):
                continue
            matched = [key for key, (action, _, _) in _BAG_METHODS.items()
                       if re.search(r"\b(?:by|while|when|after) (?:(?:the player|players) (?:was |were )?)?" + action + r"\b", fix)]
            if _NAMED_ROOF.search(fix) and (not matched or matched == [_LADDER]):
                key = _ROOF
                en, de = _ROOF_TITLE
            elif len(matched) == 1:
                key = matched[0]
                _, en, de = _BAG_METHODS[key]
            else:
                continue
            if key == _LADDER:
                # A fix restricted to an unrelated building is not a general ladder fix.
                if re.search(r"\bladders? (?:at|in|on|during|near|inside|outside|behind|above|under)\b", fix):
                    continue
                roof = current.get(_ROOF)
                if (roof and _ROOF not in changes and day > roof["reportedOn"]
                        and re.search(r"\bladder\b", roof["en"].get("steps", ""), re.I)):
                    changes[_ROOF] = _uncertain_roof(roof, url, day)
            row = current.get(key)
            if not row or changes.get(key, {}).get("status") == "patched" or day <= row["reportedOn"]:
                continue
            replacement = dict(row, origin="support", status="patched", reportedOn=day,
                               sources=list(dict.fromkeys([url] + row["sources"])),
                               en=dict(title=en, summary="This method could duplicate a stash bag or its value. The update fixed that issue."),
                               de=dict(title=de, summary="Mit dieser Methode ließ sich eine Beutetasche oder ihr Wert verdoppeln. Das Update hat diesen Fehler behoben."))
            replacement.pop("version", None)
            if version:
                replacement["version"] = version
            changes[key] = replacement
    return list(changes.values())


def test():
    """Deterministic offline fixtures for the sync command's self-test."""
    root = "https://support.rockstargames.com/en-US/articles/"
    update = root + "Aa1/gtavi-title-update-1-20-notes-ps5"
    launch = root + "Bb2/grand-theft-auto-vi-launch-updates-ps5"
    urls = [update, launch, update, update.replace("gtavi-", "gtav-"),
            launch.replace("en-US", "de-DE"), launch.replace("vi-launch", "vice-city-launch"),
            update.replace("support.rockstargames.com", "example.com")]
    xml = '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">' + "".join(
        f"<url><loc>{url}</loc></url>" for url in urls) + "</urlset>"
    assert discover(xml) == [update, launch]
    ladder = dict(id="glitch-ladder-stash", status="reported", reportedOn="2026-12-01",
                  sources=["https://games.gg/"], pins=["map-pin"], targets=[], en={"steps": "old"}, de={"steps": "alt"})
    specific = ("<article><h1>GTAVI Title Update 1.20 Notes</h1><p>[December 8, 2026]</p>"
                "<p>Fixed an exploit that allowed players to duplicate stash bags while climbing a ladder.</p></article>")
    archived = retirements(specific, update, [ladder])
    assert not retirements(specific.replace("<p>Fixed", "<h2>GTA Online</h2><p>Fixed"), update, [ladder])
    assert not retirements(specific.replace("2026]", "2026] – Multiplayer"), update, [ladder])
    assert len(archived) == 1 and archived[0]["id"] == ladder["id"] and archived[0]["pins"] == ["map-pin"]
    assert archived[0]["status"] == "patched" and archived[0]["reportedOn"] == "2026-12-08"
    assert "steps" not in archived[0]["de"] and "steps" not in archived[0]["en"]
    assert not retirements(specific, update, archived)
    assert not retirements(specific, update, [dict(ladder, reportedOn="2026-12-09")])
    bags = [dict(ladder, id=key) for key in _BAG_METHODS]
    for phrase, target in [("holding two soda cans", "glitch-bag-soda"),
                           ("dropping the bag between two portable toilets", "glitch-bag-porta-potty"),
                           ("standing on a trailered boat", "glitch-bag-boat")]:
        one = retirements(specific.replace("climbing a ladder", phrase), update, bags)
        assert [x["id"] for x in one] == [target] and one[0]["status"] == "patched"
    for ambiguous in ("holding an item", "using a boat", "at a shipyard", "carrying a soda can"):
        assert not retirements(specific.replace("climbing a ladder", ambiguous), update, bags)
    for phrase in ["on rooftops", "while holding a hot dog", "while climbing a ladder in Online",
                   "while climbing a ladder or by using an elevator", "while climbing a ladder. It is not fixed"]:
        assert not retirements(specific.replace("while climbing a ladder", phrase), update, [ladder])

    roof = dict(ladder, id="glitch-yasmani-rooftop-sale", kind="trick", risk="loss",
                sources=["https://www.vice.com/"], en={"steps": "Climb the ladder."}, de={"steps": "Steig die Leiter hoch."})
    passive = specific.replace("allowed players to duplicate stash bags while", "resulted in stash bags being duplicated when")
    result = {r["id"]: r for r in retirements(passive, update, [ladder, roof])}
    assert result[_LADDER]["status"] == "patched" and result[_ROOF]["status"] == "disputed"
    uncertain = result[_ROOF]
    assert uncertain["sources"] == [update] + roof["sources"] and "version" not in uncertain
    assert uncertain.get("origin") != "support" and uncertain["pins"] == roof["pins"]
    assert all("steps" not in uncertain[lang] and uncertain[lang]["remedy"] for lang in ("en", "de"))
    assert not retirements(passive, update, list(result.values()))
    assert not retirements(passive, update, [dict(roof, en={"steps": "Use a different method."})])
    assert not retirements(passive, update, [dict(roof, reportedOn="2026-12-09")])
    assert not retirements(passive.replace("being duplicated", "not being duplicated"), update, [ladder, roof])
    assert not retirements(specific.replace("a ladder.", "a ladder inside a warehouse."), update, [ladder, roof])
    crash = specific.replace("allowed players to", "caused a crash when trying to")
    assert not retirements(crash, update, [ladder, roof])
    named = specific.replace("while climbing a ladder", "by climbing a ladder on Yasmani’s roof")
    direct = retirements(named, update, [ladder, roof])
    assert [r["id"] for r in direct] == [_ROOF] and direct[0]["status"] == "patched"
    later = update.replace("1-20", "1-21")
    confirmed = retirements(named.replace("December 8", "December 9").replace("1.20", "1.21"), later, [uncertain])
    assert len(confirmed) == 1 and confirmed[0]["status"] == "patched" and confirmed[0]["version"] == "1.21"
    assert confirmed[0]["sources"] == [later, update] + roof["sources"]
    assert all("steps" not in confirmed[0][lang] for lang in ("en", "de"))
    combined = passive.replace("</article>", "<p>Fixed a bug where stash bags could be duplicated on the roof of Yasmani's shop.</p></article>")
    assert {r["id"]: r["status"] for r in retirements(combined, update, [ladder, roof])} == {
        _LADDER: "patched", _ROOF: "patched"}

    missions = [dict(id="m01-test", number=1, name="Test Run", chapter=1),
                dict(id="m81-fully-catered", number=81, name="Fully Catered", chapter=4)]
    curated = [dict(id="glitch-" + k, status="patched") for k in ("autosave", "fully-catered-duplicate")]
    page = """<article><h3>GTAVI Title Update 1.20 Notes (PS5)</h3>
        <p>Last Updated: December 20, 2026</p>
        <p><strong>[December 8, 2026]</strong></p><ul>
        <li><p>Test Run &ndash; fixed an issue that resulted in an NPC not spawning</p></li>
        <li>Fixed an issue that caused the game to crash</li>
        <li>Fixed an issue that resulted in the game not autosaving correctly</li>
        <li>Fully Catered – fixed an issue that resulted in the Mission appearing twice</li>
        <li>Another Run – fixed an issue that resulted in a vehicle not appearing</li>
        <li>Reported an issue with a vehicle not appearing</li>
        <li>Fixed an audio error. A vehicle is still not appearing.</li>
        <li>Fixed an issue that resulted in vehicles having incorrect weight</li>
        <li>Fixed an issue that caused inaccurate text</li></ul>
        <script>Fixed an issue causing the player to become stuck on a black screen</script>
        <p>[November 30, 2026]</p><li>Fixed an issue that caused the game to crash</li>
        <li>Fixed issues with vehicles that resulted in them disappearing in front of the player</li>
        <li>Fixed an issue that resulted in a mission not triggering</li></article>"""
    rows = parse(page, update, missions, curated)
    mixed = page.replace("<li>Fixed an issue that caused the game to crash", "<h3>GTA Online</h3><li>Fixed an issue that caused the game to crash", 1)
    story = parse(mixed, update, missions, curated)
    assert next(r for r in story if r["id"] == "glitch-support-game-crash")["reportedOn"] == "2026-11-30"
    assert [r["id"] for r in rows] == ["glitch-support-" + s for s in (
        "m01-test-missing-npc", "game-crash", "missing-vehicle", "mission-trigger")]
    assert rows[0]["chapter"] == 1 and rows[0]["targets"] == ["m01-test"]
    assert rows[0]["reportedOn"] == "2026-12-08" and rows[0]["version"] == "1.20"
    assert rows[-1]["reportedOn"] == "2026-11-30" and "version" not in rows[-1]
    assert all(r["de"]["summary"] != r["en"]["summary"] and r["status"] == "patched" for r in rows)
    assert not parse(page, update, missions, curated + rows)
    newer = page.replace("December 8, 2026", "December 18, 2026").replace("1.20 Notes", "1.21 Notes")
    next_url = update.replace("1-20", "1-21")
    recurring = parse(newer, next_url, missions, curated + rows)
    assert [r["id"] for r in recurring] == [r["id"] for r in rows[:2]]
    assert all(r["reportedOn"] == "2026-12-18" and r["version"] == "1.21" for r in recurring)
    assert recurring[0]["sources"] == [next_url, update]
    assert not parse(page, update, missions, curated + recurring + rows[2:])
    manual = [dict(r, origin=None) for r in rows]
    assert not parse(newer, next_url, missions, curated + manual)
    extra = page.replace("</article>", """
        <li>Fixed an issue that prevented players from completing ‘Test Run’.</li>
        <li>Test Run – fixed an issue that prevented mission progression.</li>
        <li>Test Run – fixed an issue that prevented players from starting an engine.</li>
        <li>Test Run – fixed an issue that resulted in a vehicle not appearing.</li>
        <li>Fixed an issue during ‘Unknown Run’ that resulted in an NPC not appearing.</li></article>""")
    assert [r["id"] for r in parse(extra, update, missions, curated + rows)] == [
        "glitch-support-m01-test-progress", "glitch-support-m01-test-missing-vehicle"]
    old = """<article><h3>Grand Theft Auto VI Launch Updates</h3>
        <p>[November 23, 2026] - General</p><p>Fixed issues that caused the game to crash</p>
        <p>Fixed an issue that resulted in the game not autosaving correctly</p></article>"""
    assert not parse(old, launch, missions, rows + curated)
    assert all("version" not in row for row in parse(old, launch, missions, []))
    assert {r["id"] for r in parse(old, launch, missions, [])} == {"glitch-support-autosave", "glitch-support-game-crash"}
    notice = old.replace("the game not autosaving correctly", "the ‘unable to autosave’ warning displaying incorrectly")
    assert not parse(notice, launch, missions, rows)
    for markup in ("", "<article></article>", old, page.replace("GTAVI", "GTAV"),
                   page.replace("December 8", "December 48"), page.replace("</article>", ""),
                   "<article><h3>GTAVI Title Update 1.20 Notes</h3><p>[December 8, 2026]</p></article>"):
        try:
            parse(markup, update, missions, [])
        except ValueError:
            continue
        raise AssertionError("Unexpected support page accepted")
    print("Rockstar import: discovery, sections, dates, mission links, exclusions and duplicate checks OK")
