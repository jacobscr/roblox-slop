# Frost Lake (`glimmer_lake`)

Planet Glimmer, Raketenstufe 3, Weltursprung (3000, 0, 3000). Bausteine, Vorlagen und Formeln: [README](README.md).

## 1. Stimmung

Ein riesiger, spiegelglatter See aus jadegrünem Eis, ringsum Schnee und knuffige Tannen. Vor langer Zeit ist ein kleiner Komet sanft ins Eis geplumpst und schläft seitdem, sein Schweif steht als gefrorener Bogen am Himmel. Die Luft ist klar, weit und still, und wer Glück hat, sieht das Polarlicht tanzen.

**Postkarte:** Jadegrünes Eis bis zum Horizont, der Kometenschweif schwingt nach links oben, rechts führt die verschneite Rampe zum Grat.

## 2. Farben und Material

| Anteil | Farbe (RGB) | Rolle |
|---|---|---|
| 60 % | Schnee 234, 243, 252; Schneeschatten 184, 204, 236 | Ufer, Hügel, Tannen |
| 30 % | Jadeeis 126, 220, 192; Gletscher 142, 210, 208 | See, Klippen, Landmarke |
| 10 % | Nachtblau 60, 84, 140; Polarviolett 176, 140, 255 | Eislöcher, Tannenstämme, Eishörner |
| Signal | Gold 255, 214, 90 mit dunklem Rand 74, 62, 112 | nur Benutzbares |

Weg 196, 216, 236. Wegleuchten 255, 176, 200: warmes Rosa, damit die Kälte freundlich bleibt.

| Zweck | Pack | Ersatz ohne Upload |
|---|---|---|
| See | `ice_jade_005` | `Ice` als Part-Material, 126, 220, 192, `Reflectance 0,1` |
| Schnee | bleibt Terrain `Snow` | `Snow` mit Terrainfarbe laut README |
| Klippen, Brocken | `ice_aqua_001` | `SmoothPlastic` 142, 210, 208 |
| Landmarke | `ice_jade_011` | `SmoothPlastic`, `Reflectance 0,1` |
| Himmel | `Skies/night_stars_teal_005` | Standardhimmel, `StarCount 4000` |

`VFX/Meshes/ice_mound.glb` kann große Eisbrocken ersetzen, wenn der Upload klappt.

## 3. Licht

Ausgangspunkt: „Frost“ für die helle Phase, gemischt mit „Readable night“. Der hellste der beiden Glimmer-Orte, damit er sich klar vom Hollow absetzt.

| Eigenschaft | day | night | event (Aurora) |
|---|---|---|---|
| Ambient | 104, 122, 154 | 66, 82, 124 | 84, 122, 140 |
| OutdoorAmbient | 134, 154, 188 | 88, 108, 156 | 110, 156, 172 |
| Brightness | 1,7 | 0,7 | 1,1 |
| ClockTime | 0 | 0 | 0 |
| ColorShift_Top | 204, 228, 255 | 150, 184, 255 | 150, 255, 214 |
| ColorShift_Bottom | 70, 110, 140 | 40, 60, 110 | 60, 110, 140 |
| Atmosphere Density / Offset | 0,3 / 0,05 | 0,28 / 0,05 | 0,28 / 0,05 |
| Atmosphere Color | 150, 188, 214 | 74, 100, 150 | 96, 160, 172 |
| Atmosphere Decay | 96, 130, 180 | 46, 64, 116 | 70, 100, 160 |
| Glare / Haze | 0 / 0,8 | 0 / 0,5 | 0 / 0,6 |
| Bloom Intensity / Size / Threshold | 0,5 / 24 / 1,3 | 0,8 / 24 / 1 | 0,9 / 30 / 1 |
| ColorCorrection Brightness / Contrast / Saturation | 0,01 / 0,08 / 0,08 | 0,04 / 0,06 / 0,1 | 0,03 / 0,08 / 0,2 |
| ColorCorrection TintColor | 244, 250, 255 | 230, 240, 255 | 236, 255, 248 |

Bei `ClockTime 0` kommt das Richtungslicht vom Mond, die Ziele der README gelten für `Lighting:GetMoonDirection()`. Schnee darf nie reinweiß ausbrennen.

## 4. Lageplan

Ein Zeichen = 5 Studs breit, 9 Studs tief.

```text
        Norden (−Z), Blick ab Spawn
z -108 |################,,,,,,,,,,,##################|
z  -99 |#############,,,,,,,,,,,,,,,,,,,#############|
z  -90 |###########,,,,,,,,,,,,,,,,,,,,,,,,,#########|
z  -81 |#########,,,,,,,,=====,,,,,r,,,,,,,,,,#######|
z  -72 |######,,,,,,,==============,,,,,,,,,,,,,,####|
z  -63 |####,,,r,,=========L=========,,,r,,,^^^^,,,##|
z  -54 |###,,,,,,======================,,^^^^^^^^^,##|
z  -45 |###,,,,,========================^^^bb^bb^^^,#|
z  -36 |##,,,,,==========================^bb^B^^b^^,#|
z  -27 |##,,,,===========================^^b^^^bb^^,#|
z  -18 |#,,T,,===========================^^^^bb^^^^,#|
z   -9 |#,,,,,==========aaaa=============,^^::^^^,,,#|
z   +0 |,,,,,,=========a====aa===========,,^::^^,,,,#|
z   +9 |#,,,,,,=======a===A==a==========,,,^::^^,,,,#|
z  +18 |#,,,H,,,=======a====a===========,,,^::^,,,,,#|
z  +27 |##,,,,:::======================,,o,^::^,,,,,#|
z  +36 |##,,,,,,,:===================,,,,,,^::^,,,,,#|
z  +45 |##,,,,,,,,,,,=============,,,,,,,,::::,,,T,##|
z  +54 |###,,,,,,,,,o,,,,,,,,::,,,,,,,::::,,,,,,,,###|
z  +63 |####,,,,,,,,,,,,,,,,,,::,,,:::K,,,,,,,,,,####|
z  +72 |######,T,,,,,,,,,,,,,,,:::::,,,,,I,,,,,,#####|
z  +81 |#######,,,,,,,,R,,::::::S:,,,,,,,,,,,,#######|
z  +90 |#########,,,,,,,,,,,,,,,,,,,,,,,,,T,#########|
z  +99 |############,,,,,,,,,,,,,,,,,,,,,############|
z +108 |#############################################|
       x−110                 x0                 x+110
```

Legende: `S` Spawn, `P/R` LandingPad mit Rocket, `K` Kiosk, `I` IndexBoard, `L` Landmark, `A`/`B` Fangstelle mit Ring `a`/`b`, `H` Hideout, `:` Weg und Rampe, `=` Eis, `^` Boden ab 3,5 Studs Höhe (Grat auf y 18), `T` Tannen, `o` Schneehaufen, `r` Eisbrocken, `,` Schnee, `#` außerhalb der Wand.

| Element | x | y (Boden) | z | Grundfläche | Drehung (Yaw) |
|---|---|---|---|---|---|
| Spawn | 8 | 2 | 84 | 8 × 8 | 9° |
| LandingPad | −34 | 2 | 80 | 28 × 28 | 0° |
| Rocket | −34 | 2 | 80 | 9 × 9, 14 hoch | −81° |
| Kiosk | 40 | 2 | 64 | 14 × 14, 12,9 hoch | 113° |
| IndexBoard | 56 | 2 | 72 | 12 × 4, 9,5 hoch | 103° |
| Landmark | −16 | 0 | −62 | 54 × 26, 55 hoch | 0° |
| SpotA | −22 | 0 | 8 | Zone r = 16 | 0° |
| SpotA AlienAnchor | −22 | −0,2 | 8 | 1 × 1 × 1, unsichtbar | −158° |
| SpotA SignPost | −7,5 | 0 | 20,3 | 3 × 1, 8 hoch | −166° |
| SpotB | 76 | 18 | −34 | Zone r = 14 | 0° |
| SpotB AlienAnchor | 76 | 18,4 | −34 | 1 × 1 × 1, unsichtbar | 150° |
| SpotB SignPost | 83,6 | 18 | −18,8 | 3 × 1, 8 hoch | 171° |
| Hideout | −88 | 2 | 16 | 12 × 12, 6 hoch | −77° |

Begehbar rund 38.000 Quadrat-Studs.

**Wege** (ausgetretene Spur im Schnee, auf dem Eis endet sie)

| Weg | Breite Farbband | Wegpunkte (x, z) |
|---|---|---|
| Main | 10 | (8, 84) → (4, 66) → (−4, 50) |
| Ridge | 10 | (8, 80) → (44, 54) → (74, 44) → (74, −12) |
| KioskArm | 8 | (24, 68) → (33, 65) |
| PadArm | 8 | (6, 80) → (−21, 80) |
| NookArm | 5 | (−52, 42) → (−80, 24) |

**Terrain**

Grundhöhe `base = 2`, Kulissenboden `discY = −3,5`. Reihenfolge einhalten.

| Nr. | Form | Mitte (x, z) | Radien / Kante | Höhe |
|---|---|---|---|---|
| 1 | plateau | (−14, −14) | rx 64, rz 64, edge 6 | top −3 |
| 2 | plateau | (76, −34) | rx 22, rz 24, edge 8 | top 18 |
| 3 | ramp | (74, 44) → (74, −12) | Breite 16 | y 2 → 18 |

**Eisfläche `LakeIce`:** ein stehender Zylinder Ø 136, h 2, Mitte (−14, −1, −14), Oberkante y 0, Tag `SP_Ground`, `CustomPhysicalProperties` mit Reibung 0,6, damit niemand rutscht. Das Terrain hat darunter eine Mulde bis y −3.
Am Ufer steigt der Schnee auf y 2. Die Uferkante ist kurz und steil, darum an drei Stellen flache Schneerampen (Wedge 12 × 2 × 8): bei (−4, 52), (37, 30) und (−65, 30), jeweils zur Seemitte geneigt.
Tiefe im Eis: acht dunklere flache Scheiben (Ø 10 bis 26, h 0,1, Oberkante y 0,03, (104, 200, 178), je 0,01 höhenversetzt) und zwölf helle Risslinien (Block 0,4 × 0,1 × 8 bis 20).

**Rand** (Wandmaße siehe README, Abschnitt 4)

| Nr. | von (x, z) | bis (x, z) | Länge | Typ | Top | Wand-Mitte | Wand-Yaw | Wand-Länge |
|---|---|---|---|---|---|---|---|---|
| 1 | (−34, −108) | (20, −110) | 54 | Packeis, dahinter gefrorenes Meer | −7 | (−7, 25, −109) | 92° | 56 |
| 2 | (20, −110) | (66, −90) | 50 | Packeis, dahinter gefrorenes Meer | −7 | (43, 25, −100) | 67° | 52 |
| 3 | (66, −90) | (102, −66) | 43 | Eisklippe (Abbruch) | −7 | (84, 25, −78) | 56° | 45 |
| 4 | (102, −66) | (110, −20) | 47 | Eisklippe (Abbruch) | −7 | (106, 25, −43) | 10° | 49 |
| 5 | (110, −20) | (106, 36) | 56 | Eisklippe (Abbruch) | −7 | (108, 25, 8) | −4° | 58 |
| 6 | (106, 36) | (84, 78) | 47 | Schneehügel mit Tannen | 14 | (95, 25, 57) | −28° | 49 |
| 7 | (84, 78) | (40, 106) | 52 | Schneehügel mit Tannen | 14 | (62, 25, 92) | −58° | 54 |
| 8 | (40, 106) | (−14, 108) | 54 | Schneehügel mit Tannen | 14 | (13, 25, 107) | −88° | 56 |
| 9 | (−14, 108) | (−62, 96) | 49 | Schneehügel mit Tannen | 14 | (−38, 25, 102) | −104° | 51 |
| 10 | (−62, 96) | (−98, 58) | 52 | Schneehügel mit Tannen | 14 | (−80, 25, 77) | −137° | 54 |
| 11 | (−98, 58) | (−110, 0) | 59 | Schneehügel mit Tannen | 14 | (−104, 25, 29) | −168° | 61 |
| 12 | (−110, 0) | (−96, −60) | 62 | Schneehügel mit Tannen | 14 | (−103, 25, −30) | 167° | 64 |
| 13 | (−96, −60) | (−34, −108) | 78 | Packeis, dahinter gefrorenes Meer | −7 | (−65, 25, −84) | 128° | 80 |

**Kulisse**

| Teil | x | y (Mitte) | z | Form |
|---|---|---|---|---|
| Iceberg1 | −150 | 12 | −300 | T_Crystal, Size (70, 40, 70) |
| Iceberg2 | −40 | 19 | −420 | T_Crystal, Size (110, 54, 110) |
| Iceberg3 | 120 | 14 | −360 | T_Crystal, Size (80, 44, 80) |
| Iceberg4 | 300 | 17 | −220 | T_Crystal, Size (90, 50, 90) |
| SnowDome5 | −400 | −120 | 40 | Ball, Ø 300 |
| SnowDome6 | −250 | −120 | 350 | Ball, Ø 300 |
| SnowDome7 | 180 | −125 | 390 | Ball, Ø 300 |
| SnowDome8 | −360 | −125 | −300 | Ball, Ø 290 |
| Zwei Monde „Pim und Pam“ | −404 | 224 | −593 | Ball, Ø 80 |
| Zweiter Mond „Pam“ | −487 | 305 | −500 | Ball, Ø 38 |

Der Kulissenboden (y −3,5) ist hier das gefrorene Meer: (150, 206, 210), `SmoothPlastic`. Im Norden geht das Packeis flach in ihn über, so scheint der See endlos. Eisberge 142, 210, 208 mit Schneekappe (Ei in Spitzenbreite), Dome in Schnee, beides laut Farbregel mit (150, 188, 214) gemischt.

## 5. Landmarke: The Sleepy Comet

Kleiner Komet, im Eis eingeschlafen, mit gefrorenem Schweif. Oberkante y 55, höchster anderer Punkt etwa 30 (Eishörner auf dem Grat), Verhältnis 1,83. 38 Teile. **Alle Positionen in den Achsen des Ortes, Yaw 0.** Das Gesicht schaut nach Süden (+Z) zum Spawn.

| Teil | Form | Größe | Position | Farbe |
|---|---|---|---|---|
| Head | Kugel | Ø 18 | 0, 5, 0 | 126, 220, 192 |
| SnowCap | Ei | 12 × 4 × 12 | −1, 13,2, 0 | 240, 248, 255 |
| EyeLid ×2, Blush ×2, Mouth | Eier | 2,6 × 0,6 × 0,6; 1,8 × 1 × 0,4; 1 × 1 × 0,4 | ±3, 7, 8,2; ±4,6, 5, 7,6; 0, 5, 8,9 | 60, 84, 140; 255, 170, 190; 60, 84, 140 |
| Glint ×6 | Kristall ×0,2 bis 0,35 | – | auf dem Kopf verteilt, nicht im Gesicht | Neon 176, 255, 226 |
| Tail ×9 | `T_Crystal`, Mitte zwischen A und B, Y-Achse von A nach B, Länge 1,25 × Abstand (letztes 1,8 ×) | siehe unten | siehe unten | Verlauf 126, 220, 192 → 196, 176, 255 |
| Strand ×6 | `T_Crystal`, Breite 1,6 bis 2,6, Länge 9 bis 14 | – | neben Tail 2 bis 7, abwechselnd vorn und hinten, 12° abgespreizt | 206, 240, 246 |
| Crack ×10 | Block 0,6 × 0,1 × 8 bis 18 | – | sternförmig auf dem Eis ab Radius 9, Oberkante y 0,06 | Neon 176, 255, 226, `Transparency 0,35` |
| BumpRing ×4 | Schneehaufen-Eier 8 × 3 × 5 | – | Radius 10 bis 11, hinten und seitlich | Schnee |

| Segment | A (x, y, z) | B (x, y, z) | Breite |
|---|---|---|---|
| 1 | (0, 6, 0) | (−4,2, 8,6, −1,3) | 13 |
| 2 | (−4,2, 8,6, −1,3) | (−8,4, 12,5, −2,7) | 12 |
| 3 | (−8,4, 12,5, −2,7) | (−12,7, 17, −4) | 11 |
| 4 | (−12,7, 17, −4) | (−16,9, 22, −5,3) | 10 |
| 5 | (−16,9, 22, −5,3) | (−21,1, 27,4, −6,7) | 8,5 |
| 6 | (−21,1, 27,4, −6,7) | (−25,3, 33,2, −8) | 7,2 |
| 7 | (−25,3, 33,2, −8) | (−29,6, 39,2, −9,3) | 6 |
| 8 | (−29,6, 39,2, −9,3) | (−33,8, 45,5, −10,7) | 4,8 |
| 9 | (−33,8, 45,5, −10,7) | (−38, 52, −12) | 3,4 |

- **Bewegung:** Kopf atmet 1,5 % in 6 s. Bei jedem Ausatmen kommt eine Wolke aus 6 Schneeflocken aus dem Mund. Ein Lichtpunkt läuft alle 8 s den Schweif hinauf.
- **Licht:** ein PointLight (0, 8, 12), Range 36, Brightness 1, Mint. **Kollision:** Head und Tail 1 bis 3.
- **Ton:** kleines, helles Schnarchen mit Glasklirren, Reichweite 55.

## 6. Fangstellen

**A. Ice Holes (`lake_holes`)**, Ring Radius 16 auf dem Eis.
- **Steht dort:** drei runde Eislöcher als dunkle Scheiben auf dem Eis, man kann nicht hineinfallen: Hauptloch Ø 8 in der Mitte unter dem AlienAnchor, zwei kleine Ø 4 bei (−8, −6) und (7, −8) von der Mitte. Je Scheibe h 0,1, Oberkante y 0,08, (60, 84, 140), darüber kleinere hellblaue Wasserscheibe. 18 Eisstücke als Lochrand, vier kleine Schneehaufen. Zwei umgedrehte Eimer als Hocker und eine kleine Laterne in Rosa.
- **Bewegt sich:** Wasser schwappt (Scheibe wippt 0,05), Dampfwölkchen, unter dem Eis gleitet ein großer weicher Schatten langsam im Kreis.
- **„Hier leben Aliens“:** Aus einem Nebenloch taucht alle 9 s ein nasser Kopf mit zwei Ohren auf, prustet und verschwindet. Kreisrunde Rutschspuren verbinden die Löcher.

**B. Aurora Ridge (`lake_ridge`)**, Ring Radius 14 auf dem Grat (y 18), Ort des mythischen Aliens während des Polarlichts.
- **Steht dort:** sieben „Eishörner“ (`T_Crystal` ×0,5 bis 0,9, Breite ×1,4) im Halbkreis auf Radius 17 bis 20, Osten und Norden, nach innen geneigt wie Finger. Westen offen: Von dort sieht man den ganzen See und den Kometen. Kleine Splitter, Schneeflecken. In der Mitte eine polierte Eisscheibe Ø 9, h 0,2, in Polarviolett.
- **Bewegt sich:** Farbwelle läuft durch die Hörner (Mint nach Violett, 6 s). Schnee weht über die Kante.
- **„Hier leben Aliens“:** Hinter dem größten Horn schaut ein flauschiger Schwanz hervor und zuckt weg, wenn man näher als 10 Studs kommt. Beim Polarlicht erscheint in der Eisscheibe ein dunkler, gehörnter Schatten: Hinweis auf das mythische Alien.
- **Sicherheit:** Die Westkante ist offen, der Sprung aufs Eis (18 Studs) ist erlaubt und macht Spaß. Es gibt keinen Fallschaden (im Code sicherstellen).

**Hideout „Cocoa Bench“** am Westufer: halbrunde Schneemauer (fünf Schneehaufen), Bank mit zwei Sitzen, kleines Lagerfeuer aus drei Holzrollen und rosa Leuchtkugel, zwei Becher. Blick über den See zum Grat.

## 7. Weg des Spielers

| Strecke | Wegpunkte (x, z) | Studs | Sekunden bei 16 Studs/s |
|---|---|---|---|
| Spawn → Spot A (Ringkante) | (8, 84) → (−16, 23) | 66 | 4,1 |
| Spawn → Spot B (Ringkante) | (8, 84) → (74, 44) → (74, −20) | 141 | 8,8 |
| Spot A → Kiosk | (−22, 8) → (40, 64) | 84 | 5,2 |
| Spot B → Kiosk | (76, −34) → (74, 44) → (40, 64) | 117 | 7,3 |
| Spot A → Spot B | (−22, 8) → (50, 34) → (74, 40) → (76, −34) | 175 | 11 |
| Spawn → Landmark | (8, 84) → (−10, −48) | 133 | 8,3 |
| Spot B → Rocket | (76, −34) → (74, 44) → (8, 80) → (−22, 80) | 183 | 11,5 |

- **Beim Spawn sichtbar:** Mitte der Komet, links davor Ring A auf dem Eis, rechts der Kiosk am Bildrand und Säule B oben auf dem Grat. Rakete links knapp außerhalb.
- **Zug nach vorn:** Die leere Eisfläche lädt zum Loslaufen ein. Die Rampe im Osten ist von überall zu sehen, die Säule B steht am höchsten Punkt.
- **Freie Mitte:** der ganze See. Nur Ring A, Löcher und Komet stehen darauf.

## 8. Deko und Budget

**Gruppen im Inneren**

| Gruppe | Vorlage | Mitte (x, z) | Radius | Anzahl | Skalierung |
|---|---|---|---|---|---|
| Tannengruppe West | T_SnowPine | (−94, −18) | 8 | 4 | 0,7 / 0,9 / 1,0 / 1,2 |
| Tannengruppe Südwest | T_SnowPine | (−74, 70) | 9 | 4 | 0,7 / 0,9 / 1,0 / 1,2 |
| Tannengruppe Süd | T_SnowPine | (60, 89) | 5 | 3 | 0,7 / 0,9 / 1,1 |
| Tannengruppe Rampe | T_SnowPine | (96, 44) | 6 | 3 | 0,7 / 0,9 / 1,1 |
| Schneehaufen Süd | T_SnowPile | (−48, 58) | 6 | 4 | 0,6–1,1 |
| Schneehaufen Ost | T_SnowPile | (56, 30) | 4 | 3 | 0,5–0,9 |
| Eisbrocken Nord | T_FacetRock | (26, −78) | 8 | 7 | 0,4–1,2 |
| Eisbrocken Nordwest | T_FacetRock | (−76, −66) | 7 | 6 | 0,4–1,2 |
| Eisbrocken unter dem Grat | T_FacetRock | (52, −60) | 5 | 5 | 0,5–1,2 |
| Ice Holes: Lochrand-Eis | T_FacetRock | (−22, 8) | 14 | 18 | 0,15–0,3 |
| Ice Holes: Schneehaufen | T_SnowPile | (−22, 8) | 17 | 4 | 0,3–0,5 |
| Aurora Ridge: Eishörner | T_Crystal | (76, −34) | 17 | 7 | 0,5–0,9 |
| Aurora Ridge: Schnee | T_SnowPile | (76, −34) | 15 | 5 | 0,3–0,6 |
| Aurora Ridge: Splitter | T_Crystal | (76, −34) | 14 | 10 | 0,1–0,2 |
| Wegleuchten | T_PathLamp | siehe Regel „Wegleuchten“ |  | 10 | 1,0 |

**Randdeko** (Mengen aus der Randlänge)

| Randtyp | Vorlage | Anzahl | Skalierung | Abstand d vom Rand (− = innen) |
|---|---|---|---|---|
| Packeis, dahinter gefrorenes Meer | T_FacetRock | 13 | 1,0–1,6 | 1 bis 8 |
| Packeis, dahinter gefrorenes Meer | T_FacetRock | 26 | 0,5–0,8 | −2 bis 5 |
| Packeis, dahinter gefrorenes Meer | T_FacetRock | 52 | 0,15–0,3 | −6 bis 3 |
| Eisklippe (Abbruch) | T_Crystal | 10 | 0,3–0,5 | 0 bis 4 |
| Eisklippe (Abbruch) | T_SnowPile | 20 | 0,5–0,8 | −3 bis 2 |
| Eisklippe (Abbruch) | T_FacetRock | 40 | 0,15–0,3 | −5 bis 2 |
| Schneehügel mit Tannen | T_SnowPine | 27 | 0,9–1,25 | 4 bis 16 |
| Schneehügel mit Tannen | T_SnowPile | 54 | 0,8–1,4 | −5 bis 8 |
| Schneehügel mit Tannen | T_FacetRock | 108 | 0,2–0,4 | −7 bis 5 |

Tannen: Eier in Schnee und Schneeschatten, Unterseite Nachtblau 60, 84, 140 am Stamm. Fünf „SnowPals“ (zwei Schneekugeln Ø 3 und 2, Antennen-Kristalle, Knopfaugen) stehen als Schneemänner in Alienform an den Tannengruppen und am Kiosk: reine Deko, unbeweglich.

| Teil | Anzahl | Parts je Stück | Parts | Dreiecke |
|---|---|---|---|---|
| T_Crystal | 27 | 1 | 27 | 1,6 k |
| T_FacetRock | 275 | 1 | 275 | 27,5 k |
| T_PathLamp | 10 | 2 | 20 | 6,2 k |
| T_SnowPile | 90 | 1 | 90 | 45 k |
| T_SnowPine | 41 | 4 | 164 | 66,4 k |
| Rocket | 1 | 30 | 30 | 8,5 k |
| LandingPad | 1 | 22 | 22 | 3,4 k |
| Kiosk mit Pip | 1 | 39 | 39 | 12,5 k |
| IndexBoard | 1 | 14 | 14 | 0,5 k |
| Spot-Marker | 2 | 40 | 80 | 1,8 k |
| Landmark | 1 | 38 | 38 | 3,3 k |
| Spot-Sonderteile, Hideout, Licht-Träger | 1 | 46 | 46 | 6,2 k |
| Backdrop, SkyBodies | 1 | 16 | 16 | 6 k |
| Unsichtbare Wände | 13 | 1 | 13 | 0 |
| Terrain (300 × 300) | – | – | – | ca. 35 k |
| **Summe** |  |  | **874** | **224 k** |

Mit Models, Ordnern, Attachments, Beams und Meshes rund **1430 Instanzen** (Grenze 10.000). Die Dreiecke gelten für den ganzen Ort, im Bild sind davon meist 50 bis 70 % (Grenze 300.000 bis 600.000).

**Lichter: 7.** Pad, Kiosk, Spot A, Spot B, Landmarke, Hideout-Feuer, Rampenfuß. Schatten: keines.

## 9. Leben und Ton

- 100 langsame Schneeflocken um die Kamera, 20 glitzernde Eispartikel über dem See.
- 4 „Snowhops“: weiße Kugeln Ø 0,7, hüpfen durch den Schnee und hinterlassen Tupfen, die nach 4 s verschwinden.
- 5 Lichtfische unter dem Eis: flache Neon-Eier 0,8 × 0,1 × 0,3 knapp über der Eisoberfläche (y 0,05), wirken wie darunter, folgen Spielern neugierig.
- **Töne:** weiter, leiser Wind; Eis knackt und singt alle 15 bis 30 s fern; Wasser an den Löchern 25; Schnarchen am Kometen 55; Knistern am Hideout 20; Schritte auf Schnee und Eis verschieden; Musik: Klavier und Glockenspiel, viel Raum.

## 10. Wetter und Nacht

- **Aurora (3 Minuten):** Bauart wie in [glimmer_hollow](glimmer_hollow.md), Abschnitt 10, aber größer, das hier ist der beste Platz dafür: 16 Beams, je 44 breit, 170 hoch, Unterkante y 80, geschwungen von (−260, −220) über (0, −320) bis (280, −120), sodass der Vorhang hinter Komet und Grat steht. Das Eis bekommt einen Schein: vier große flache Scheiben Ø 40 bis 60, h 0,1, Neon, `Transparency 0,85`, wandern langsam und wechseln Mint, Türkis, Violett. Eishörner und Kometenschweif übernehmen die Farbe. Ton: hoher, schwebender Chor.
- **Nacht (tiefe Phase):** Schnee wird blau, Eislöcher, Risse und Schweif leuchten 40 % stärker, Wegleuchten und Hideout-Feuer geben Wärme. Die Monde Pim und Pam bleiben hell.

## 11. Prüfbilder und Checkliste

Kameras in lokalen Koordinaten, FOV 70:
1. **Ankunft:** Kamera (10,3, 11,5, 97,8), Blick auf (0, 13, −10).
2. **Grat:** Kamera (58, 27, −12), Blick auf (86, 20, −48).
3. **Übersicht:** Kamera (0, 125, 165), Blick auf (0, 0, −10).

- [ ] Sieht man in Bild 1 den ganzen Schweif, Ring A und Säule B?
- [ ] Laufzeit Spawn bis Eislöcher und bis Grat je höchstens 12 s, beide bis Kiosk höchstens 15 s?
- [ ] Rutscht niemand auf dem Eis, und kommt man überall wieder ans Ufer?
- [ ] Geht der See im Norden ohne sichtbare Kante in den Horizont über?
- [ ] Sind die goldenen Ringe auf Eis und Schnee klar zu sehen (dunkler Rand)?
- [ ] Hat Schnee noch Farbe und Schatten, brennt nichts aus?
- [ ] Sieht der Komet niedlich aus und nicht wie ein Absturz?
- [ ] Ist nichts außer der Landmarke höher als 36 Studs?
- [ ] Flimmern keine übereinanderliegenden Scheiben auf dem Eis?
- [ ] Unterscheidet sich der Ort auf einem kleinen Bild sofort vom Crystal Hollow?
