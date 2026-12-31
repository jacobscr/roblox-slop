# Bubble Meadow (`pompom_meadow`)

Planet Pompom, Startort, Weltursprung (0, 0, 0). Bausteine, Vorlagen und Formeln: [README](README.md).

## 1. Stimmung

Eine weiche, türkise Wiese im warmen Licht des späten Nachmittags. Ein riesiger Pompom-Baum schläft auf seinem Hügel und atmet, Seifenblasen steigen aus dem Teich. Nichts hier ist gefährlich, und hinter jeder Blume wackelt etwas.

**Postkarte:** Vorn der goldene Ring im Blumenbeet, dahinter groß der schlafende rosa Baum, rechts Blasen über dem Teich und der Ringplanet am Pfirsichhimmel.

## 2. Farben und Material

| Anteil | Farbe (RGB) | Rolle |
|---|---|---|
| 60 % | Türkisgras 110, 214, 190; Schattengras 78, 184, 170 | Boden, Hügel |
| 30 % | Pompomrosa 255, 158, 178; Hellrosa 255, 196, 204; Creme 255, 240, 222 | Baumkronen, Landmarke, Weg (248, 220, 184) |
| 10 % | Flieder 190, 150, 255; Weiß | Blüten, Wegleuchten (255, 190, 214) |
| Signal | Gold 255, 214, 90 | nur Benutzbares |

Stämme 172, 124, 132. Felsen 204, 176, 220. Teich 120, 226, 240.

| Zweck | Pack | Ersatz ohne Upload |
|---|---|---|
| Boden | `grass_teal_003` auf `LeafyGrass` | `LeafyGrass` mit Terrainfarbe laut README |
| Weg | `sand_white_003` auf `Ground` | `Ground` 248, 220, 184 |
| Teichfläche | `water_caustics_cyan_000` | `Glass` 120, 226, 240, `Transparency 0,35` |
| Himmel Tag | `Skies/golden_hour_peach_*` (erste der vier laut `CATALOG.csv`) | Standardhimmel, Atmosphere färbt ein |
| Himmel Nacht | `Skies/night_stars_teal_002` | Standardhimmel, `StarCount 2500` |

## 3. Licht

Ausgangspunkt: Vault-Rezept „Bright cartoon“, wärmer und etwas tiefer stehend.

| Eigenschaft | day | night | event (Bubble Rain) |
|---|---|---|---|
| Ambient | 122, 108, 122 | 66, 76, 116 | 124, 116, 138 |
| OutdoorAmbient | 168, 150, 160 | 92, 108, 150 | 164, 158, 184 |
| Brightness | 2,4 | 0,8 | 2,1 |
| ClockTime | 16,3 | 0 | 16,3 |
| ColorShift_Top | 255, 214, 170 | 150, 190, 255 | 255, 206, 236 |
| ColorShift_Bottom | 90, 120, 130 | 40, 50, 90 | 90, 120, 150 |
| Atmosphere Density / Offset | 0,27 / 0,15 | 0,28 / 0,1 | 0,32 / 0,15 |
| Atmosphere Color | 255, 214, 204 | 70, 104, 140 | 226, 206, 255 |
| Atmosphere Decay | 255, 176, 160 | 44, 66, 110 | 170, 190, 255 |
| Glare / Haze | 0,2 / 0,8 | 0 / 0,5 | 0,3 / 1,2 |
| Bloom Intensity / Size / Threshold | 0,45 / 24 / 1,3 | 0,75 / 24 / 1 | 0,6 / 28 / 1,2 |
| ColorCorrection Brightness / Contrast / Saturation | 0,02 / 0,06 / 0,12 | 0,03 / 0,05 / 0,1 | 0,03 / 0,04 / 0,18 |
| ColorCorrection TintColor | 255, 248, 240 | 226, 238, 255 | 250, 242, 255 |

## 4. Lageplan

Ein Zeichen = 5 Studs breit, 9 Studs tief.

```text
        Norden (−Z), Blick ab Spawn
z -108 |################,,,,,,,,,,,,,################|
z  -99 |#############,,,,,,,,,,,,,,,,,,,,,###########|
z  -90 |##########,,,,T,,,o,,,,,,,,,,,,,,,,,,,#######|
z  -81 |#######,,,,,,,,,,,,,,,,^^^^^,,,,,,,,,,,######|
z  -72 |######,,,,,,,,,,,,,,,,^^^^^^^^,,,,,,T,,,#####|
z  -63 |#####,,,,,,,,,,,,,,,,,^^^L^^^^,,,,,,,,,,,####|
z  -54 |####,,,,^^^^,,,,,,,,,,^^^^^^^,,,,,,,,,,,,,,##|
z  -45 |###,,,,,^H^^^,,,,,,,,,,,,,,,,,,,,bbbb,,,,,,##|
z  -36 |##,,,,,,,^^^:::,,,,,,,,,::,,,,,b,,~~,bb,,,,,#|
z  -27 |##,,,,,,,,,,,,,:::,,,,,,::,,,,b,~~~~~~,b,,,,#|
z  -18 |##,,,o,,,,,,,,,,,,:::,,,::,,,:b:~~B~~~,b,,,,#|
z   -9 |##,,,T,,,,,,,,,,,,,,,,:::::::,,b,~~~,,b,,,,,#|
z   +0 |#,,,,,,,,,,,,,,,,,,,,,,,:::,,,,,,bbbb,,,,,,,#|
z   +9 |#,,,,,,,,,,,f,,,,,,,,,,,::,,,,,,,,,,,,,,,,,,#|
z  +18 |#,,,,,,,,,,,,,,,,,,,,,,,::,,,,,,,,,,,,,,,,,,#|
z  +27 |#,,,,,,,,,,,,,,,,aa,,aa,::,,,,,,,,,,,,,,,,,##|
z  +36 |#,,,,,,,,,,,,,,,,a,A,,a::,,,,,,,,,,,f,,,,,,##|
z  +45 |##,,,,,,,,,,,,,,,aa,,aa::,::K,,,,,,,,,,,,,,##|
z  +54 |###,,,,,,,,,,,,,,,,,,,:::,,,,,,I,,,,,o,,,,###|
z  +63 |####,,,,,,,,,,R,:::,,,::,,,,,,,,,,,,,,,,#####|
z  +72 |#####,,,,,,,,,,,,,,,::::,,,,,,,,,,,,,,,######|
z  +81 |######,,,,,,,,,,,,,,,,S,,,,,,,,,,,,,,########|
z  +90 |#########r,,,,,,,,,,,,,,,,,,,,,,,,,,#########|
z  +99 |############,,,,,,,,,,,,,,,,,,,,#############|
z +108 |#############################################|
       x−110                 x0                 x+110
```

Legende: `S` Spawn, `P/R` LandingPad mit Rocket, `K` Kiosk, `I` IndexBoard, `L` Landmark, `A`/`B` Fangstelle mit Ring `a`/`b`, `H` Hideout, `:` Weg, `~` Wasser, `^` Boden ab 3,5 Studs Höhe, `T` Bäume, `o` Büsche, `f` Blumen, `r` Felsen, `,` freie Wiese, `#` außerhalb der Wand.

| Element | x | y (Boden) | z | Grundfläche | Drehung (Yaw) |
|---|---|---|---|---|---|
| Spawn | 0 | 0 | 78 | 8 × 8 | −6° |
| LandingPad | −40 | 0 | 64 | 28 × 28 | 0° |
| Rocket | −40 | 0 | 64 | 9 × 9, 14 hoch | −84° |
| Kiosk | 30 | 0 | 46 | 14 × 14, 12,9 hoch | 124° |
| IndexBoard | 45 | 0 | 58 | 12 × 4, 9,5 hoch | 102° |
| Landmark | 16 | 7 | −66 | 46 × 46, 48 hoch | 174° |
| SpotA | −13 | 0 | 36 | Zone r = 14 | 0° |
| SpotA AlienAnchor | −13 | 0,4 | 36 | 1 × 1 × 1, unsichtbar | −163° |
| SpotA SignPost | −0,9 | 0 | 48 | 3 × 1, 8 hoch | −178° |
| SpotB | 62 | −2 | −22 | Zone r = 22 | 0° |
| SpotB AlienAnchor | 62 | −0,9 | −22 | 1 × 1 × 1, unsichtbar | 148° |
| SpotB SignPost | 52,6 | 0 | 1,2 | 3 × 1, 8 hoch | 115° |
| Hideout | −64 | 4,9 | −44 | 12 × 12, 6 hoch | −107° |

Begehbar rund 38.000 Quadrat-Studs.

**Wege**

| Weg | Breite Farbband | Wegpunkte (x, z) |
|---|---|---|
| Main | 10 | (0, 78) → (4, 54) → (10, 30) → (12, 0) → (14, −38) |
| Pond | 8 | (12, 2) → (28, −10) → (41, −18) |
| KioskArm | 8 | (5, 52) → (24, 48) |
| PadArm | 8 | (2, 70) → (−28, 65) |
| NookArm | 5 | (12, −4) → (−20, −22) → (−52, −40) |

**Terrain**

Grundhöhe `base = 0`, Kulissenboden `discY = −38`. Reihenfolge einhalten.

| Nr. | Form | Mitte (x, z) | Radien / Kante | Höhe |
|---|---|---|---|---|
| 1 | mound | (16, −66) | rx 40, rz 40 | H 7 |
| 2 | mound | (−62, −46) | rx 34, rz 34 | H 5 |
| 3 | mound | (−72, 14) | rx 26, rz 26 | H 3 |
| 4 | plateau | (62, −22) | rx 13, rz 13, edge 6 | top −2 |

Teich: Wasserfläche als stehender Zylinder Ø 30, h 0,3, Oberkante y −0,6, `CanCollide = false`. Tiefe 1,4 Studs, man watet durch.

**Rand** (Wandmaße siehe README, Abschnitt 4)

| Nr. | von (x, z) | bis (x, z) | Länge | Typ | Top | Wand-Mitte | Wand-Yaw | Wand-Länge |
|---|---|---|---|---|---|---|---|---|
| 1 | (−30, −108) | (30, −110) | 60 | Pompom-Hügel | 16 | (0, 25, −109) | 92° | 62 |
| 2 | (30, −110) | (74, −92) | 48 | Pompom-Hügel | 16 | (52, 25, −101) | 68° | 50 |
| 3 | (74, −92) | (104, −50) | 52 | Pompom-Hügel | 16 | (89, 25, −71) | 36° | 54 |
| 4 | (104, −50) | (110, 0) | 50 | Wolkenkante (Abbruch) | −34 | (107, 25, −25) | 7° | 52 |
| 5 | (110, 0) | (100, 48) | 49 | Wolkenkante (Abbruch) | −34 | (105, 25, 24) | −12° | 51 |
| 6 | (100, 48) | (66, 92) | 56 | Pompom-Hügel | 16 | (83, 25, 70) | −38° | 58 |
| 7 | (66, 92) | (20, 108) | 49 | Pompom-Hügel | 16 | (43, 25, 100) | −71° | 51 |
| 8 | (20, 108) | (−36, 106) | 56 | Runde Felsen | 12 | (−8, 25, 107) | −92° | 58 |
| 9 | (−36, 106) | (−82, 84) | 51 | Runde Felsen | 12 | (−59, 25, 95) | −116° | 53 |
| 10 | (−82, 84) | (−108, 30) | 60 | Pompom-Hügel | 16 | (−95, 25, 57) | −154° | 62 |
| 11 | (−108, 30) | (−102, −36) | 66 | Pompom-Hügel | 16 | (−105, 25, −3) | 175° | 68 |
| 12 | (−102, −36) | (−72, −86) | 58 | Pompom-Hügel | 16 | (−87, 25, −61) | 149° | 60 |
| 13 | (−72, −86) | (−30, −108) | 47 | Pompom-Hügel | 16 | (−51, 25, −97) | 118° | 49 |

**Kulisse**

| Teil | x | y (Mitte) | z | Form |
|---|---|---|---|---|
| Hill1 | −330 | −95 | −330 | Ball, Ø 260 |
| Hill2 | −90 | −108 | −430 | Ball, Ø 290 |
| Hill3 | 210 | −120 | −440 | Ball, Ø 300 |
| Hill4 | −430 | −90 | 40 | Ball, Ø 250 |
| Hill5 | −260 | −95 | 330 | Ball, Ø 240 |
| Hill6 | 160 | −100 | 360 | Ball, Ø 250 |
| Ringplanet „Mama Pompom“ | 433 | 138 | −606 | Ball, Ø 150 |

Hügel in Schattengras, laut Farbregel mit (255, 214, 204) gemischt. Kulissenboden rosa Wolkenmeer (255, 214, 222), darauf im Osten 9 Wolken-Eier: 90 × 22 × 60 bis 160 × 34 × 90, x 190 bis 420, y −30, z −160 bis 160, Weiß bis (255, 226, 232), `Transparency 0,1`.

## 5. Landmarke: Mama Pompoms Baum

Schlafender Riesenbaum, 48 Studs auf 7 Studs Hügel, Oberkante y 55. Höchster anderer Punkt am Ort etwa 31 (Bäume auf dem Randhügel), Verhältnis 1,77. 50 Teile. Positionen relativ zum Pivot, Gesicht nach −Z.

| Teil | Form | Größe | Position | Farbe |
|---|---|---|---|---|
| Trunk1 bis 4 | Zylinder stehend | Ø 11 h 9; Ø 9,4 h 9; Ø 8,4 h 9; Ø 7,6 h 8 | 0, 4, 0; 0, 11, 0; 0,3, 18, 0; −0,3, 24, 0 | 172, 124, 132 / 188, 138, 144 im Wechsel |
| Root ×5 | Kugel | Ø 5 | Radius 6, y 0,3, alle 72° ab 36° | 172, 124, 132 |
| CrownMain | Kugel | Ø 26 | 0, 32, 0 | 255, 158, 178 |
| CrownL, CrownR | Kugel | Ø 18 | −14, 27, 2; 13, 28, 3 | 255, 172, 188 |
| CrownBack, CrownFront | Kugel | Ø 14 | 5, 25, 12; −5, 25,5, −11 | 255, 158, 178; 255, 184, 196 |
| CrownTop | Kugel | Ø 12 | 3, 42, −1 | 255, 196, 204 |
| Highlight ×3 | Ei | 9 × 3 × 9 | auf CrownMain, CrownL, CrownR oben, 0,4 herausstehend | 255, 224, 226 |
| EyeLid ×2, Lash ×4 | Eier | 2,2 × 0,5 × 0,5; 0,5 × 0,4 × 0,4 | ±2,1, 10,5, −4,2; Wimpern am äußeren Lidrand | 74, 62, 112 |
| Blush ×2, Mouth | Eier | 1,4 × 0,8 × 0,3; 0,8 × 0,8 × 0,3 | ±3,2, 9,3, −3,5; 0, 9, −4,7 | 255, 150, 170; 120, 74, 96 |
| Lantern ×10 | Kugel an Zylinder | Ø 2,4 an Ø 0,3, Länge 3 bis 6 | unter dem Kronenrand, Radius 12 bis 19, nicht vor dem Gesicht | `Glass` 190, 240, 255, `Transparency 0,4`; nachts Neon |
| Swing | Brett 5 × 0,5 × 2 (`Seat` ×1), zwei Seile Ø 0,3, h 18 | – | Brett 13, 2,2, −2 | Creme |

- **Bewegung:** Die sechs Kronenkugeln wachsen und schrumpfen gemeinsam um 2 % in 5 s (Atem). Alle 20 s löst sich ein Flaum und schwebt herab.
- **Licht:** ein PointLight in der Krone (0, 22, −8), Range 30, Brightness 0,7, Rosa. Kollision nur Trunk1 bis 3 und Swing.
- **Ton:** leises Schnarchen, Reichweite 45.

## 6. Fangstellen

**A. Flower Patch (`meadow_flowers`)**, Ring Radius 14, erste Fangstelle des Spiels.
- **Steht dort:** neun Riesenblumen (`T_LoopFlower` ×1,6 bis 2,4, also bis 7,4 Studs) an der Nord- und Westseite, 16 kleine im Beet, Gras. Südseite offen, damit das Alien frei zu sehen ist. In der Mitte ein flacher Erdhügel (Ei 7 × 1,2 × 7, (150, 112, 128)) mit dunklem Loch (Zylinder Ø 3, h 0,1).
- **Bewegt sich:** Riesenblumen drehen sich zum Spieler. Alle 6 s wackelt eine Blume, als stoße jemand von unten.
- **„Hier leben Aliens“:** vier kleine runde Fußspuren führen vom Weg zum Loch, alle 10 s lugen zwei Augen 0,8 s aus dem Loch.

**B. Bubble Pond (`meadow_pond`)**, Ring Radius 22 ganz um den Teich.
- **Steht dort:** Teich Radius 15, 14 Schilfrohre in drei Gruppen (Nord, Ost, Südost), neun Ufersteine, fünf Seerosen-Pads (Zylinder Ø 3 bis 5, h 0,3, (120, 220, 160)) am Rand. Die Mitte bleibt frei. Drei Blasenschlote: Kugeln Ø 2,4 mit dunkler Öffnung am Teichgrund.
- **Bewegt sich:** Blasen steigen aus den Schloten, Pads schaukeln, Ringe auf dem Wasser.
- **„Hier leben Aliens“:** Eine besonders große Blase mit einem Schatten darin steigt alle 12 s auf und platzt.

**Hideout „Puff Nook“** auf dem kleinen Hügel im Westen: umgelegter Stamm (Zylinder Ø 2, Länge 9) mit zwei Sitzen, dahinter drei Büsche, Blick zum Baum und auf den Teich.

## 7. Weg des Spielers

| Strecke | Wegpunkte (x, z) | Studs | Sekunden bei 16 Studs/s |
|---|---|---|---|
| Spawn → Spot A (Ringkante) | (0, 78) → (−9, 49) | 30 | 1,9 |
| Spawn → Spot B (Ringkante) | (0, 78) → (12, 20) → (43, −12) | 104 | 6,5 |
| Spot A → Kiosk | (−13, 36) → (30, 46) | 44 | 2,8 |
| Spot B → Kiosk | (62, −22) → (30, 46) | 75 | 4,7 |
| Spot A → Spot B | (−13, 36) → (62, −22) | 95 | 5,9 |
| Spawn → Landmark | (0, 78) → (12, 0) → (14, −54) | 133 | 8,3 |
| Spot B → Rocket | (62, −22) → (12, 30) → (−28, 64) | 125 | 7,8 |

- **Beim Spawn sichtbar:** Mitte der Baum, links vorn Ring A mit Lichtsäule, rechts Lichtsäule B, rechts der Kiosk. Pad und Rakete liegen links knapp außerhalb: Der Spieler kommt gerade von dort.
- **Zug nach vorn:** Ring A liegt links am Weg, 30 Studs. Vom Kiosk aus zeigt der Weg auf Säule B. Von B sieht man über die Wolkenkante den Ringplaneten.
- **Freie Mitte:** rund um (10, 5) stehen im Radius 35 nur flaches Gras und Ringe.

## 8. Deko und Budget

**Gruppen im Inneren**

| Gruppe | Vorlage | Mitte (x, z) | Radius | Anzahl | Skalierung |
|---|---|---|---|---|---|
| Baumgruppe West | T_PompomTree | (−86, −8) | 9 | 3 | 0,8 / 1,0 / 1,2 |
| Buschsaum West | T_PuffBush | (−84, −22) | 8 | 5 | 0,8–1,4 |
| Baumgruppe Nordwest | T_PompomTree | (−40, −86) | 9 | 3 | 0,8 / 1,0 / 1,1 |
| Hügelbüsche | T_PuffBush | (−22, −90) | 8 | 5 | 0,8–1,4 |
| Baumgruppe Nordost | T_PompomTree | (70, −68) | 8 | 3 | 0,7 / 0,9 / 1,1 |
| Blumeninsel West | T_LoopFlower | (−52, 6) | 7 | 9 | 0,8–1,2 |
| Blumeninsel Süd | T_LoopFlower | (70, 36) | 7 | 8 | 0,8–1,2 |
| Felsgruppe Süd | T_RoundRock | (−64, 88) | 5 | 4 | 0,6 / 0,8 / 1,2 / 1,6 |
| Büsche hinter Kiosk | T_PuffBush | (76, 58) | 8 | 4 | 0,9–1,3 |
| Grasbüschel Mitte | T_GrassTuft | (36, 4) | 8 | 8 | 0,8–1,1 |
| Grasbüschel West | T_GrassTuft | (−34, 2) | 10 | 14 | 0,8–1,3 |
| Grasbüschel Süd | T_GrassTuft | (64, 72) | 9 | 10 | 0,8–1,3 |
| Flower Patch: Riesenblumen | T_LoopFlower | (−13, 36) | 12 | 9 | 1,6–2,4 |
| Flower Patch: Blumenbeet | T_LoopFlower | (−13, 36) | 13 | 16 | 0,7–1,1 |
| Flower Patch: Gras | T_GrassTuft | (−13, 36) | 13 | 20 | 0,8–1,2 |
| Bubble Pond: Schilf | T_Reed | (62, −22) | 17 | 14 | 0,8–1,2 |
| Bubble Pond: Ufersteine | T_RoundRock | (62, −22) | 18 | 9 | 0,3–0,6 |
| Wegleuchten | T_PathLamp | siehe Regel „Wegleuchten“ |  | 10 | 1,0 |

**Randdeko** (Mengen aus der Randlänge)

| Randtyp | Vorlage | Anzahl | Skalierung | Abstand d vom Rand (− = innen) |
|---|---|---|---|---|
| Pompom-Hügel | T_PompomTree | 35 | 0,9–1,15 | 4 bis 16 |
| Pompom-Hügel | T_PuffBush | 70 | 1,0–1,6 | −6 bis 6 |
| Pompom-Hügel | T_GrassTuft | 140 | 1,0–1,5 | −8 bis 4 |
| Wolkenkante (Abbruch) | T_RoundRock | 7 | 0,6–0,9 | 0 bis 3 |
| Wolkenkante (Abbruch) | T_LoopFlower | 14 | 0,8–1,1 | −4 bis 1 |
| Wolkenkante (Abbruch) | T_GrassTuft | 28 | 1,0–1,5 | −5 bis 2 |
| Runde Felsen | T_RoundRock | 8 | 1,6–2,4 | 1 bis 9 |
| Runde Felsen | T_RoundRock | 16 | 0,6–1,0 | −3 bis 4 |
| Runde Felsen | T_GrassTuft | 32 | 1,0–1,5 | −6 bis 4 |

Farben: Baumkronen Rosa, Hellrosa, je Gruppe eine in Flieder. Büsche 78, 184, 170 und 110, 214, 190. Blüten Flieder und Weiß, Mitte Creme.

| Teil | Anzahl | Parts je Stück | Parts | Dreiecke |
|---|---|---|---|---|
| T_GrassTuft | 252 | 3 | 756 | 6 k |
| T_LoopFlower | 56 | 7 | 392 | 68,3 k |
| T_PathLamp | 10 | 2 | 20 | 6,2 k |
| T_PompomTree | 44 | 4 | 176 | 71,3 k |
| T_PuffBush | 84 | 3 | 252 | 126 k |
| T_Reed | 14 | 2 | 28 | 8,7 k |
| T_RoundRock | 44 | 1 | 44 | 22 k |
| Rocket | 1 | 30 | 30 | 8,5 k |
| LandingPad | 1 | 22 | 22 | 3,4 k |
| Kiosk mit Pip | 1 | 39 | 39 | 12,5 k |
| IndexBoard | 1 | 14 | 14 | 0,5 k |
| Spot-Marker | 2 | 40 | 80 | 1,8 k |
| Landmark | 1 | 50 | 50 | 15,5 k |
| Spot-Sonderteile, Hideout, Licht-Träger | 1 | 46 | 46 | 6,2 k |
| Backdrop, SkyBodies | 1 | 14 | 14 | 6 k |
| Unsichtbare Wände | 13 | 1 | 13 | 0 |
| Terrain (300 × 300) | – | – | – | ca. 35 k |
| **Summe** |  |  | **1976** | **398 k** |

Mit Models, Ordnern, Attachments, Beams und Meshes rund **2920 Instanzen** (Grenze 10.000). Die Dreiecke gelten für den ganzen Ort, im Bild sind davon meist 50 bis 70 % (Grenze 300.000 bis 600.000).

**Lichter: 6.** Pad, Kiosk, Spot A, Spot B, Landmarke, Hideout. Schatten: keines.

## 9. Leben und Ton

- 8 schwebende Blasen (Teich), 40 Pollen-Partikel (255, 240, 222) über der Wiese, nachts 40 Glühwürmchen in Mint.
- 6 „Puffbees“: zwei Kugeln Ø 0,5 und 0,35, fliegen Achten um die Blumen.
- **Töne:** Wiesenwind leise überall (Schleife); Blubbern am Teich, Reichweite 40; Summen im Blumenbeet, 25; Schnarchen am Baum, 45; „Plopp“ bei jeder Blase; Musik: Ukulele und Glockenspiel, langsam.

## 10. Wetter und Nacht

- **Bubble Rain (3 Minuten):** Statt Regen sinken große Seifenblasen. Client-Emitter 60 × 1 × 60, 35 Studs über der Kamera, Rate 24, Lebenszeit 7 s, Größe 0,6 bis 1,6. Dazu 16 echte Blasen aus dem Vorrat Ø 2 bis 4, die am Boden 2 s hüpfen. Regenbogen: fünf Beams als Bogen Radius 160 hinter dem Baum. Lichtsäulen +30 % Helligkeit. Ton: helles Plätschern mit Glöckchen.
- **Nacht:** Boden wird blaugrün, nicht schwarz. Laternen im Baum und Wegleuchten gehen an (`SP_Glow`), Blütenmitten leuchten schwach. Der Ringplanet bleibt hell.

## 11. Prüfbilder und Checkliste

Kameras in lokalen Koordinaten, FOV 70:
1. **Ankunft:** Kamera (−1,5, 9,5, 91,9), Blick auf (8, 14, 0).
2. **Teich und Fernsicht:** Kamera (34, 8, −2), Blick auf (66, 3, −26).
3. **Übersicht:** Kamera (0, 125, 165), Blick auf (0, 0, −10).

- [ ] Sieht man in Bild 1 den ganzen Baum samt Spitze und den Ring A?
- [ ] Ist Säule B vom Spawn aus erkennbar?
- [ ] Laufzeit Spawn bis Ring A höchstens 8 s, Teich bis Kiosk höchstens 15 s?
- [ ] Ist nichts außer der Landmarke höher als 36 Studs (Lichtsäulen und Himmel zählen nicht)?
- [ ] Ist die Mitte im Radius 35 um (10, 5) frei von Hindernissen?
- [ ] Kommt Gold nur an benutzbaren Dingen vor?
- [ ] Hält die Wand an jedem Randstück, und sieht man dahinter keine Weltkante?
- [ ] Kann man in den Teich hinein und überall wieder hinaus?
- [ ] Bleibt der Ort auf Grafikstufe 1 ohne Schatten und Bloom lesbar?
- [ ] Liegen Instanzen, Lichter und Partikel unter den Grenzen, und ist alles verankert?

## 12. Gebaut (Fassung 4, 31.12.2026)

Maßgeblich ist `world/pompom_meadow.luau`. Wo der Plan oben etwas anderes sagt, gilt dieser Abschnitt.

| Teil | Jetzt |
|---|---|
| Landeplatz | (−50, 22), Rampe −152°, Rakete −145°, untere Stufe Ø 30,4 |
| Kiosk, Pip | (36, 50), 117°. Pip (25,9, 48,2) |
| Alien-Buch | (61, 47), 117° |
| Schild Flower Patch | (−24, 50), −140° |
| Hauptweg | Ende (15, −49), Rampe auf den Baumhügel von (13,3, −24) bis (14,7, −46), y 0 auf 3,7, Breite 12 |
| Wege | Hauptweg 10, Arme 8 breit, glatte Ränder, runde Kurven, alle Platten auf ebenem Boden gleich hoch. Der Teich hat einen festen Weg, Versteck und Alien-Buch haben Trittsteine |
| Schild Bubble Pond | (38, −4), 135° |
| Theke | Oberkante 3,5 Studs, damit man darüber schauen kann |
| Lichtsäule | 16 dünne Lagen statt Bild, 11 breit, zum Rand hin auslaufend |
| Teichwasser | SmoothPlastic, 0,25 durchsichtig (Glas wurde von weitem grau) |
| Kleine Bäume | Fuß in Stammfarbe, damit sie am Hang fest stehen |
| Nachtlicht | Gläser im Laden und Lampen am Landeplatz leuchten nur nachts |
| Inseln | zusätzlich LawnWest (−72, 54) und LawnSouthRim (60, 88) |
| Rasen | Textur 14 Studs je Kachel (vorher 26) |
| Wegleuchten | 8 |
| Teich | Wasser Ø 34, Rand Ø 34,5 außen und 32 innen, 15 Ufersteine, Quellen mit echtem Loch |
| Baum | 7 Wurzeln statt zwei Kugeln, 6 Laternen, eine bei (6, −14), Atemhöhe 39 |
| Hügel in der Ferne | 3 statt 6, y −55 / −66 / −50 |
| Wolken | 28 am Rand, 5 Gruppen |
| Gras | BedGrass 6, GrassMiddle 4, GrassWest 7, GrassSouth 5 |

**Gemessen im Playtest:** Spawn bis Spot A 1,8 s, bis Spot B 6,4 s, Spot A bis Kiosk 2,2 s, Spawn bis Baum 7,8 s. Durch den Teich 2,5 s, Ausstieg nach
Osten, Süden und Norden geht. Rand in zwölf Richtungen mit Laufen (Tempo 48) und Springen: hält überall.
**Umfang:** 356.330 Dreiecke, 1.037 Teile, 325 Vereinigungen, 6 Lichter, 32 Effekte, 1.443 Instanzen.
**Schwebeprüfung:** 932 sichtbare Teile gegen den Boden gemessen (weitere 50 sind Kulisse ohne Boden darunter: Wolken, Ferne, Planet). Es schwebt nur, was schweben soll (Laternen, Blasen, Pip, Lesezeichen).
