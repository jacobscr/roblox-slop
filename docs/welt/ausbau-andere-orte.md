# Ausbau der drei anderen Landeplätze auf 600 × 600

Stand 31.12.2026. Kurzplan nach dem Muster von [pompom_meadow_gross.md](pompom_meadow_gross.md). **Erst bauen, wenn Bubble Meadow groß Jacob gefällt** (`KONZEPT.md`, Abschnitt 12).
Lage und Abstände sind von Hand überschlagen, **nicht** wie bei Bubble Meadow durchgerechnet. Vor dem Bau bekommt jeder Ort dieselbe Prüfung: Terrain-Tabelle, Steigungen, Laufzeiten, Sichtlinien.

**Gilt für alle drei**
- Der kleine Bauplan bleibt unverändert als Kern (rund ±110 um den Ursprung). Weg fallen nur Rand, Wände und nahe Kulisse.
- Sechs Viertel, sechs Fangstellen (4 sichtbar, 2 versteckt mit +25 % Glück und Stempel), drei Pip-Bots, die nur ankaufen, 40 Splitterstellen, 5 Goldkapseln, 3 Sichtungen je Viertel, ein Schauergebiet je Viertel.
- Rundweg 10 breit bei Radius rund 110 bis 200, dazu fünf Tore vom Kern. Randlinie bei rund ±300 mit mindestens drei verschiedenen Gründen, warum es nicht weitergeht.
- Heimat und Gast mit denselben Anteilen wie auf der Wiese: gewöhnlich 0,75 zu 0,25, selten und episch 1,25 zu 0,75, legendär 1,5 zu 1. Jede Stelle braucht mindestens eine gewöhnliche, eine ungewöhnliche und eine seltene Art.
- Das mythische Alien bleibt genau an seiner Stelle und unter seiner Bedingung.
- Budget je Ausschnitt 600.000 Dreiecke, Lichter höchstens 12 im Umkreis von 200 Studs. Bauteile aus dem Kit der Wiese, nur neu eingefärbt, dazu die unten genannten.

## 1. Pink Dunes (`pompom_dunes`)

**Idee:** Ein rosa Meer aus Sand. Die Wiese ist zum Hüpfen, die Dünen sind zum Gleiten: Alles hier rutscht, weht und singt.
**Hauptlandmarke:** The Wind Ring bei (40, −66) bleibt. Über ihm kreisen neun große Ringsteine langsam bis y 95, damit man ihn aus jedem Viertel sieht.
**Kern wird:** Drift Village mit Oase, Kiosk (−28, 58), Rakete, Buch. Die Wind Rocks bei (76, 18) werden zum Fuß der Mesa.

| Viertel | Mitte (x, z) | Höhe | Charakter | Nebenlandmarke | Was man tut |
|---|---|---|---|---|---|
| 1 Drift Village | (−20, 30) | −5 bis 6 | Zeltdächer, Oase, Kakteengarten im Südwesten bei (−170, 190) | Lampion-Segel, 16 hoch | verkaufen, Teetisch, Windspiel |
| 2 Wind Mesa | (130, 20) | 8 bis 30 | runde Schichtfelsen in drei Stufen | Pancake Tower, 34 hoch | Wind Rocks, klettern, Panorama |
| 3 Singing Dunes | (−40, −200) | 0 bis 42 | höchste Düne, der Sand summt beim Rutschen | Dune Organ, sieben Steinpfeifen | Sandrutschen, Orgel spielen |
| 4 Palm Lagoon | (170, 190) | −5 bis 8 | zweite, breite Oase, grün und kühl | umgestürzte Riesenmuschel | planschen, Hängematten, Floß |
| 5 Ribbon Canyon | (−215, −10) | 0 bis 38 | enge, gewellte Schlucht mit Farbstreifen | Steinbrücke | Aufwind, Echo, Versteckspiel |
| 6 Sunken Shell | (205, −195) | −10 bis 14 | halb versunkenes Riesenschneckenhaus | die Muschelspirale, 30 hoch | im Inneren hinablaufen |

| Fangstelle | Lage (x, y, z) | Art | Heimat von | Verkauf |
|---|---|---|---|---|
| `dunes_oasis` | (−6, −5, 8) | sichtbar, alt | Palmoo, Fennip | Kiosk, rund 5 s |
| `dunes_rocks` | (76, 8, 18) | sichtbar, alt | Boldozy, Duskaboo (nachts), **Razkorn nur hier bei Nacht** | Kiosk, rund 9 s |
| `dunes_song` | (−40, 24, −190) | sichtbar | Breezlo, Melodune | Bot (−130, −110), rund 10 s |
| `dunes_lagoon` | (165, −3, 185) | sichtbar | Sandoo | Bot (140, 165), rund 2 s |
| `dunes_ledge` | (−225, 34, −30), Felsbalkon über der Schlucht | versteckt | Pebbo, Kitelo | Bot (−130, −110), rund 10 s |
| `dunes_shell` | (205, −8, −195), Herz des Schneckenhauses | versteckt | Mirajoo | Bot (180, −160), rund 4 s |

- **Bewohner:** Mira Mint (Teeverkäuferin, 3 Sandoo), Old Pancake (stapelt Steine, 2 Boldozy), Hum (dirigiert die Düne, Orgelmelodie nachspielen), Coco (schläft auf dem Floß, 5 Kokosnüsse), Ribbon (malt Farbstreifen, Aussicht vom Balkon), Curly (Einsiedlerkrebs ohne Haus, findet am Ende eins).
- **Spielzeug:** drei Sandrutschen von (−40, −215) nach Süden, zwei Aufwinde (−205, 5) und (−60, −150), Muschelrutsche nach innen, Kaktus-Trampoline am Kiosk und auf der Mesa, Drachensegler von der Mesa zur Lagune, Rollstein-Laufrad, Schnellweg im Schluchtboden, Geysir-Kissen in der Lagune.
- **Geheimnisse:** Balkon nur vom Aufwind aus sichtbar; Schneckenhaus rauscht, wenn man näher kommt; Schatten der Ringsteine zeigt mittags auf eine Goldkapsel; die Orgel öffnet bei fünf richtigen Tönen eine Sandtür; nachts glühen Razkorns Spuren von der Schlucht zu den Wind Rocks.
- **Ränder:** Dünenkamm mit Abbruch (Norden, Westen), Tafelberge (Osten), Wolkenmeer (Süden). Kulisse: endlose Dünenreihen, der Ringplanet im Ring.
- **Neu im Kit:** `sandSlide`, `windLift`, `canyonWall` (Schichtwand mit Welle), `shellSpiral`.
- **Achtung:** Gold auf Rosa ist schwach, der dunkle Sockel am Ring bleibt Pflicht. Der Weg des Mythischen ist unheimlich, aber nie bedrohlich.

## 2. Crystal Hollow (`glimmer_hollow`)

**Idee:** Ein Tal, das auf Berührung klingt und leuchtet. Dunkelheit ist hier gemütlich, und jeder Schritt macht Licht.
**Hauptlandmarke:** The Star Heart bei (−8, −64) bleibt. Aus seiner Spitze steigt ein dünner Lichtfaden mit fünf schwebenden Splittern bis y 110, der im Herzschlag aufhellt.
**Kern wird:** Hollow Camp mit Sims, Rampe, Kiosk (−27, 38), Crystal Garden. Der Eingang der Glow Cave liegt am Westrand des Kerns und führt jetzt weiter hinein.

| Viertel | Mitte (x, z) | Höhe | Charakter | Nebenlandmarke | Was man tut |
|---|---|---|---|---|---|
| 1 Hollow Camp | (0, 20) | 0 bis 12 | Zelte aus Leuchtstoff, Kristallbeete | Laternenbogen, 16 hoch | verkaufen, Beete zum Klingen bringen |
| 2 Lantern Caverns | (−190, −20) | −8 bis 18 | drei verbundene Pilzhöhlen hinter der Glow Cave | Riesenlaternenpilz, 24 hoch | Höhlenrunde, Pilztrampoline |
| 3 Prism Ridge | (150, −190) | 6 bis 44 | Grat aus Prismen, wirft Regenbögen | Prisma-Tor | klettern, Lichtstrahlen drehen |
| 4 Mirror Springs | (200, 45) | −4 bis 6 | warme, spiegelnde Leuchtbecken in Terrassen | Dampfblüte | baden, von Becken zu Becken rutschen |
| 5 Echo Gorge | (−185, −205) | −6 bis 26 | schmale Klamm mit Brücken | hängende Kristallglocke | Echo-Spiel, Glocke läuten |
| 6 Starfall Terrace | (40, 215) | 12 bis 34 | offene Terrassen hinter dem Landeplatz, viel Himmel | Sternwarte, 22 hoch | Sterne schauen, Schwebesteine |

| Fangstelle | Lage (x, y, z) | Art | Heimat von | Verkauf |
|---|---|---|---|---|
| `hollow_garden` | (36, 0, 4) | sichtbar, alt | Prizzle, Chimbo | Kiosk, rund 5 s |
| `hollow_cave` | (−78, 0, −8) | sichtbar, alt | Fungloo, Flapsi, Lumello | Kiosk, rund 6 s |
| `hollow_prism` | (150, 40, −180) | sichtbar | Quartzel | Bot (120, −150), rund 5 s |
| `hollow_springs` | (195, −3, 45) | sichtbar | Opalou | Bot (150, 90), rund 5 s |
| `hollow_geode` | (−200, −4, −215), Inneres einer Druse | versteckt | Glintle, Starloom (nachts) | Bot (−160, −170), rund 5 s |
| `hollow_perch` | (110, 62, 230), schwebende Kristallinsel | versteckt | Kaleidoo | Bot (150, 90), rund 12 s mit Sprung |

- **Bewohner:** Tink (Kristallstimmer, Tonleiter), Morel (Pilzgärtner, 3 Fungloo), Prism (dreht Spiegel, Regenbogen auf das Tor lenken), Misty (badet immer, 5 Handtücher), Ding-Dong (Glockenwesen, Glocke zu zweit läuten), Astra (Sternwarte, ein Alien bei Nacht).
- **Spielzeug:** Kristall-Sprungfelder am Camp, im Prism Ridge und auf der Terrasse, Lichtlift am Star Heart, Eisrutsche vom Grat in die Springs, Pilztrampoline, Loren-Seifenblase durch die Höhlen, Schwebesteine zur Insel (sie erscheinen im Herzschlag), Schnellweg über Leuchtmoos, Schwerelos-Kuppel in der Sternwarte.
- **Geheimnisse:** Druse öffnet sich, wenn man dreimal klingelt; Schwebeinsel vom Camp aus nur als heller Stern zu sehen; Höhlenzeichnungen zeigen den Weg zur Klamm; das Star Heart schlägt schneller, wenn vier Spieler ringsum stehen; hinter der Dampfblüte sitzt ein Deko-Molch mit Badehaube.
- **Ränder:** Kristallwand (Westen, Norden), Abbruch in ein leuchtendes Tal (Osten), Sternenabgrund (Süden). Kulisse: Mondplanet Lumi, Kristallberge mit Lichtadern.
- **Neu im Kit:** `T_Crystal` und `T_FacetRock` öffentlich, `jumpCrystal`, `lightBeamPuzzle`, `floatingStones`, `caveShell` (verbundene Höhlen aus `Kit.carve` und Parts).
- **Achtung:** Kamera in den Höhlen: Decken mindestens 16 hoch, Gänge 14 breit. Leuchtflächen höchstens ein Sechstel des Bildes. Kein Mythic an diesem Ort, das ist im Konzept so.

## 3. Frost Lake (`glimmer_lake`)

**Idee:** Winterferien auf einem fremden Planeten: schlittern, rodeln, Kakao trinken und warten, bis der Himmel tanzt.
**Hauptlandmarke:** The Sleepy Comet bei (−16, −62) bleibt. Sein Schweif verlängert sich als Band aus Eisfunken bis y 105 nach Nordwesten und zeigt dabei auf den Comet Crater.
**Kern wird:** Cocoa Harbor mit See, Ice Holes, Kiosk (40, 64). Der bestehende Grat ist der Anfang der Aurora Ridge.

| Viertel | Mitte (x, z) | Höhe | Charakter | Nebenlandmarke | Was man tut |
|---|---|---|---|---|---|
| 1 Cocoa Harbor | (0, 30) | 0 bis 4 | Hafen am Eis, bunte Fischerhütten, See bis z −130 vergrößert | Kakao-Kessel, 14 hoch | schlittern, Eisfischen, verkaufen |
| 2 Aurora Ridge | (165, −50) | 18 bis 54 | Grat in drei Stufen mit Eishörnern | The Great Horn, Spitze y 62 | Polarlicht aus der Nähe, Abfahrt |
| 3 Pinecone Woods | (−210, 40) | 2 bis 20 | dichter Schneewald, warme Fenster | Zapfenhaus, 22 hoch | Baumhäuser, Schneeballziele |
| 4 Comet Crater | (−190, −200) | −8 bis 22 | runder Krater mit leuchtenden Splittern | großer Splitter, 26 hoch | Halfpipe, schweben |
| 5 Whale Ice | (190, −220) | −6 bis 24 | Eishöhle, gewölbt wie ein freundlicher Wal | der Eiswal, bläst alle 60 s | durch den Bauch laufen |
| 6 Snowdrift Slopes | (130, 205) | 2 bis 44 | Rodelhänge, Schneemänner | The Snow Globe, begehbare Kugel | rodeln, Schneemann bauen |

| Fangstelle | Lage (x, y, z) | Art | Heimat von | Verkauf |
|---|---|---|---|---|
| `lake_holes` | (−22, 0, 8) | sichtbar, alt | Chillop, Plungo, Lunafin (nachts) | Kiosk, rund 7 s |
| `lake_ridge` | (76, 18, −34) | sichtbar, alt | Glissy, Auroo, **Glaskrag nur hier beim Polarlicht** | Kiosk, rund 9 s mit Sprung |
| `lake_pines` | (−205, 8, 40) | sichtbar | Mittsy, Hushoo | Bot (−200, −80), rund 9 s |
| `lake_crater` | (−185, −6, −195) | sichtbar | Flurrbo | Bot (−200, −80), rund 9 s |
| `lake_whale` | (190, −4, −220), im Bauch des Eiswals | versteckt | Sealumi | Bot (160, −180), rund 5 s |
| `lake_globe` | (190, 44, 215), Inneres der Schneekugel auf dem höchsten Hang | versteckt | Polaroo | Bot (120, 160), rund 7 s |

- **Bewohner:** Cocoa Joe (rührt den Kessel, 5 Marshmallows), Skipper Slide (schlittert im Kreis, 3 Chillop), Pinny (Eule mit Schal, Lichterkette reparieren), Shard (sammelt Splitter, Kraterrunde), Bluebelle (singt mit dem Wal, Melodie), Frosty Fred (Schneemann ohne Nase).
- **Spielzeug:** drei Rodelbahnen, Eisrutsche vom Grat bis zum See, Fontäne des Wals als Lift auf seinen Rücken, Schneehaufen-Trampoline, Krater mit halber Schwerkraft, Schlittschuh-Schnellweg rund um den See, Gondel vom Hafen zum Grat, Schneekanone zur Rodelbahn.
- **Geheimnisse:** Eingang in den Wal nur sichtbar, wenn er bläst; von außen sieht man in der Schneekugel eine winzige Bubble Meadow; unter dem Eis schwimmt nachts Lunafins Schatten zur nächsten Kapsel; hinter dem Zapfenhaus führt ein Tunnel zum Krater; beim Polarlicht erscheint Glaskrags Umriss im Great Horn.
- **Ränder:** Packeis mit offener Eisfläche (Norden), Gletscherwand (Osten), Tannenhang (Westen), verschneite Hügel (Süden). Kulisse: Pim und Pam, ferne Eisberge.
- **Neu im Kit:** `sledTrack`, `gondola`, `iceWhale`, `snowGlobe`, `lowGravityZone`.
- **Achtung:** Weiß auf Weiß. Jede Fläche braucht blaue Schatten, jedes Viertel eine warme Farbe (Fenster, Schals, Wegleuchten). Das Eis bleibt beherrschbar: Rutschen nur auf den Schlittschuh-Bahnen.

## 4. Offene Punkte
- Reihenfolge bleibt Pink Dunes, Crystal Hollow, Frost Lake. Zuerst den Kern nach `ENTWURF-HINWEISE.md` prüfen, denn die Bauskripte liefen noch nie in Studio.
- Vier neue Spot-IDs je Ort in `Config/Sites`, `Aliens.spots` und `Economy.indexRewards`. Alte IDs bleiben.
- Terrain-Slots: Die Wiese belegt künftig bis zu sieben. Die Vergabe für alle vier Orte vorher festlegen.
- Die Orte liegen 3.000 Studs auseinander. Mit Wolkenboden Ø 2.600 bleibt eine Lücke von 400. Fernwasser und Hügel dürfen nicht über 1.400 vom Ursprung hinausreichen.
- Himmelsbilder und Symbole laufen über Jacobs Freigabe für bis zu 100 weitere Bilder. Sie gilt laut Karte für die drei anderen Landeplätze und Menüsymbole.
