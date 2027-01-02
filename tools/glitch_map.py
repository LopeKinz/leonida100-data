"""Recognize actionable reports from Open GTA 6 Map, without fetching or editing files.

Map data © fbritoferreira and contributors, https://github.com/fbritoferreira/gta6
(CC BY 4.0, https://creativecommons.org/licenses/by/4.0/). Reports are summarized
in English and German. Only source IDs and exact Leonida point links are retained.
"""
import re

SOURCE = "https://gta6.fbritoferreira.com/data/locations.json"

# A report that has been corrected, questioned or withdrawn needs editorial review.
REVIEW = re.compile(
    r"\?|\b(?:unconfirmed|uncertain|unsure|unverified|untested|unknown|maybe|probably|possibly|supposedly|"
    r"online|multiplayer|modded|mod menu|trainer|fake|incorrect|not verified|not true|"
    r"rumou?rs?|debunked|false|outdated|out of date|obsolete|retracted|withdrawn|removed|patched|fixed|"
    r"no longer|not anymore|not sure|not tested|not confirmed|not a (?:bug|glitch)|"
    r"doesn't work|does not work|used to|i think|i guess|before (?:the )?(?:patch|update)|"
    r"cannot (?:clip|phase|glitch)|can't (?:clip|phase|glitch)|may have been|might have been|"
    r"stopped working|no evidence|doesn't happen|does not happen|not reproducible)\b"
)


def _text(value):
    if not isinstance(value, str):
        return ""
    return " ".join(value.casefold().replace("’", "'").split())


def _copy(title, summary, steps):
    return {"title": title, "summary": summary, "steps": steps}


def _recognize(place, text):
    """Return a bilingual template only when its specific trigger is present."""
    kind = place.get("kind")
    if re.search(r"\b(?:does not|doesn't|won't|will not|never) counts? (?:towards?|as) (?:a |the |your )?base[- ]jumps?\b", text):
        tower = "watson bay" in _text(place.get("name")) and "water tower" in text and "red" in text
        return "oddity", "low", ["stunts"], (
            _copy("The Watson Bay jump does not count" if tower else "This BASE jump does not count",
                  "The red light on the Watson Bay water tower looks like a BASE jump marker. Players report that jumping here leaves the counter unchanged." if tower else "Players report that this jump adds nothing to the BASE jump total.",
                  "For completion, choose a listed BASE jump and check the counter after landing."),
            _copy("Der Sprung in Watson Bay zählt nicht" if tower else "Dieser BASE-Sprung zählt nicht",
                  "Das rote Licht am Wasserturm in Watson Bay sieht wie die Markierung für einen BASE-Sprung aus. Laut Spielberichten bleibt der Zähler bei diesem Sprung unverändert." if tower else "Laut Spielberichten erhöht dieser Sprung den Zähler für BASE-Sprünge nicht.",
                  "Wähle für den Fortschritt einen BASE-Sprung von der Checkliste und prüfe nach der Landung den Zähler."))
    if kind == "food" and re.search(r"\b(?:doesn't|does not|won't|will not) count as a fast[- ]food robbery\b", text):
        return "oddity", "low", [], (
            _copy("This food stall does not count", "Players report that this stall gives no credit for a fast food robbery.",
                  "Check your counter before taking on another job."),
            _copy("Dieser Imbissstand zählt nicht", "Laut Spielberichten zählt ein Überfall hier nicht als Fast-Food-Raub.",
                  "Prüfe den Zähler, bevor du den nächsten Überfall beginnst."))
    if (kind == "watch" and "ark royal quantum" in _text(place.get("name")) and "safe" in text
            and re.search(r"\b(?:plays vr|vr (?:gamer|player))\b", text)
            and re.search(r"(?:doesn't|does not) always have the same people|different (?:residents|people|occupants)", text)):
        return "trick", "low", ["styles-uhr-34-unbekannt"], (
            _copy("Check who is home", "Different residents can appear at this house. The Ark Royal Quantum is tied to the VR player.",
                  "Look for someone using a VR headset before checking the safe."),
            _copy("Schau nach, wer zu Hause ist", "Hier können verschiedene Bewohner auftauchen. Die Ark Royal Quantum gehört zur Begegnung mit dem VR-Spieler.",
                  "Achte vor dem Öffnen des Safes auf jemanden mit einer VR-Brille."))
    if ("mission" in text and re.search(r"\b(?:bug|glitch(?:es|ed)?)\b", text)
            and re.search(r"\b(?:pick(?:ing)? (?:it |them )?up|loot(?:ing)?|collect(?:ing)?)\b", text)
            and re.search(r"\b(?:you (?:can |will )?lose (?:it|them|the loot)|(?:item|loot|pickup) (?:disappears|vanishes))\b", text)):
        return "bug", "loss", [], (
            _copy("Pickup may disappear during the mission", "Players report losing loot when collecting it here during a mission.",
                  "Save separately before starting. Leave optional loot for later."),
            _copy("Beute kann in der Mission verschwinden", "Spieler berichten, dass sie hier beim Einsammeln während einer Mission Beute verloren haben.",
                  "Speichere vor dem Start separat. Lass optionale Beute für später liegen."))
    if (re.search(r"\b(?:mission|objective|checkpoint)\b", text)
            and re.search(r"\b(?:soft[- ]?lock(?:ed|s)?|cannot progress|can't progress|won't progress|"
                          r"(?:marker|objective) (?:disappears|vanishes|is missing)|mission (?:freezes|gets stuck))\b", text)
            and re.search(r"\brestart (?:the |this |your )?(?:whole |entire )?mission\b", text)):
        return "bug", "progress", [], (
            _copy("Mission progress can stall here", "Players report that the next objective may stop working at this point.",
                  "Keep a separate save. If you cannot continue, try restarting the mission. This resets the current attempt."),
            _copy("Die Mission kann hier hängen bleiben", "Laut Spielberichten funktioniert das nächste Ziel hier manchmal nicht mehr.",
                  "Bewahre einen separaten Spielstand auf. Falls es nicht weitergeht, starte die Mission neu. Damit setzt du den laufenden Versuch zurück."))
    if kind == "loot" and "bug" in text and "stairs" in text and "left edge of the roof" in text and "boxes" in text:
        return "bug", "low", [], (
            _copy("Trouble reaching the rooftop boxes", "Players report an access problem at the top of the stairs.",
                  "Take the stairs, then follow the left edge of the roof toward the boxes."),
            _copy("Schwer erreichbare Kisten auf dem Dach", "Spieler berichten von einem Zugangsproblem am oberen Treppenende.",
                  "Geh die Treppe hoch und folge der linken Dachkante zu den Kisten."))
    if (re.search(r"\b(?:clip|phase|glitch) (?:through|into|inside) (?:the |a |this )?(?:closed |locked )?(?:wall|door|building|house|interior|garage)\b", text)
            and re.search(r"\b(?:you can|crouch|jump|park|climb|stand)\b", text)):
        return "trick", "progress", [], (
            _copy("Pass through a solid barrier", "Players report getting through a solid barrier here. You may get stuck on the other side.",
                  "Save in a separate slot before trying it. Reload that save if you get trapped."),
            _copy("Durch ein festes Hindernis gelangen", "Spieler berichten, dass sie hier durch ein Hindernis gelangt sind. Dahinter kannst du stecken bleiben.",
                  "Speichere vorher auf einem eigenen Platz. Lade diesen Spielstand, falls du feststeckst."))
    if kind != "vehicle":
        return None
    missing = re.search(r"\b(?:rare spawn|(?:isn't|is not|not) (?:there|here)|(?:doesn't|does not|won't) (?:always )?(?:spawn|appear)|"
                        r"spawn (?:as|instead)|is missing|(?:car|vehicle|truck|bike|helicopter) (?:is )?absent)\b", text)
    if missing and re.search(r"\bswitch characters? and (?:then )?switch back\b", text):
        return "trick", "low", [], (
            _copy("Missing vehicle after arriving", "Players report that switching characters can refresh the vehicle at this spot.",
                  "Switch to the other character, switch back and look again."),
            _copy("Das Fahrzeug fehlt bei der Ankunft", "Ein Figurenwechsel kann das Fahrzeug hier laut Spielberichten erscheinen lassen.",
                  "Wechsle kurz zur anderen Figur und dann zurück. Schau noch einmal nach."))
    if ((missing and re.search(r"\b(?:save (?:first )?and reload|reload (?:the |your )?(?:auto)?save)\b", text))
            or re.search(r"\b(?:save reloads?|reload(?:ing)? (?:the |your )?(?:auto)?save) (?:to appear|until it (?:spawns|appears|shows up))\b", text)):
        return "trick", "low", [], (
            _copy("Try reloading for this vehicle", "The vehicle may be missing on arrival. Players report another chance after reloading.",
                  "Save in a separate slot before reloading. Check the same location again."),
            _copy("Neuladen kann das Fahrzeug zurückbringen", "Das Fahrzeug fehlt manchmal bei der Ankunft. Laut Spielberichten kann es nach dem Laden erscheinen.",
                  "Speichere vor dem Neuladen separat. Schau anschließend am selben Ort nach."))
    if re.search(r"\b(?:always )?respawns here\b", text) and re.search(r"\b(?:can't|cannot|can not) be (?:stored|saved) in (?:a |your )?garage\b", text):
        return "trick", "low", [], (
            _copy("Return here for the vehicle", "Players report that this vehicle reappears here even though normal garage storage is unavailable.",
                  "If you lose the vehicle, check this spot again."),
            _copy("Hol das Fahrzeug hier wieder ab", "Laut Spielberichten taucht dieses Fahrzeug hier wieder auf, auch wenn du es nicht regulär in der Garage abstellen kannst.",
                  "Schau hier wieder nach, falls dir das Fahrzeug abhandenkommt."))
    return None


def _mission(text, missions):
    # Short titles such as “Moses” can also be a person. Require a mission cue.
    found = []
    for mission in missions:
        title = _text(mission.get("name"))
        if not title or not mission.get("id"):
            continue
        pattern = r'["“\x27]?' + re.escape(title) + r'["”\x27]?(?!\w)'
        if re.search(r'\b(?:during (?:the )?(?:(?:main |story )?mission )?|mission |stop in )' + pattern, text):
            found.append(mission)
    return found[0] if len(found) == 1 else None


def parse(locations: list[dict], markers: dict[str, dict], missions: list[dict], existing: list[dict]) -> list[dict]:
    """Return only new reports. Conflicting copies of a raw ID require review."""
    known = {key for note in existing for key in note.get("sourceIDs") or []}
    ids = {note.get("id") for note in existing}
    candidates = {}
    for place in locations:
        if not isinstance(place, dict):
            continue
        key = place.get("id")
        if not isinstance(key, str) or not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", key):
            continue
        marker = markers.get("map-ogm-" + key)
        if key in known or "glitch-map-" + key in ids or marker is None or marker.get("kept"):
            continue
        if candidates.setdefault(key, place) != place:
            candidates[key] = None

    result = []
    for key, place in sorted(candidates.items()):
        if not place or place.get("confidence") not in (None, "community", "verified", "confirmed"):
            continue
        if place.get("status") not in (None, "active", "community", "reported", "verified", "confirmed") or any(
                place.get(k) for k in ("deleted", "withdrawn", "outdated", "patched", "unverified")):
            continue
        text = _text(place.get("description"))
        if not text or REVIEW.search(text) or REVIEW.search(_text(place.get("name"))):
            continue
        match = _recognize(place, text)
        if not match:
            continue
        kind, risk, targets, (en, de) = match
        note = {"id": "glitch-map-" + key, "kind": kind, "risk": risk, "origin": "map",
                "status": "reported", "sourceIDs": [key], "sources": [SOURCE], "targets": targets,
                "pins": ["map-ogm-" + key], "en": en, "de": de}
        mission = _mission(text, missions)
        if place.get("kind") == "vehicle" and re.search(r"\bswitch characters? and (?:then )?switch back\b", text):
            gate = next((m for m in missions if m["id"] == "m31-coffee-break"), None)
            if gate:
                note.update(chapter=gate["chapter"], afterMission=gate["id"])
        if mission:
            targets.append(mission["id"])
            if type(mission.get("chapter")) is int:
                note["chapter"] = mission["chapter"]
        result.append(note)
    return result


def test():
    """Offline regression examples, independent of the current upstream snapshot."""
    examples = [
        ("easteregg", "A red light on the water tower does NOT count towards the BASE jumps.", "oddity"),
        ("vehicle", "If it isn't there, switch characters and switch back.", "trick"),
        ("vehicle", "Rare spawn. Save first and reload if a different car appears.", "trick"),
        ("vehicle", "It cannot be stored in a garage but always respawns here.", "trick"),
        ("scoop", "During the mission “Boobie Time” don't pick it up. It glitches and you lose it.", "bug"),
        ("event", "The objective disappears during the mission. Restart the mission to continue.", "bug"),
        ("easteregg", "Crouch at the entrance and you can clip through the wall.", "trick"),
        ("food", "It doesn’t count as a fast food robbery.", "oddity"),
        ("watch", "The man plays VR near the safe. This house doesn't always have the same people.", "trick"),
        ("loot", "Access bug. Climb the stairs and walk along the left edge of the roof to the boxes.", "bug"),
    ]
    locations = [{"id": f"spot-{i}", "name": "B&G Ark Royal Quantum" if kind == "watch" else "Watson Bay",
                  "kind": kind, "description": text} for i, (kind, text, _) in enumerate(examples)]
    markers = {"map-ogm-" + p["id"]: {} for p in locations}
    missions = [{"id": "m44-boobie-time", "name": "Boobie Time", "chapter": 3}]
    got = parse(locations + locations, markers, missions, [])
    assert len(got) == len(examples)
    assert [n["kind"] for n in got] == [kind for _, _, kind in examples]
    assert got[0]["targets"] == ["stunts"] and "Watson Bay" in got[0]["de"]["title"]
    switch = parse(locations[1:2], markers, [{"id": "m31-coffee-break", "name": "Coffee Break", "chapter": 2}], [])
    assert switch[0]["afterMission"] == "m31-coffee-break" and switch[0]["chapter"] == 2
    assert got[4]["chapter"] == 3 and got[4]["targets"] == ["m44-boobie-time"] and got[4]["risk"] == "loss"
    for i, note in enumerate(got):
        assert note["id"] == "glitch-map-spot-" + str(i) and note["sourceIDs"] == [f"spot-{i}"]
        assert note["pins"] == [f"map-ogm-spot-{i}"] and note["sources"] == [SOURCE]
        assert note["origin"] == "map" and note["status"] == "reported"
        assert note["en"].keys() == note["de"].keys() and note["en"]["summary"] != note["de"]["summary"]
    assert parse(locations[::-1], markers, missions, []) == got
    assert not parse(locations, markers, missions, got)
    assert not parse(locations, {}, missions, [])
    assert not parse(locations[:1], {"map-ogm-spot-0": {"kept": True}}, missions, [])
    assert not parse(locations[:1], markers, [], [{"id": "glitch-curated", "sourceIDs": ["spot-0"]}])
    assert not parse(locations[:1], markers, [], [{"id": "glitch-map-spot-0"}])
    assert not parse([locations[0], dict(locations[0], description="Corrected.")], markers, [], [])
    for field in ({"withdrawn": True}, {"confidence": "uncertain"}, {"status": "patched"}, {"description": None}):
        assert not parse([dict(locations[0], **field)], markers, [], [])
    for text in ("A van stuck in mud.", "Bug zapper on the wall.", "The car has a glitching radio.",
                 "An odd ball stuck up a tree.", "Reload your gun when the truck is missing.",
                 "This was patched. You can clip through the wall.", "Not sure if you can clip through the wall.",
                 "You can no longer clip through the wall.", "Save first and reload. The patch fixed the rare spawn.",
                 "Online only. You can clip through the door.", "It counts towards the BASE jumps.",
                 "5th floor, not counting the ground floor."):
        assert not parse([dict(locations[1], description=text)], markers, missions, []), text
    print("Map import: exact pins, mission links, bilingual reports, exclusions and duplicate checks OK")


if __name__ == "__main__":
    test()
