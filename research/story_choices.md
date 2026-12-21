# GTA 6 – Story-Entscheidungen, Systeme, Enden (Recherche, Stand 2026-12-21)

Alle Aussagen stammen aus Seiten, die per WebFetch gelesen wurden (Kürzel unten). Es sind überwiegend SEO-/Fan-Guides, nichts ist offiziell von Rockstar bestätigt. "?" = Lücke, "nicht gefunden" = in keiner gelesenen Quelle. Missionsliste/Kapitel siehe `story_missions.md`.

Quellenkürzel (alle gelesen):
- KGC = https://www.keengamer.com/articles/guides/gta-6-all-story-mission-choices-and-consequences/
- GR = https://gamerant.com/gta-6-all-choices-consequences/
- BB = https://beebom.com/gta-6-choices-consequences/
- OL = https://outputlag.com/guides/gta-6-choices-and-consequences/
- VCH = https://www.vicecityhustle.com/guides/gta-6-choices-and-consequences
- GL = https://www.gameleap.com/articles/gta-6-endings-best-ending
- PPE = https://www.powerpyx.com/gta-6-all-endings/
- KGE = https://www.keengamer.com/articles/guides/gta-6-endings-guide-all-endings-and-how-to-get-the-best-one/
- XPE = https://xboxplay.games/gta-6/gta-6-all-endings-explained-how-to-get-the-best-ending-77657
- PCG = https://www.pcgamer.com/uk/games/grand-theft-auto/gta-6-endings/ (nur Anfang lesbar, abgeschnitten)
- VGR = https://www.videogameschronicle.com/guide/gta-6-jason-lucia-relationship-levels-explained-how-to-improve-jason-and-lucias-relationship/
- KGR = https://www.keengamer.com/articles/guides/gta-6-relationship-guide-how-to-raise-jason-and-lucias-bond/
- VGP = https://www.videogameschronicle.com/guide/gta-6-criminal-profiles-explained/
- VGH = https://www.videogameschronicle.com/guide/gta-6-the-cartel-heist-walkthrough-save-nicole-perfect-ending/
- TAB = https://thetab.com/2026/12/09/people-are-realising-gta-6s-chapter-3-has-multiple-endings-and-nicole-doesnt-have-to-die
- PO = https://www.player.one/gta-6-should-jason-kill-spare-omar-vcia-takedown-mission-164700
- PPT = https://www.powerpyx.com/gta-6-grand-theft-auto-vI-trophy-guide-roadmap/
- GW = https://gta.wiki/w/You_Gotta_Know_When_to_Get_Off
- Nur Websuche-Snippet (Seite nicht selbst gelesen, daher schwächer): Profil-Tiers-Überblick (WebSuche; Quellen u. a. svg.com, redbull.com, ibtimes.co.uk), Relationship-Überblick (Insider Gaming).

Wichtig: Es gibt laut PPT, KGC, OL, VCH keinen Missions-Replay und kein New Game+. Manuelle Saves sind der einzige Weg, Alternativen zu sehen.

---

## 1. Flowcharts je Kapitel

Legende: Rechtecke = Missionen; Rauten = Entscheidung; `[R+]` Relationship steigt, `[R-]` sinkt, `[P+]` Criminal Profile Richtung Professional/Restrained, `[P-]` Richtung Violent/Ruthless/Hardened. Nur belegte Zweige; "?" = Lücke.

### Kapitel 1 – Just Like Paradise (M1–22)

```mermaid
flowchart TD
  M1[Prologue] --> M2[Gone Fishing]
  M2 --> M3[Gear Up]
  M3 --> D3{Waffe: Shotgun oder Tactical Rifle}
  D3 -->|nur Missionswaffe, kein Langzeiteffekt| M5[Lab Fees / Just a Scratch / ...]
  M5 --> M7[Pipework]
  M7 --> D7{Mandy: Interrupt / Provoke / Defuse}
  D7 -->|nur Dialog, Mandy bittet immer zu gehen| M8[Hey Arnold!]
  M8 --> D8{Arnold toeten oder verschonen}
  D8 -->|toeten| P8A[P-: Hardened laut BB/KGC, Violent laut OL; kein Bonus]
  D8 -->|verschonen| P8B[P+: Restrained; Arnold kann zurueckkehren; 10000 USD von Brian in Kap.4 laut KGC/GR]
  P8A --> M9[Island Dreams]
  P8B --> M9
  M9 --> D9{Hai harpunieren oder nichts tun}
  D9 -->|harpunieren| R9A[Dobbs lebt]
  D9 -->|nichts| R9B[Dobbs stirbt - Folge ?]
  R9A --> HOUSE
  R9B --> HOUSE
  HOUSE[Vor Coming Home: Hausreparaturen + Lucia-Vorbereitungen] --> DH{erledigen?}
  DH -->|ja Reparaturen, Groceries, Flowers, Necklace, Haircut, Kleidung| RH1[R+]
  DH -->|nein / Waende unfertig| RH2[R-]
  DH --> DPAINT{Wandfarbe}
  DPAINT -->|Stormy Blue / Pastel Peach / Tropical Green| RC[nur kosmetisch]
  RH1 --> M11[Coming Home]
  RH2 --> M11
  M11 --> D11{Donnies Angebot im Bad}
  D11 -->|annehmen| R11A[R- laut BB; KGC nur Zusatzszene]
  D11 -->|ablehnen| R11B[R+ laut BB]
  R11A --> M12[Buck Me]
  R11B --> M12
  M12 --> D12{Say Nothing / Saved Cash}
  D12 -->|beides: Bank lehnt Kredit ab| M13[Clean Up After Donnie]
  M13 --> D13{Kingfishers: Reason / Threaten}
  D13 -->|nur Dialog, Kampf immer, zaehlt zum Profil| M14[Down to Earth]
  M14 --> D14{Schmuggler: ausschalten oder toeten}
  D14 -->|ausschalten| P14A[P+: Professional]
  D14 -->|toeten| P14B[P-: Violent]
  P14A --> M16[Day Release]
  P14B --> M16
  M16 --> D16{Jetski zusammen / Haende halten NINE1NINE + Balkon}
  D16 -->|ja| R16A[R+]
  D16 -->|solo / ignorieren| R16B[kein Gewinn]
  M16 --> D16b{Kleid, Mattia Handschlag, Drogen, Champagner}
  D16b -->|ohne Langzeiteffekt| M17
  R16A --> M17[Swamped]
  R16B --> M17
  M17 --> D17{Brians Ruhestand Lucia erzaehlen}
  D17 -->|erzaehlen| R17A[R+ / Lucia unterstuetzend]
  D17 -->|schweigen| R17B[R- Streit in Recalibration]
  R17A --> M19[Recalibration]
  R17B --> M19
  M19 --> M20[Tourist Trap - PNR Kap.1]
  M20 --> M21[Home Sweet Home]
  M21 --> D21{allein fliehen oder Andy kontaktieren}
  D21 -->|Andy unentdeckt erreichen| R21[Andys Jacke fuer Lucia]
  D21 -->|allein| M22[Discharge Time]
  R21 --> M22
```

### Kapitel 2 – Paradise Lost (M23–33)

```mermaid
flowchart TD
  M23[What's in the Bag?] --> D23{Halskette Linda geben oder behalten}
  D23 -->|beides| R23[Bei nicht bezahlbarer Miete wird sie ohnehin Pfand; Schulden zahlen = zurueck]
  R23 --> CARE[Taking Care of Jason / Slam Dunk / Breakfast Run / Thrillbillies]
  CARE --> DC{neben Jason schlafen, Medikamente, Fruehstueck, Kleidung + Haende halten}
  DC -->|ja| RC1[R+]
  DC -->|skip| RC2[kein Gewinn]
  RC1 --> M26[Girls' Trip]
  RC2 --> M26
  M26 --> D26{Kolts: Defuse zweimal / Provoke}
  D26 -->|defuse| P26A[kein Kampf; P+ Lucia Professional]
  D26 -->|provoke| P26B[Faustkampf]
  P26A --> M31[Coffee Break]
  P26B --> M31
  M31 --> D31{Reihenfolge Bowling / Pfandhaus / Mud Club}
  D31 -->|nur Reihenfolge| M32[Afternoon Delight]
  M32 --> D32{Frankie helfen}
  D32 -->|helfen| R32A[Jason tanzt, leiser Raub, kein Wanted laut BB]
  D32 -->|ablehnen| R32B[laut, 3 Sterne, schwere Flucht]
  R32A --> M33[Checking Out - PNR Kap.2]
  R32B --> M33
  OPT[Optional Twist Wrist Smash Grab: Wache ruhig/bedrohen/lassen - 2000 USD gleich]
```

### Kapitel 3 – Tits, Ass, Drug Money (M34–59)

```mermaid
flowchart TD
  M34[Welcome to Vice City] --> D34{Dre'Quans Geld nehmen}
  D34 -->|nehmen| R34A[500 USD je, muss ausgegeben werden; Extra-Taenzer]
  D34 -->|nein| R34B[weiter zu Boobie]
  R34A --> M35[Dealer's Choice]
  R34B --> M35
  M35 --> D35{Pure oder Cut}
  D35 -->|Pure| R35A[friedlich]
  D35 -->|Cut| D35b{Half Price oder Take it or leave it}
  D35b -->|Half Price| R35B[friedlich, halber Preis laut BB]
  D35b -->|Full Price| R35C[Schiesserei + Polizei]
  R35A --> M36[Meet the Heders]
  R35B --> M36
  R35C --> M36
  M36 --> D36{Surf and Turf}
  D36 -->|ja| R36[R+]
  M36 --> M37[Dubious Provenance]
  M37 --> D37{Statue geben oder ablehnen}
  D37 -->|geben| R37A[Crowex Bobby Ambrose Uhr]
  D37 -->|ablehnen| R37B[Halifax vor Kap.3-Ende neu kontaktieren sonst verpasst; Uhr weg]
  R37A --> D37b{Halifax trauen}
  D37b -->|trauen| R37C[Konfrontation spaeter; Teil 3 offen laut VCH]
  D37b -->|misstrauen| R37D[Alternativroute zur Statue]
  R37C --> D37c{Halifax erschiessen oder verschonen}
  R37D --> D37c
  D37c -->|erschiessen| P37A[P-]
  D37c -->|verschonen| P37B[P+; Loot + 32 Hustler]
  P37A --> M38[Mami Knows Best]
  P37B --> M38
  M38 --> D38{Lorena 5000 USD geben}
  D38 -->|geben| R38[R+]
  M38 --> D38b{M7-Haus zerstoeren}
  D38b -->|ja| R38b[Haus dauerhaft veraendert]
  R38 --> M41[Here Kitty Kitty / Credit Check]
  R38b --> M41
  M41 --> D41{Credit Check: Zaertlichkeiten}
  D41 -->|ja| R41[R+]
  R41 --> M52[Ride or Die: Sneaker 1580 USD zahlen oder Basketball]
  M52 --> M55[Safe Word]
  M55 --> D55{Pool-Shooting teilnehmen}
  D55 -->|ablehnen| R55A[R+]
  D55 -->|teilnehmen| R55B[R-; Lucia lenkt ab]
  R55A --> PREP
  R55B --> PREP
  PREP[Heist-Prep: Company Property, Hidden Charges, The Missing Link, Sinfrontera, Security Expert] --> D53{Company Property: Ladung schuetzen}
  D53 -->|alle 3 Kisten| R53A[P+; 3 Ladungen fuer Hidden Charges]
  D53 -->|zerstoert| R53B[weniger Sprengstoff]
  R53A --> D54{Missing Link: Monty voll verhoeren}
  R53B --> D54
  D54 -->|voll| R54A[P+ Bonus; hilft Cartel Heist]
  D54 -->|frueh toeten| R54B[Info fehlt]
  R54A --> D58{Hidden Charges: Hilfe holen}
  R54B --> D58
  D58 -->|ja| R58A[R+; mehr Tuerme, mehr Heist-Zeit]
  D58 -->|allein| R58B[weniger Zeit]
  R58A --> BB57[Bricked Up: roter Beutel / Partner abholen]
  R58B --> BB57
  BB57 --> M59[The Cartel Heist - PNR Kap.3]
  M59 --> D59{alle 10 grossen Stapel vor Alarm}
  D59 -->|ja Perfect Heist| R59A[Nicole lebt; 150000 USD]
  D59 -->|nein Emergency Escape| R59B[Nicole stirbt, 100000 USD; Folgen spaeter ?]
```

### Kapitel 4 – Vice City, Baby (M60–84)

```mermaid
flowchart TD
  M62[Company Cars] --> D62{Fahrzeug je Figur}
  D62 -->|Wahl| R62[beide behalten ihr Auto]
  R62 --> M64[Pool Day]
  M64 --> D64{Tequila Sunrise an Lucia}
  D64 -->|bringen| R64[R+]
  M64 --> D64b{Eddie Acosta Einladung}
  D64b -->|beides| R64b[Dachparty offen; Bezahlung NFT = Geldverlust]
  R64 --> M67[Making Gainz]
  R64b --> M67
  M67 --> D67{Steroide}
  D67 -->|ja| R67A[Lucia Muskel 5/5]
  D67 -->|nein| R67B[4/4]
  R67A --> M68[Watch It: Outfit Nola Relaxed / Refined]
  R67B --> M68
  M68 --> M73[Adventures in Babysitting]
  M73 --> M74[Fresh Evidence: Rock Paper Scissors nur Raetselweg]
  M74 --> M75[Power Play]
  M75 --> BD[Bad Driver! - vor Power Play machen; Felipe toeten = 20000 USD, verschonen = Impaler + P+]
  M75 --> M76[Child's Play]
  M76 --> D76{Gustavo erschiessen}
  D76 -->|beides| R76[Gustavo stirbt]
  R76 --> M77[Headliners]
  M77 --> D77{Bush weiterschlagen}
  D77 -->|weiter| P77A[P-: Violent]
  D77 -->|stoppen| P77B[P+: Restrained]
  P77A --> D77b{Im Club bleiben}
  P77B --> D77b
  D77b -->|bleiben| R77[R+ extra, K17 Pistole Chance]
  D77b --> M82[VCIA Takedown]
  M82 --> D82{Omar toeten oder ausser Gefecht}
  D82 -->|ausser Gefecht / laufen lassen| P82A[P+ Professional]
  D82 -->|toeten| P82B[P-]
  P82A --> M83[Sunset - PNR Kap.4]
  P82B --> M83
  M83 --> D83{Raul erschiessen}
  D83 -->|beides| R83[Raul stirbt; sonst schiesst Partner]
  R83 --> M84[Starting From Zero]
  M84 --> D84{Beziehung: zusammenbleiben oder trennen - nur bei niedriger R}
  D84 -->|bleiben| R84A[R+]
  D84 -->|trennen| R84B[Enden eingeschraenkt: Tower-Pfad]
  R84A --> D84b{Mattia/Giorgio mit leerer Waffe}
  R84B --> D84b
  D84b -->|schiessen| P84A[Ruthless, P-]
  D84b -->|nicht| P84B[Restrained, P+]
```

Hinweis: Wo "Starting From Zero" liegt, ist uneinig (KGC: Kap.4-Tabelle; GR: Kap.5; PPT: letzte Mission, siehe Widersprüche).

### Kapitel 5 – Top of the World, Ma (M85–91)

```mermaid
flowchart TD
  M85[Bird in the Hand] --> M86[Taking Liberties]
  M86 --> M87[VC Baby]
  M87 --> D87{Mattia helfen}
  D87 -->|helfen| R87A[Krankenhausfahrt; P+ laut GR]
  D87 -->|nein| R87B[Mattia bricht sich Bein; ueberlebt]
  R87A --> PRE
  R87B --> PRE
  PRE[Vor Protective Custody: Family Savings auf 2 Mio. USD, 150000 USD Checking fuer Abes Gebuehr, manueller Save] --> DB{Beziehung niedrig: trennen}
  DB -->|trennen| TOWER[Tower/Penthouse-Pfad]
  DB -->|zusammen| M90[Protective Custody - PNR Kap.5, Proceed an Abes Tuer]
  M90 --> DM{Mendez erschiessen oder warten und Take Deal}
  DM -->|erschiessen| BR[Bridge]
  DM -->|Take Deal| SW[Swamp/Penthouse-Ende, laut Quellen schlecht/Tod]
  BR --> M91[The End of the Road]
  M91 --> DS{Swim For It oder No Surrender}
  DS -->|No Surrender| E1[beide sterben]
  DS -->|Swim For It + Exit| E2{Profile + Beziehung + Savings}
  E2 -->|Professional, 4/4, 2 Mio.| EB[Bestes Ende: Familie vereint]
  E2 -->|sauber, 4/4, unter 2 Mio.| EG[Jason im Gefaengnis, Lucia frei]
  E2 -->|Psycho oder schlechter| EF[beide sterben]
  TOWER --> DT{Stay Down oder Defend Jason}
  DT -->|Stay Down| ET1[Jason stirbt, Lucia lebt]
  DT -->|Defend Jason| ET2[beide sterben]
```

Vollständige Endings-Matrix siehe Abschnitt 4.

---

## 2. Entscheidungen im Detail (mit Quellen)

Format: Mission (Kap.) – Optionen – Sofort – Langfristig – Quellen. Details in `story_choices.json`.

### Kapitel 1
- **Gear Up**: Shotgun/Tactical Rifle – nur Missionswaffe, kein Langzeiteffekt. KGC.
- **Pipework**: Interrupt/Provoke/Defuse Mandy – nur Dialog, Mandy bittet immer zu gehen; keine Romanze möglich. KGC, BB.
- **Hey Arnold!**: Töten – Hardened (BB, KGC, VCH) bzw. "Violent" (OL), keine Auszahlung (VCH). Verschonen – Restrained; Arnold kann zurückkehren (BB, VCH); $10.000 von Brian in Kap.4 (KGC, GR; VCH: nur eine Quelle). Nicht wiederholbar (G1 aus story_missions.md).
- **Island Dreams**: Hai harpunieren = Dobbs lebt; nichts tun = Dobbs stirbt. KGC. Langzeitfolge nicht gefunden.
- **Haus-Reparaturen/Lucias Vorbereitungen (vor/bei Coming Home)**: erledigen = R+, ignorieren = R-; Wandfarben rein kosmetisch. KGC, BB, OL (je Aufgabe ein Herz).
- **Coming Home**: Donnies Angebot annehmen – BB: R-, ablehnen R+; KGC: nur Zusatzszene (Widerspruch). Cal-Dating-App: folgenlos.
- **Clean Up After Donnie**: Reason/Threaten – nur Dialog, Kampf passiert immer und zählt zum Profil. KGC, BB.
- **Buck Me!**: Say Nothing/Saved Cash – Bank lehnt Kredit in jedem Fall ab (KGC, BB, GR: "Saved Cash" macht Kredit schlecht); OL: "Saved Cash" "should" ein Herz geben (hedge, unbelegt).
- **Down to Earth**: Schmuggler ausschalten = Professional, töten = Violent. KGC.
- **Day Release**: Jetski zusammen (R+), Hände halten bei NINE1NINE und Balkon (R+), Rest (Kleid, Mattias Hand/Drogen, Champagner) ohne Effekt. KGC, BB, OL.
- **Swamped** (BB: Day Release): Brians Ruhestand erwähnen = R+ ; schweigen = Streit/R- in Recalibration. KGC, BB, OL, GR.
- **Home Sweet Home**: Andy unentdeckt kontaktieren = Andys Jacke. KGC.

### Kapitel 2
- **What's in the Bag?**: Halskette – wird so oder so Pfand. KGC, GR, BB.
- **Taking Care of Jason / Slam Dunk / Breakfast Run / Thrillbillies**: Fürsorge-Aktionen = R+. KGC.
- **Girls' Trip**: Defuse zweimal = kein Kampf, Lucia Professional (KGC); OL: keine Meterwirkung genannt.
- **Afternoon Delight**: Helfen = leiser Raub; ablehnen = laut, 3 Sterne. KGC, GR, BB, OL.
- Coffee Break, Twist Wrist Smash Grab: ohne Folge. KGC.

### Kapitel 3
- **Welcome to Vice City**: Geld nehmen = $500 je (GR), muss ausgegeben werden (BB, VCH). Kein Effekt auf Story/Belohnungen (VCH).
- **Dealer's Choice**: Hook kosmetisch; Pure = friedlich; Cut = Preisstreit, "Take It or Leave It" = Schießerei + Polizei. KGC, GR, BB, OL.
- **Dubious Provenance**: siehe Flowchart; Ablehnen ohne Rückruf = Teile 2–3 und Belohnungen weg (VCH, KGC, OL). Halifax erschießen = Profil negativ (KGC, GR, OL).
- **Meet the Heders**: Surf and Turf = R+. KGC.
- **Mami Knows Best**: Lorena $5.000 geben = R+; M7-Haus zerstören = dauerhaft. KGC.
- **Top Billing**: Bettler nur kosmetisch; Jasons Pommes nehmen = R+ (als Lucia). KGC, GR.
- **Credit Check**: Zärtlichkeiten = R+. KGC.
- **Safe Word**: Ablehnen = R+, teilnehmen = R- (Lucia lenkt ab). KGC, GR, OL (hedged).
- **The Missing Link**: Monty voll verhören = Professional-Bonus + hilft Cartel Heist; Monty stirbt in jedem Fall. KGC; GR-Labels unklar.
- **Company Property**: alle Kisten schützen = Professional-Bonus + mehr Sprengstoff; nur dann 3 Ladungen für Hidden Charges (KGC, VGH).
- **Hidden Charges**: Hilfe = R+ und mehr Türme = bis ~11 Min. Heist-Zeit (KGC, VGH). 
- **Bricked Up**: roter Beutel = Professional-Bonus + $3.500; Partner stehen lassen = R-. KGC.
- **The Cartel Heist**: Perfect Heist (alle 10 große Stapel, VGH; KGC/GR sprechen von $10 Mio. Vault-Cut/10×$1M OL) = Nicole lebt, $150.000; sonst Emergency Escape, Nicole stirbt scripted, $100.000. Spätere Wirkung auf Missionen/Trophäen nicht gefunden (VGH, TAB). Trophäe "Break the Bank" an Abschluss gebunden (PPT, VGH).
- **Here, Kitty Kitty**: Charles stirbt in jedem Fall (OL).
- Optional: Climbing the Cellerichain (kein Reward), This Is a Free Call From… (Raph/Shayna), Steal the Scooter (Penumbra). KGC, OL, VCH.

### Kapitel 4
- **Company Cars**: gewählte Autos bleiben. KGC, GR.
- **Pool Day**: Tequila Sunrise = R+; Eddie-Party bezahlen = Geld weg (NFT). KGC, VCH.
- **Making Gainz**: Steroide = Lucia Stärke 5/5, kein Gesundheitsbonus (GR); Ablehnen 4/4. 
- **Watch It**: Outfit-Wahl kosmetisch.
- **Bad Driver! (optional, vor Power Play)**: Felipe töten = $20.000 von Andrea; verschonen = Impaler + positives Profil (KGC, GR, OL); VCH: Fahrzeug unbestätigt.
- **Child's Play**: Gustavo stirbt in jedem Fall, kein Profilmark (KGC, GR, OL).
- **Headliners**: VIP-Wahl nur Auszahlung (bis ~$50.000 laut VCH); Bush weiterschlagen = Violent, stoppen = Restrained; im Club bleiben = R+ plus K17-Chance. KGC.
- **VCIA Takedown**: Omar töten = Profil negativ, ausschalten = Professional (KGC, GR, PO); Auszahlung fest $250.000 (PO); Wein-Antwort: "Overly Ripe Grapes" vermeidet Verdacht, "Old Term" macht Manager misstrauisch, Nate rettet (GR). Weitere Heist-Wahlmöglichkeiten (Dachroute vs. Tor): nur Websuche-Snippet (keine Konsequenz belegt).
- **Sunset**: Raul stirbt in jedem Fall. KGC, GR.
- **Starting From Zero**: Beziehung bleiben/trennen nur bei niedriger R (KGC, OL); Mattia/Giorgio mit leerer Waffe: schießen = Ruthless, nicht schießen = Restrained (KGC, OL, GR). Mattia überlebt.

### Kapitel 5
- **VC Baby**: Mattia helfen = ca. 9 min Fahrt, positives Profil (GR); sonst Beinbruch. Er überlebt.
- **Vor Protective Custody**: trennen (nur bei R 1–2/4, OL, KGE) blockiert Bridge/Bestes Ende; $2 Mio. Family Savings einzahlen, nicht entnehmbar (OL, VCH); $150.000 Checking für Abes Gebühr (KGE).
- **Protective Custody**: erschießen oder auf "Take Deal" warten. GL, PPE, KGE, XPE, OL.
- **The End of the Road**: Swim For It (dann Exit) oder No Surrender. 
- **Tower**: Stay Down oder Defend Jason. GL, PPE, KGE.

### Nebenaufgaben mit Entscheidungen (Auswahl)
Brother to Brother (Yago stirbt in jedem Fall; verlassen = Ruthless laut OL, retten = kein negativer Eintrag laut KGC), Kyle (Preis/Strawberry/Buddy), Skunk Ape (Verhandeln vor Schuss = $10.000), Peach!/Cellerica, Eddie Acosta, The Audacity (DacityCoin $22.350/$25.250/wertlos), Gene (Uhr), Dodos Rising Polar Bear, Freddie-Hurrikan (Betrag widersprüchlich: $5.000+Dubster vs $10.000 flat, VCH). Alles KGC/VCH.

---

## 3. Systeme / Meter

### Beziehung Jason & Lucia
- 4 Stufen. Namen: Running on Empty (1/4), Partners In Crime (2/4, VGR) bzw. Not So Hot (2/4, KGR, KGE, OL), Crazy in Love (3/4), Hot Together (4/4).
- Steigt: gemeinsame Hauptmissionen, Händchenhalten, SMS-Antworten, nebeneinander schlafen, Küssen, Raubüberfälle/Flucht vor Polizei, Sport/Billard (VGR); Minigolf, Tauchen, Fallschirm, Kajak, Gym, Zoo, Einkaufen; auch als Lucia spielen, sonst "stalls before Hot Together" (KGR). Missionswahlen siehe oben.
- Sinkt: Ignorieren von Texten/Anrufen, Partner mitten im Ausflug verlassen, lange Soloszeiten, Partner mit Auto treffen, Mission-Wahlen gegen den Partner, solo Stripclub (KGR); ein scripted Story-Punkt senkt um eine Stufe (VGR, = Recalibration-Streit laut KGC/OL).
- Anzeige: Jason-and-Lucia-Menü (Touchpad, Bumper) / D-Pad rechts halten (VGR); Herz-Icon bei Anstieg, Doppelherz über Zuhause bei Hot Together (KGR).
- Wirkung: Hot Together schaltet intime Szenen (KGR); Trennung ("Split Up") nur bei niedriger Stufe, schließt Bridge-Enden (KGE, OL); keine Stat-Boni (KGR). VGR: Paar kann nicht dauerhaft getrennt werden; Widerspruch zu Trennungs-Prompt. PPT: Beziehung "doesn't matter for trophies".
- Wert pro Aktion: nicht gefunden.

### Criminal Profile (professionell vs. Psycho)
- Pro Figur getrennt (VCH, KGC; KGE "both"; VGP sagt dazu nichts). Tiers laut VGP/VCH: Professional, Hardened, Violent, Psycho, Irredeemable. Vorab-/Snippet-Variante: Professional, Aggressive, Violent, Psycho + "Shattered" (nur Websuche, Release-Namen verlässlicher).
- Hebel (VGP): Professional = perfekte Stealth/nicht-tödlich; Hardened = Gewalt/auch tödlich, aber kein Dauer-Töten von Zivilisten/Polizei; Violent = unnötig Cops/Zivilisten töten, am Boden liegende Gegner erschießen; Psycho = regelmäßig Haustiere, Zivilisten, Polizei töten; Irredeemable = darüber hinaus, permanent. Tiers 1–4 reversibel (VGP, VCH).
- Zusätzlich benannte Mission-Marker: "Restrained" (Verschonen: Arnold, Halifax, Felipe, Omar, Mattia-Waffe, Bush) und "Ruthless" (Mattia schießen, Yago verlassen laut OL). Wie viele Punkte je Marker und Tier-Schwellen: nicht gefunden.
- Effekt: Focus-Buff (Professional/Hardened durch nicht-tödliche Takedowns, Violent/Psycho durch Headshots, VGP); Psycho verliert Surrender, Verhandlungen mit Cops (VGP); Ende: Violent/Psycho+ = Tod auf der Brücke (KGE, GL, PPE). PPT: Profil ändert Polizeiverhalten, 100% mit Violent-Profil möglich; Trophäe "Actions Speak Louder" (500 Profil-Aktionen).
- Anzeige in-game: Charakterseite mit Psycho-Warnungen (nur Snippet); sonst nicht gefunden. Kollateralschäden/Hitze/Wanted-Interaktion: VGP erwähnt Kollateral nicht (Snippet: Raub ohne Kollateral = restrained).

### Family Savings / BuckMe
- Konto, Einzahlungen nicht entnehmbar; nur dieses Konto zählt für $2 Mio. (OL, VCH, KGE). Cartel-Heist-Cut zählt dazu (OL). 
- Schwellen: $2 Mio. für Bestes Ende; $500.000–$1 Mio. für "Jason Escapes with Rocco" (GL, PPE, KGE, XPE).

### Weitere
- Wanted Level (Afternoon Delight, Steal the Scooter; BB).
- Crew/Loyalität/Ruf-Systeme: nicht gefunden. Keine Crew-Auswahl für Heists in gelesenen Quellen; Heist-"Ansatz" besteht aus Prep-Erfolgen (Company Property → Hidden Charges → Vault-Zeit) und Performance (Perfect Heist).
- Stealth vs. laut beim Cartel Heist: VGH: kein Vergleich; Prep-Missionen steuern Zeit. Sonst nur der Kampfweg beschrieben.

---

## 4. Endings-Matrix

Anzahl uneinig (siehe Widersprüche). Entscheidend: Méndez (erschießen vs. Take Deal), Beziehung, Profil, Family Savings, Brücken-/Tower-Wahl.

Variante GL/PPE (12 aufgelistet, "mindestens 13"):
| # | Pfad | Profil | Beziehung | Savings | Wahl | Ergebnis |
|---|---|---|---|---|---|---|
| 1 | Bridge | Psycho/Irredeemable | 3–4 | <2 Mio | Swim | beide tot |
| 2 | Bridge | Psycho/Irredeemable | 3–4 | 2 Mio | Swim | beide tot, Geld an Lorena/Tommy |
| 3 | Bridge | Hardened | 4/4 | <2 Mio | Swim | Jason im Knast, Lucia frei |
| 4 | Bridge | Professional | 4/4 | 2 Mio | Swim | BESTES ENDE: Jason später frei, Familie vereint |
| 5 | Bridge | beliebig | 3–4 | <2 Mio | No Surrender | beide tot |
| 6 | Bridge | Professional | 3–4 | 2 Mio | No Surrender | beide tot, Geld an Lorena |
| 7 | Penthouse | Psycho | getrennt | 2 Mio | Stay Down | Jason tot, Lucia frei |
| 8 | Penthouse | Psycho | getrennt | 2 Mio | Defend Jason | beide tot |
| 9 | Penthouse | Hardened | getrennt | <2 Mio | Stay Down | Jason tot, Lucia lebt |
| 10 | Penthouse | Professional | getrennt | 500k–1 Mio | ? | beide leben, Jason mit Hund Rocco auf der Flucht |
| 11 | Spezial | Professional | getrennt | 2 Mio, Méndez tot | ? | Lucia nimmt Deal, Jason frei aber getrennt (PPE) |
| 12 | Swamp | ? | ? | ? | Take Deal | Méndez lässt beide hinrichten |

Variante KGE (8): Two Years Later (best), Jason Takes the Fall, Failed Escape, No Surrender, Jason Escapes with Rocco (Tower, beide Professional, ≥$500k), Defend Jason, The Sacrifice (Stay Down), Méndez's Deal (Swamp, beide tot).
Variante XPE (9): u. a. Everyone Survives and Thrives, Jason Imprisoned, The Separation, Tommy's Future (No Surrender + 2 Mio), Life of Crime, Go Out Together, Change Your Mind, Fight To The End, Buried in the Swamp.
Variante OL/VCH: Swim For It hängt von Profilen, Beziehung und Savings ab; Take Deal = schlechtestes Ende, überspringt Finale (VCH).

Bestes Ende (GL, PPE, KGE, XPE, KGC-Checkliste): beide Professional, Hot Together 4/4, $2 Mio. Family Savings, Méndez erschießen, Swim For It, dann Exit. Nach Abspann: Lucia zahlt Abe $2,5 Mio, Jason nach zwei Jahren frei (VCH).

Trophäen: "You Gotta Know When to Get Off" (Gold) = "Complete the final mission" (GW, PPT, KGE); bei jedem Ende; an kein bestimmtes Ende gebunden (PPT: keine endingspezifische Trophäe). Abschluss schaltet 100%-Checkliste und Cheats (GL, PPE).
Replay: Nach Abspann Rückkehr kurz vor Protective Custody/letzte Missionen (KGE, GL, PPE, XPE, VCH). Tower-Enden brauchen Save vor Protective Custody mit Beziehung ≤2/4 (KGE). Point of no return: Bestätigen von Protective Custody an Abes Tür (KGE); danach direkt Finale.

---

## 5. Verpassbares durch Entscheidungen
- Dubious Provenance: Statue ablehnen ohne Halifax-Rückruf vor Kap.3-Ende = Teile 2–3 + Crowex-Uhr verpasst (VCH, KGC, OL).
- Bad Driver!/Felipe: nur vor Power Play (Kap.4); Töten = $20.000, Verschonen = Impaler (KGC, VCH, OL).
- Heist-Ergebnis Cartel Heist: Perfect Heist (+$50.000 gegenüber Emergency, Nicole). Mission nicht wiederholbar.
- Positive Mental Attitude (Bronze): erste Meditation nur in Kap.1, "currently unclear" ob nötig (PPT).
- Trophäen nach PPT: nichts für 100% verpassbar außer evtl. Positive Mental Attitude; keine Trophäe hängt an Beziehung, Profil-Tier oder Endwahl (außer Gold für Abschluss und "Actions Speak Louder").
- Beziehungs-/Profil-bezogene Freischaltungen: Andys Jacke (Home Sweet Home), Hot-Together-Szenen, K17 Pistole (Headliners), Felipe's Impaler, Arnold-Zahlung $10.000.

---

## Widersprüche
- Anzahl Enden: 12 gelistet/"mindestens 13" (GL, PPE), 8 (KGE), 9 gelistet/"fast 10 (potentiell 23)" (XPE), 6 (Digit, aus story_missions.md), Websuche: "eight major, 13 variations".
- Beziehungsstufe 2/4: "Partners In Crime" (VGR) vs "Not So Hot" (KGR, KGE, OL, Insider).
- Bestes-Ende-Beziehung: 4/4 (GL, PPE, KGE) vs 3/4 oder 4/4 (OL).
- Profil fürs gute Ende: Professional (GL, PPE, KGE, XPE) vs Hardened oder Professional (OL, KGE für Ende 2); VCH: Quellen uneins.
- Savings-Schwelle: $2 Mio. (alle Ending-Guides) vs Rocco-Ende ≥$500.000/$500k–$1 Mio.; Websuche: eine Quelle "weniger als 2 Mio. für gutes Ende"; XPE-Tabelle "Poor relationship" bei Jason Imprisoned widerspricht Text; KGE-Replay widerspricht "kein Replay".
- Arnold-Töten: Hardened (BB, KGC, VCH) vs Violent (OL). $10.000 von Brian: KGC, GR vs nur eine Quelle (VCH).
- Donnies Angebot: BB (R-/R+) vs KGC (nur Zusatzszene).
- Brians Ruhestand: Swamped (KGC, OL, GR) vs Day Release (BB).
- Felipe-Belohnung: Impaler (KGC, GR, OL) vs unbestätigt (VCH). Kill-Folge für Profil: nur implizit (OL).
- Cartel-Heist-Beute: 10 große Stapel/$150.000 (VGH, KGC, OL), GR "$10 Mio. aus dem Tresor", Vault-Zeit 55 s (TAB) vs 38 s (Websuche-Snippet); Prep-Anzahl 3 vs 4 (Snippet).
- Starting From Zero: Kap.4 (KGC, OL), Kap.5 (GR), "letzte Mission" (PPT) vs "The End of the Road" als Finale (KGC, OL, KGE).
- Trennen: "Split Up" blockiert Enden (KGC, KGE, OL) vs "kann nicht dauerhaft getrennt werden" (VGR, Websuche).
- Wo Trennung angeboten wird: Starting From Zero (KGC) vs vor Protective Custody/law office (OL, KGE).
- Omar: Professional-Bonus (KGC), Restrained-Meldung (PO), kein Endeffekt (PO).
- Freddie-Hurrikan: $5.000 + Dubster (Beebom/LADbible laut VCH) vs $10.000 flat (PowerPyx laut VCH).
- Safe Word: bestätigt (KGC, GR) vs "should" (OL).
- Profil-Tiers: 5 Tiers (VGP, VCH) vs 4 + Shattered (Vorabberichte, Snippet).
- Finale Rückkehr: "vor letzten zwei Missionen" (PPE) vs "kurz vor Protective Custody" (KGE).

## Nicht gefunden
- Punktwerte/Schwellen der Beziehungs- und Profil-Meter; wie Kollateralschaden/Hitze/Wanted konkret zählen; wo das Profil in-game angezeigt wird (nur Snippet-Hinweis).
- Eine Trophäe pro Ending, "Perfect Heist"- oder Nicole-Trophäe (PPT: keine); Long-term-Folge von Nicoles Tod (VGH, TAB).
- Crew-/Loyalitäts-/Ruf-Systeme, Crew-Auswahl für Heists; stealth vs. laut-Vergleich für Cartel Heist/VCIA Takedown (nur Snippets zur Dachroute).
- Bridge-Endings genaue Regeln "Hardened/Professional" (Quellen uneins), Bedingungen für Ending 11 und 12 (GL "unconfirmed").
- Langzeitfolge von Island Dreams (Dobbs), Dubious Provenance Teil 3 Belohnungen exakt, Sinfrontera/Security-Expert-Entscheidungen, Chapter-2/3-Nebenentscheidungen jenseits oben.
- Nicht lesbar: PC Gamer Endings (abgeschnitten), Dexerto Criminal Profile (abgeschnitten), alcasthq/mobalytics (403).
