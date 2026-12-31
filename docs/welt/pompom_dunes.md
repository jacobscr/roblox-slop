# Pink Dunes (`pompom_dunes`)

Planet Pompom, Raketenstufe 1, Weltursprung (3000, 0, 0). Bausteine, Vorlagen und Formeln: [README](README.md).

## 1. Stimmung

Weite rosa Dünen im tiefen Abendlicht, still und warm. Der Wind hat aus dem Fels einen riesigen Ring geschliffen, der leise summt. In einer Mulde liegt eine grüne Oase, auf der Felsstufe im Osten tanzt der Sand zwischen runden Steinsäulen.

**Postkarte:** Der Ringplanet hängt genau im Loch des Wind Ring, davor glitzert die Oase zwischen Pompom-Palmen.

## 2. Farben und Material

| Anteil | Farbe (RGB) | Rolle |
|---|---|---|
| 60 % | Rosa Sand 247, 178, 198; Schattensand 224, 134, 164 | Boden, Dünen |
| 30 % | Fels hell 255, 206, 196; Fels dunkel 206, 112, 142 | Schichtfelsen, Landmarke |
| 10 % | Oasengrün 92, 206, 160; Wasser 96, 214, 224 | nur Oase, Kakteen, wenig Dünengras |
| Signal | Gold 255, 214, 90 mit dunklem Rand 74, 62, 112 | nur Benutzbares |

Stämme 186, 116, 126. Palmkronen 255, 240, 222, damit sie sich vom Meadow unterscheiden. Dünengras 236, 208, 160. Wegleuchten 130, 236, 220.
Gold auf Rosa hat weniger Kontrast als auf Türkis: Jeder Ringstrich bekommt hier unten einen dunklen Sockel 2,8 × 0,2 × 1,1.

| Zweck | Pack | Ersatz ohne Upload |
|---|---|---|
| Boden | `sand_pink_005` auf `Sand` | `Sand` mit Terrainfarbe laut README |
| Weg | `sand_white_003` auf `Salt` | `Salt` 255, 228, 214 |
| Schichtfelsen | glatt lassen (`stone_wall_canyon_002` nur testen, es ist eine Mauertextur) | `SmoothPlastic` in zwei Farben |
| Wasser | `water_caustics_aqua_001` | `Glass` 96, 214, 224, `Transparency 0,3` |
| Himmel Tag | `Skies/golden_hour_amber_*` (erste der vier laut `CATALOG.csv`) | Standardhimmel, Atmosphere färbt ein |
| Himmel Nacht | `Skies/night_stars_navy_000` | Standardhimmel, `StarCount 4000` |

## 3. Licht

Ausgangspunkt: „Bright cartoon“ mit der warmen Farbe aus „Lava and ember“, aber hell und freundlich. Tiefere Sonne als auf der Wiese, damit die Dünen Form bekommen.

| Eigenschaft | day | night | event (Bubble Rain) |
|---|---|---|---|
| Ambient | 128, 100, 112 | 62, 58, 112 | 126, 110, 134 |
| OutdoorAmbient | 170, 136, 146 | 92, 88, 150 | 166, 148, 176 |
| Brightness | 2,6 | 0,8 | 2,2 |
| ClockTime | 16,9 | 0 | 16,9 |
| ColorShift_Top | 255, 196, 140 | 160, 160, 255 | 255, 196, 224 |
| ColorShift_Bottom | 140, 80, 120 | 50, 40, 100 | 120, 100, 150 |
| Atmosphere Density / Offset | 0,3 / 0,1 | 0,24 / 0,1 | 0,33 / 0,1 |
| Atmosphere Color | 255, 196, 172 | 78, 72, 140 | 240, 196, 236 |
| Atmosphere Decay | 255, 140, 130 | 60, 44, 110 | 190, 160, 255 |
| Glare / Haze | 0,4 / 1,4 | 0 / 0,4 | 0,3 / 1,5 |
| Bloom Intensity / Size / Threshold | 0,4 / 24 / 1,4 | 0,7 / 24 / 1 | 0,6 / 28 / 1,2 |
| ColorCorrection Brightness / Contrast / Saturation | 0 / 0,1 / 0,1 | 0,04 / 0,06 / 0,1 | 0,02 / 0,06 / 0,16 |
| ColorCorrection TintColor | 255, 244, 234 | 232, 230, 255 | 255, 240, 252 |

## 4. Lageplan

Ein Zeichen = 5 Studs breit, 9 Studs tief. Der Spieler schaut am Spawn nach **Nordosten**.

```text
        Norden (−Z), Blick ab Spawn
z -108 |#############################################|
z  -99 |#######################,,,,,,,,,#############|
z  -90 |################,,,,,,,,,,,,,,,,,,,,,########|
z  -81 |#############,,,,,,,,r,,,,,,,,,,,,,,,,,######|
z  -72 |##########,,,,,,,,,,,,,,,,,,^^^^^,,,,,,,#####|
z  -63 |#########,,,,c,,,,,,,,,,,,,,^^L^^,,,,,,,,####|
z  -54 |########,,,,,,,,,,,,^^^,,,,,,^^^,,,,,,,,,,###|
z  -45 |######,,,,,,,,,,,,,,,,,,,,,,,:,,,,,,,,,,,,,##|
z  -36 |#####,,,,,,,,,,,,,,,,,,,,,,,::,,,,,,,,,r,,,,#|
z  -27 |####,^^^^^H^^,,,,,,,,,,,,,,,:,,,,,,,,,,,,,,,#|
z  -18 |###,,,,,,,,::,,,,,,,aaa,,,,::,,,,,,,,,,,,,,,#|
z   -9 |###,,,,,,,,,::,,,aa,,,,,a,::,,,,,,,,^^^,,,,,#|
z   +0 |##,,,,,,,,,,,::,a,,~~~~,,a::,,,,,^^^^bb^^^,,#|
z   +9 |##,,,,,,,,,,,,::a,,~~A~~,:a,,,,,^^bb^^^^b^^,#|
z  +18 |##,,,,,,,,,,,,,:aa,,~~~,,a,,,,::::b^^B^^b^^,#|
z  +27 |#,,,,,,,,,,,,,,,:aa,,,,aa:::::::^^bb^^^^b^^,#|
z  +36 |#,,,,,,,,,,,,,:::,,,,:::::,,,,,,,^^^^bb^^^,##|
z  +45 |#,,,R,,,,,,,,:::::::::,,,,,,,,,,,,,,^^^,,,,##|
z  +54 |#,,,,,::,,,,::::K,,,,,,,,,,,,,,,,,r,,,,,,,###|
z  +63 |##,,,,,::::::,,,,,,,,,,,,,,,^^^^,,,,,,,,#####|
z  +72 |##,,,,,,,:S:,,,,,,,I,,,,,,,,,,,,,,,,#########|
z  +81 |###,,,,,,,,,,,,,,,,,,,,,,,c,,,,,#############|
z  +90 |#####,,,,,,,,,,,,,,,,,,,,,,,#################|
z  +99 |#########,c,,,,,,,,,,,,,#####################|
z +108 |#############################################|
       x−110                 x0                 x+110
```

Legende: `S` Spawn, `P/R` LandingPad mit Rocket, `K` Kiosk, `I` IndexBoard, `L` Landmark, `A`/`B` Fangstelle mit Ring `a`/`b`, `H` Hideout, `:` Weg, `~` Wasser, `^` Boden ab 3,5 Studs Höhe, `r` Schichtfelsen, `c` Kakteen, `,` freier Sand, `#` außerhalb der Wand.

| Element | x | y (Boden) | z | Grundfläche | Drehung (Yaw) |
|---|---|---|---|---|---|
| Spawn | −62 | 0 | 74 | 8 × 8 | −36° |
| LandingPad | −88 | 0 | 46 | 28 × 28 | 0° |
| Rocket | −88 | 0 | 46 | 9 × 9, 14 hoch | −117° |
| Kiosk | −28 | 0 | 58 | 14 × 14, 12,9 hoch | 106° |
| IndexBoard | −14 | 0 | 71 | 12 × 4, 9,5 hoch | 85° |
| Landmark | 40 | 5 | −66 | 47 × 10, 43,5 hoch | 144° |
| SpotA | −6 | −5 | 8 | Zone r = 24 | 0° |
| SpotA AlienAnchor | −6 | −3,4 | 8 | 1 × 1 × 1, unsichtbar | 140° |
| SpotA SignPost | −11,8 | −3 | 34,4 | 3 × 1, 8 hoch | 128° |
| SpotB | 76 | 8 | 18 | Zone r = 16 | 0° |
| SpotB AlienAnchor | 76 | 8,4 | 18 | 1 × 1 × 1, unsichtbar | 112° |
| SpotB SignPost | 60,8 | 8 | 29,3 | 3 × 1, 8 hoch | 82° |
| Hideout | −60 | 5,5 | −30 | 14 × 12, 7 hoch | −121° |

Begehbar rund 35.000 Quadrat-Studs.

**Wege** (festgetretener heller Sand)

| Weg | Breite Farbband | Wegpunkte (x, z) |
|---|---|---|
| Main | 10 | (−62, 74) → (−44, 48) → (−24, 24) |
| Rocks | 10 | (−42, 46) → (−10, 42) → (30, 25) → (55, 20) |
| Ring | 8 | (14, 20) → (26, −14) → (36, −48) |
| PadArm | 8 | (−64, 70) → (−78, 54) |
| KioskArm | 8 | (−46, 52) → (−35, 56) |
| NookArm | 5 | (−34, 18) → (−52, −18) |

**Terrain**

Grundhöhe `base = 0`, Kulissenboden `discY = −26`. Reihenfolge einhalten.

| Nr. | Form | Mitte (x, z) | Radien / Kante | Höhe |
|---|---|---|---|---|
| 1 | mound | (40, −66) | rx 38, rz 38 | H 5 |
| 2 | mound | (−66, −28) | rx 46, rz 18 | H 6 |
| 3 | mound | (−6, −56) | rx 40, rz 15 | H 4 |
| 4 | mound | (36, 66) | rx 36, rz 13 | H 5 |
| 5 | plateau | (−6, 8) | rx 26, rz 26, edge 16 | top −3 |
| 6 | plateau | (−6, 8) | rx 11, rz 11, edge 4 | top −5 |
| 7 | plateau | (76, 18) | rx 24, rz 24, edge 8 | top 8 |
| 8 | ramp | (30, 25) → (55, 20) | Breite 16 | y 0 → 8 |

Oasenbecken: Wasserfläche als stehender Zylinder Ø 26, h 0,3, Oberkante y −3,6, `CanCollide = false`. Wassertiefe 1,4 Studs.
Oasenboden im Radius 22 um die Mitte in `Sandstone`, weil Terraingras zur Wiese gehört. Das Grün kommt aus Pflanzen und acht flachen Moos-Eiern (6 × 0,5 × 5, (92, 206, 160)).
Die Stufe unter den Wind Rocks ringsum mit neun `T_PancakeRock` ×0,6 bis 0,8 einfassen, außer an der Rampe im Westen.

**Rand** (Wandmaße siehe README, Abschnitt 4)

| Nr. | von (x, z) | bis (x, z) | Länge | Typ | Top | Wand-Mitte | Wand-Yaw | Wand-Länge |
|---|---|---|---|---|---|---|---|---|
| 1 | (−64, −70) | (−20, −96) | 51 | Wanderdüne | 18 | (−42, 25, −83) | 121° | 53 |
| 2 | (−20, −96) | (34, −104) | 55 | Sandkante (Abbruch) | −24 | (7, 25, −100) | 98° | 57 |
| 3 | (34, −104) | (80, −88) | 49 | Sandkante (Abbruch) | −24 | (57, 25, −96) | 71° | 51 |
| 4 | (80, −88) | (106, −40) | 55 | Schichtfelsen | 16 | (93, 25, −64) | 28° | 57 |
| 5 | (106, −40) | (110, 24) | 64 | Schichtfelsen | 16 | (108, 25, −8) | 4° | 66 |
| 6 | (110, 24) | (92, 62) | 42 | Schichtfelsen | 16 | (101, 25, 43) | −25° | 44 |
| 7 | (92, 62) | (40, 84) | 56 | Wanderdüne | 18 | (66, 25, 73) | −67° | 58 |
| 8 | (40, 84) | (−10, 106) | 55 | Wanderdüne | 18 | (15, 25, 95) | −66° | 57 |
| 9 | (−10, 106) | (−58, 104) | 48 | Wanderdüne | 18 | (−34, 25, 105) | −92° | 50 |
| 10 | (−58, 104) | (−98, 84) | 45 | Wanderdüne | 18 | (−78, 25, 94) | −117° | 47 |
| 11 | (−98, 84) | (−110, 40) | 46 | Wanderdüne | 18 | (−104, 25, 62) | −165° | 48 |
| 12 | (−110, 40) | (−96, −20) | 62 | Wanderdüne | 18 | (−103, 25, 10) | 167° | 64 |
| 13 | (−96, −20) | (−64, −70) | 59 | Wanderdüne | 18 | (−80, 25, −45) | 147° | 61 |

**Kulisse**

| Teil | x | y (Mitte) | z | Form |
|---|---|---|---|---|
| Dune1 | −60 | −135 | −440 | Ball, Ø 300 |
| Dune2 | −360 | −125 | −260 | Ball, Ø 290 |
| Dune3 | −440 | −120 | 120 | Ball, Ø 280 |
| Dune4 | −180 | −120 | 390 | Ball, Ø 280 |
| Dune5 | 190 | −120 | 380 | Ball, Ø 280 |
| Mesa6 | 420 | −4 | −190 | Zylinder stehend, Ø 110, 48 hoch |
| Mesa7 | 400 | −8 | 150 | Zylinder stehend, Ø 130, 40 hoch |
| Ringplanet „Mama Pompom“ (im Loch des Wind Ring) | 419 | 77 | −586 | Ball, Ø 84 |

Dünenkugeln in Rosa, laut Farbregel mit (255, 196, 172) gemischt. Tafelberge aus zwei Scheiben wie `T_PancakeRock`. Kulissenboden (246, 184, 190).
Der Ringplanet liegt auf der Linie Ankunftskamera, Loch des Wind Ring, Himmel. **Zuletzt nach Augenmaß in Bild 1 zentrieren.** Er darf den Fels nicht berühren (Lochrand rund 1,5° Luft). Der flache Planetenring darf dahinter verschwinden.

## 5. Landmarke: The Wind Ring

Stehender Steinring, 43,5 Studs über dem Pivot auf 5 Studs Düne, Oberkante y 48,5. Höchster anderer Punkt etwa 30, Verhältnis 1,62. 39 Teile. Der Ring liegt in der X-Y-Ebene des Modells, das Loch (Ø 28) zeigt zum Spawn.

18 Blöcke auf einem Kreis mit Radius 19 um (0, 20, 0); die untersten Blöcke stecken im Sand. Größe `(8,4, radial, Tiefe)`, Drehung `CFrame.Angles(0, 0, math.rad(Winkel))`, Winkel 0° unten:

| Nr. | Winkel | x | y | Größe radial | Tiefe z | Farbe |
|---|---|---|---|---|---|---|
| 1 | 0° | 0 | 1 | 8,8 | 10 | dunkel |
| 2 | 20° | 6,5 | 2,1 | 9,6 | 8,8 | hell |
| 3 | 40° | 12,2 | 5,4 | 8,4 | 9,6 | dunkel |
| 4 | 60° | 16,5 | 10,5 | 8,8 | 8,4 | hell |
| 5 | 80° | 18,7 | 16,7 | 9,6 | 10 | dunkel |
| 6 | 100° | 18,7 | 23,3 | 8,4 | 8,8 | hell |
| 7 | 120° | 16,5 | 29,5 | 8,8 | 9,6 | dunkel |
| 8 | 140° | 12,2 | 34,6 | 9,6 | 8,4 | hell |
| 9 | 160° | 6,5 | 37,9 | 8,4 | 10 | dunkel |
| 10 | 180° | 0 | 39 | 8,8 | 8,8 | hell |
| 11 | 200° | −6,5 | 37,9 | 9,6 | 9,6 | dunkel |
| 12 | 220° | −12,2 | 34,6 | 8,4 | 8,4 | hell |
| 13 | 240° | −16,5 | 29,5 | 8,8 | 10 | dunkel |
| 14 | 260° | −18,7 | 23,3 | 9,6 | 8,8 | hell |
| 15 | 280° | −18,7 | 16,7 | 8,4 | 9,6 | dunkel |
| 16 | 300° | −16,5 | 10,5 | 8,8 | 8,4 | hell |
| 17 | 320° | −12,2 | 5,4 | 9,6 | 10 | dunkel |
| 18 | 340° | −6,5 | 2,1 | 8,4 | 8,8 | hell |

Hell 255, 206, 196, dunkel 206, 112, 142.

- **Füße:** zwei `T_PancakeRock` ×1,1 bei x ±16, z 0 (8 Teile). Sie tragen den Ring und verdecken, wo er in den Sand geht.
- **Sandrampen:** zwei Wedges 14 × 6 × 18 vor und hinter dem Ring (`Sand`-Farbe, `SmoothPlastic`), höchste Kante innen am unteren Lochrand (y 6). So läuft man bequem mitten durch das Loch.
- **Windspiel:** fünf Muscheln oben im Loch bei x −8, −4, 0, 4, 8, am oberen Lochrand (y 32 bis 34): Faden Ø 0,3, h 2 bis 4, daran Ei 1,6 × 2 × 0,8 in Creme und Oasengrün.
- **WindCore:** unsichtbarer Part 26 × 26 × 2 im Loch (Mitte 0, 20, 0) als Emitter für Sandschleier.
- **Bewegung:** Sandpartikel ziehen langsam durch das Loch nach Süden, Muscheln schwingen 6°.
- **Licht:** ein PointLight (0, 12, −6), Range 28, warm. **Kollision:** nur die unteren sieben Blöcke, Rampen und Füße.
- **Ton:** tiefes, sanftes Summen, Reichweite 60.

## 6. Fangstellen

**A. Oasis (`dunes_oasis`)**, Ring Radius 24 auf dem Boden der Mulde (y −3).
- **Steht dort:** sieben `T_PalmPuff`, vier davon als Gruppe im Osten, drei im Norden. **Südwestseite offen**, sonst verdecken Palmen Alien und Wind Ring. Schilf in drei Gruppen, acht Büsche, Ufersteine, Moos-Eier.
- **Bewegt sich:** Palmkronen wippen, Lichtflecken auf dem Wasser, zwei Blätter treiben im Kreis.
- **„Hier leben Aliens“:** Im Wasser kreist ein kleiner Schatten, ab und zu schaut eine Schnauze mit zwei Blasen heraus. Am Ufer liegt eine Reihe winziger nasser Fußabdrücke, die verblassen.

**B. Wind Rocks (`dunes_rocks`)**, Ring Radius 16 auf der Felsstufe (y 8), Ort des mythischen Aliens bei Nacht.
- **Steht dort:** sechs `T_PancakeRock` ×0,9 bis 1,5 auf Radius 19 bis 22, vor allem Osten, Norden und Süden. Westen offen zur Rampe. Fünf niedrige Trittsteine, Dünengras. In der Mitte eine glatte Mulde (Ei 9 × 0,6 × 9, Fels dunkel) mit Windspirale aus drei hellen Bögen.
- **Bewegt sich:** Zwei kleine Sandwirbel (Emitter, 12 Partikel) umkreisen die Säulen. Ein Stein auf der höchsten Säule wackelt.
- **„Hier leben Aliens“:** Aus drei Felslöchern (dunkle Scheiben Ø 1,6) blinzelt abwechselnd ein Augenpaar. Nachts glühen in der größten Säule dünne dunkelrote Risse: der einzige Hinweis auf das mythische Alien.

**Hideout „Shade Sail“** auf der Westdüne: zwei Pfosten Ø 0,8, h 7, ein gespanntes Tuch (Block 12 × 0,3 × 9, 12° geneigt, Creme) und zwei Sitzkissen. Blick über die ganze Oase zum Ring.

## 7. Weg des Spielers

| Strecke | Wegpunkte (x, z) | Studs | Sekunden bei 16 Studs/s |
|---|---|---|---|
| Spawn → Spot A (Ringkante) | (−62, 74) → (−22, 26) | 62 | 3,9 |
| Spawn → Spot B (Ringkante) | (−62, 74) → (−10, 42) → (30, 25) → (60, 19) | 135 | 8,4 |
| Spot A → Kiosk | (−6, 8) → (−28, 58) | 55 | 3,4 |
| Spot B → Kiosk | (76, 18) → (30, 25) → (−10, 42) → (−28, 58) | 114 | 7,1 |
| Spot A → Spot B | (−6, 8) → (30, 25) → (76, 18) | 86 | 5,4 |
| Spawn → Landmark | (−62, 74) → (−28, 34) → (26, 10) → (36, −50) | 172 | 10,8 |
| Spot B → Rocket | (76, 18) → (30, 25) → (−10, 42) → (−76, 50) | 156 | 9,8 |

- **Beim Spawn sichtbar:** Mitte der Wind Ring mit Planet, davor die Oase, rechts Kiosk und Säule B auf der Felsstufe. Rakete links knapp außerhalb.
- **Zug nach vorn:** Der Weg fällt zur Oase ab, dahinter steigt er zum Ring. Vom Oasenrand leuchtet Säule B auf der Stufe über dem Spieler.
- **Freie Mitte:** Zwischen Oase und Ring bleibt der Sand leer. Ruhe ist hier Teil der Stimmung.

## 8. Deko und Budget

**Gruppen im Inneren**

| Gruppe | Vorlage | Mitte (x, z) | Radius | Anzahl | Skalierung |
|---|---|---|---|---|---|
| Felsgruppe Nord | T_PancakeRock | (−6, −78) | 8 | 3 | 0,5 / 0,8 / 1,1 |
| Kaktusfamilie Nordwest | T_PuffCactus | (−44, −62) | 7 | 5 | 0,7–1,4 |
| Kaktusfamilie Süd | T_PuffCactus | (18, 82) | 6 | 5 | 0,7–1,3 |
| Felsgruppe Süd | T_PancakeRock | (62, 58) | 7 | 3 | 0,5 / 0,7 / 1,0 |
| Felsgruppe Ost | T_PancakeRock | (84, −36) | 9 | 3 | 0,6 / 0,9 / 1,4 |
| Dünengras West | T_GrassTuft | (−74, 8) | 12 | 16 | 1,0–1,8 |
| Dünengras Mitte | T_GrassTuft | (52, −18) | 9 | 12 | 1,0–1,6 |
| Kakteen Landeplatz | T_PuffCactus | (−62, 96) | 4 | 3 | 0,7–1,2 |
| Oasis: Pompom-Palmen | T_PalmPuff | (−6, 8) | 20 | 7 | 0,8–1,2 |
| Oasis: Schilf | T_Reed | (−6, 8) | 14 | 18 | 0,8–1,3 |
| Oasis: Büsche | T_PuffBush | (−6, 8) | 21 | 8 | 0,6–1,0 |
| Oasis: Ufersteine | T_RoundRock | (−6, 8) | 15 | 8 | 0,3–0,6 |
| Wind Rocks: Säulen | T_PancakeRock | (76, 18) | 17 | 6 | 0,9 / 1,0 / 1,1 / 1,2 / 1,3 / 1,5 |
| Wind Rocks: Trittsteine | T_PancakeRock | (76, 18) | 12 | 5 | 0,2–0,3 |
| Wind Rocks: Gras | T_GrassTuft | (76, 18) | 15 | 12 | 0,8–1,2 |
| Wegleuchten | T_PathLamp | siehe Regel „Wegleuchten“ |  | 10 | 1,0 |

**Randdeko** (Mengen aus der Randlänge)

| Randtyp | Vorlage | Anzahl | Skalierung | Abstand d vom Rand (− = innen) |
|---|---|---|---|---|
| Wanderdüne | T_PancakeRock | 30 | 0,7–1,1 | 4 bis 14 |
| Wanderdüne | T_PuffCactus | 60 | 0,8–1,3 | −6 bis 5 |
| Wanderdüne | T_GrassTuft | 120 | 1,0–1,8 | −8 bis 6 |
| Sandkante (Abbruch) | T_PancakeRock | 7 | 0,3–0,4 | 0 bis 3 |
| Sandkante (Abbruch) | T_GrassTuft | 14 | 1,2–1,8 | −5 bis 1 |
| Sandkante (Abbruch) | T_GrassTuft | 28 | 0,8–1,2 | −6 bis 2 |
| Schichtfelsen | T_PancakeRock | 11 | 1,2–1,7 | 2 bis 9 |
| Schichtfelsen | T_PancakeRock | 22 | 0,5–0,8 | 0 bis 6 |
| Schichtfelsen | T_GrassTuft | 44 | 0,8–1,4 | −6 bis 2 |

Kakteen 92, 206, 160 mit cremefarbener Blüte. Für 5 % der Randfelsen eine kleine Muschel (Ei 1,4 × 1 × 1) daneben.

| Teil | Anzahl | Parts je Stück | Parts | Dreiecke |
|---|---|---|---|---|
| T_GrassTuft | 246 | 3 | 738 | 5,9 k |
| T_PalmPuff | 7 | 10 | 70 | 27 k |
| T_PancakeRock | 90 | 4 | 360 | 43,2 k |
| T_PathLamp | 10 | 2 | 20 | 6,2 k |
| T_PuffBush | 8 | 3 | 24 | 12 k |
| T_PuffCactus | 73 | 4 | 292 | 146 k |
| T_Reed | 18 | 2 | 36 | 11,2 k |
| T_RoundRock | 8 | 1 | 8 | 4 k |
| Rocket | 1 | 30 | 30 | 8,5 k |
| LandingPad | 1 | 22 | 22 | 3,4 k |
| Kiosk mit Pip | 1 | 39 | 39 | 12,5 k |
| IndexBoard | 1 | 14 | 14 | 0,5 k |
| Spot-Marker | 2 | 40 | 80 | 1,8 k |
| Landmark | 1 | 39 | 39 | 4,3 k |
| Spot-Sonderteile, Hideout, Licht-Träger | 1 | 34 | 34 | 5,2 k |
| Backdrop, SkyBodies | 1 | 15 | 15 | 6 k |
| Unsichtbare Wände | 13 | 1 | 13 | 0 |
| Terrain (300 × 300) | – | – | – | ca. 35 k |
| **Summe** |  |  | **1834** | **333 k** |

Mit Models, Ordnern, Attachments, Beams und Meshes rund **2730 Instanzen** (Grenze 10.000). Die Dreiecke gelten für den ganzen Ort, im Bild sind davon meist 50 bis 70 % (Grenze 300.000 bis 600.000).

**Lichter: 6.** Pad, Kiosk, Spot A, Spot B, Landmarke, Hideout. Schatten: keines.

## 9. Leben und Ton

- 80 Sandkörner als flache Partikel, ziehen in Bodennähe nach Süden. 40 Glühwürmchen nachts nur an der Oase.
- 5 „Tumblepuffs“: cremefarbene Kugeln Ø 0,8, rollen mit dem Wind, hüpfen über den Weg.
- 3 „Sandskipper“: flache Eier Ø 0,7, gleiten durch den Sand und tauchen ab, wenn jemand näher als 8 Studs kommt.
- **Töne:** weicher Wind überall; Wasser und Grillen an der Oase, Reichweite 40; Summen und Muschelklang am Ring, 60; hohles Pfeifen an den Wind Rocks, 30; Musik: Marimba und tiefe Flöte.

## 10. Wetter und Nacht

- **Bubble Rain (3 Minuten):** gleiche Blasen wie auf der Wiese (README-Vorrat, Werte in [pompom_meadow](pompom_meadow.md), Abschnitt 10), hier in Rosa und Türkis. Im Loch des Wind Ring spannt sich eine riesige Seifenhaut: Zylinder Ø 28, 0,2 dick, `Glass`, `Transparency 0,7`, Farbe wandert langsam. Wer hindurchgeht, hört ein „Plopp“, sie bildet sich nach 5 s neu.
- **Nacht:** Sand wird violettrosa, viele Sterne, Dunst dünner, der Planet leuchtet kräftig im Ring. Wegleuchten in Türkis, Oase mit Glühwürmchen, rote Risse an den Wind Rocks.

## 11. Prüfbilder und Checkliste

Kameras in lokalen Koordinaten, FOV 70:
1. **Ankunft:** Kamera (−70,2, 9,5, 85,3), Blick auf (0, 12, −12).
2. **Wind Rocks:** Kamera (46, 17, 34), Blick auf (80, 12, 12).
3. **Übersicht:** Kamera (0, 125, 165), Blick auf (0, 0, −10).

- [ ] Sitzt der Ringplanet in Bild 1 im Loch, ohne den Fels zu berühren?
- [ ] Verdeckt keine Palme das Loch oder den AlienAnchor der Oase?
- [ ] Laufzeit Spawn bis Oase und bis Wind Rocks je höchstens 12 s?
- [ ] Jede Fangstelle bis Kiosk höchstens 15 s?
- [ ] Hebt sich der goldene Ring vom rosa Sand ab (dunkler Sockel vorhanden)?
- [ ] Kommt man überall aus der Mulde heraus und die Rampe ohne Springen hinauf?
- [ ] Ist nichts außer der Landmarke höher als 32 Studs?
- [ ] Ist Grün nur an der Oase und den Kakteen zu sehen?
- [ ] Sieht man an der Sandkante im Norden Weite statt Weltkante?
- [ ] Bleiben Dünenformen auf Grafikstufe 1 erkennbar, und ist alles verankert?
