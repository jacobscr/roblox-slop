# Welt: gemeinsame Regeln und Bausteine

Stand 31.12.2026. Bauplan, noch nichts davon in Studio gebaut oder getestet. Gilt für alle vier Landeplätze:
[pompom_meadow](pompom_meadow.md), [pompom_dunes](pompom_dunes.md), [glimmer_hollow](glimmer_hollow.md), [glimmer_lake](glimmer_lake.md).

Die Lagepläne sind durchgerechnet (Höhen, Wege, Abstände, Bildausschnitt der ersten Ansicht). Dreieckszahlen sind Schätzungen, siehe Abschnitt 10.

## 1. Maßstab und Koordinaten

| Größe | Wert |
|---|---|
| Spielerfigur | 5 Studs hoch, Augenhöhe rund 4,5 |
| Lauftempo | 16 Studs/s |
| Begehbare Fläche | Vieleck, etwa 220 × 220 Studs |
| Hauptweg | 20 Studs frei von Hindernissen, davon 10 bis 14 farbig |
| Nebenweg | 12 Studs frei, davon 5 bis 8 farbig |
| Durchgang, Tor | mindestens 14 breit, 12 hoch |
| Stufe ohne Rampe | höchstens 1 Stud |
| Rampe | höchstens 20° (Ausnahme: kurze Beckenränder) |
| Sitzhöhe | 1,8 Studs |

- **Lokale Koordinaten:** Alle Werte sind relativ zum Ursprung des Ortes (`TECHNIK.md`, Abschnitt 7). Welt = Ursprung + lokal.
- **Norden ist −Z**, Osten ist +X. Der Spieler schaut am Spawn ungefähr nach Norden zur Landmarke.
- **Pivot** jedes Modells: Mitte unten. **Vorderseite: −Z.** Yaw θ heißt `CFrame.new(pos) * CFrame.Angles(0, math.rad(θ), 0)`.
- **Zylinder** liegen in Roblox auf der X-Achse. Stehender Zylinder „Ø d, Höhe h“: `Size = (h, d, d)`, zusätzlich `CFrame.Angles(0, 0, math.rad(90))`. Scheibe nach vorn (Fenster): `CFrame.Angles(0, math.rad(90), 0)`.
- **Ei** heißt: Block-Part mit `SpecialMesh`, `MeshType = Sphere`. Nur so gibt es ungleiche Achsen. Kollision bleibt ein Block, deshalb bei jedem Ei `CanCollide = false`.
- **Höhe:** Nach dem Terrain jedes Modell per Raycast auf den Boden setzen (nur Terrain und Teile mit Tag `SP_Ground` treffen). Die y-Werte der Tabellen dienen als Kontrolle. Abweichung über 1 Stud: Terrain prüfen.

## 2. Stil

**Formensprache:** rund, dick, wenige Details. Ecken nur bei Kristall und Eis. Keine dünnen Stäbe unter 0,3 Studs.
Jeder Ort bekommt genau eine Leitform: Meadow = Kugel, Dunes = Ring und Scheibenstapel, Hollow = Spitze, Lake = Bogen.

**Farbe:** 60 % Boden und Rand, 30 % Pflanzen und Felsen, 10 % Akzent.

**Gold ist die Farbe für „kannst du benutzen“.** `RGB 255, 214, 90`, überall gleich: Fangring, Schildknopf, Kiosktheke, Buchzeichen.
Gold kommt sonst nirgends vor, auch nicht als Deko, Blume oder Fenster. Dunkler Partner für Kontrast: `RGB 74, 62, 112`.

**Roter Faden:** Jede Landmarke wirkt lebendig, weil sie eine langsame Bewegung und einen Ton hat.
Der Baum atmet, der Ring summt, der Kristall schlägt wie ein Herz, der Komet schnarcht Schnee.

**Leuchtflächen:** höchstens ein Sechstel des Bildes, Neon nur für Teile unter 4 Studs, für Kristallkerne und für die im Bauplan genannten Stellen.

**So wirkt ein Ort gestaltet:**
1. Ein Blick am Spawn genügt für: Ziel, Weg, Landmarke.
2. Deko steht in Gruppen aus groß, mittel, klein. Zwischen den Gruppen ist bewusst nichts.
3. Der Rand ist dicht, die Mitte frei (mindestens 35 Studs Radius ohne Hindernis).
4. Zwei bis drei Materialien je Ort. Der Boden hat Textur, Gegenstände sind glatt.
5. Etwas bewegt sich immer, aber langsam.
6. Der Rand hat einen Grund: Abbruch, Hang, Fels, Packeis.

**Vermeiden:** gleichmäßig verstreute Deko; gleiche Größen nebeneinander; schwebende oder halb versunkene Teile; Türen, die nicht aufgehen;
Neon als Grundfarbe; graue Baseplate am Horizont; sichtbare Kanten der Welt; mehr als eine Landmarke; schwarze Nacht.

## 3. Terrain

Alle vier Orte nutzen Roblox Terrain für Boden und Hänge und Parts für alles andere. Kein Terrain-Wasser: Wasserflächen sind Parts,
weil die Wasserfarbe global gilt und flache Becken dann nie die Schwimm-Animation auslösen.

**Terrainfarben gelten für den ganzen Place.** Darum gehört jedes Material genau einem Ort. Nie woanders verwenden, auch nicht für Parts:

| Ort | Boden | Weg | Hang, Fels |
|---|---|---|---|
| pompom_meadow | `LeafyGrass` 110, 214, 190 | `Ground` 248, 220, 184 | `Limestone` 204, 176, 220 |
| pompom_dunes | `Sand` 247, 178, 198 | `Salt` 255, 228, 214 | `Sandstone` 224, 134, 164 |
| glimmer_hollow | `Slate` 78, 66, 128 | `Pavement` 134, 118, 196 | `Basalt` 58, 47, 102 |
| glimmer_lake | `Snow` 234, 243, 252 | `Concrete` 196, 216, 236 | `Glacier` 142, 210, 208 |

Setzen mit `Terrain:SetMaterialColor`. Pack-Materialien als `MaterialVariant` je Basismaterial; dann die Terrainfarbe auf 255, 255, 255 setzen und
prüfen, ob die Textur nicht doppelt gefärbt wird. `Grass` bleibt unbenutzt, damit keine Grashalm-Dekoration Leistung kostet.

**Höhenfunktion** für alle Orte. Die Formen je Ort stehen dort in der Tabelle „Terrain“ und werden der Reihe nach angewendet:

```lua
local function ss(a, b, x) x = math.clamp((x-a)/(b-a), 0, 1) return x*x*(3-2*x) end
local function lerp(a, b, t) return a + (b-a)*t end
-- mound {cx, cz, rx, rz, H}
h += H * (1 - ss(0, 1, math.sqrt(((x-cx)/rx)^2 + ((z-cz)/rz)^2)))
-- plateau {cx, cz, rx, rz, top, edge}: innen flach auf top, weicher Rand
local d = math.sqrt(((x-cx)/rx)^2 + ((z-cz)/rz)^2)
h = lerp(h, top, 1 - ss(0, edge, (d-1) * math.min(rx, rz)))
-- ramp {x1, z1, y1, x2, z2, y2, width}: t = Lage entlang 0..1 (nur dort), s = seitlicher Abstand
h = lerp(h, lerp(y1, y2, t), 1 - ss(width/2, width/2 + 4, s))
-- Rand, zuletzt: d = Abstand nach außen vom Vieleck (innen 0), dist_i = Abstand zu Randstück i
local top = sum(Top_i / (dist_i+2)^4) / sum(1 / (dist_i+2)^4)
h += top * ss(0, 20, d) + math.noise(x/22, z/22, seed) * 4 * ss(6, 16, d)
h = lerp(h, discY - 4, ss(26, 46, d))   -- Gelände taucht unter den Kulissenboden
```

- Schreiben mit `WriteVoxels`, Auflösung 4, Bereich x und z von −160 bis 160, y von `discY − 8` bis 48. In Streifen mit `task.wait()` dazwischen.
- Belegung je Voxel `clamp((h − yUnten)/4, 0, 1)`, sonst entstehen Stufen.
- Hangmaterial, wo die Steigung über 0,9 liegt. Wegmaterial, wo der Abstand zur Weglinie kleiner als halbe Breite ist, Rand mit `math.noise` um ±1,5 Studs aufgebrochen.
- Im begehbaren Bereich **kein** Zufallsrauschen. Die Tabellenhöhen gelten sonst nicht mehr.

## 4. Rand-Kit

Reihenfolge von innen nach außen: Randdeko, unsichtbare Wand, Hang oder Abbruch, Kulissenboden.

- **Unsichtbare Wand:** je Randstück ein Part, `Size = (2, 90, Länge + 2)`, Mitte und Yaw stehen in der Ortstabelle. `Transparency = 1`, `CanCollide = true`, `CanQuery = false`, `CanTouch = false`, `CastShadow = false`, Name `BorderWall_<Nr>`.
- **Randdeko:** je 14 Studs Randlänge ein großes Teil, zwei mittlere, vier kleine. Mengen, Größen und Abstände stehen je Ort. Großes Teil zuerst, die anderen im Umkreis von 6 Studs darum, damit Gruppen entstehen.
- **Abbruchkanten** bekommen nur Deko bis 4 Studs Höhe, damit die Fernsicht frei bleibt. Der Spieler muss sehen, warum es nicht weitergeht.
- Hinter der Wand haben alle Deko-Teile `CanCollide = false`.

## 5. Kulissen-Kit

So entsteht der Eindruck eines großen Planeten, von nah nach fern:

| Ebene | Entfernung | Bau |
|---|---|---|
| Rand | 110 bis 155 | Terrain und Randdeko |
| Kulissenboden | bis 900 | ein stehender Zylinder Ø 1.800, Höhe 4, Oberkante auf `discY`, in Bodenfarbe mit 30 % Dunstfarbe. Der Rand verschwindet im Dunst, der Horizont ist gerade |
| Silhouetten | 300 bis 600 | je Ort 6 bis 8 riesige Kugeln, Tafelberge oder Kristalle, zu zwei Dritteln im Boden. Höchstens 60 % der Winkelhöhe der Landmarke |
| Himmelskörper | rund 820 | unbeleuchtet wirkende Kugeln, siehe unten |
| Himmel | – | `Sky` und `Atmosphere` aus dem Licht-Preset |

- **Farbregel:** Je weiter weg, desto näher an der Dunstfarbe: 300 Studs 30 % gemischt, 450 Studs 50 %, 600 Studs 65 %.
- **Ringplanet „Mama Pompom“:** Kugel (255, 176, 190), dazu zwei Bänder als Zylinder Ø 1,004-fach, Höhe 0,08-fach (255, 206, 196), Ring als flacher Zylinder Ø 1,9-fach, Höhe 2, `Transparency 0,35`, (255, 232, 200). Planet und Ring gemeinsam 22° um Z gekippt. Auf beiden Pompom-Plätzen derselbe Planet, so gehören sie zusammen. Durchmesser Ø meint immer die Kugel in der Ortstabelle.
- **„Lumi“** (Hollow): Kugel (126, 112, 214) mit fünf flachen Krater-Eiern (104, 90, 190). **„Pim und Pam“** (Lake): zwei Kugeln (214, 240, 236) und (196, 206, 246).
- Material `SmoothPlastic`, `CastShadow = false`, alles ohne Kollision, Touch und Query.
- **Zu testen:** Dunst kann ferne Körper ganz verschlucken. Dann Entfernung und Durchmesser mit demselben Faktor verkleinern (zum Beispiel ×0,6), die Größe im Bild bleibt gleich. Hilft das nicht, Material `Neon` mit um 40 % dunklerer Farbe.
- `Backdrop` wird als Model mit `ModelStreamingMode = Persistent` angelegt, sonst fehlt der Horizont. Der LightingController blendet auf dem Client die Kulissen der anderen drei Orte aus (Tag `SP_Backdrop`).

## 6. Bausteine aus Studio-Teilen

Alle Positionen relativ zum Pivot. „Deko“ heißt `CanCollide`, `CanTouch`, `CanQuery` alle aus. Alles ist verankert. Material `SmoothPlastic`, wenn nichts anderes dabeisteht.
`Schatten` nur bei Teilen ab 3 Studs. Vorlagen einmal bauen, in `ServerStorage.StarPalsTemplates` ablegen und klonen.

### 6.1 Rocket (13,9 Studs hoch, 19 Teile auf Stufe 0)

| Teil | Form | Größe | Position | Farbe |
|---|---|---|---|---|
| Body | Ei | 6,4 × 9,6 × 6,4 | 0, 7,4, 0 | 255, 246, 232 |
| Belt | Zylinder stehend | Ø 6,3, h 0,6 | 0, 6, 0 | Tierfarbe |
| Nose | Ei | 4,6 × 3,6 × 4,6 | 0, 11,2, 0 | Tierfarbe |
| AntennaRod / AntennaBall | Zylinder / Kugel | Ø 0,3, h 0,8 / Ø 0,8 | 0, 13,2, 0 / 0, 13,6, 0 | 74, 62, 112 / Tierfarbe hell |
| WindowFrame | Scheibe nach vorn | Ø 2,8, 0,6 dick | 0, 8, −3,0 | 74, 62, 112 |
| WindowGlass | Scheibe nach vorn | Ø 2,1, 0,7 dick | 0, 8, −3,05 | 150, 228, 255 |
| WindowGlint | Ei | 0,5 × 0,8 × 0,1 | 0,5, 8,4, −3,45 | 255, 255, 255 |
| Cheek ×2 | Ei | 0,9 × 0,6 × 0,4 | ±1,9, 6,7, −2,55 | 255, 170, 180 |
| Nozzle | Zylinder stehend | Ø 2,8, h 1,4 | 0, 2,1, 0 | 74, 62, 112 |
| Fin ×3 | Ei | 0,9 × 4,4 × 2,8 | Radius 3,2, y 3,4, bei 90°, 180°, 270° (vorn bleibt frei), 18° nach außen gekippt | Tierfarbe |
| Foot ×3 | Kugel | Ø 1,4 | Radius 4,1, y 0,7, gleiche Winkel | 255, 246, 232 |
| Hitbox | Block, unsichtbar, `CanCollide` | 6 × 12 × 6 | 0, 6, 0 | – |
| PromptPart | Block, unsichtbar | 1 × 1 × 1 | 0, 4, −5 | ProximityPrompt „Star Map“, Reichweite 12, ohne Sichtlinienprüfung |

| Raketenstufe | Tierfarbe | Zusatz |
|---|---|---|
| 0 „Pebble“ | Koralle 255, 138, 128 | keiner |
| 1 „Bubble“ | Mint 122, 226, 196 | 2 Seitenkapseln (Eier 1,8 × 4 × 1,8 bei ±3,6, 5, 0,6) |
| 2 „Comet“ | Himmelblau 120, 176, 255 | wie 1, dazu Kragen Ø 5,8, h 0,7 bei y 9,6 (weiß) und ein zweites Heckrohr Ø 1,6, h 1 bei 0, 1,2, 1,4 |
| 3 „Aurora“ | Violett 176, 130, 255 | wie 2, dazu Heckring aus 6 Kugeln Ø 0,9 (Neon 150, 255, 225) bei Radius 2, y 1,4 und Spitze Neon |

Auf dem Landeplatz steht für jeden Spieler lokal seine eigene Stufe. Der Server stellt nur Hitbox und Prompt. Startsequenz: 0,4 s zusammendrücken (Höhe ×0,9), dann 2 s nach oben mit Partikeln.

### 6.2 LandingPad (22 Teile, Ø 28)

Rand Zylinder Ø 28, h 0,6 (74, 62, 112), Pack `scifi_panels_navy_003`, Ersatz `SmoothPlastic`. Deck Zylinder Ø 25, h 1,0 (236, 234, 246), Pack `scifi_panels_white_000`, Ersatz `Metal`.
Innenscheibe Ø 11, Oberkante 1,04 (Planetenfarbe). Stern in der Mitte: zwei Blöcke 7 × 0,1 × 1,4, um 90° gekreuzt, Oberkante 1,1, weiß.
Acht Randmarken 2,6 × 0,1 × 0,9 bei Radius 10,8, alle 45°, weiß. Vier Poller bei Radius 13 und 45°, 135°, 225°, 315°: Zylinder Ø 0,9, h 2,2 plus Kugel Ø 1,3 (Neon, Planetenfarbe hell).
Rampe zum Weg: Wedge 8 × 1 × 3. Ein PointLight in der Mitte, y 5, Range 24, Brightness 0,8. Planetenfarbe: Pompom 255, 150, 170, Glimmer 140, 120, 235.

### 6.3 Kiosk mit Pip (39 Teile, 14 breit)

| Teil | Form | Größe | Position | Farbe |
|---|---|---|---|---|
| Floor | Zylinder stehend | Ø 14, h 0,6 | 0, 0,3, 0 | 74, 62, 112 |
| Counter | Block | 9 × 3,2 × 2 | 0, 2,2, −3,2 | 255, 246, 232 |
| CounterTop | Block | 10 × 0,5 × 2,8 | 0, 4,05, −3,2 | Gold 255, 214, 90 |
| BackWall | Block | 9 × 7 × 1 | 0, 4,1, 3,2 | 255, 170, 180 |
| Post ×2 | Zylinder stehend | Ø 0,8, h 8 | ±4,6, 4,6, −2,4 | 255, 246, 232 |
| RoofDisc | Zylinder stehend | Ø 12,4, h 0,6 | 0, 8,6, 0 | 255, 246, 232 |
| Roof | Ei | 13 × 5 × 12 | 0, 9,4, 0 | 255, 138, 158 |
| RoofDot ×5 | Ei | 2 × 0,5 × 2 | auf der Dachfläche: einer oben, vier bei Radius 3,6 | 255, 250, 244 |
| Antenna | Zylinder + Kugel | Ø 0,3, h 1 / Ø 0,8 | 0, 12,2, 0 / 0, 12,5, 0 | 74, 62, 112 / Mint |
| Shelf, Jar ×4 | Block, Kugeln | 7 × 0,3 × 1,2, Ø 1,2 | 0, 4,6, 2,2; x −2,4 / −0,8 / 0,8 / 2,4, y 5,4 | Bonbonfarben, kein Gold |
| SignPlate | Block mit SurfaceGui „SHOP“ | 6 × 1,8 × 0,4 | 0, 7,4, −4,4 | 74, 62, 112, Schrift weiß |
| PromptPart ×2 | unsichtbar | 1 × 1 × 1 | −2, 4, −5 / 2, 4, −5 | Prompts „Sell“ und „Upgrade“, Reichweite 12 |

Kollision nur bei Floor, Counter, BackWall. Ein PointLight unter dem Dach (0, 7,5, −1), Range 20, warm 255, 220, 190.

**Pip** schwebt rechts vor der Theke (3,8, 0, −6,4), 7,6 Studs bis zur Antenne, niemals hinter der Theke:

| Teil | Form | Größe | Position | Farbe |
|---|---|---|---|---|
| Body | Ei | 2,6 × 2,4 × 2,2 | 0, 2,6, 0 | 255, 250, 244 |
| Head | Ei | 3,4 × 2,8 × 2,8 | 0, 4,9, 0 | 255, 250, 244 |
| Screen | Ei | 2,6 × 1,8 × 0,6 | 0, 4,9, −1,2 | 46, 38, 84 |
| Eye ×2 | Ei, Neon | 0,45 × 0,7 × 0,2 | ±0,6, 5, −1,5 | 150, 255, 235 |
| Smile, Cheek ×2 | Block, Eier | 0,5 × 0,12 × 0,1; 0,4 × 0,25 × 0,1 | 0, 4,45, −1,48; ±1, 4,6, −1,4 | wie Eye; 255, 150, 170 |
| Ear ×2 | Scheibe seitlich | Ø 1, 0,5 dick | ±1,75, 4,9, 0 | Gold |
| AntennaRod, AntennaBall | Zylinder, Kugel | Ø 0,3, h 1; Ø 0,6 | 0, 6,7, 0; 0, 7,3, 0 | 74, 62, 112; Gold, Neon |
| Arm ×2 | Ei | 0,6 × 1,4 × 0,6 | ±1,6, 2,7, −0,2, 20° abgespreizt | 214, 208, 240 |
| BellyLight | Ei | 0,7 × 0,7 × 0,2 | 0, 2,7, −1,05 | Mint |
| HoverRing | Zylinder stehend | Ø 1,8, h 0,2 | 0, 1,1, 0 | Neon Mint, `Transparency 0,4` |

Bewegung (Client): Schweben ±0,3 Studs in 2,4 s, Blinzeln alle 3 bis 5 s, dreht den Kopf zum nächsten Spieler unter 20 Studs. Als Führer im Tutorial fliegt eine lokale Kopie voraus.

### 6.4 IndexBoard (14 Teile, 9,5 hoch)

Riesiges aufgeschlagenes Buch. Sockel Zylinder Ø 6, h 0,6 (74, 62, 112). Zwei Pfosten Ø 0,8, h 3, x ±1,6. Um 12° nach hinten geneigt:
zwei Deckel 5,8 × 6,8 × 0,5 bei ±2,8, 6, 0,2 (176, 130, 255), Yaw ±10° nach innen; zwei Seiten 5,2 × 6,2 × 0,5 davor bei z −0,15 (255, 250, 240) mit `SurfaceGui`
(links Bild der Aliens dieses Ortes als Schatten, rechts „3 / 10“); Rücken Zylinder Ø 0,9, h 6,8. Vier Buchecken 0,9 × 0,9 × 0,7 (255, 250, 240). Lesezeichen 0,9 × 3 × 0,2 in Gold rechts unten. Unsichtbarer PromptPart 0, 3, −3 „Alien Book“.

### 6.5 Fangstellen-Marker

Muss aus 100 Studs ohne Text sagen: „Hier passiert etwas.“ Vier Signale in Stufen:

| Entfernung | Signal | Bau |
|---|---|---|
| 160 bis 60 | **Lichtsäule und Symbol** | `Beam` senkrecht zwischen zwei Attachments (y 0 und y 24), Breite 6, `FaceCamera`, `LightEmission 1`, `LightInfluence 0`, Farbe Gold, `Transparency` 0,55 unten bis 1 oben. Keine Textur nötig. Darüber `BillboardGui` 40 × 40 px in y 13: goldener Kreis mit weißem Stern, `MaxDistance 170`, unter 25 Studs ausgeblendet |
| 60 bis 15 | **Ring und Schild** | siehe unten, dazu Ortsname im Billboard ab 60 Studs |
| unter 15 | **Habitat bewegt sich** | Blätter wackeln, Blasen steigen, je nach Ort |
| im Ring | **Antwort** | Ring wird heller und dreht sich langsam, Lichtsäule blendet aus, damit das Alien frei steht, Fangknopf erscheint |

- **Zone:** unsichtbarer Zylinder, Radius laut Ort, h 16, Attribut `SpotId`, `CanCollide` und `CanTouch` aus. Mitte 6 über dem Boden der Fangstelle.
- **Ring:** `N = round(2π r / 4)` Striche, je Block 2,4 × 0,3 × 0,7, Gold, Neon, tangential gedreht, einzeln per Raycast 0,1 über dem Boden. r 14: 22, r 16: 25, r 22: 35, r 24: 38. Drehen nur optisch: Helligkeit läuft um, Teile bleiben stehen.
- **Schild** (Position je Ort, 28° neben dem Ankunftsweg): Fuß Ø 2, h 0,5; Pfosten Ø 0,8, h 5; Rahmen 7,4 × 4 × 0,4 (74, 62, 112) in y 6; Tafel 6,8 × 3,4 × 0,5 (255, 250, 240) mit Ortsname, Schrift 74, 62, 112; Dachkugel Ø 1. Darunter ein dicker runder **Odds-Knopf**, Scheibe nach vorn Ø 2,2 in Gold mit dunklem Ring Ø 2,6, y 3, Aufschrift „%“. ProximityPrompt „Odds“, Reichweite 8.
- **AlienAnchor:** unsichtbarer Part 1 × 1 × 1 in der Mitte, Vorderseite zum Ankunftsweg. Freihalten: Radius 6 rundum, 12 nach oben (Reserve, falls Giant wirklich dreifache Größe bedeutet).
- **Licht:** ein PointLight in y 4, Range 18, Brightness 1, Gold.
- Mehrere Spieler sehen je ihr eigenes Alien am Anker. Aliens anderer Spieler zeigt der Client um 6 Studs zu deren Seite versetzt und halb durchsichtig (Vorschlag).

### 6.6 Hideout

Je Ort ein stiller Platz für zwei Freunde: zwei `Seat`-Parts nebeneinander mit schöner Aussicht. Kein Gold, kein Prompt. Belohnung ist der Blick.

## 7. Deko-Vorlagen

Maße bei Skalierung 1. Die Farbe setzt der Ort.

| Vorlage | Bau | Höhe | Teile | Kollision |
|---|---|---|---|---|
| T_PompomTree | Stamm Ø 1,4, h 6; Kugeln Ø 7 (0, 9, 0), Ø 5 (2,6, 7,6, 0,5), Ø 4,4 (−2,4, 8, −0,6) | 12,5 | 4 | nur Stamm |
| T_PuffBush | Kugeln Ø 4 (0, 1,2, 0), Ø 3 (1,9, 0,8, 0,6), Ø 2,6 (−1,6, 0,7, −0,5) | 3,2 | 3 | aus |
| T_LoopFlower | Stiel Ø 0,3, h 2,6; fünf Scheiben Ø 1,2, 0,3 dick, Radius 0,8 in y 2,7; Mittelkugel Ø 0,9 | 3,1 | 7 | aus |
| T_GrassTuft | drei Wedges 0,3 × 1,6 × 0,7, um 60° versetzt, 12° nach außen | 1,6 | 3 | aus |
| T_RoundRock | Kugel Ø 5, Mitte y 0,6 | 3,1 | 1 | an |
| T_FacetRock | Union (Schnittmenge) aus vier verdrehten Blöcken um 6 × 4,5 × 5, Verfahren wie in `laternenpass/LP_Kit.luau`, drei Varianten | 4,5 | 1 | Hull |
| T_Crystal | Union: zwei Blöcke 3 × 9 × 3, um 45° gedreht, darauf Pyramiden aus je vier CornerWedges, h 3 | 12 | 1 | Box, unter 2 Studs aus |
| T_GlowMushroom | Stiel Ø 0,8, h 2,6; Hut-Ei 3,4 × 1,8 × 3,4 in y 2,9; drei Punktkugeln Ø 0,5 | 3,8 | 5 | aus, ab Skala 1,5 Stiel an |
| T_PancakeRock | vier Zylinder: Ø 10 h 3, Ø 8,4 h 2,4, Ø 9 h 2,6, Ø 6,6 h 2,2, je bis 0,6 versetzt, zwei Farben im Wechsel | 10,2 | 4 | an |
| T_PalmPuff | drei Stammzylinder Ø 1,4 → 1,0, je h 3,6, je 6° mehr geneigt; Kronenkugel Ø 3; sechs Blatt-Eier 1,4 × 0,8 × 6, 25° hängend | 13 | 10 | nur Stamm |
| T_PuffCactus | Ei 3 × 5 × 3 (Mitte y 2,3); zwei Armkugeln Ø 1,6 (±1,8, 2,8, 0); Blüte Ø 1 oben | 4,8 | 4 | aus |
| T_Reed | Stiel Ø 0,3, h 4; Kolben-Ei 0,6 × 1,6 × 0,6 | 4,6 | 2 | aus |
| T_SnowPine | Stamm Ø 1,4, h 2; Eier 8 × 4,4 × 8 (y 3,2), 6 × 4 × 6 (y 5,9), 3,8 × 3,6 × 3,8 (y 8,3) | 10,1 | 4 | nur Stamm |
| T_SnowPile | Ei 8 × 4 × 6, halb im Boden | 2 | 1 | aus |
| T_PathLamp | Pfosten Ø 0,4, h 5; Kugel Ø 2, Neon in Ortsfarbe, nie Gold | 6 | 2 | aus |

**Streuregel:** `Random.new(Seed des Ortes)`, Punkt im Gruppenradius würfeln, verwerfen, wenn er näher liegt als: 2 Studs an einem Fangring (außer Gruppen dieser Fangstelle), 6 an AlienAnchor, 3 an Pad, Kiosk, Buch oder Schild, 1 am Farbband eines Weges, 60 % der Vorlagenbreite an einem gleich großen Nachbarn. Yaw zufällig, Neigung höchstens 6° (Kristalle 20°).
**Seeds:** meadow 11, dunes 22, hollow 33, lake 44.
**Wegleuchten:** entlang des Hauptwegs alle 26 Studs, abwechselnd links und rechts, 2,5 Studs neben dem Farbband. Der Rest an die Wege zu Spot B. Sie haben **kein** PointLight.

## 8. Leben

Alles nur auf dem Client, nur am aktuellen Ort, Teile aus einem Vorrat (Pool). Bei Grafikstufe 1 bis 3 halbiert.

| Baustein | Bau | Menge |
|---|---|---|
| Schwebende Blasen | Kugel Ø 0,8 bis 2,4, `Transparency 0,55`, `Reflectance 0,1`, steigt 1,5 Studs/s, seitlich Sinus, platzt bei Berührung mit Ton | 8 |
| Glühwürmchen | ein ParticleEmitter an unsichtbarem Part 40 × 8 × 40, `LightEmission 1`, Größe 0,25, Lebenszeit 5 s, Rate 8 | 40 lebend |
| Sporen, Sandkörner, Schnee | wie oben, eigene Farbe und Richtung | 60 bis 120 lebend |
| Wackelpflanzen | höchstens 40 Pflanzen im Umkreis von 60 Studs, 3° Schwung, 2 bis 3 s; innerhalb 4 Studs vom Spieler einmal 12° | 40 |
| Deko-Tierchen | 1 bis 3 Teile, höchstens 0,8 Studs groß, **ohne Gesicht**, damit niemand sie fangen will. Weichen Spielern aus | 4 bis 8 |

Obergrenze: 250 lebende Partikel je Ort im Normalzustand, 450 im Wetter-Event. Partikel nutzen die Standardtextur von Roblox oder Pack `VFX/Textures/glow_soft`.
Töne als `AudioPlayer`, `AudioEmitter` und `Wire`. Asset-IDs stehen hier bewusst nicht: im Creator Store suchen, anhören, dann eintragen.

## 9. Licht: gemeinsame Regeln

- Jeder Ort hat drei Zustände: `day`, `night`, `event`. Überblenden in 6 s, bei Reisen sofort. Nur der LightingController ändert Lighting.
- `GlobalShadows = true`, `EnvironmentDiffuseScale 0,6`, `EnvironmentSpecularScale 0,3`, `ExposureCompensation 0`, `ShadowSoftness 0,4`. `PrioritizeLightingQuality` aus.
- **Sonnenrichtung:** Licht kommt von hinten links über die Schulter des Spielers, dann sind Landmarke und Schilder hell. Ziel für `Lighting:GetSunDirection()`: x −0,5, y 0,6, z +0,6 (je ±0,25). Uhrzeit der Tabelle setzen, dann `GeographicLatitude` anpassen und die Uhrzeit erst danach verändern.
- **Glimmer-Orte:** Mit den Pack-Nachthimmeln testen, ob `ClockTime 15` bei gleicher Brightness besseres Streiflicht gibt als der schwache Mond bei `ClockTime 0`. Mit dem Standardhimmel geht nur 0, sonst fehlen die Sterne.
- Ohne eigene Himmelsbilder: `Sky` mit Standardhimmel, `SunAngularSize 14`, `MoonAngularSize 0`, `StarCount` laut Ort. Den Farbton liefern Atmosphere und ColorCorrection.
- Bloom, SunRays und Schatten fehlen auf schwachen Handys. Darum jeden Ort zusätzlich auf Grafikstufe 1 ansehen.
- Kamera nach der Landung: Blick zur Landmarke, Neigung −5° statt der üblichen rund −15°. Sonst schneidet der obere Bildrand die Landmarke an.

## 10. Namen und Budget

```text
Workspace.World.<siteId>            Model/Folder, Attribut SiteId
  Spawn                             SpawnLocation 8×1×8 (nur pompom_meadow Enabled, sonst Part)
  LandingPad / Rocket / Kiosk / IndexBoard / Landmark        je Model, PrimaryPart = Pivot
  Spots/<spotId>                    Model
    Zone                            Attribut SpotId, Radius
    AlienAnchor
    Ring/RingDash_01 ..             Beacon (Attachments + Beam), SpotLight
    SignPost                        OddsButton, Prompt
    Habitat                         Deko dieser Fangstelle
  Geometry
    Paths, Props/<Gruppe>_<Nr>, Border/BorderWall_01 .., Hideout, Water, Floors
  Backdrop                          Persistent; GroundDisc, Silhouette_01 .., SkyBodies
  AmbientZones                      unsichtbare Parts mit Attribut AmbientId
```

- Instanznamen in PascalCase, Nummern zweistellig. IDs in snake_case wie in `KONZEPT.md`: `meadow_flowers`, `meadow_pond`, `dunes_oasis`, `dunes_rocks`, `hollow_garden`, `hollow_cave`, `lake_holes`, `lake_ridge`.
- Tags: `SP_Ground` (Boden aus Parts), `SP_Sway` (Wackelpflanze), `SP_Glow` (Farbe wechselt mit Tag, Nacht, Event), `SP_Backdrop`, `SP_LandmarkMove`.
- Teile mit Pack-Vorbild tragen das Attribut `LF_Asset` mit dem Katalogpfad.
- Pack-Felsen (`Boulder_*`, `Rock_*`) haben fast alle eine grüne Oberseite. Nur `Boulder_12` darf als `T_FacetRock` dienen.
- **Schätzwerte für Dreiecke:** Block 12, Wedge 8, Zylinder 120, Kugel oder Ei 500, Union 60 bis 100. Vor dem Großbau an je einem Teil in Studio messen. Ist die Kugel teurer, zuerst `T_PuffBush`, `T_GlowMushroom` und `T_PuffCactus` verkleinern oder als ein Mesh backen.

## 11. Baureihenfolge

1. Terrain, Kulissenboden, Wände. Rundgang ohne Deko, Zeiten stoppen.
2. Spawn, Pad, Kiosk, Buch, Landmarke, Marker als einfache Blöcke. Drei Prüfbilder.
3. Licht-Preset `day`. Danach erst Farben feinstellen.
4. Landmarke und beide Habitate fertig bauen.
5. Rand, Kulisse, Gruppen, Wegleuchten.
6. `night`, `event`, Bewegung, Ton.
7. Dieselben drei Prüfbilder, Rundgang, Checkliste des Ortes, dann `save_place`.
