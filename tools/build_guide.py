"""Generate a local, dependency-free reader from the reviewed Leonida dataset."""
from pathlib import Path
import collections, json, html, math, re, datetime
from urllib.parse import urlparse
root = Path(__file__).resolve().parents[1] / 'data'
load = lambda name: json.loads((root/(name+'.json')).read_text(encoding='utf-8'))
manifest=load('manifest')
missions=load('missions')['missions']
glitches=load('glitches')['glitches']
knowledge=load('knowledge')
speedrun=load('speedrun')
reports=load('missions').get('codeReports',[])
markerHints=json.loads(Path(__file__).with_name('marker_hints.json').read_text(encoding="utf-8"))
safeNotes=json.loads(Path(__file__).with_name('safe_notes.json').read_text(encoding="utf-8"))
misses=load('missables')['missables']
check=load('checklist')
chapters=load('chapters')['chapters']
trophies=load('trophies')
choices=load('choices')
places=[p for p in load('places')['places'] if p['kind'] in ['district','town','place']]
sets={d['category']:d['items'] for f in manifest['files'] if f.startswith('items/') for d in [load(f[:-5])]}
items={i['id']:i for entries in sets.values() for i in entries}
names={i['id']:i['title'] for i in items.values()}
names.update({m['id']:m['name'] for m in missions})
names.update({c['id']:c['name'] for c in check['categories']})
gtavi='https://jeanropke.github.io/GTAVIMap/'
ogm='https://github.com/fbritoferreira/gta6'
notes='https://github.com/LopeKinz/leonida100-data/blob/main/tools/safe_notes.json'
layers=collections.defaultdict(list)
marks={}
for f in manifest['files']:
    if f.startswith('map/') and f not in ('map/index.json','map/wildlife.json'):
        for l in load(f[:-5])['layers']:
            for p in l['points']:
                if p.get('id'):
                    p['layer']=l.get('name') or l['key']
                    p['source']=ogm if f.endswith('open-gta6-map.json') else gtavi
                    layers[l['key']].append(p)
                    marks[p['id']]=p
distance=lambda a,b:math.hypot(a['x']-b['x'],a['y']-b['y'])*24576
def anchor(p):
    nearest = min(places,key=lambda q:distance(p,q))
    return f"{nearest['name']} · {round(distance(p,nearest))} m"
def pos(p):
    return [round(24576*p['x']-15872),round(13312-24576*p['y'])]
status={'fixed':'Fester Code','possible':'Mehrere möglich','reported':'Spielerbericht','dynamic':'Im Spiel ermittelt','none':'Ohne Zahlencode','unknown':'Unbekannt'}
safes=sorted(layers['native_keypad_safes'],key=lambda p:(list(status).index(p['codeStatus']),anchor(p)))
eggs=[p for k,v in layers.items() if k.startswith('easter_eggs_') or k=='ogm_easter_eggs' for p in v]
def numbers(mark):
    return (' · '+mark.get('code')) if mark.get('code') else ''
def clue(p):
    title=p.get('title') or p.get('layer') or 'Markierung'
    explanation=' · '+status[p['codeStatus']] if 'codeStatus' in p else ''
    return title+explanation+numbers(p)
def hint(p):
    return ' · '.join([q for q in (clue(p),p.get('desc')) if q])
def linked(i):
    return [marks[x] for x in i.get('guidePoints') or [] if x in marks]
def nearby(p,omit=()):
    matches=[]
    for group in (safes,eggs):
        candidates=sorted((distance(p,q),q['id'],q) for q in group if distance(p,q)<=250 and q.get('id')!=p.get('id') and q['id'] not in omit)
        matches.extend((d,clue(q)) for d,_,q in candidates[:4])
    return [f"{round(d)} m · {title}" for d,title in sorted(matches)]
def names_for(ids):
    return [names.get(i,i) for i in (ids or [])]
def reference(i):
    sources = (i.get('sources') or []) + [p['source'] for p in linked(i)]
    sources += [p['source'] for part in i.get('parts') or [] for p in linked(part)]
    return list(dict.fromkeys(u for u in sources if u and urlparse(u).scheme=='https' and urlparse(u).netloc))
def guide(i):
    return [('Missionscodes',i.get('guideCodes')),('Direkt zugeordnet',[hint(p) for p in linked(i)]),('Wissenswertes',i.get('trivia'))]
part_labels={}
offsets={m['continuation']:len(m.get('parts') or [m]) for m in missions if m.get('continuation')}
part_unlocks=collections.defaultdict(list)
for m in missions:
    if gate:=m.get('afterPart'):
        part_unlocks[(gate['mission'],gate['part'])].append(m['name'])
def first_requirements(i):
    # Older app versions read the full mission gate. A preparation may open earlier.
    first=(i.get('parts') or [{}])[0]
    return first.get('requires',i.get('requires'))
def prerequisites(m):
    gate=m.get('afterPart')
    required=first_requirements(m) or []
    if not gate:
        return names_for(required)
    parent=next(item for item in missions if item['id']==gate['mission'])
    number,part=next((n,p) for n,p in enumerate(parent['parts'],1) if p['id']==gate['part'])
    label=f'Nur Teil {number}'
    part_labels[label]=f'Part {number} only'
    other=names_for(key for key in required if key!=parent['id'])
    return [*other,' · '.join([parent['name'],label,part['title']])]
def steps(i):
    parts=i.get('parts') or []
    if not parts:
        yield 'Start',i.get('trigger')
        yield 'Wartezeit',i.get('wait')
        return
    if len(parts)==1 and i.get('trigger') not in (parts[0]['trigger'],parts[0].get('wait')):
        yield 'Start',i.get('trigger')
    offset=offsets.get(i['id'],0)
    seen=set(first_requirements(i) or []) if i['id'] not in items else set()
    for n,part in enumerate(parts,1):
        if offset or i.get('continuation'):
            # Keep the story step and its optional follow-ups numbered as one series.
            label=f'Teil {n+offset}'
            part_labels[label]=f'Part {n+offset}'
            label=('Freiwillig' if offset else 'Story')+' · '+label
        elif len(parts)>1:
            label=f'Teil {n} von {len(parts)}'
            part_labels[label]=f'Part {n} of {len(parts)}'
        else:
            label=None
        heading=' · '.join(s for s in (label,part['title'],part.get('character')) if s)
        lines=[]
        gates=list(part.get('requires') or [])
        if n==len(parts):
            gates.extend(i.get('requires') or [])
        added=[key for key in dict.fromkeys(gates) if key not in seen]
        if added:
            lines.append(' · '.join(['Frühestens nach',*names_for(added)]))
            seen.update(added)
        if part.get('wait'):
            lines.append(part['wait'])
        lines.append(part['trigger'])
        for pin in linked(part):
            lines.append(clue(pin))
            if pin.get('desc'): lines.append(pin['desc'])
        lines.extend(tip for tip in part.get('trivia') or [] if tip not in (i.get('trivia') or []))
        if unlocks:=part_unlocks.get((i['id'],part['id'])):
            lines.append(' · '.join(['Nach diesem Teil möglich',*unlocks]))
        yield heading,lines if len(lines)>1 else lines[0]
        if part.get('paths'):
            yield part['question'], [' · '.join([answer['title'], answer.get('wait') or answer['trigger']])
                                    for answer in part['paths']]
def ch(n):
    return 'Prolog' if n==0 else f'Kapitel {n}' if n else ''
rows=[]
contexts=collections.defaultdict(list)
def entry(kind,title,sub,fields,*,chapter=None,group=None,p=None,code=None,state=None,ref=None,spoiler=False,icon=None,link_id=None):
    row={'kind':kind,'name':title,'sub':' · '.join(str(t) for t in sub if t),'a':[[k,v] for k,v in fields if v], 'ch':chapter,'g':group,'p':pos(p) if p else None,'c':code,'s':state,'ref':ref,'hide':spoiler,'icon':icon}
    if link_id:
        contexts[link_id].append(len(rows))
    rows.append({k:v for k,v in row.items() if v is not None and v is not False and v!='' and v!=[]})
def condition(i):
    return {'unverified':'Ungeprüfte Angabe','disputed':'Widersprüchliche Angaben'}.get(i.get('status'))
def pin_sources(p):
    extra = markerHints.get(p['id'], {}).get('sources', [])
    source = safeNotes.get(p['id'].removeprefix('map-native_keypad_safes-'),{}).get('source')
    return list(dict.fromkeys([p['source'], *extra] + ([source] if source else [])))

for p in safes:
    title=p['title']
    if re.fullmatch('Safe(?: [a-f0-9]{12,})?',title):
        title='Safe · '+anchor(p).split(' · ')[0]
    entry('safes',title,[anchor(p)],[('Fundhinweis',p.get('desc')),('Marker',p['id'])],p=p,code=p.get('code'),state=p['codeStatus'],group=status[p['codeStatus']],ref=pin_sources(p)+[notes],link_id=p['id'])
for report in reports:
    entry('reports',report['name'],['Ort unbestätigt'],[('Fundhinweis',report['note'])],
          code=' / '.join(report['codes']),state='reported',group=status['reported'],ref=report['sources'])
# Mirror the app's code directory. Garages, bunkers and mission drop-offs have
# their own layers and can be missed if only keypad_doors is read.
for key, layer in layers.items():
    if key == 'native_keypad_safes': continue
    for p in layer:
        # Alternate player reports stay searchable in the full bilingual clue.
        # Avoid displaying them as equivalent codes alongside a documented PIN.
        reported = markerHints.get(p['id'], {}).get('reportedHintCodes', [])
        clues = p.get('hintCodes', [])
        primary = [clue for clue in clues if clue not in reported]
        code = p.get('code') or ' / '.join(primary or clues)
        state = 'reported' if clues and not primary and not p.get('code') else None
        if not code and key != 'keypad_doors': continue
        entry('doors',p.get('title') or p['layer'],[anchor(p)],[('Fundhinweis',p.get('desc')),('Marker',p['id'])],p=p,
              code=code,state=state,group=status.get(state),ref=pin_sources(p),link_id=p['id'])
for c in chapters:
    n=c['number']
    warnings=[i for i in misses if i.get('chapter')==n]
    deadlines=[i for i in sets['optional'] if i.get('chapter')==n and i.get('availableUntil') and not any(i['id'] in (m.get('quests') or []) for m in warnings)]
    jobs=[i['title'] for i in sets['optional'] if i.get('chapter')==n]
    story=[str(m['number']).zfill(2)+' · '+m['name'] for m in missions if m['chapter']==n]
    entry('chapters',ch(n) if n==0 else ch(n)+' · '+c['name'],[c['place']['label'],'1 Mission' if len(story)==1 else f'{len(story)} Missionen','1 Nebenjob' if len(jobs)==1 else f'{len(jobs)} Nebenjobs'],[
      ('Überblick',c.get('note')),('Vorher separat speichern',c.get('pointOfNoReturn')),
      ('Verpassbar',[m['title']+' · '+m['deadline'] for m in warnings]+[i['title']+' · vor '+names[i['availableUntil']] for i in deadlines]),
      ('Story',story),('Nebenjobs ab diesem Kapitel',jobs)],chapter=n,p=c['place'])
for m in missions:
    p=m.get('location')
    during=[i['title'] for i in misses if i.get('missionPickup') and m['id']==i.get('before')]
    before=[i['title'] for i in misses if not i.get('missionPickup') and m['id'] in [i.get('before'), *(i.get('alsoBefore') or [])]]
    before.extend(i['title'] for i in sets['optional'] if i.get('availableUntil')==m['id'] and not any(i['id'] in (d.get('quests') or []) for d in misses))
    deadline='Vor dem letzten Teil erledigen' if len(m.get('parts') or [])>1 else 'Vor dem Start erledigen'
    entry('story',m['name'],[ch(m['chapter']),m.get('character'),m.get('region')],[
      (deadline,before),('Vorher speichern', 'Separaten Spielstand anlegen.' if before or during or m.get('loses') else None),
      ('Voraussetzungen',prerequisites(m)),('Kontakt',m.get('giver')),*steps(m),('Benötigt',m.get('needs')),
      ('Während der Mission',during),('Verpassbar',m.get('missables')),('Geht verloren',m.get('loses')),('Bleibt erhalten',m.get('keeps')),*guide(m),
      ('Ablauf',m.get('description')),('Belohnungen',m.get('rewards')),('Freischaltungen',m.get('unlocks')),
      ('In der Nähe · bis 250 m Luftlinie',nearby(p,m.get('guidePoints') or []) if p else None)],chapter=m['chapter'],p=p,ref=reference(m),icon=str(m['number']).zfill(2),link_id=m['id'])
for opt in (True,False):
    for category in check['categories']:
        cid=category['id']
        if (cid=='optional')!=opt: continue
        for i in sets.get(cid,[]):
            pins=[marks[k] for k in (i.get('points') or []) if k in marks]
            p=pins[0] if len(pins)==1 else None
            chapter=i.get('chapter')
            if chapter is None and i.get('unlockedBy') and not i.get('requiresDiscovery'):
                chapter=next(m['chapter'] for m in missions if m['id']==i['unlockedBy'])
            until=i.get('availableUntil')
            goal=i.get('goal')
            if i.get('parts') and goal==i['parts'][-1]['trigger']:
                goal=None
            fields=[('Hinweis',condition(i)),('Vor dem Start von',names.get(until)),('Frühestens nach',names.get(i.get('unlockedBy'))),('Vorher erledigen',names_for(([i['after']] if i.get('after') else []) + (i.get('alsoAfter') or []))),
             ('Zeitfenster',i.get('timing')),('Zeitpunkt',i.get('chapterNote')),('Ort',i.get('location')),*steps(i),('Ziel',goal),
             *guide(i),('Tipp',i.get('tip')),('Belohnung',i.get('reward')),('Preis',i.get('price')),('Typ',i.get('kind')),
             ('Zählwert',str(i['amount']) if 'amount' in i else None)]
            if opt and p: fields.append(('In der Nähe · bis 250 m Luftlinie',nearby(p,i.get('guidePoints') or [])))
            if len(pins)>1:
                fields.append(('Markierungen',[f"{q.get('title') or q['layer']} · X {pos(q)[0]}, Y {pos(q)[1]}" for q in pins]))
            if i.get('layers') and cid=='cards':
                fields.append(('Einzelkarten',[f"{q['title']} · X {pos(q)[0]}, Y {pos(q)[1]}" for l in i['layers'] for q in layers[l]]))
            entry('quests' if opt else 'items',i['title'],[ch(chapter),i.get('character') if opt else category['name'],i.get('group'),i.get('region')],fields,chapter=chapter,p=p,group=i.get('group') if opt else category['name'],ref=reference(i),link_id=i['id'])
# Optional follow-ups stay separate from the numbered parts and their completion count.
for job in [*missions,*items.values()]:
    if job.get('parts'):
        rows[contexts[job['id']][0]]['partCount']=len(job['parts'])
    if job.get('continuation'):
        rows[contexts[job['id']][0]]['follow']=contexts[job['continuation']][0]
for i in misses:
    entry('misses',i['title'],[ch(i.get('chapter')),i.get('deadline')],[('Hinweis',condition(i)),('Zeitfenster',i.get('deadline')),('Start',i.get('trigger')),('Betrifft',names_for(i.get('quests'))),('Folge',i.get('consequence')),('Trophäe',i.get('trophyRisk')),('Details',i.get('note'))],chapter=i.get('chapter'),p=i.get('location'),ref=reference(i),link_id=i['id'])
for p in eggs:
    entry('eggs',p['title'],[p['layer'],anchor(p)],[('Fundhinweis',p.get('desc')),('Marker',p['id'])],group=p['layer'],p=p,ref=pin_sources(p),code=p.get('code'),link_id=p['id'])
for c in check['categories']:
    entry('goals',c['name'],[ch(c.get('unlockChapter')),f"{c['weight']} % Gewicht",c['summary']],[('Verfügbarkeit',c.get('unlockNote')),('Vorher',c.get('beforeContinuing')),('Start',c.get('trigger')),('Regeln',c.get('howItWorks')),('Ausrüstung',c.get('tools')),('Fortschritt',c.get('tracking')),('Tipp',c.get('tip')),('Hinweise',c.get('notes'))],chapter=c.get('unlockChapter'),ref=reference(c),link_id=c['id'])
for f in check['fences']:
    entry('fences',f['title'],[ch(f.get('chapter')),f.get('region')],[('Ort',f.get('location')),('Tipp',f.get('tip'))],chapter=f.get('chapter'),ref=reference(f),link_id=f['id'])
for t in trophies['trophies']:
    entry('trophies',t['name'],[t['grade'],ch(t.get('chapter')),str(t['gamerscore'])+' GS','Verpassbar' if t.get('missable') else None],[('Trophäe',t['description']),('Zeitpunkt',t.get('chapterNote')),('Bedingung',t.get('howToGet')),('Achtung',t.get('missableReason')),('Tipp',t.get('tips'))],chapter=t.get('chapter'),group=t['grade'],ref=reference(t),spoiler=t.get('hidden'),link_id=t['id'])
for i in choices['decisions']:
    entry('choices',i['mission'],[ch(i['chapter']),i.get('title')],[(o['choice']+(' · Empfehlung' if o.get('best') else ''),[q for q in (o.get('immediate'),o.get('longTerm')) if q]) for o in i['options']],chapter=i['chapter'],ref=reference(i),spoiler=True)
for i in choices['systems']:
    entry('choices',i['name'],['Spielsystem'],[('Einfluss',i.get('howItChanges')),('Auswirkungen',i.get('effects'))],ref=reference(i),spoiler=True)
for i in choices['endings']:
    entry('endings',i['name'],['Finale'],[('Bedingungen',i.get('requirements')),('Ausgang',i.get('outcome')),('Trophäen',i.get('trophies')),('Einordnung',choices.get('endingsNote'))],ref=reference(i),spoiler=True)
glitch_status={'documented':'Dokumentiert','reported':'Spielerbericht','patched':'Behoben','disputed':'Umstritten'}
glitch_kinds={'bug':'Fehler','trick':'Trick','oddity':'Besonderheit'}
glitch_risks={'progress':'Fortschritt gefährdet','loss':'Verlustrisiko','missable':'Verpassbar'}
target_topics={'fence':'loot','bankjobs':'loot','vaults':'loot','vehicles':'vehicles',
               'races':'vehicles','racegold':'vehicles','weapons':'equipment'}
def report_topics(note):
    # An explicit empty list also overrides the default inferred from the targets.
    if 'topics' in note:
        return note['topics']
    return sorted({target_topics[key] for target in note['targets']
                   if (key:=target.partition('-')[0]) in target_topics})

date_labels={'Datum unbekannt':'Date unknown'}
mission_numbers={m['id']:m['number'] for m in missions}
map_reports='https://gta6.fbritoferreira.com/data/locations.json'
for note in glitches:
    # Keep these links explicit. A nearby building may belong to a different mission.
    gate=note.get('afterMission')
    targets=([gate] if gate else [])+note['targets']
    linked_rows=list(dict.fromkeys(i for key in targets for i in contexts[key]))
    pin_rows=[i for key in note['pins'] for i in contexts[key]]
    for i in set(linked_rows+pin_rows):
        rows[i].setdefault('links',[]).append(len(rows))
    patched=note['status']=='patched'
    disputed_trick=note['status']=='disputed' and note['kind']=='trick'
    fields={'Was passiert':'summary','Laut Bericht' if disputed_trick else 'Vorgehen':'steps','Abhilfe':'remedy'}
    reported=note.get('reportedOn')
    date_label='Behoben am' if patched else 'Veröffentlicht am'
    date_summary='Datum unbekannt'
    if reported:
        date_de=datetime.date.fromisoformat(reported).strftime('%d.%m.%Y')
        date_summary=f'{date_label} {date_de}'
        date_labels[date_summary]=('Fixed on ' if patched else 'Published on ')+reported
    version=note.get('version')
    if version=='1.003.001':
        version='PS5 '+version
    sources=reference(note)
    if (note.get('sourceIDs') or note.get('origin')=='map') and map_reports not in sources:
        sources.append(map_reports)
    if not sources:
        raise ValueError(f"{note['id']} needs a source")
    entry('glitches',note['en']['title'],[ch(note.get('chapter')),
        f"Nach Mission {mission_numbers[gate]}" if gate else None,
        glitch_kinds[note['kind']],None if patched else glitch_risks.get(note['risk']),date_summary],[
        ('Frühestens nach',names.get(gate)),
        ('Hinweis','Dieser Trick ist umstritten. Verlass dich beim Weiterspielen nicht darauf.' if disputed_trick else None),
        *((label,note['en'].get(key)) for label,key in fields.items()),
        ('Spielversion',version),(date_label,reported),
        ('Herkunft','Automatisch aus der verlinkten Quelle übernommen.' if note.get('origin') else None)],
        chapter=note.get('chapter'),group=glitch_status[note['status']],ref=sources,
        spoiler=any(rows[i].get('hide') for i in linked_rows))
    row=rows[-1]
    row.update(issue=note['kind'],risk=note['risk'],status=note['status'])
    if note['kind']=='trick' and note['status'] in ('reported','documented') and (note['en'].get('steps') or '').strip():
        row['trick']=True
        row['topics']=report_topics(note)
    # Keep translations local. Two reports may share an English title or phrase
    # yet require different German copy, and neither should change a mission name.
    row['nameDe']=note['de']['title']
    row['fieldsDe']={label:note['de'][key] for label,key in fields.items() if note['en'].get(key)}
    if reported:
        row['reportedOn']=reported
        row['fieldsDe'][date_label]=date_de
    if note.get('sourceIDs'):
        row['sourceIDs']=note['sourceIDs']
    if gate:
        row['after']=contexts[gate][0]
    if linked_rows:
        row['links']=linked_rows
    for key in note['pins']:
        p=marks[key]
        title=p.get('title','')
        if not title or re.search(r' [a-f0-9]{8,}$',title):
            title='Markierung'
        row.setdefault('spots',[]).append({'name':title,'sub':anchor(p),'p':pos(p),'ref':pin_sources(p)})

# Keep handbook text on its own row. Article titles can also occur in the
# dictionary as mission names and may have a different translation there.
topics={
    'basics':'Einstieg','money':'Geld & Betriebe','combat':'Kampf & Polizei','vehicles':'Fahrzeuge',
    'activities':'Aktivitäten','completion':'100 % & Trophäen','people':'Figuren & Gruppen',
    'regions':'Regionen & Stadtteile','culture':'Radio & Kultur','technical':'Plattformen & Editionen',
    'secrets':'Geheimnisse','speed':'Speedrun','controls':'Steuerung',
}
def german_date(iso):
    return datetime.date.fromisoformat(iso).strftime('%d.%m.%Y')

def handbook_entry(kind,data,group,fields,checked,chapter,refs):
    entry(kind,data['en']['title'],[group,ch(chapter)],
          [(label,data['en'].get(key)) for label,key in fields]+[('Stand',checked)],
          chapter=chapter,group=group,ref=list(dict.fromkeys(refs)),
          spoiler=data.get('spoiler'),link_id=data['id'])
    row=rows[-1]
    row['nameDe']=data['de']['title']
    row['fieldsDe']={label:data['de'][key] for label,key in fields if data['en'].get(key)}
    row['fieldsDe']['Stand']=german_date(checked)
    if data.get('keywords'):
        row['keywords']=data['keywords']
    return row

def connect_guide(keys,backlink_only=False):
    # Glitch links have their own risk and version filters. Keep these separate.
    index=len(rows)-1
    for i in dict.fromkeys(i for key in keys for i in contexts[key]):
        if not backlink_only:
            rows[index].setdefault('related',[]).append(i)
        rows[i].setdefault('related',[]).append(index)

def guide_spot(key):
    p=marks[key]
    name=p.get('title') or p['layer']
    if re.search(r' [a-f0-9]{8,}$',name):
        name=p['layer']
    spot={'name':name,'sub':anchor(p),'p':pos(p),'ref':pin_sources(p)}
    # Reuse the primary codes and confidence labels in the access directory.
    for i in contexts[key]:
        if rows[i]['kind'] in ('safes','doors') and rows[i].get('c'):
            spot.update({k:rows[i][k] for k in ('c','s','g') if k in rows[i]})
            break
    return spot

strategies_at=collections.defaultdict(list)
for article in knowledge['entries']:
    row=handbook_entry('knowledge',article,topics[article['group']],
         [('Kurz erklärt','summary'),('Details','steps'),('Hinweis','note')],
         knowledge['checked'],article.get('chapter'),article['sources'])
    connect_guide(key for field in ('missions','items','categories') for key in article.get(field,[]))
    if pins:=article.get('pins'):
        row['spots']=[guide_spot(key) for key in pins]
        connect_guide(pins,backlink_only=True)
    if article['group']=='speed':
        row['strategy']=True
        for key in article.get('pins',[])+article.get('items',[]):
            strategies_at[key].append(len(rows)-1)

def duration(seconds):
    minutes,ms=divmod(round(seconds*1000),60000)
    hours,minutes=divmod(minutes,60)
    seconds,ms=divmod(ms,1000)
    return f'{hours}:{minutes:02}:{seconds:02}'+(f'.{ms:03}' if ms else '')

for run in speedrun['categories']:
    key=run['id']
    chapter=int(key[2:]) if key.startswith('ch') else None
    group='Kapitel' if chapter else 'Herausforderungen' if key in ('street-sweeper','jumps') else 'Story'
    refs={run['source']:'Regeln'}
    if route:=run.get('routeSource'):
        refs[route]='Safecodes' if run.get('stops') else 'Community-Splits'
    ref=run.get('reference')
    if ref:
        refs[ref['source']]='Geprüfter Lauf'
    row=handbook_entry('speedrun',run,group,
        [('Zeitnahme starten','start'),('Zeitnahme stoppen','finish'),('Vorgaben','notes')],
        speedrun['checked'],chapter,refs)
    row['refLabels']=refs
    if ref:
        on=ref.get('accessible')
        row['a'].extend([['Referenzzeit',duration(ref['seconds'])],['Datum des Laufs',ref['date']],
                         ['Zeit geprüft am',ref['checked']]])
        row['fieldsDe'].update({'Datum des Laufs':german_date(ref['date']),'Zeit geprüft am':german_date(ref['checked'])})
        if on is not None:
            row['a'].append(['Konsole','Barrierefreiheit eingeschaltet' if on else 'Barrierefreiheit ausgeschaltet'])
    if run.get('startsAt') and run.get('endsAt'):
        window=[datetime.datetime.fromisoformat(run[k].replace('Z','+00:00')).astimezone(datetime.timezone.utc)
                for k in ('startsAt','endsAt')]
        row['a'].append(['Wettbewerbszeitraum (UTC)',' – '.join(t.strftime('%Y-%m-%d %H:%M') for t in window)])
        row['fieldsDe']['Wettbewerbszeitraum (UTC)']=' – '.join(t.strftime('%d.%m.%Y %H:%M') for t in window)
    connect_guide(run[k] for k in ('article','start','finish') if run.get(k))
    if sequence:=run.get('missions'):
        # Preserve the route order, which can differ from story numbering.
        row['splits']=[contexts[k][0] for k in sequence]
        cues={cue['mission']:cue for cue in speedrun.get('cues',[]) if key in cue['modes']}
        if cues:
            def reminders(lang):
                return [f"#{int(k[1:3])} · {cues[k][lang]}" for k in sequence if k in cues]
            row['a'].append(['Hinweise unterwegs',reminders('en')])
            row['fieldsDe']['Hinweise unterwegs']=reminders('de')
            row['ref']=list(dict.fromkeys(row['ref']+[u for cue in cues.values() for u in cue['sources']]))
    if key=='jumps':
        jumps=run.get('itinerary') or sorted((k for k in items if k.startswith('stunts-stunt-jump-')),key=lambda k:int(k.rsplit('-',1)[1]))
        targets=[]
        for jump in jumps:
            p=marks[items[jump]['points'][0]]
            x,y=pos(p)
            targets.append(' · '.join([names[jump],p.get('title') or anchor(p),f'X {x}, Y {y}']))
            row['ref'].extend([*reference(items[jump]),*pin_sources(p)])
        row['a'].append(['Sprungorte',targets])
        row['ref']=list(dict.fromkeys(row['ref']))
    if stops:=run.get('stops'):
        if order:=run.get('itinerary'):
            stops=sorted(stops,key=lambda s:order.index(s['item']))
        # Only the safe explicitly attached to a stop is relevant. Never guess
        # from proximity, and never convert its combination to a number.
        row['spots']=[]
        for stop in stops:
            spot=guide_spot(stop['pin'])
            if names[stop['item']]!=spot['name']:
                spot['sub']=names[stop['item']]+' · '+spot['sub']
            if safe:=stop.get('safe'):
                spot['safe']=contexts[safe][0]
                if stop.get('bonus'): spot['bonus']=True
            if doors:=stop.get('doors'):
                spot['doors']=[contexts[door][0] for door in doors]
            targets=[x for x in stop.values() if isinstance(x,str)]+stop.get('doors',[])
            local_tips=list(dict.fromkeys(i for target in targets for i in strategies_at[target]
                                          if i not in row.get('related',[])))
            if local_tips:
                spot['related']=local_tips
            row['spots'].append(spot)
        connect_guide([s['item'] for s in stops]+[s['safe'] for s in stops if s.get('safe')]+[d for s in stops for d in s.get('doors',[])],backlink_only=True)

labels={'safes':'Safes','knowledge':'Spielwissen','speedrun':'Speedrun','doors':'Zugänge','reports':'Fundberichte','chapters':'Kapitelplan','story':'Missionen','quests':'Nebenjobs','misses':'Verpassbares','glitches':'Glitches & Tipps','eggs':'Easter Eggs','goals':'100 %','items':'Checkliste','fences':'Hehler','trophies':'Trophäen','choices':'Entscheidungen','endings':'Enden'}
notesde={'fixed':'Die Karte nennt eine feste Kombination. Führende Nullen gehören zum Code.','possible':'Das Spiel wählt eine der angegebenen Kombinationen aus.','reported':'Aus Spielerberichten. Die Kombination kann in deinem Spiel abweichen.','dynamic':'Das Spiel legt den Code fest. Achte auf Hinweise in der Umgebung.','none':'Kein Zahlencode hinterlegt. Für den Zugang können weitere Bedingungen gelten.','unknown':'Die Quellen nennen keine eindeutige Kombination oder Öffnungsmethode.'}
labels_en=dict(zip(labels,('Safes','Game guide','Speedrun','Access codes','Reports','Chapter plan','Missions','Side jobs','Missables','Glitches & tips','Easter eggs','100%','Checklist','Fences','Trophies','Choices','Endings')))
labels_en['all']='All sections'
notes_en={
'fixed':'The map lists a fixed code. Include any leading zeros.',
'possible':'The game selects one of the combinations listed here.',
'reported':'Reported by players. The code may be different in your game.',
'dynamic':'The game sets the code. Look around for clues.',
'none':'No numeric code listed. You may still need to meet other conditions.',
'unknown':'No confirmed combination or opening method in the sources.'}
en={
 **date_labels,
 **part_labels,
 'Einstieg':'Getting started','Geld & Betriebe':'Money & businesses','Kampf & Polizei':'Combat & police',
 'Aktivitäten':'Activities','100 % & Trophäen':'100% & trophies','Figuren & Gruppen':'Characters & groups',
 'Regionen & Stadtteile':'Regions & districts','Radio & Kultur':'Radio & culture','Plattformen & Editionen':'Platforms & editions',
 'Geheimnisse':'Secrets','Steuerung':'Controls','Kurz erklärt':'Summary','Stand':'As of',
 'Herausforderungen':'Challenges','Zeitnahme starten':'Start timing','Zeitnahme stoppen':'Stop timing','Vorgaben':'Requirements',
 'Hinweise unterwegs':'Route reminders',
 'Referenzzeit':'Reference time','Datum des Laufs':'Run date','Zeit geprüft am':'Time checked on','Konsole':'Console',
 'Barrierefreiheit eingeschaltet':'Accessibility settings on','Barrierefreiheit ausgeschaltet':'Accessibility settings off',
 'Wettbewerbszeitraum (UTC)':'Entry window (UTC)','Safecodes':'Safe codes','Geprüfter Lauf':'Verified run',
 'Community-Splits':'Community splits','Sprungorte':'Jump locations','Trainingssplits':'Practice splits',
 'Strategien':'Strategies','Alle Missionen':'All missions','Mit Kartenpunkt':'With a location','Nur Regeln':'Rules only',
 'Mehrere Teile':'Multiple parts','Mit Fortsetzung':'With follow-up','Freiwillig':'Optional','Freiwillige Fortsetzung':'Optional follow-up',
 'Nach diesem Teil möglich':'Available after this part','Vor dem letzten Teil erledigen':'Finish before the last part',
 'Neueste Tricks':'Latest tricks','Geld & Beute':'Money & loot','Fahrzeuge':'Vehicles','Waffen & Ausrüstung':'Weapons & gear',
 'Dokumentiert':'Documented','Behoben':'Patched','Umstritten':'Disputed','Fehler':'Bug','Besonderheit':'Oddity',
 'Fortschritt gefährdet':'Progress at risk','Verlustrisiko':'Risk of loss','Was passiert':'What happens','Vorgehen':'Steps',
 'Abhilfe':'Workaround','Spielversion':'Game version','Veröffentlicht am':'Published on','Behoben am':'Fixed on',
 'Laut Bericht':'Reported method','Herkunft':'Origin','Alle Hinweise':'All tips',
 'Automatisch aus der verlinkten Quelle übernommen.':'Automatically added from the linked source.',
 'Dieser Trick ist umstritten. Verlass dich beim Weiterspielen nicht darauf.':'This trick is disputed. Do not rely on it for progress.',
 **{f'Nach Mission {n}':f'After mission {n}' for n in mission_numbers.values()},
 'Fehler und Abhilfe':'Bugs and fixes','Tricks':'Tricks','Besonderheiten':'Oddities','Mit Risiko':'With risks',
 'Fester Code':'Fixed code','Mehrere möglich':'Several possible','Spielerbericht':'Player report','Im Spiel ermittelt':'Set in game','Ohne Zahlencode':'No numeric code','Unbekannt':'Unknown',
 'Ort unbestätigt':'Exact location unconfirmed', 'Markierung':'Marker','Ungeprüfte Angabe':'Unverified','Widersprüchliche Angaben':'Conflicting reports','Separaten Spielstand anlegen.':'Create a separate save.',
 'Missionscodes':'Mission codes','Direkt zugeordnet':'Linked locations','Wissenswertes':'Good to know','Fundhinweis':'Where to look','Überblick':'Overview','Vorher separat speichern':'Create a separate save beforehand',
 'Verpassbar':'Missable','Nebenjobs ab diesem Kapitel':'Side jobs from this chapter','Vor dem Start erledigen':'Finish before starting','Vorher speichern':'Save beforehand','Während der Mission':'During the mission',
 'Voraussetzungen':'Prerequisites','Kontakt':'Contact','Wartezeit':'Wait time','Benötigt':'Required','Geht verloren':'Lost','Bleibt erhalten':'Kept','Ablauf':'Walkthrough',
 'Belohnungen':'Rewards','Freischaltungen':'Unlocks','In der Nähe · bis 250 m Luftlinie':'Nearby · within a 250 m radius','Hinweis':'Note','Vor dem Start von':'Before starting',
 'Frühestens nach':'Available after','Vorher erledigen':'Finish first','Zeitpunkt':'When','Ort':'Location','Ziel':'Objective','Tipp':'Tip','Belohnung':'Reward','Preis':'Price','Typ':'Type',
 'Zählwert':'Value','Markierungen':'Markers','Einzelkarten':'Individual cards','Zeitfenster':'Time window','Betrifft':'Related jobs','Folge':'Consequence','Trophäe':'Trophy',
 'Verfügbarkeit':'Availability','Vorher':'Before continuing','Regeln':'Rules','Ausrüstung':'Equipment','Fortschritt':'Progress','Hinweise':'Notes','Bedingung':'Requirement',
 'Achtung':'Warning','Empfehlung':'Recommended','Spielsystem':'Game mechanic','Einfluss':'What affects it','Auswirkungen':'Effects','Bedingungen':'Requirements','Ausgang':'Outcome',
 'Trophäen':'Trophies','Einordnung':'Context','Prolog':'Prologue','Kapitel':'Chapter','Alle Safes':'All safes','Alle Kategorien':'All categories','Alle Gruppen':'All groups','Mit Codeangabe':'With codes','Alle Kapitel':'All chapters','Ohne Kapitel':'No chapter',
 'Spielkoordinaten':'Game coordinates','Quellen':'Sources'
}
de=load('i18n/de')
de.update({
    'Platinum':'Platin','Silver':'Silber','Hidden encounters':'Versteckte Begegnungen','Partner activities':'Gemeinsame Aktivitäten','Chapter 1 errands':'Besorgungen in Kapitel 1',
    **{f'Chapter {n} optional jobs':f'Nebenjobs in Kapitel {n}' for n in range(2,5)},
    'Kill Arnold':'Arnold töten','Spare Arnold':'Arnold verschonen','Spare Felipe':'Felipe verschonen','Incapacitate Omar':'Omar außer Gefecht setzen',
    'Tower path':'Weg durch den Turm','Relationship between Jason and Lucia':'Beziehung zwischen Jason und Lucia','Criminal profile':'Kriminelles Profil',
    'Family Savings':'Familienersparnisse','Professional bonuses and Perfect Heist':'Profibonusse und „Perfect Heist“','Wanted level and cash in missions':'Fahndungslevel und Bargeld in Missionen',
    'Best ending: everyone survives':'Bestes Ende · Alle überleben','Jason takes the fall':'Jason nimmt die Schuld auf sich','Failed Escape':'Gescheiterte Flucht',
    'No Surrender':'Keine Kapitulation','Jason escapes with Rocco':'Jason flieht mit Rocco','The Sacrifice: Stay Down':'Das Opfer · Bleib unten',
    "Mendez's deal: buried in the Swamp":'Mendez’ Deal · Im Sumpf begraben','How many endings there are':'Wie viele Enden gibt es?',
})
de.update(load('i18n/de'))
totalcodes=sum(bool(s.get('code')) for s in safes)
stamp=datetime.datetime.fromisoformat(manifest['updated'].replace('Z','+00:00')).strftime('%d.%m.%Y')
counts=collections.Counter(r['kind'] for r in rows)
print('Rows:',len(rows),counts)
def encoded(v):
    return json.dumps(v,ensure_ascii=False,separators=(',',':')).replace('<','\\u003c').replace('\u2028','\\u2028').replace('\u2029','\\u2029')
page=r'''<!doctype html>
<html lang="de">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<meta name="color-scheme" content="dark">
<meta name="referrer" content="no-referrer">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; img-src data:">
<title>Leonida · GTA VI Spielguide</title>
<style>
*{box-sizing:border-box}html{--bg:#0b1821;--panel:#132633;--light:#1d3443;--line:#2c414e;--cream:#fcf5e3;--low:#b5c5ce;--mint:#78e1cc;--coral:#ff987c;--gold:#ffd886;color:var(--cream);background:var(--bg);font:16px/1.5 -apple-system,BlinkMacSystemFont,"Segoe UI",sans-serif}body{margin:0 auto;width:min(1140px,100%);padding:24px clamp(14px,4vw,36px) 50px}button,input,select{font:inherit;color:inherit;min-height:44px;background:var(--panel);border-radius:11px;border:1px solid var(--line);padding:8px 13px;min-width:0}button,select,summary,input[type=checkbox]{cursor:pointer}button,summary,select{touch-action:manipulation}button:hover,select:hover{border-color:var(--mint)}a{color:var(--mint);text-underline-offset:3px}a:hover{color:white}button:focus-visible,summary:focus-visible,input:focus,select:focus,a:focus-visible{outline:2px solid var(--mint);outline-offset:3px}p,h1,h2,h3{margin:0}svg{display:block}[hidden]{display:none!important}.hero{position:relative;overflow:hidden;border-radius:22px;background:linear-gradient(116deg,#102d3a 13%,#214554 58%,#875357);isolation:isolate;border:1px solid #49626a;margin-bottom:20px}.hero:after{content:"";position:absolute;inset:0;pointer-events:none;background:linear-gradient(90deg,transparent 58%,#ffb67213);z-index:-1}.vista{position:absolute;height:100%;right:0;bottom:0;z-index:-2;color:#0b212d}.intro{padding:clamp(20px,4vw,38px)}.kicker{display:flex;align-items:center;gap:11px;font-size:12px;letter-spacing:2.4px;font-weight:800;color:#a6f1de}.kicker:before{content:"";width:20px;height:2px;background:currentColor}h1{font:italic 700 clamp(58px,8.5vw,97px)/1.07 Georgia,serif;letter-spacing:-.06em;margin-bottom:14px}.stats{display:flex;gap:8px 22px;align-items:center;flex-wrap:wrap;font-size:15px;color:#d9e3e5}.stats b{font-variant-numeric:tabular-nums;color:#fff4d9}.stats span{white-space:nowrap}.layout{display:grid;grid-template-columns:230px minmax(0,1fr);gap:clamp(18px,3vw,34px);align-items:start}nav{display:flex;flex-direction:column;gap:3px;position:sticky;top:14px;max-height:calc(100vh - 28px);overflow:auto;padding:3px}.tab{display:flex;gap:10px;justify-content:space-between;align-items:center;border-color:transparent;background:none;font-size:15px;font-weight:650;min-height:43px;text-align:left}.tab small{font-size:12px;font-variant-numeric:tabular-nums;font-weight:500;opacity:.81}.tab[aria-pressed=true]{color:#102431;background:var(--mint)}main{min-width:0}.toolbar{background:var(--bg);padding:3px 0 12px}.search{display:flex;align-items:center;gap:10px}.field{position:relative;flex:1;min-width:0}.field svg{position:absolute;left:15px;top:14px;color:var(--low)}#query{width:100%;padding:11px 12px 11px 45px;font-size:16px;background:var(--panel);border-color:#49616d}#query::placeholder{color:var(--low)}.filters{display:flex;gap:8px;margin-top:10px}.filters select{max-width:100%;flex:auto;background:var(--panel);font-size:15px}.switch{display:flex;align-items:center;gap:7px;min-height:44px;font-size:14px;font-weight:600;white-space:nowrap;padding:0 6px;margin-left:auto}.switch input{min-height:0;width:18px;height:18px;accent-color:var(--mint)}h2{font-weight:760;font-size:clamp(23px,3vw,30px);letter-spacing:-.04em}.heading{display:flex;align-items:baseline;gap:16px;justify-content:space-between;margin:9px 0 4px}#count{font-size:14px;font-weight:600;color:var(--mint);white-space:nowrap}#description{font-size:14px;margin-bottom:18px;color:var(--low)}.record{background:var(--panel);border:1px solid var(--line);border-radius:14px;margin-bottom:9px;overflow:hidden}.record[open]{border-color:#5e8a92}.record>summary{list-style:none;padding:17px 18px;display:grid;grid-template-columns:minmax(0,1fr) auto 14px;align-items:center;gap:13px}.record>summary::-webkit-details-marker{display:none}.record summary:hover,.record[open]>summary{background:#19303e}.arrow{font-size:22px;font-weight:400;line-height:1;color:var(--low);justify-self:end}.arrow:before{content:"+"}.record[open] .arrow:before{content:"−"}.title{font-size:17px;line-height:1.26;display:block;font-weight:670;letter-spacing:-.015em;overflow-wrap:anywhere}.sub{color:var(--low);font-size:14px;display:block;margin-top:5px;line-height:1.38;overflow-wrap:anywhere}.num,.type{color:var(--mint);font-size:13px;font-weight:700;letter-spacing:.04em;margin-right:8px}.type{display:block;margin-bottom:5px}.num{font-family:ui-monospace,monospace}.right{display:grid;justify-items:end;gap:4px}code{color:var(--mint);font:700 20px/1.12 ui-monospace,"SFMono-Regular",Consolas,monospace;letter-spacing:1px;-webkit-user-select:all;user-select:all}.badge{color:var(--low);font-size:12px;font-weight:650}.fixed{color:var(--mint)}.possible,.dynamic{color:var(--gold)}.reported,.unknown{color:var(--coral)}.detail{padding:0 18px 19px;font-size:15px;overflow-wrap:anywhere}.detail h3{margin:18px 0 3px;color:var(--mint);font-size:14px;letter-spacing:.01em}.detail p{white-space:pre-line}.detail ul{padding:0 0 0 18px;margin:3px 0}.detail li+li{margin-top:5px}.detail li::marker{color:#7a929f}.codes{display:flex;flex-wrap:wrap;gap:7px;margin:18px 0 8px}.codes code{padding:10px 12px;border-radius:10px;background:var(--bg);font-size:22px}.source{display:flex;flex-wrap:wrap;gap:2px 12px;margin-top:8px}.source a{font-size:13px;padding:7px 0;overflow-wrap:anywhere}.point{font:14px ui-monospace,monospace;margin-top:14px;color:var(--low)}#more,#unlock{background:var(--mint);color:var(--bg);font-weight:700;margin:10px 0;width:100%}#empty{border:1px dashed #516875;padding:24px 16px;border-radius:14px;color:var(--low);text-align:center}.end{display:flex;justify-content:center;gap:15px;margin-top:10px}.end button{font-size:14px;color:var(--low)}footer{border-top:1px solid var(--line);padding-top:20px;margin-top:32px;color:var(--low);font-size:13px}footer p+p{margin-top:10px}noscript h2{margin-top:20px}noscript summary{padding:10px 0}noscript details{border-bottom:1px solid var(--line)}noscript p{margin-bottom:12px}noscript+*{min-width:0}
@media(max-width:820px){body{padding-top:14px}.hero{margin-bottom:10px}.layout{display:block}nav{position:relative;top:auto;flex-direction:row;gap:4px;overflow-x:auto;padding:4px 2px 8px;scrollbar-width:thin}.tab{flex:none;padding-inline:12px;background:var(--panel)}.vista{right:-70px}.stats{gap:6px 12px;font-size:14px}.record>summary{padding:15px 14px;gap:10px}.detail{padding-inline:14px}.filters{flex-wrap:wrap}.filters select{flex:1}.filters select:only-of-type{max-width:70%}.switch{margin-left:0}.hero:after{background:linear-gradient(90deg,#102d3a8a 30%,transparent 100%)}}
@media(max-width:560px){.hero{border-radius:16px}.intro{padding:19px 16px 16px}.kicker{font-size:10px;letter-spacing:1.6px}.vista{height:92%;right:-29px;bottom:12px}.stats{position:relative;z-index:0;font-size:12px;gap:6px 12px}.stats:before{content:"";position:absolute;inset:-14px -17px -18px;z-index:-1;background:linear-gradient(transparent,#0b212df5 38%)}h1{font-size:54px;margin-bottom:18px}.tab{font-size:14px}.search{gap:6px}.search>button{padding-inline:10px;font-size:14px}.record .title{font-size:16px}.sub{font-size:13px}.right{max-width:95px;text-align:right}.record summary code{font-size:18px}.badge{font-size:11px}.heading{margin-top:5px}.filters{gap:6px}.filters select{padding-inline:8px;font-size:14px}.switch{font-size:13px;padding:0}.switch input{margin:0}.filters.hasBoth .switch{flex-basis:100%}.filters.hasBoth select{flex:1}.record>summary{padding:15px 12px;gap:8px}.detail{font-size:15px}}@media(max-width:370px){.stats{font-size:11px;gap:5px 8px}.intro{padding-inline:12px}.title{font-size:15px!important}.right{max-width:74px}.vista{right:-55px}}
#lang{position:absolute;top:10px;right:12px;padding:5px 13px;border-radius:22px;border-color:#86c5bd;background:#122e39eb;color:#ccfff1;font-weight:650;font-size:14px;letter-spacing:.1px}#lang:hover{background:#1b3d4c}#lang:focus-visible{outline-offset:1px}@media(max-width:370px){#lang{font-size:13px;top:7px;right:7px;padding-inline:10px}.kicker{gap:7px;letter-spacing:1px}}
.related{border-top:1px solid var(--line);margin-top:5px}
.related>summary{padding:10px 0;color:var(--cream);font-weight:600;min-height:44px}
.related>.detail{padding:0 0 12px 12px;border-left:2px solid var(--line)}
.related .detail>h3:first-child{margin-top:5px}
.related .badge{margin-left:8px}.disputed{color:var(--gold)}.documented{color:var(--mint)}
.related code,noscript code{font-size:16px;margin-left:8px}.type{overflow-wrap:anywhere}
#runBar select{flex:1;min-width:0}#strats{font-size:14px;font-weight:650;color:var(--mint);border-color:var(--mint)}
#strats[aria-pressed=true]{color:var(--bg);background:var(--mint)}
.detail ol{padding-left:2em}.detail ol li::marker{font-variant-numeric:tabular-nums}
.detail ol .related{border:0}.detail ol .related>summary{padding-block:6px}
noscript section{overflow-wrap:anywhere}noscript h3,noscript h4{margin:1em 0 .4em}
noscript :is(ul,ol){padding-left:1.75em}noscript .source{margin-bottom:1em}
</style>
</head>
<body>
<header class="hero">
<svg class="vista" viewBox="0 0 510 228" aria-hidden="true">
<defs>
<linearGradient id="sun" x2="0" y2="1"><stop stop-color="#ffe2a1"/><stop offset="1" stop-color="#fa745c"/></linearGradient>
<clipPath id="disc"><circle cx="327" cy="127" r="95"/></clipPath>
<path id="palm" d="M5 163Q30 74 0 0Q33 40 14 163M0 0Q24 -35 67 -8L43 -13 45 -16 35 -15 29 -15 20 -10Q42 -13 58 21L45 13 43 7 39 12 30 5 26 0 24 4 14 0Q31 10 26 45L21 37 22 29 18 32 12 20 9 10 6 14 0 2Q-8 22 -6 33L-10 29 -10 43 -14 40 -16 53Q-26 8 -3 0L-26 10 -30 7 -33 15 -45 21 -49 19 -62 31Q-52 -4 -10 -4Q-45 -3 -59 -18L-37 -15 -25 -19 -15 -15 -9 -12Q-33 -30 -19 -52L-18 -38 -11 -37 -7 -28 -5 -37 1 -29Z"/>
</defs>
<g fill="url(#sun)" clip-path="url(#disc)"><path d="M208 31H433V130H208ZM204 134H437V148H204ZM204 153H437V165H204ZM204 171H437V181H204ZM204 188H437V195H204ZM204 202H437V207H204Z"/></g>
<g stroke="#ffca91" fill="none" stroke-width="2" opacity=".8"><path d="M141 122q9 -5 16 2q6 -10 15 -8M161 92q10 -4 17 2q8 -11 18 -8M285 80q8 -3 13 1q8 -9 14 -6"/></g>
<g fill="currentColor"><path d="M90 228L200 216 284 219 360 207 408 209 490 196 510 199V228Z"/><use href="#palm" transform="translate(406 60) scale(1.11) rotate(5)"/><use href="#palm" transform="translate(477 100) scale(-.76 .76) rotate(3)"/><use href="#palm" transform="translate(225 151) scale(.5) rotate(-8)"/></g>
</svg>
<div class="intro"><div class="kicker" id="kicker">GTA VI · Spielguide</div><h1>Leonida</h1>
<div class="stats"><span><b>__SAFES__</b> Safes</span><span><b>__CODES__</b> <span id="codesLabel">mit Codeangaben</span></span><span><b>__STORY__</b> <span id="storyLabel">Missionen</span></span></div></div>
<button hidden id="lang" lang="en" aria-label="Switch to English">English</button>
</header>
<noscript>
<p><a href="#de">Deutsch</a> · <a href="#en" lang="en">English</a></p>
<p><a href="#knowledge">Spielwissen</a> · <a href="#speedrun">Speedrun</a> · <a href="#de-safes">Safes</a> · <a href="#de-story">Missionen</a> · <a href="#de-glitches">Glitches</a></p>
<p lang="en"><a href="#en-knowledge">Game guide</a> · <a href="#en-speedrun">Speedrun</a> · <a href="#en-safes">Safes</a> · <a href="#en-story">Missions</a> · <a href="#en-glitches">Glitches</a></p>
<p>Mit JavaScript stehen auch alle Filter und Einträge zur Verfügung.</p>
<p lang="en">Open this file with JavaScript enabled for all entries and filters.</p>
__FALLBACK__</noscript>
<section class="layout" hidden id="reader">
<nav aria-label="Bereiche" id="tabs"></nav>
<main>
<div class="toolbar" id="tools">
<div class="search"><div class="field"><svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><circle cx="10" cy="10" r="7"/><path d="m15 15 6 6"/></svg><input id="query" type="search" autocapitalize="off" autocomplete="off" spellcheck="false" aria-label="Diesen Bereich durchsuchen"></div><button id="all">Überall</button></div>
<div class="filters" id="filters"><select id="group" aria-label="Gruppe oder Codestatus"></select><select id="ch" aria-label="Kapitel"></select><label class="switch"><input type="checkbox" id="spoiler"><span id="spoilerLabel">Spoiler zeigen</span></label></div>
<div class="filters" hidden id="runBar"><button id="strats"></button><select id="mission" aria-label="Strategien nach Mission"></select></div>
</div>
<div class="heading"><h2 id="title"></h2><span id="count" aria-live="polite"></span></div>
<p id="description"></p><div id="results"></div>
<button hidden id="more"></button>
<div hidden id="empty"></div>
<button hidden id="unlock">Spoiler einblenden</button>
<div class="end"><button id="reset">Filter zurücksetzen</button><button id="up">Nach oben ↑</button></div>
</main></section>
<footer id="footerDe">
<p><strong>Leonida · Stand __DATE__</strong> · Inoffizieller GTA VI Guide auf Basis von <a href="https://github.com/LopeKinz/leonida100-data" target="_blank" rel="noopener noreferrer">Leonida 100% Data</a>. Deutsche Missionsnamen sind teilweise redaktionelle Übersetzungen. Eigennamen von Geschäften und Orten bleiben erhalten. Einzelne Beschreibungen wurden maschinell vorübersetzt. Einträge aus Fanquellen können sich widersprechen oder je nach Spielstand abweichen. Storydetails in geöffneten Einträgen können Handlungsverläufe verraten.</p>
<p>Kartendaten von <a href="https://jeanropke.github.io/GTAVIMap/" target="_blank" rel="noopener noreferrer">Jean Ropke · GTAVIMap</a> und <a href="https://github.com/fbritoferreira/gta6" target="_blank" rel="noopener noreferrer">Open GTA 6 Map</a> © 2026 fbritoferreira und Mitwirkende, <a href="https://creativecommons.org/licenses/by/4.0/" target="_blank" rel="noopener noreferrer">CC BY 4.0</a>. Koordinaten umgerechnet, Beschreibungen redigiert, überlappende Angaben verknüpft. Ortsnamen und Abstände sind Näherungen. Alle Rechte an GTA VI liegen bei den jeweiligen Rechteinhabern.</p>
<p>Die Suche funktioniert offline. Nur beim Öffnen eines Quellenlinks ist eine Verbindung nötig. Dieser Guide liest oder ändert keine Spielstände.</p>
</footer>
<footer id="footerEn" hidden lang="en">
<p><strong>Leonida · Updated __DATE_EN__</strong> · Unofficial GTA VI guide based on <a href="https://github.com/LopeKinz/leonida100-data" target="_blank" rel="noopener noreferrer">Leonida 100% Data</a>. Fan sources may disagree and details can vary by playthrough. Some German names are editorial translations. Expanded entries can reveal story events.</p>
<p>Map data by <a href="https://jeanropke.github.io/GTAVIMap/" target="_blank" rel="noopener noreferrer">Jean Ropke · GTAVIMap</a> and <a href="https://github.com/fbritoferreira/gta6" target="_blank" rel="noopener noreferrer">Open GTA 6 Map</a> © 2026 fbritoferreira and contributors, <a href="https://creativecommons.org/licenses/by/4.0/" target="_blank" rel="noopener noreferrer">CC BY 4.0</a>. Coordinates converted, descriptions edited and overlapping entries linked. Place names and distances are approximate. All rights to GTA VI belong to their respective owners.</p>
<p>Search works offline. Only source links need a connection. This guide never reads or modifies game saves.</p>
</footer>
<script>
const entries=__ROWS__, labelsDe=__LABELS__, labelsEn=__LABELS_EN__, notesDe=__NOTES__,notesEn=__NOTES_EN__;
const deText=__DE__, enText=__EN__;
function translated(text,de){
 if(typeof text!=='string')return text;
 const dict=de?deText:enText;
 if(Object.prototype.hasOwnProperty.call(dict,text))return dict[text];
 if(text.includes(' · '))return text.split(' · ').map(s=>translated(s,de)).join(' · ');
 if(de && text.startsWith('vor '))return 'vor '+translated(text.slice(4),true);
 if(de)return text.replace(/^Door ([a-f0-9]{12,})$/,'Tür $1');
 return text.replace(/^Kapitel (\d+)$/,'Chapter $1').replace(/^(\d+) Missionen$/,'$1 missions').replace(/^1 Mission$/,'1 mission')
   .replace(/^(\d+) Nebenjobs$/,'$1 side jobs').replace(/^1 Nebenjob$/,'1 side job').replace(/^([\d.]+) % Gewicht$/,'$1% weight').replace(/^vor /,'before ');
}
function localize(r,de){
 const t=s=>translated(s,de);
 const name=r.nameDe?(de?r.nameDe:r.name):t(r.name);
 const a=(r.a||[]).map(([k,v])=>{
   if(r.fieldsDe?.[k])return [t(k),de?r.fieldsDe[k]:v];
   return [t(k),k==='Marker'?v:Array.isArray(v)?v.map(t):t(v)];
 });
 return {...r,name,sub:t(r.sub),groupName:t(r.g),a,spots:r.spots?.map(p=>localize(p,de))};
}
const german=entries.map(r=>localize(r,true)),english=entries.map(r=>localize(r,false));
let isGerman=true,rows=german,labels=labelsDe,notes=notesDe,tips;
const say=(de,en)=>isGerman?de:en, tr=s=>translated(s,isGerman);
const countByKind={}, $=id=>document.getElementById(id);
const tipsDe={
 knowledge:'Wähle ein Thema oder suche auf Deutsch und Englisch. Öffne einen Artikel für die passenden Missionen, Orte und Quellen. Storydetails mit Spoilerwarnung bleiben zunächst verborgen.',
 speedrun:'Wähle eine Mission für passende Strategien. Die Zeit läuft auch beim Laden. Splits helfen beim Üben. Referenzzeiten gelten für den angegebenen Stand. Prüfe vor dem Einreichen die verlinkten Regeln.',
 safes:'__CODES__ Safes haben eine oder mehrere Codeangaben. Öffne einen Eintrag für Varianten, Hinweise und Spielkoordinaten. Die Entfernung bezieht sich auf den nächsten benannten Ort.',
 doors:'Türen, Garagen und Rätsel. Lies den Hinweis zum jeweiligen Zugang, bevor du den Code ausprobierst.',
 reports:'Für diese Angaben fehlen eindeutige Kartenpunkte. Die Kombination kann von deinem Spielstand abweichen.',
 chapters:'Öffne dein Kapitel für Fristen und Aufgaben. Die Reihenfolge der Story ist eine Orientierung, manche Missionen lassen sich parallel starten.',
 story:'Wähle „Mehrere Teile“ für Aufgaben mit Pausen. Öffne eine Mission, um den nächsten Schritt und mögliche Verluste zu sehen.',
 quests:'Das Kapitel ist eine Orientierung. Anrufe, frühere Aufträge und Tageszeit können den Start verschieben.',
 misses:'Einträge mit eigenem Warnhinweis. Weitere befristete Nebenjobs findest du im Kapitelplan.',
 glitches:'Prüfe die Spielversion und speichere vor riskanten Versuchen separat. Spielerberichte können je nach Version und Spielstand abweichen.',
 eggs:'Der Abstand bezieht sich auf den nächsten benannten Ort. Die Hinweise im Eintrag helfen dir bei der Suche.',
 goals:'So wird jede der 35 Kategorien gewertet. In der Checkliste findest du die einzelnen Aufgaben und Sammelobjekte.',
 items:'Einzelne Einträge für die 100-%-Liste. Wähle eine Kategorie, um zum Beispiel Flamingos oder Karten zu finden.',
 fences:'Wo du die Beute verkaufen kannst und ab wann die Kontakte in der Story auftauchen.',
 trophies:'Trophäen, Bedingungen und Xbox-Gamerscore. Geheime Trophäen bleiben bis zur Freigabe ausgeblendet.',
 choices:'Optionen und Auswirkungen im Überblick. Die Empfehlungen stammen aus den jeweiligen Ratgebern.',
 endings:'Die Zahl der Enden variiert je nach Quelle und Zählweise. Hier stehen die in Leonida erfassten Varianten.',
 all:'Alle freigegebenen Bereiche. Du kannst auf Deutsch und Englisch suchen.'
};
const tipsEn={
 knowledge:'Pick a topic or search in English and German. Open an article for related missions, places and sources. Articles marked as spoilers stay hidden until you enable them.',
 speedrun:'Choose a mission for matching strategies. Timing includes loads. Use splits to practise. Reference times reflect the date shown. Check the linked rules before submitting a run.',
 safes:'__CODES__ safes have one or more listed codes. Open a record for alternatives, clues and game coordinates. Distances are measured from the nearest named location.',
 doors:'Doors, garages and puzzles. Read the clue for each entrance before trying the code.',
 reports:'These reports have no reliable pin. The combination may vary in your game.',
 chapters:'Open your chapter for deadlines and tasks. Story order is a guide. Some missions can run in parallel.',
 story:'Choose “Multiple parts” for missions with breaks. Open a mission to see the next step and what you might lose.',
 quests:'The chapter is a rough guide. Calls, earlier jobs and time of day can affect when you can start.',
 misses:'These tasks have their own warnings. Check the chapter plan for other time-sensitive side jobs.',
 glitches:'Check your game version and use a separate save before trying anything risky. Player reports may vary by version and save.',
 eggs:'Distances are measured from the nearest named location. Open an entry for clues.',
 goals:'See how each of the 35 categories counts towards 100%. The checklist lists individual tasks and collectibles.',
 items:'Tasks for the 100% checklist. Choose a category to find flamingos, cards or other collectibles.',
 fences:'Where to sell loot and when the contacts appear in the story.',
 trophies:'Trophies, requirements and Xbox Gamerscore. Hidden trophies stay concealed until you enable spoilers.',
 choices:'Options and their consequences. Recommendations come from the linked guides.',
 endings:'Sources differ on how many endings there are. These are the variants listed in Leonida.',
 all:'All unlocked sections. Search in English or German.'
};
const norm=s=>String(s).replace(/[ßẞ]/g,'ss').normalize('NFD').replace(/[\u0300-\u036f]/g,'').toLowerCase().replace(/[’'“”]/g,'').replace(/[^a-z0-9]+/g,' ').trim();
const text=r=>[labelsDe[r.kind],labelsEn[r.kind],r.name,r.sub,r.groupName,r.c,r.icon];
const missionText=m=>'mission '+Number(m.icon)+' '+m.icon+' '+m.name;
const searchable=(r,locale)=>[...text(r),...(r.keywords||[]),JSON.stringify(r.a.filter(f=>f[0]!=='Marker')),
 ...(r.follow==null?[]:[locale[r.follow].name,JSON.stringify(locale[r.follow].a)]),
 ...(r.spots||[]).flatMap(p=>[p.name,p.sub,p.c,locale[p.safe]?.name,locale[p.safe]?.c,locale[p.doors?.[0]]?.c]),
 ...(r.splits||[]).map(i=>missionText(locale[i])),
 ...(r.links||(r.kind==='knowledge'?r.related:null)||[]).filter(i=>!locale[i].hide).map(i=>{
   const link=locale[i];
   return link.kind==='story'?missionText(link):link.name;
 })].join(' ');
const hay=german.map((r,i)=>norm(searchable(r,german)+' '+searchable(english[i],english)));
function rank(r,words){
 const matches=s=>words.every(w=>s.includes(w));
 if(r.c && matches(r.c))return 0;
 if((r.spots||[]).some(p=>[p.c,rows[p.safe]?.c,rows[p.doors?.[0]]?.c].some(c=>c&&matches(c))))return 0;
 if(matches(norm(r.name)))return 1;
 const direct=(r.a||[]).filter(f=>!f[0].startsWith(say('In der Nähe','Nearby'))&&f[0]!=='Marker');
 return matches(norm([...text(r),JSON.stringify(direct)].join(' ')))?2:3;
}
rows.forEach(r=>countByKind[r.kind]=(countByKind[r.kind]||0)+1);
const strategyCount=rows.filter(r=>r.strategy).length;
countByKind.speedrun+=strategyCount;
let kind='safes', hits=[], shown=0;
function element(tag,text,cls){
 const e=document.createElement(tag); if(text!=null)e.textContent=text; if(cls)e.className=cls; return e;
}
const tabs={};
for(const [key,text] of Object.entries(labels)){
 const b=element('button',text,'tab');
 if(key!=='all') b.append(element('small',countByKind[key]));
 b.onclick=()=>{selectKind(key);if($('tools').getBoundingClientRect().top<0)$('tools').scrollIntoView()};
 tabs[key]=b;$('tabs').append(b);
}
function options(el,items){
 el.replaceChildren();
 for(const [text,value] of items) el.add(new Option(tr(text),value));
 el.hidden=items.length<2;
}
const trickGroups=new Set(['@latest','@loot','@vehicles','@equipment']);
const multipart=r=>!!r.partCount||r.follow!=null;
// Strategies are the same articles in both tabs. Global search lists each once.
const inSection=r=>r.kind===kind||(kind==='speedrun'&&r.strategy);
function selectKind(next,keep=false,filters=null){
 kind=next;
 for(const [key,b] of Object.entries(tabs)) b.setAttribute('aria-pressed',String(key===kind));
 if(!keep)$('query').value='';
 $('title').textContent=labels[kind];
 $('query').placeholder=kind==='safes'?say('Ort, Name oder Code','Place, name or code'):kind==='all'?say('Alle Bereiche durchsuchen','Search all sections'):say(labels[kind]+' durchsuchen','Search '+labels[kind].toLowerCase());
 $('description').textContent=tips[kind];
 const active=rows.filter(inSection);
 const groups=Array.from(new Set(active.map(r=>r.g).filter(Boolean)));
 const extras=[];
 if(kind==='safes')extras.push(['Mit Codeangabe','@codes']);
 else groups.sort((a,b)=>tr(a).localeCompare(tr(b),say('de','en')));
 if(active.some(multipart))extras.push(['Mehrere Teile','@parts']);
 if(active.some(r=>r.follow!=null))extras.push(['Mit Fortsetzung','@follow']);
 $('runBar').hidden=kind!=='speedrun';
 $('mission').replaceChildren();
 if(kind==='speedrun'){
   extras.push(['Nur Regeln','@rules'],['Mit Kartenpunkt','@mapped']);
   const ids=new Set(active.filter(r=>r.strategy).flatMap(r=>r.related||[]).filter(i=>rows[i].kind==='story'));
   const names=Array.from(ids).sort((a,b)=>a-b).map(i=>['#'+rows[i].icon+' · '+rows[i].name,String(i)]);
   options($('mission'),[['Alle Missionen',''],...names]);
   $('mission').setAttribute('aria-label',say('Strategien nach Mission','Strategies by mission'));
   $('strats').textContent=tr('Strategien')+' · '+strategyCount;
 }
 if(kind==='glitches')extras.push(['Neueste Tricks','@latest'],['Geld & Beute','@loot'],['Fahrzeuge','@vehicles'],['Waffen & Ausrüstung','@equipment'],
  ['Fehler und Abhilfe','@bug'],['Tricks','@trick'],['Besonderheiten','@oddity'],['Mit Risiko','@risk']);
 options($('group'),[[kind==='safes'?'Alle Safes':kind==='items'?'Alle Kategorien':kind==='glitches'?'Alle Hinweise':'Alle Gruppen',''],...extras,
   ...groups.map(g=>[kind==='speedrun'&&g==='Speedrun'?'Strategien':g,g])]);
 const chapters=Array.from(new Set(active.map(r=>r.ch).filter(n=>n!=null))).sort();
 const list=chapters.map(n=>[n===0?'Prolog':'Kapitel '+n,String(n)]);
 if(chapters.length && active.some(r=>r.ch==null))list.push(['Ohne Kapitel','none']);
 options($('ch'),[['Alle Kapitel',''],...list]);
 $('filters').classList.toggle('hasBoth',!$('ch').hidden&&!$('group').hidden);
 $('all').hidden=kind==='all';
 if(filters){$('group').value=filters.group;$('ch').value=filters.chapter;$('mission').value=filters.mission||''}
 render();
}
function acceptsGroup(r,group){
 if(!group)return true;
 if(group==='@codes')return !!r.c;
 if(group==='@parts')return multipart(r);
 if(group==='@follow')return r.follow!=null;
 if(group==='@rules')return r.kind==='speedrun';
 if(group==='@mapped')return r.strategy&&r.spots?.length;
 if(!group.startsWith('@'))return r.g===group;
 if(group==='@trick')return !!r.trick;
 if(trickGroups.has(group))return !!r.trick&&(group==='@latest'?!!r.reportedOn:r.topics.includes(group.slice(1)));
 if(r.status==='patched')return false;
 if(group==='@risk')return ['progress','loss','missable'].includes(r.risk);
 return group==='@'+r.issue;
}
function render(){
 const words=norm($('query').value).split(' '), group=$('group').value, chapter=$('ch').value, allow=$('spoiler').checked;
 const mission=$('mission').value;
 $('strats').setAttribute('aria-pressed',String(group==='Speedrun'));
 const gated=!allow && (kind==='choices'||kind==='endings');
 let hiddenArticle=false;
 hits=gated?[]:rows.filter((r,i)=>{
   if(kind!=='all' && !inSection(r))return false;
   if(mission&&(!r.strategy||!r.related?.includes(Number(mission))))return false;
   if(!acceptsGroup(r,group))return false;
   if(chapter && chapter!==String(r.ch==null?'none':r.ch))return false;
   if(!words.every(w=>/^\d{4,8}$/.test(w)?(' '+hay[i]+' ').includes(' '+w+' '):hay[i].includes(w)))return false;
   if(!allow&&r.hide){
     if(kind==='knowledge'||kind==='speedrun')hiddenArticle=true;
     return false;
   }
   return true;
 });
 if(trickGroups.has(group))hits.sort((a,b)=>(b.reportedOn||'').localeCompare(a.reportedOn||''));
 else if(words[0]&&hits.length<350)hits.sort((a,b)=>rank(a,words)-rank(b,words));
 else if(kind==='speedrun')hits.sort((a,b)=>Number(!!a.strategy)-Number(!!b.strategy));
 if(kind==='glitches')$('description').textContent=trickGroups.has(group)?say('Neueste Veröffentlichungen zuerst. Spielerberichte können je nach Version abweichen.','Newest publications first. Player reports may vary by version.'):tips.glitches;
 $('count').textContent=gated?say('Geschützt','Hidden'):hits.length.toLocaleString(say('de-DE','en-US'))+say(' Treffer',hits.length===1?' result':' results');
 $('results').replaceChildren();shown=0;
 $('empty').hidden=hits.length!==0;
 $('empty').textContent=gated?say('Dieser Bereich verrät Folgen von Entscheidungen und mögliche Enden.','This section reveals consequences of choices and possible endings.'):say('Keine passenden Einträge. Versuche einen englischen Ortsnamen oder entferne einen Filter.','No results. Try a place name or remove a filter.');
 if(hiddenArticle&&!hits.length)$('empty').textContent=say('Passende Artikel enthalten Spoiler.','Matching articles contain spoilers.');
 $('unlock').hidden=!gated&&!hiddenArticle;
 more();
}
function more(){
 const next=Math.min(hits.length,shown+40),fragment=document.createDocumentFragment();
 for(;shown<next;shown++)fragment.append(card(hits[shown]));
 $('results').append(fragment);
 const remaining=hits.length-shown;
 $('more').hidden=!remaining;
 $('more').textContent=say('Weitere '+Math.min(40,remaining)+' anzeigen · '+remaining+' übrig','Show '+Math.min(40,remaining)+' more · '+remaining+' left');
}
function card(r){
 const root=element('details',null,'record'), head=element('summary'), info=element('div');
 if(kind==='all') info.append(element('span',labels[r.kind],'type'));
 if(kind==='speedrun'&&r.strategy){
   const names=(r.related||[]).map(i=>rows[i]).filter(x=>x.kind==='story').map(m=>'#'+m.icon+' · '+m.name);
   info.append(element('span',names.join(' / ')||tr('Strategien'),'type'));
 }
 const label=element('span',r.name,'title');
 if(r.icon)label.prepend(element('span',r.icon,'num'));
 info.append(label); if(r.sub)info.append(element('span',r.sub,'sub'));
 const right=element('div',null,'right');
 if(r.c){
   const parts=r.c.split(/\s*\/\s*/);
   right.append(element('code',parts.length>1?parts.length+'×':r.c));
 }
 if(r.s)right.append(element('span',r.groupName,'badge '+r.s));
 if(r.status)right.append(element('span',r.groupName,'badge '+r.status));
 if(r.partCount>1)right.append(element('span',r.partCount+say(' Teile',' parts'),'badge fixed'));
 if(r.follow!=null)right.append(element('span','+ '+(rows[r.follow].partCount||1)+' optional','badge possible'));
 if(r.hide)right.append(element('span','Spoiler','badge reported'));
 const arrow=element('span',null,'arrow');arrow.setAttribute('aria-hidden','true');
 head.append(info,right,arrow);root.append(head);
 root.addEventListener('toggle',()=>{if(root.open&&root.children.length===1)root.append(detail(r))});
 return root;
}
function related(r,showStrategies=false){
 const box=element('details',null,'related'), head=element('summary',(r.icon?'#'+r.icon+' · ':'')+r.name);
 if(r.status)head.append(element('span',r.groupName,'badge '+r.status));
 const source=rows[r.safe]||r;
 if(r.bonus)head.append(element('span',say('Zusatztresor','Optional safe'),'badge'));
 if(source.c)head.append(element('code',source.c));
 if(r.doors?.length)head.append(element('span',say('Türcode','Door code'),'badge'),element('code',rows[r.doors[0]].c));
 if(source.s&&source.s!=='fixed')head.append(element('span',source.groupName,'badge '+source.s));
 if(r.sub)head.append(element('span',r.sub,'sub'));
 box.append(head);
 box.addEventListener('toggle',()=>{if(box.open&&box.children.length===1)box.append(detail(r,false,showStrategies))});
 return box;
}
function detail(r,allowLinks=true,showStrategies=false){
 const d=element('div',null,'detail');
 if(r.c){
  const codes=element('div',null,'codes');
  r.c.split(/\s*\/\s*/).forEach(code=>codes.append(element('code',code)));d.append(codes);
 }
 if(r.s)d.append(element('h3',r.groupName),element('p',notes[r.s]));
 const links=allowLinks&&r.links?r.links.map(i=>rows[i]).filter(item=>!item.hide||$('spoiler').checked):[];
 const history=[];
 if(links.length&&r.kind!=='glitches'){
   const current=[],later=[];
   for(const note of links){
     if(note.status==='patched'||(note.status==='disputed'&&note.issue==='trick'))history.push(note);
     else if(rows[note.after]===r)later.push(note);
     else current.push(note);
   }
   if(current.length)d.append(element('h3',labels.glitches),...current.map(item=>related(item)));
   if(later.length)d.append(element('h3',say('Nach dieser Mission','After this mission')),...later.map(item=>related(item)));
 }
 for(const [title,content] of r.a||[]){
   d.append(element('h3',title));
   if(Array.isArray(content)){
     const list=element('ul');
     for(const line of content) list.append(element('li',line));
     const cues=title===tr('Hinweise unterwegs');
     if((content.length>20||cues)&&r.kind==='speedrun'){
       const fold=element('details',null,'related');
       fold.append(element('summary',content.length+(cues?say(' Hinweise anzeigen',' reminders'):say(' Ziele anzeigen',' locations'))),list);d.append(fold);
     }else d.append(list);
   }else d.append(element('p',content));
 }
 if(r.follow!=null)d.append(element('h3',tr('Freiwillige Fortsetzung')),related(rows[r.follow]));
 if(r.p)d.append(element('h3',tr('Spielkoordinaten')),element('div','X '+r.p[0]+'   ·   Y '+r.p[1],'point'));
 if(r.safe!=null)d.append(element('h3',(r.bonus?say('Zusatztresor · ','Optional safe · '):'')+rows[r.safe].name),detail(rows[r.safe],false));
 if(r.doors?.length)d.append(element('h3',say('Türen','Doors')),...r.doors.map(i=>related(rows[i])));
 if(r.spots){
   const codes=r.spots.filter(p=>p.safe!=null).length;
   const heading=r.kind==='speedrun'?r.spots.length+say(' Betriebe · ',' operations · ')+codes+say(' Safecodes',' safe codes'):tr('Markierungen');
   d.append(element('h3',heading),...r.spots.map(spot=>related(spot,r.kind==='speedrun')));
 }
 if(r.splits){
   const fold=element('details',null,'related'), list=element('ol');
   for(const i of r.splits){
     const item=element('li');item.append(related(rows[i],true));list.append(item);
   }
   fold.append(element('summary',tr('Trainingssplits')+' · '+r.splits.length),list);d.append(fold);
 }
 if((allowLinks||showStrategies)&&r.related){
   const groups=new Map();
   for(const i of r.related){
     const target=rows[i];
     if((!allowLinks&&!target.strategy)||(target.hide&&!$('spoiler').checked))continue;
     const title=target.strategy?tr('Strategien'):labels[target.kind];
     if(!groups.has(title))groups.set(title,[]);
     groups.get(title).push(related(target));
   }
   for(const [title,cards] of groups)d.append(element('h3',title),...cards);
 }
 if(links.length&&r.kind==='glitches')d.append(element('h3',say('Passende Einträge','Related entries')),...links.map(item=>related(item)));
 if(history.length)d.append(element('h3',say('Frühere Korrekturen und umstrittene Tricks','Past fixes and disputed tricks')),...history.map(item=>related(item)));
 if(r.ref){
   d.append(element('h3',tr('Quellen')));
   if(r.sourceIDs)d.append(element('span','Open GTA 6 Map · fbritoferreira · CC BY 4.0 · '+r.sourceIDs.join(' · '),'sub'));
   const sources=element('div',null,'source');
   r.ref.forEach((url,i)=>{
     const label=r.refLabels?.[url]?tr(r.refLabels[url]):i+1;
     const link=element('a',label+' · '+new URL(url).hostname.replace(/^www\./,'')+' ↗');
     link.href=url;link.target='_blank';link.rel='noopener noreferrer';
     sources.append(link);
   });d.append(sources);
 }
 return d;
}
$('more').onclick=more;
$('query').oninput=render;
$('group').onchange=()=>{$('mission').value='';render()};
$('ch').onchange=()=>{$('mission').value='';render()};
$('spoiler').onchange=render;
$('strats').onclick=()=>{
 $('group').value=$('group').value==='Speedrun'?'':'Speedrun';
 $('mission').value='';render();
};
$('mission').onchange=()=>{
 if($('mission').value){
   $('group').value='Speedrun';
   if($('ch').value!==String(rows[Number($('mission').value)].ch))$('ch').value='';
 }
 render();
};
$('unlock').onclick=()=>{$('spoiler').checked=true;render()};
$('all').onclick=()=>{selectKind('all',true);$('tabs').scrollLeft=$('tabs').scrollWidth};
$('reset').onclick=()=>{selectKind(kind);$('tools').scrollIntoView()};
$('up').onclick=()=>window.scrollTo(0,0);
function language(de,restore){
 const filters=restore?{group:$('group').value,chapter:$('ch').value,mission:$('mission').value}:null;
 const expanded=restore?Array.from($('results').children,(e,i)=>e.open?i:-1).filter(i=>i>=0):[];
 const previous=shown;
 isGerman=de;rows=say(german,english);labels=say(labelsDe,labelsEn);notes=say(notesDe,notesEn);tips=say(tipsDe,tipsEn);
 document.documentElement.lang=say('de','en');
 document.title=say('Leonida · GTA VI Spielguide','Leonida · GTA VI Guide');
 $('lang').lang=say('en','de');$('lang').setAttribute('aria-label',say('Switch to English','Auf Deutsch umstellen'));
 $('footerDe').hidden=!de;$('footerEn').hidden=de;
 const texts={kicker:['GTA VI · Spielguide','GTA VI · Guide'],lang:['English','Deutsch'],codesLabel:['mit Codeangaben','with codes'],storyLabel:['Missionen','missions'],
  all:['Überall','Search all'],spoilerLabel:['Spoiler zeigen','Show spoilers'],unlock:['Spoiler einblenden','Reveal spoilers'],reset:['Filter zurücksetzen','Reset filters'],up:['Nach oben ↑','Back to top ↑']};
 const names={tabs:['Bereiche','Sections'],query:['Diesen Bereich durchsuchen','Search this section'],group:['Gruppe oder Codestatus','Group or code status'],ch:['Kapitel','Chapter']};
 for(const [id,pair] of Object.entries(texts))$(id).textContent=say(...pair);
 for(const [id,pair] of Object.entries(names))$(id).setAttribute('aria-label',say(...pair));
 for(const [key,b] of Object.entries(tabs))b.firstChild.nodeValue=labels[key];
 selectKind(kind,true,filters);
 while(shown<Math.min(previous,hits.length))more();
 for(const i of expanded)if($('results').children[i])$('results').children[i].open=true;
}
$('lang').onclick=()=>language(!isGerman,true);
$('reader').hidden=false;$('lang').hidden=false;
language(true,false);
function openSection(){
 const route={'#tricks':['glitches','@latest'],'#parts':['story','@parts'],'#knowledge':['knowledge',''],
              '#speedrun':['speedrun',''],'#strategies':['speedrun','Speedrun']}[globalThis.location?.hash];
 if(!route)return;
 const [section,group]=route;
 selectKind(section,false,{group,chapter:''});
 $('tabs').scrollLeft=Math.max(0,tabs[section].offsetLeft-12);
}
openSection();
globalThis.addEventListener?.('hashchange',openSection);
</script>
</body></html>'''
# File viewers may disable scripts. Preserve both languages there, including digits and player reports.
def plain_text(text, german):
    dictionary = de if german else en
    if text in dictionary:
        return dictionary[text]
    if ' · ' in text:
        return ' · '.join(plain_text(s, german) for s in text.split(' · '))
    if text.startswith('vor '):
        return ('vor ' if german else 'before ') + plain_text(text[4:], german)
    if german:
        return text
    text = re.sub(r'^Kapitel (\d+)$', r'Chapter \1', text)
    text = re.sub(r'^(\d+) Missionen$', r'\1 missions', text)
    text = re.sub(r'^(\d+) Nebenjobs$', r'\1 side jobs', text)
    return {'1 Mission':'1 mission', '1 Nebenjob':'1 side job'}.get(text, text)

fallback=[]
for lang, headings, language in [('de', labels, 'Deutsch'), ('en', labels_en, 'English')]:
    def translated(text):
        return html.escape(plain_text(str(text), lang == 'de'))
    def row_name(record):
        if 'nameDe' in record:
            return html.escape(record['nameDe'] if lang=='de' else record['name'])
        return translated(record['name'])
    def source_links(record):
        links=[]
        for n,url in enumerate(record.get('ref',[]),1):
            label=translated(record.get('refLabels',{}).get(url,str(n)))
            links.append(f'<a href="{html.escape(url)}" target="_blank" rel="noopener noreferrer">{label} · {html.escape(urlparse(url).hostname)} ↗</a>')
        return '<div class="source">'+''.join(links)+'</div>'
    def spot_location(spot):
        x,y=spot['p']
        return f'{row_name(spot)} · {translated(spot["sub"])} · X {x}, Y {y}'
    fallback.append(f'<section lang="{lang}" id="{lang}"><h2>{language}</h2>')
    sections=['knowledge','speedrun','safes','doors','reports','chapters','story','quests','items','glitches']
    available={i for i,r in enumerate(rows) if r['kind'] in sections and not r.get('hide')
               and (r['kind']!='safes' or r.get('c')) and (r['kind']!='items' or r.get('partCount'))}
    strategy_anchor='strategies' if lang=='de' else 'en-strategies'
    strategy_count=sum(1 for i in available if rows[i].get('strategy'))
    for kind in sections:
        records=[(i,r) for i,r in enumerate(rows) if i in available and r['kind']==kind]
        if not records: continue
        anchor_id=kind if lang=='de' and kind in ('knowledge','speedrun') else f'{lang}-{kind}'
        fallback.append(f'<h3 id="{anchor_id}">{html.escape(headings[kind])}</h3>')
        if kind=='knowledge':
            records.sort(key=lambda pair:translated(pair[1]['g']).casefold())
            fallback.append('<p>'+('Artikel mit Spoilern bleiben in dieser Ansicht verborgen.' if lang=='de' else 'Articles containing spoilers are hidden in this view.')+'</p>')
        if kind=='speedrun':
            if strategy_count:
                fallback.append(f'<p><a href="#{strategy_anchor}">{translated("Strategien")} · {strategy_count}</a></p>')
            fallback.append('<p>'+('Ladezeiten zählen mit. Die Splits dienen zum Üben. Prüfe vor dem Einreichen das aktuelle Regelwerk.' if lang=='de' else 'Timing includes loads. Use splits to practise. Check the current rules before submitting.')+'</p>')
        group=None
        for index,r in records:
            if kind=='knowledge' and group!=r['g']:
                group=r['g']
                if r.get('strategy'):
                    fallback.append(f'<h4 id="{strategy_anchor}">Speedrun · {translated("Strategien")}</h4>')
                else:
                    fallback.append('<h4>'+translated(group)+'</h4>')
            name=row_name(r)
            if r.get('strategy'):
                missions_here=['#'+rows[i]['icon'] for i in r.get('related',[]) if rows[i]['kind']=='story']
                prefix=' · '.join(v for v in [translated(ch(r.get('ch'))),', '.join(missions_here)] if v)
                if prefix:
                    name=prefix+' · '+name
            code=html.escape(r.get('c',''))
            state=translated(r.get('g','')) if r.get('s') or r.get('status') else ''
            number=html.escape(str(r.get('icon','')))
            if r.get('partCount',0)>1:
                name+=f" · {r['partCount']} "+('Teile' if lang=='de' else 'parts')
            if 'follow' in r:
                name+=f" · + {rows[r['follow']].get('partCount',1)} optional"
            fallback.append(f'<details id="{lang}-{index}"><summary>{number} {name} <code>{code}</code> {state}</summary><p>{translated(r.get("sub",""))}</p>')
            for k,v in r.get('a',[]):
                if k=='Marker': continue
                local=k in r.get('fieldsDe',{})
                if local and lang=='de':
                    v=r['fieldsDe'][k]
                render_value=html.escape if local else translated
                if isinstance(v,list) and kind in ('knowledge','speedrun'):
                    text='<ul>'+''.join('<li>'+render_value(line)+'</li>' for line in v)+'</ul>'
                    if len(v)>20:
                        fallback.append(f'<details><summary>{translated(k)} · {len(v)}</summary>{text}</details>')
                    else:
                        fallback.append('<b>'+translated(k)+'</b>'+text)
                else:
                    text=' · '.join(map(render_value,v)) if isinstance(v,list) else render_value(v)
                    fallback.append('<p><b>'+translated(k)+'</b><br>'+text+'</p>')
            if 'follow' in r:
                i=r['follow']
                section=translated('Freiwillige Fortsetzung')
                fallback.append(f'<p><a href="#{lang}-{i}">{section} · {row_name(rows[i])}</a></p>')
            if r.get('splits'):
                splits=r['splits']
                fallback.append(f'<details><summary>{translated("Trainingssplits")} · {len(splits)}</summary><ol>')
                for i in splits:
                    fallback.append(f'<li><a href="#{lang}-{i}">#{rows[i]["icon"]} · {row_name(rows[i])}</a></li>')
                fallback.append('</ol></details>')
            if kind=='speedrun' and r.get('spots'):
                count=len(r['spots'])
                codes=sum('safe' in spot for spot in r['spots'])
                label=f'{count} Betriebe · {codes} Safecodes' if lang=='de' else f'{count} operations · {codes} safe codes'
                fallback.append(f'<p><b>{label}</b></p>')
            for spot in r.get('spots',[]):
                point=spot_location(spot)
                if 'safe' in spot:
                    i=spot['safe']
                    safe=rows[i]
                    if spot.get('bonus'): point+='<br><b>'+('Zusatztresor' if lang=='de' else 'Optional safe')+'</b>'
                    point+=f'<br><a href="#{lang}-{i}">{spot_location(safe)}</a> · {translated(safe["g"])} <code>{html.escape(safe["c"])}</code>'
                elif spot.get('c'):
                    point+=f' · {translated(spot.get("g",""))} <code>{html.escape(spot["c"])}</code>'
                for i in spot.get('doors',[]):
                    door=rows[i]
                    label='Türcode' if lang=='de' else 'Door code'
                    point+=f'<br>{label} · <a href="#{lang}-{i}">{spot_location(door)}</a> <code>{html.escape(door["c"])}</code>'
                for i in spot.get('related',[]):
                    if i in available:
                        point+=f'<br><a href="#{lang}-{i}">{translated("Strategien")} · {row_name(rows[i])}</a>'
                fallback.append(f'<p>{point}</p>')
            for i in r.get('related',[]):
                target=rows[i]
                if target.get('hide'): continue
                label=html.escape(headings[target['kind']])+' · '+row_name(target)
                if i in available:
                    label=f'<a href="#{lang}-{i}">{label}</a>'
                fallback.append(f'<p>{label}</p>')
            for i in r.get('links',[]):
                target=rows[i]
                if target.get('hide') or target['kind'] not in ('story','quests','glitches'): continue
                section=headings[target['kind']]
                if target.get('after')==index:
                    section='Nach dieser Mission' if lang=='de' else 'After this mission'
                status_text=' · '+translated(target['g']) if target.get('status') else ''
                fallback.append(f'<p><a href="#{lang}-{i}">{section} · {row_name(target)}{status_text}</a></p>')
            if kind in ('glitches','knowledge','speedrun'):
                if r.get('sourceIDs'):
                    fallback.append('<p>Open GTA 6 Map · fbritoferreira · CC BY 4.0 · '+html.escape(' · '.join(r['sourceIDs']))+'</p>')
                fallback.append(source_links(r))
            fallback.append('</details>')
    fallback.append('</section>')
for name,value in [('SAFES',len(safes)),('CODES',totalcodes),('STORY',len(missions)),('DATE',stamp),('DATE_EN',manifest['updated'][:10]),('DE',encoded(de)),('EN',encoded(en)),('LABELS_EN',encoded(labels_en)),('NOTES_EN',encoded(notes_en)),('LABELS',encoded({**labels,'all':'Alle Bereiche'})),('NOTES',encoded(notesde)),('FALLBACK',''.join(fallback)),('ROWS',encoded(rows))]:
    page=page.replace('__'+name+'__',str(value))
assert '[object Object]' not in page
dest=root.parent / 'research' / 'Leonida-Guide.html'
dest.write_text(page, encoding='utf-8')
print(dest,dest.stat().st_size)

# A readable title crosswalk for people following a video or another language edition.
index_lines = [
    "# Leonida 100% · Deutsch und Englisch",
    "",
    "Die Nummern entsprechen dem Missionsverzeichnis von Leonida. Andere Guides ordnen parallele Missionen teilweise anders. Die Suche in der deutschen App versteht auch die englischen Originaltitel.",
    "",
    "Grundlage sind die [deutsche Trophäenliste](https://www.exophase.com/game/grand-theft-auto-vi-psn/trophies/de/), die [englische Liste](https://www.exophase.com/game/grand-theft-auto-vi-psn/trophies/), die [Storylösung](https://www.giga.de/games/gta-6-komplettloesung-fuer-alle-kapitel-story-missionen--01M7SNGT6ZP1QV3341Q2EGZCWK) und die [Nebenmissionsübersicht](https://www.giga.de/games/gta-6-fremde-freaks-alle-nebenmissionen-verpassbares--01M825M3PA6008M6MM6Y1TM1SQ). Ein Teil der Namen ist redaktionell übersetzt, etwa „Willkommen in Vice City“ und „Hauptattraktionen“. Im Spiel und im Trophäenmenü kann der englische Titel stehen. Eigennamen von Geschäften, Personen und Orten bleiben erhalten.",
    "",
    "The German column lists the names used in this guide. Some are editorial translations. The English column helps identify the corresponding mission, side job or trophy across versions.",
    "",
    "[Kapitelplan](GTA-VI-Spielguide.md) · [Quellen und strittige Angaben](Quellenabgleich.md)",
]


def table(heading, iterable):
    index_lines.extend(["", "## " + heading, "", "| Nr. | Deutsch | English |", "|---|---|---|"])
    for number, name in iterable:
        escaped = [s.replace("|", r"\|").replace("*", r"\*") for s in (de[name], name)]
        index_lines.append(f"| {number} | {escaped[0]} | {escaped[1]} |")


for chapter in chapters:
    n = chapter["number"]
    title = ch(n) + (" · " + de[chapter["name"]] if n else "")
    table(title, ((m["number"], m["name"]) for m in missions if m["chapter"] == n))
table("Nebenaufträge · Side jobs", enumerate((i["title"] for i in sets["optional"]), 1))
table("Herausforderungen · Challenges", enumerate((i["title"] for i in sets["challenges"]), 1))
table("Ziele für 100 % · Completion goals", enumerate((c["name"] for c in check["categories"]), 1))
table("Trophäen · Trophies", enumerate((t["name"] for t in trophies["trophies"]), 1))
dest.with_name("DE-EN.md").write_text("\n".join(index_lines) + "\n", encoding="utf-8")
