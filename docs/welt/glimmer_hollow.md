# Crystal Hollow (`glimmer_hollow`)

Planet Glimmer, Raketenstufe 2, Weltursprung (0, 0, 3000). Bausteine, Vorlagen und Formeln: [README](README.md).

## 1. Stimmung

Ein geschützter Talkessel aus violettem Kristall unter einem Sternenhimmel. In der Mitte schlägt langsam das Star Heart, und mit jedem Schlag läuft ein Schimmer durch das Tal. Es ist Nacht, aber nie dunkel: Alles hier leuchtet ein bisschen, freundlich und leise.

**Postkarte:** Blick vom hohen Sims in den Kessel: hinten das riesige pulsierende Star Heart, rechts der Mondplanet Lumi, links der türkis glühende Höhlenmund.

## 2. Farben und Material

| Anteil | Farbe (RGB) | Rolle |
|---|---|---|
| 60 % | Nachtviolett 78, 66, 128; Basalt 58, 47, 102 | Boden, Wände |
| 30 % | Kristallviolett 160, 124, 255; Flieder 206, 178, 255 | Kristalle, Landmarke |
| 10 % | Höhlentürkis 96, 240, 226; Pink 255, 140, 214 | Pilze, Höhle; Pink nur im Crystal Garden |
| Signal | Gold 255, 214, 90 | nur Benutzbares |

Weg 134, 118, 196. Wegleuchten 150, 210, 255.

| Zweck | Pack | Ersatz ohne Upload |
|---|---|---|
| Boden | bleibt Terrain `Slate` | `Slate` mit Terrainfarbe laut README |
| Kristalle | `ice_violet_004`, zweite Sorte `ice_violet_010` | `SmoothPlastic`, `Reflectance 0,08`; kein `Glass` (teuer auf Handys) |
| Felsen | `Boulder_12.glb` umgefärbt | `T_FacetRock`, `Basalt` ist dem Terrain vorbehalten, also `SmoothPlastic` |
| Himmel | `Skies/night_stars_indigo_001` | Standardhimmel, `StarCount 5000` |

`VFX/Meshes/crystal.glb` kann `T_Crystal` ersetzen, wenn der Upload klappt.

## 3. Licht

Ausgangspunkt: „Crystal cave“, aber deutlich heller (Brightness und Ambient angehoben), damit Kinder am Handy alles erkennen. Glimmer hat immer Nachthimmel; `day` ist die helle Phase.

| Eigenschaft | day | night | event (Aurora) |
|---|---|---|---|
| Ambient | 92, 80, 136 | 66, 58, 116 | 84, 100, 140 |
| OutdoorAmbient | 116, 102, 166 | 84, 76, 146 | 104, 134, 170 |
| Brightness | 1,2 | 0,6 | 1 |
| ClockTime | 0 | 0 | 0 |
| ColorShift_Top | 200, 180, 255 | 150, 150, 255 | 160, 255, 226 |
| ColorShift_Bottom | 60, 40, 110 | 40, 30, 90 | 40, 80, 110 |
| Atmosphere Density / Offset | 0,34 / 0 | 0,36 / 0 | 0,32 / 0 |
| Atmosphere Color | 118, 96, 184 | 82, 68, 146 | 92, 140, 176 |
| Atmosphere Decay | 70, 50, 130 | 46, 34, 100 | 50, 110, 130 |
| Glare / Haze | 0 / 1 | 0 / 0,8 | 0 / 1 |
| Bloom Intensity / Size / Threshold | 0,8 / 24 / 1 | 1 / 28 / 0,95 | 1 / 30 / 0,95 |
| ColorCorrection Brightness / Contrast / Saturation | 0,04 / 0,08 / 0,1 | 0,04 / 0,08 / 0,12 | 0,04 / 0,08 / 0,2 |
| ColorCorrection TintColor | 246, 240, 255 | 236, 232, 255 | 236, 255, 250 |

Bei `ClockTime 0` kommt das Richtungslicht vom Mond. Die Sonnenziele der README gelten dann für `Lighting:GetMoonDirection()`.

## 4. Lageplan

Ein Zeichen = 5 Studs breit, 9 Studs tief. Der Spawn liegt 12 Studs über dem Kesselboden.

```text
        Norden (−Z), Blick ab Spawn
z -108 |#############################################|
z  -99 |##############,,,,,,,,,,,,,,,,,##############|
z  -90 |##########,,,,,,,,,,,,,,,,,,,,,,,,###########|
z  -81 |######,,,,,,,,,,,,,,,,,,,,,,x,,,,,,,,########|
z  -72 |####,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,#######|
z  -63 |####,,,,,,x,,,,,,,,^L^,,,,,,,,,,,,,,,,,######|
z  -54 |###,,,,,,,,,,m,,,,,,,,,,,,,,,,,,,,,,,,,,,####|
z  -45 |##,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,,^H,,,,,,###|
z  -36 |#,,,,,,,,,,,,,,,,,,,,::,,,,,,,,,,,:,,,,,,,###|
z  -27 |#,,,,,,,,,,,,,,,,,,,,::,,,,,,,,,,::,,,,,,,,##|
z  -18 |#,,,bb,,bb,,,,,,,,,,,::,,,,,,,,,::,,,,,,x,,##|
z   -9 |#,,,b,B,,b,,,,,,,,,,,,::,,,aa,aa:,,,,,,,,,,##|
z   +0 |#,,,b,,,bb,,,,,,,,,,,,::,,a,,A,,a,,,,,,,,,,,#|
z   +9 |#,,,,,,,,,,,::::,,,,,,::,,a,,,,,a,,,,,,,,,,,#|
z  +18 |#,,,,,,,,,,,,,,,:::::,:::::aaaaa,,,,,,,,,,,##|
z  +27 |#,,,,,,,,,,,,,,,,,,,,::::,,,,,,,,,,,,,m,,,,##|
z  +36 |##,,,,,m,,,,,,,,,K::::::,,,,,,,,,,,,,,,,,,,##|
z  +45 |###,,,,,,,,,,,,,,,,,^:::^,,,,,,,,,,,,,,,,,###|
z  +54 |####,,,,,,,,,,I,,,,,^:::^,,,r,,,x,,,,,,,,,###|
z  +63 |#####,,,,,,,,,,,,,,,^:::^,,,,,,,,,,,,,,,#####|
z  +72 |######,,,,,,^^^^^^^^^:::^^^^^^^^^,,,,,,######|
z  +81 |########^^^^^^^^^^^^^:S:::^^^^^^^^^^^,#######|
z  +90 |##########^^^^^^^^^^^^:^^^^^^R^^^^^^^########|
z  +99 |############^^^^^^^^^^^^^^^^^^^^^^^##########|
z +108 |#####################^^^^^###################|
       x−110                 x0                 x+110
```

Legende: `S` Spawn, `P/R` LandingPad mit Rocket, `K` Kiosk, `I` IndexBoard, `L` Landmark, `A`/`B` Fangstelle mit Ring `a`/`b` (B liegt in der Höhle), `H` Hideout, `:` Weg und Rampe, `^` Boden ab 3,5 Studs Höhe (im Süden das Sims auf y 12), `x` Kristalle, `m` Pilze, `r` Felsen, `,` freier Boden, `#` außerhalb der Wand.

| Element | x | y (Boden) | z | Grundfläche | Drehung (Yaw) |
|---|---|---|---|---|---|
| Spawn | 0 | 12 | 84 | 8 × 8 | 3° |
| LandingPad | 36 | 12 | 88 | 28 × 28 | 0° |
| Rocket | 36 | 12 | 88 | 9 × 9, 14 hoch | 68° |
| Kiosk | −27 | 0 | 38 | 14 × 14, 12,9 hoch | −114° |
| IndexBoard | −42 | 0 | 50 | 12 × 4, 9,5 hoch | −74° |
| Landmark | −8 | 4 | −64 | 42 × 42, 52 hoch | −177° |
| SpotA | 36 | 0 | 4 | Zone r = 16 | 0° |
| SpotA AlienAnchor | 36 | 0,4 | 4 | 1 × 1 × 1, unsichtbar | 156° |
| SpotA SignPost | 28,8 | 0 | 21,6 | 3 × 1, 8 hoch | 113° |
| SpotB | −78 | 0 | −8 | Zone r = 14 | 0° |
| SpotB AlienAnchor | −78 | 0,4 | −8 | 1 × 1 × 1, unsichtbar | −140° |
| SpotB SignPost | −50 | 0 | 18 | 3 × 1, 8 hoch | −108° |
| Hideout | 66 | 3,8 | −46 | 12 × 12, 6 hoch | 123° |

Begehbar rund 38.000 Quadrat-Studs. Das Schild von Spot B steht außen neben dem Höhlenmund, damit man es von der Rampe liest.

**Wege**

| Weg | Breite Farbband | Wegpunkte (x, z) |
|---|---|---|
| Ramp | 14 | (0, 84) → (0, 70) → (0, 34) |
| Main | 10 | (0, 34) → (2, 0) → (−4, −40) |
| Garden | 8 | (2, 28) → (22, 14) |
| Cave | 8 | (0, 26) → (−30, 14) → (−54, 4) |
| KioskArm | 8 | (−2, 34) → (−19, 38) |
| PadArm | 8 | (2, 82) → (24, 86) |
| NookArm | 5 | (48, −10) → (60, −34) |

**Terrain**

Grundhöhe `base = 0`, Kulissenboden `discY = −20`. Reihenfolge einhalten.

| Nr. | Form | Mitte (x, z) | Radien / Kante | Höhe |
|---|---|---|---|---|
| 1 | mound | (−8, −64) | rx 34, rz 34 | H 4 |
| 2 | mound | (62, −46) | rx 30, rz 24 | H 4 |
| 3 | plateau | (0, 90) | rx 60, rz 20, edge 8 | top 12 |
| 4 | ramp | (0, 70) → (0, 34) | Breite 20 | y 12 → 0 |

Der Abbruch am Sims (12 Studs) ist harmlos: Man darf hinunterspringen. Zurück geht es über die Rampe.

**Rand** (Wandmaße siehe README, Abschnitt 4). Nur im Nordwesten und Norden ist die Wand niedrig, damit die Fernsicht hinter dem Star Heart offen bleibt.

| Nr. | von (x, z) | bis (x, z) | Länge | Typ | Top | Wand-Mitte | Wand-Yaw | Wand-Länge |
|---|---|---|---|---|---|---|---|---|
| 1 | (−20, −108) | (28, −106) | 48 | Niedriger Kamm mit Fernsicht | 7 | (4, 25, −107) | 88° | 50 |
| 2 | (28, −106) | (70, −84) | 47 | Kristallwand | 22 | (49, 25, −95) | 62° | 49 |
| 3 | (70, −84) | (98, −44) | 49 | Kristallwand | 22 | (84, 25, −64) | 35° | 51 |
| 4 | (98, −44) | (108, 6) | 51 | Kristallwand | 22 | (103, 25, −19) | 11° | 53 |
| 5 | (108, 6) | (96, 54) | 49 | Kristallwand | 22 | (102, 25, 30) | −14° | 51 |
| 6 | (96, 54) | (66, 98) | 53 | Kristallwand | 22 | (81, 25, 76) | −34° | 55 |
| 7 | (66, 98) | (10, 110) | 57 | Kristallwand | 22 | (38, 25, 104) | −78° | 59 |
| 8 | (10, 110) | (−44, 104) | 54 | Kristallwand | 22 | (−17, 25, 107) | −96° | 56 |
| 9 | (−44, 104) | (−84, 72) | 51 | Kristallwand | 22 | (−64, 25, 88) | −129° | 53 |
| 10 | (−84, 72) | (−108, 30) | 48 | Kristallwand | 22 | (−96, 25, 51) | −150° | 50 |
| 11 | (−108, 30) | (−110, −34) | 64 | Kristallwand | 22 | (−109, 25, −2) | −178° | 66 |
| 12 | (−110, −34) | (−86, −80) | 52 | Kristallwand | 22 | (−98, 25, −57) | 152° | 54 |
| 13 | (−86, −80) | (−20, −108) | 72 | Niedriger Kamm mit Fernsicht | 7 | (−53, 25, −94) | 113° | 74 |

**Kulisse**

| Teil | x | y (Mitte) | z | Form |
|---|---|---|---|---|
| Spire1 | −150 | 21 | −330 | T_Crystal, Size (46, 86, 46) |
| Spire2 | −95 | 28 | −380 | T_Crystal, Size (60, 100, 60) |
| Spire3 | 60 | 24 | −400 | T_Crystal, Size (70, 92, 70) |
| Spire4 | 130 | 15 | −350 | T_Crystal, Size (44, 74, 44) |
| Spire5 | −250 | 13 | −280 | T_Crystal, Size (50, 70, 50) |
| Ridge6 | −40 | −150 | −520 | Ball, Ø 320 |
| Ridge7 | 260 | −150 | −460 | Ball, Ø 320 |
| Ridge8 | −380 | −150 | −380 | Ball, Ø 320 |
| Mondplanet „Lumi“ | 292 | 210 | −681 | Ball, Ø 190 |

Spitzen in Kristallviolett, laut Farbregel mit (118, 96, 184) gemischt, je 5 bis 12° geneigt. Kulissenboden (70, 58, 118).

## 5. Landmarke: The Star Heart

Kristallgruppe, 52 Studs auf 4 Studs Hügel, Oberkante y 56. Höchster anderer Punkt etwa 33 (Kristalle auf der Wand), Verhältnis 1,7. 32 Teile, alle Kristalle aus `T_Crystal`, Angaben als `Size`.

| Teil | Größe | Position | Neigung | Farbe |
|---|---|---|---|---|
| HeartCrystal | 14 × 52 × 14 | 0, 26, 0 | 0° | 160, 124, 255, `Transparency 0,2` |
| HeartCore | 5 × 38 × 5 | 0, 24, 0 | 0° | Neon 255, 176, 236 |
| Petal ×6 | Höhen 34, 28, 31, 24, 33, 27; Breite 9, 7,5, 8, 7, 8,5, 7 | Radius 9, alle 60° ab 30°, Mitte auf halber Höhe −2 | 15° bis 22° nach außen | abwechselnd 160, 124, 255 und 206, 178, 255 |
| Thorn ×10 | Höhen 8 bis 14, Breite 3 bis 4,5 | Radius 16 bis 19, unregelmäßig, vorn 12 Studs Lücke | 30° bis 38° nach außen | 122, 92, 214 |
| Vein ×6 | Block 1 × 0,2 × 12 bis 18 | sternförmig auf dem Boden, vom Rand der Gruppe nach außen, in 3 Stücke brechen, wo der Hang es braucht | folgt dem Hang | Neon 190, 130, 255, `Transparency 0,3` |
| Shard ×8 | 1,2 × 3,6 × 1,2 | Kreisbahn Radius 13, y 36 bis 42 | 0° | 255, 220, 250, Neon |

- **Bewegung:** Doppelschlag alle 3 s: HeartCore 6 % breiter und heller, 0,25 s später ein zweites Mal schwächer. Die Venen werden von innen nach außen hell. Shards kreisen in 24 s und wippen.
- **Reaktion:** Steht jemand unter 20 Studs, schlägt das Herz etwas schneller (2,2 s).
- **Licht:** ein PointLight (0, 14, −10), Range 44, Brightness 1,2, Pinkviolett, schlägt mit.
- **Kollision:** HeartCrystal, Petals. **Ton:** tiefer, weicher Doppelschlag mit Glasklang, Reichweite 70.

## 6. Fangstellen

**A. Crystal Garden (`hollow_garden`)**, Ring Radius 16.
- **Steht dort:** 30 Mini-Kristalle in drei halbrunden Beetreihen (Radius 7, 10, 13) auf der Nord- und Ostseite, dazwischen fünf Pilze. Sechs „Hüter“-Kristalle ×0,6 bis 0,9 auf Radius 18 bis 20. Südwest offen. Einziger Platz mit Pink (255, 140, 214): jedes dritte Beetkristallchen.
- **Bewegt sich:** Wer vorbeigeht, lässt Kristalle aufleuchten und klingen, jede Reihe einen eigenen Ton (Tonleiter mit fünf Tönen, klingt immer gut).
- **„Hier leben Aliens“:** Ein Beetkristall ist angeknabbert, Krümel daneben. Alle 8 s hüpft ein Beetkristall kurz hoch, als säße jemand darunter.

**B. Glow Cave (`hollow_cave`)**, Ring Radius 14 im Inneren, Höhlenmitte (−78, −8).
- **Hülle aus Parts, nicht aus Terrain.** Öffnungsrichtung φ₀ = 28° (von +X nach +Z gemessen), also zum Rampenfuß. Zwölf Wandfelsen `T_FacetRock`, `Size (15, 18, 10)`, Mitte bei (−78 + 26 cos φ, 8, −8 + 26 sin φ) mit φ = 68°, 93,5°, 119°, … 348° (Schritt 25,45°), breite Seite tangential, zwei Basalttöne.
- **Decke:** ein stehender Zylinder Ø 58, h 3, Unterkante y 15, (58, 47, 102). Obenauf neun `T_FacetRock` ×1,2 bis 2 und acht `T_Crystal` ×0,4 bis 0,7, damit man nie eine runde Platte sieht. Oberkante höchstens y 27.
- **Mund:** rund 19 breit. Zwei Kristalle 5 × 17 × 5 bei φ₀ ± 24°, Radius 28, oben zueinander geneigt, Neonrand türkis. Durchgang mindestens 14 × 12.
- **Lichtsäule:** steht hier nicht in der Mitte, sondern vor dem Mund bei (−50, 0, 7), sonst steckt sie im Dach. Das Symbol ebenso.
- **Innen:** 14 Glühpilze (0,5 bis 2,2) am Rand zwischen Radius 16 und 21, 14 Deckenkristalle nach unten (keiner im Radius 7 über dem AlienAnchor), zehn Bodenkristalle, ein flacher Leuchtsee als Scheibe Ø 10, h 0,15 in Türkis, `Transparency 0,3`, unter dem Alien.
- **Bewegt sich:** Pilzhüte pulsieren als Welle von außen nach innen. Tropfen fallen mit „Pling“ in den See.
- **„Hier leben Aliens“:** Zwischen den Pilzen öffnen und schließen sich kleine Augenpaare. An der Rückwand Kinderzeichnungen aus Leuchtstrichen: runde Aliens Hand in Hand (sechs Blöcke 0,3 dick).
- **Kamera:** Decke hoch genug für normale Zoomstufen. Im Test prüfen, ob die Kamera an den Wandfelsen springt, sonst Zoom in der Höhle auf 16 begrenzen.

**Hideout „Listening Stones“** auf dem Hügel im Osten: zwei flache Kristallsitze vor einem Halbkreis aus fünf kleinen Kristallen. Dort hört man den Herzschlag deutlich.

## 7. Weg des Spielers

| Strecke | Wegpunkte (x, z) | Studs | Sekunden bei 16 Studs/s |
|---|---|---|---|
| Spawn → Spot A (Ringkante) | (0, 84) → (0, 34) → (23, 14) | 80 | 5 |
| Spawn → Spot B (Ringkante) | (0, 84) → (0, 34) → (−30, 14) → (−65, −1) | 124 | 7,8 |
| Spot A → Kiosk | (36, 4) → (−27, 38) | 72 | 4,5 |
| Spot B → Kiosk | (−78, −8) → (−54, 4) → (−27, 38) | 70 | 4,4 |
| Spot A → Spot B | (36, 4) → (−54, 4) → (−78, −8) | 117 | 7,3 |
| Spawn → Landmark | (0, 84) → (0, 34) → (2, 0) → (−4, −42) | 126 | 7,9 |
| Spot B → Rocket | (−78, −8) → (−54, 4) → (0, 34) → (0, 76) → (26, 86) | 158 | 9,9 |

- **Beim Spawn sichtbar:** Mitte das Star Heart, rechts Ring A von oben, links der türkise Höhlenmund mit Säule B, links vorn das Kioskdach. Der hohe Startpunkt ist Aussicht und Karte zugleich.
- **Zug nach vorn:** Die Rampe zielt aufs Herz, unten gabelt sich der Weg: warmes Pink rechts, Türkis links.
- **Freie Mitte:** Kesselboden rund um (0, 0) im Radius 18 ganz leer, bis Radius 35 nur Ring A und Wegleuchten.

## 8. Deko und Budget

**Gruppen im Inneren**

| Gruppe | Vorlage | Mitte (x, z) | Radius | Anzahl | Skalierung |
|---|---|---|---|---|---|
| Kristallgruppe Nordwest | T_Crystal | (−62, −66) | 9 | 7 | 0,4–1,2 |
| Pilzgruppe Nordwest | T_GlowMushroom | (−46, −52) | 6 | 6 | 0,7–2,0 |
| Kristallgruppe Ost | T_Crystal | (88, −14) | 8 | 7 | 0,4–1,2 |
| Pilzgruppe Ost | T_GlowMushroom | (78, 26) | 7 | 6 | 0,7–1,8 |
| Felsen Rampenfuß Ost | T_FacetRock | (28, 54) | 6 | 4 | 0,6–1,3 |
| Kristalle Rampenfuß Ost | T_Crystal | (52, 50) | 6 | 6 | 0,3–0,8 |
| Pilzgruppe Südwest | T_GlowMushroom | (−74, 40) | 7 | 6 | 0,7–1,8 |
| Kristallgruppe Nord | T_Crystal | (32, −84) | 8 | 7 | 0,4–1,1 |
| Rampenkristalle | T_Crystal | (0, 52) | 15 | 12 | 0,15–0,3 |
| Crystal Garden: Beetkristalle | T_Crystal | (36, 4) | 14 | 30 | 0,12–0,3 |
| Crystal Garden: große Hüter | T_Crystal | (36, 4) | 18 | 6 | 0,6–0,9 |
| Crystal Garden: Pilze | T_GlowMushroom | (36, 4) | 15 | 5 | 0,5–0,9 |
| Glow Cave: Pilze | T_GlowMushroom | (−78, −8) | 17 | 14 | 0,5–2,2 |
| Glow Cave: Deckenkristalle | T_Crystal | (−78, −8) | 18 | 14 | 0,2–0,45 |
| Glow Cave: Bodenkristalle | T_Crystal | (−78, −8) | 18 | 10 | 0,15–0,4 |
| Wegleuchten | T_PathLamp | siehe Regel „Wegleuchten“ |  | 8 | 1,0 |

**Randdeko** (Mengen aus der Randlänge)

| Randtyp | Vorlage | Anzahl | Skalierung | Abstand d vom Rand (− = innen) |
|---|---|---|---|---|
| Niedriger Kamm mit Fernsicht | T_Crystal | 9 | 0,5–0,8 | 2 bis 10 |
| Niedriger Kamm mit Fernsicht | T_FacetRock | 18 | 0,6–1,0 | 0 bis 6 |
| Niedriger Kamm mit Fernsicht | T_Crystal | 36 | 0,15–0,3 | −4 bis 2 |
| Kristallwand | T_Crystal | 41 | 1,0–1,5 | 2 bis 12 |
| Kristallwand | T_FacetRock | 82 | 1,2–2,2 | 0 bis 8 |
| Kristallwand | T_Crystal | 164 | 0,2–0,4 | −5 bis 2 |

Pilzstiele 214, 204, 250, Hüte türkis, Punkte weiß. Nur Hüte ab Skala 1,2 sind Neon, die anderen matt, sonst wird die Leuchtfläche zu groß.

| Teil | Anzahl | Parts je Stück | Parts | Dreiecke |
|---|---|---|---|---|
| T_Crystal | 349 | 1 | 349 | 20,9 k |
| T_FacetRock | 104 | 1 | 104 | 10,4 k |
| T_GlowMushroom | 37 | 5 | 185 | 78,4 k |
| T_PathLamp | 8 | 2 | 16 | 5 k |
| Rocket | 1 | 30 | 30 | 8,5 k |
| LandingPad | 1 | 22 | 22 | 3,4 k |
| Kiosk mit Pip | 1 | 39 | 39 | 12,5 k |
| IndexBoard | 1 | 14 | 14 | 0,5 k |
| Spot-Marker | 2 | 40 | 80 | 1,8 k |
| Landmark | 1 | 32 | 32 | 2,6 k |
| Spot-Sonderteile, Hideout, Licht-Träger | 1 | 48 | 48 | 3,8 k |
| Backdrop, SkyBodies | 1 | 16 | 16 | 6 k |
| Unsichtbare Wände | 13 | 1 | 13 | 0 |
| Terrain (300 × 300) | – | – | – | ca. 35 k |
| **Summe** |  |  | **948** | **189 k** |

Mit Models, Ordnern, Attachments, Beams und Meshes rund **1530 Instanzen** (Grenze 10.000). Die Dreiecke gelten für den ganzen Ort, im Bild sind davon meist 50 bis 70 % (Grenze 300.000 bis 600.000).

**Lichter: 9.** Pad, Kiosk, Spot A, Spot B, Landmarke, Höhle innen (−78, 9, −8, Range 32, Türkis), Höhlenmund, Pilzgruppe Ost, Pilzgruppe Nordwest. Schatten: höchstens Landmarke.

## 9. Leben und Ton

- 60 Leuchtsporen (206, 178, 255) steigen langsam im ganzen Tal, 40 türkise in der Höhle.
- 6 „Glimmermoths“: je zwei Wedges 0,5, flattern um Pilze und Wegleuchten.
- 4 „Shardlings“: winzige Kristallsplitter Ø 0,6, die über den Boden hüpfen und in Spalten verschwinden.
- **Töne:** tiefer, warmer Raumklang; Herzschlag 70; Glockentöne im Garten 20; Tropfen und Hall in der Höhle 35; leises Kristallklirren an den Wänden 30; Musik: Harfe und weiche Synthflächen, auf den Herzschlag abgestimmt (40 Takte je Minute).

## 10. Wetter und Nacht

- **Aurora (3 Minuten):** Vorhang aus zehn senkrechten `Beam`s nebeneinander, je 34 breit, 130 hoch, `FaceCamera = false`, ohne Textur, `LightEmission 1`, `Transparency` 1 unten, 0,45 im unteren Drittel, 1 oben. Unterkante y 70, in einer S-Kurve von (−150, −260) bis (150, −300), Farben von (110, 255, 200) nach (190, 130, 255). Die unteren Attachments wandern ±8 Studs in 9 s. Das Star Heart wechselt für die Dauer zu Mint, Kristalle mit `SP_Glow` folgen.
- **Nacht (tiefe Phase):** Umgebung eine Stufe dunkler, dafür Kristallkerne, Pilze und Venen 40 % heller, 1.000 Sterne mehr (Ersatzhimmel). Lumi zeigt einen hellen Rand. Der Unterschied zu `day` muss auf den ersten Blick erkennbar sein.

## 11. Prüfbilder und Checkliste

Kameras in lokalen Koordinaten, FOV 70:
1. **Ankunft:** Kamera (0,8, 21,5, 98), Blick auf (0, 16, 0).
2. **Höhlenmund:** Kamera (−42, 7, 12), Blick auf (−80, 5, −10).
3. **Übersicht:** Kamera (0, 125, 165), Blick auf (0, 0, −10).

- [ ] Sieht man in Bild 1 das ganze Star Heart, Ring A und das Leuchten der Höhle?
- [ ] Verdeckt die Kante des Sims keine Fangstelle?
- [ ] Laufzeit Spawn bis Garten und bis Höhle je höchstens 12 s, beide bis Kiosk höchstens 15 s?
- [ ] Sind Boden, Weg und Spieler im dunkelsten Zustand am Handy klar erkennbar?
- [ ] Nehmen Leuchtflächen höchstens ein Sechstel von Bild 1 ein?
- [ ] Passt ein Giant-Alien (12 Studs) unter die Höhlendecke, ohne Kristalle zu berühren?
- [ ] Springt die Kamera in der Höhle nicht und zeigt sie den AlienAnchor frei?
- [ ] Sieht die Höhle von außen wie Fels aus, nicht wie eine Dose?
- [ ] Ist nichts außer der Landmarke höher als 37 Studs?
- [ ] Höchstens 9 Lichter, alles verankert, keine Kollision an kleinen Kristallen?
