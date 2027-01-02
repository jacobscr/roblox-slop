# Pink Dunes, Fassung 3 (`pompom_dunes`)

> **Ersetzt durch [Fassung 4](pompom_dunes_fassung4.md)** (02.01.2027). Von hier gelten nur noch Lage, Höhen, Formen, Wege, Wasser und Höhlen.

Bauplan vom 31.12.2026 nach `KONZEPT.md`, Abschnitt 12 (Gelände Fassung 3, Lebendigkeits-Regel) und 13 (Landen). Alle Zahlen stehen in `world/Dunes3Plan.luau`.
**Nichts davon ist gebaut, nichts lief in Studio.** Gerechnet hat `tools/dunes3_check.py`, die Ausgabe steht in Abschnitt 13. Dreiecke, Preise und Tempo der Spielzeuge sind Schätzungen.
Der kleine Plan [pompom_dunes.md](pompom_dunes.md) bleibt der Kern: Spawn, Landeplatz, Kiosk, Buch, Oase und Wind Rocks liegen an denselben Punkten auf denselben Höhen. Licht, Farben und Material gelten weiter.
Der Kurzplan für die Dünen in [ausbau-andere-orte.md](ausbau-andere-orte.md) ist damit ersetzt. `dunes_song` und fünf Bewohner stammen von dort.
Koordinaten: Studs ab Ortsursprung (3000, 0, 0), x nach Osten, z nach Süden, Norden = −z, y 0 = Dorfplatz.

## 1. Idee in zehn Zeilen

1. Ein Meer aus rosa Zuckersand, kurz vor Sonnenuntergang. Der Wind hat hier alles gebaut.
2. Auf der Wiese **hüpft** man. In den Dünen **gleitet** man: Bretter, Segel, Seile, Aufwind.
3. Im Norden liegt Big Sister, eine Sicheldüne mit 115 Studs Höhe. Sie brummt, wenn man auf ihr surft.
4. Im Osten reißt der Boden auf. In der Schlucht unten fließt ein Bach, oben schaukeln Brücken.
5. Im Nordosten steht eine Stadt aus Kandis auf einem Tafelberg. Aus ihrer Spitze springt die Quelle.
6. Im Westen umarmen sich Riesenkakteen. In ihnen wohnt jemand, und unter ihnen auch.
7. Im Süden liegt ein See wie ein Spiegel. Von oben ist er ein Herz.
8. Darin schwebt bei goldenem Licht eine Insel, die es sonst nicht gibt.
9. Halb im Sand steckt eine Teekanne, so hoch wie ein Haus. Sie dampft noch.
10. In der Mitte summt der Wind Ring, und neun Steine kreisen über ihm. Den sieht man fast überall.

**Postkarte:** Vom Kamm (−70, 115, −233) nach Süden: vorn die Rinne der Surfer, dann das Dorf mit der Oase, links davon der Ring mit seinen Steinen, dahinter das Herz des Sees und die dampfende Kanne.

**Was die Wiese nicht hat:** lange schräge Linien statt runder Hügel, ein Graben quer durch die Karte, eine Spiralstadt, nackte Kämme gegen den Himmel und nur zwei grüne Stellen. Oase und Kaktuswald wirken dadurch wie ein Geschenk.

### Woran wir uns orientieren

- **Fisch-Inseln:** Sunstone hat oben, Höhlen, eine Spalte und einen Schacht mit Loren-Rätsel. Roslit hat Dorf, Teich und Vulkan [1]. Daraus: jeder Ort braucht mehrere Ebenen, und das Rätsel liegt nicht am Weg. Genaue Eingänge nennt die Quelle nicht.
- **Dünen:** Die Windseite steigt sanft, die Rutschseite fällt steil. Trockener Sand rutscht ab etwa 32 bis 34°, und bei manchen Dünen brummt er dabei mit etwa 50 bis 264 Hz [2]. Daraus: Big Sister ist einseitig, und sie brummt nur beim Surfen. Sterndünen werden bis etwa 500 Meter hoch [3], unsere Übertreibung ist also klein.
- **Felstürme:** Aus einem Plateau werden Wände, dann Fenster, dann einzelne Türme. Härtere Schichten stehen vor [4]. Daraus: Die Reihenfolge Wand, Fenster, Turm liest man am Westrand der Schlucht, und jeder Turm hat Wülste.
- **Schluchten:** Enge Spalten bekommen nur mittags Sonne [5]. Daraus: Am Boden ist es kühl und blau, ein Lichtstreifen wandert über die Wand.
- **Salzpfannen:** Sehr flach und nach Regen nur wenige Zentimeter tief unter Wasser [6]. Daraus: der begehbare Spiegelsee, 1 Stud tief.

Quellen: [1] [Stealthy Gaming](https://stealthygaming.com/all-fisch-locations-map-coordinates/), [2] [Scientific American](https://www.scientificamerican.com/article/what-are-quotbooming-sand/), [3] [Wikipedia, Dune](https://en.wikipedia.org/wiki/Dune), [4] [NPS, Hoodoos](https://www.nps.gov/brca/learn/nature/hoodoos.htm?lv=true), [5] [NPS, Wall Street](https://www.nps.gov/brca/learn/nature/wallandnarrows.htm), [6] [LibreTexts, Desert Landforms](https://geo.libretexts.org/Bookshelves/Geology/Book%3A_An_Introduction_to_Geology_(Johnson_Affolter_Inkenbrandt_and_Mosher)/13%3A_Deserts/13.04%3A_Desert_Landforms). Gelesen über Textzusammenfassungen, nicht selbst im Spiel gewesen.

## 2. Lageplan

![Höhenkarte](../bilder/dunes3-hoehen.png)

Höhenkarte aus dem Prüfskript: Linien alle 10 Studs, weiß = Wege, braun = Brücken, türkis = Wasser, blasses Türkis = Landefelder, flieder = schwebende Inseln, rot = Wahrzeichen, gold = sichtbare und violett = versteckte Fangstellen.

```text
        Norden (−Z). 1 Zeichen = 8 Studs breit, 15 Studs tief
z  -292 |############..-----------------nnnnnnnnnnnnnnnnnnnn########################|
z  -277 |#####....-----nnnnnnnnnnnnnnnnnnn^^^^^^^^^^nnnnnnn-------------------.--###|
z  -262 |#.....----nnnnnnn^^^^^^^^^^^^^^^^^^^+++^^^nnnnnn-------++++++nnnn-------###|
z  -247 |#...---nnnnn^^^^^^^^^^^^^^^^^^^++++++^+++^nnnnn-----n+++nnnn+++++nnnnn---##|
z  -232 |#..---nnn^^^^^^^+++++++++++++++^^^^^^^^^^+++nn------+nnnnnnn^^^nn+++nnn---#|
z  -217 |#---nnn^^^^^++++^^^^^^^^^^^^^^^^^^^^^^^nnnn++n-----++nnnn^^^^^^^^^nn+nn---#|
z  -202 |#-nnnn^^^^^++^^^^^^^^^^^^^^^^^^^^^^^nnnnnnnn++-----+n=nnn^^^C^^^^^^nn+nn---|
z  -187 |-nnnn^^^^+++^^^^^^^^^==i^^^^^^^^^^nnnnnnnnnn-++----+n====^^^^^++^^^^++nn---|
z  -172 |nnnn^^^^++^^nn^^nn====^^^^^^^^nnnnnnnnnnnn----+----+nnnnn=^^5^^++++++nnn---|
z  -157 |nnnnnnnn+^nnnnnnnnOnnnnnnnnnnnnnnnnnnnn-----.+-..--+-nnnnnnn^nnnnnnnnn----.|
z  -142 |nnnnnnn++nnnnnnnnnnn-----nnnnnnnnnn-----....++....-+----nnnnnnnnnnnnn---...|
z  -127 |nnnnnnn+nnn-----------3--------------..-oooo+ooo-.-+.----nnnnnnnnnn----....|
z  -112 |nnnnnnn+++---------------B--------ooooooo-.++.-oio++B..--------------......|
z   -97 |---------++++-------..-.....oooooo-........+......-o-...............-nnn...|
z   -82 |------------++++++++++ooooooo...........--++-.....-oo...vv+......---nnPnn..|
z   -67 |------------..-----.oo.................---R---.....-o-.v++v.o--------nn-...|
z   -52 |----------....--P--oo...................-++--.......oo-.=====oooooon---....|
z   -37 |-------........--.oo-....................+........---====++v..-nnnoon-----.|
z   -22 |-----............-o......................+.......--nnnn-.v+++v..nnnoonnn---|
z    -7 |-......----......-o.....................+........--nnnnn...v+++...-n=onnn--|
z    +8 |....--------.....o-.i...............1..++.........-nnnnnnn-...======noonn--|
z   +23 |...---------....-o-...............+....+++++++2++++++nnnnnn====+iv.-nnonn--|
z   +38 |..------=====-+++++++++++++.....++++++++.........-nn-nnnnnnn-.v+vv.nnnonnn-|
z   +53 |.-------H---==+-Bo-.......P....++.K.............--nnnnnnnn-...v+v.-nnnonnn-|
z   +68 |.....-----++-4--..o..........S+..++..............--nnnnn...v+++v..nnnoon---|
z   +83 |.....---+++-----..o..............+..........v.....---nn..v+++v..nnn-oon---.|
z   +98 |.....--++-........ooooo.....oooo+o..........vv.....----.v++v..-nn-ooon---..|
z  +113 |....-++................oooooo....oooo...--...vv....oo======.--oooo+-----...|
z  +128 |...-++...............=....--....---.oooo.....v..oooo..v~+~===oo----++-.....|
z  +143 |...++-------.........=....--............oooooooo....vv~++~v....G....+++....|
z  +158 |.-++---nnn---........=vvvvvvv...............vvvvvvvvvvv+~vvv..........+....|
z  +173 |.-+nnnnnnnnn--..--...=....vvvvvvvvvvvvvvvvvvvvvvvvvvvvv+~vBvvvvvvvv...++...|
z  +188 |--+nn^^++++n-----..............vvvvvvvvvvvvv~~~~~~~~~~~~~~~vvvvvv......+...|
z  +203 |--+-n^^^^^n+n---......+..........vvvvvvvvvv~~~~~~~~~~~~~~~~~~vv........+...|
z  +218 |--++nn^^^n++++++++++++++++++++++++++vvvvvvv~~~~~~~~~~~~~~~~~~vv...6....+..#|
z  +233 |#--+++++++n---..+..---...........vv++++vvvvv~~~~~~~i~~~~~~~vvvv.......++..#|
z  +248 |#..----+----......---...............vv++++vvvv~~~~~~~~~~~vvvvvvv.....++...#|
z  +263 |#....------.....----.............P..vvvvv+++vvvvv~~~~~~vvvvvvvv++++++.....#|
z  +278 |#.........---...--......---...........vvvvvv++vvvv~~~~vvv+++++++vvv.......#|
z  +293 |############...........---..................vvvvvv~~~vvvvvvvvv.v...########|
         x−296                              x0                             x+296
```

Legende: `#` außerhalb; `~` See; `v` unter y −10; `.` bis 14; `-` bis 32; `n` bis 60; `^` darüber; `o` Sugar Loop; `+` andere Wege; `=` Brücke; `i` schwebende Insel; `P` Landefeld; `B` Pip-Bot; `S` Spawn; `K` Kiosk; `1` bis `6` Fangstellen (Abschnitt 7).
Wahrzeichen: `R` Wind Ring, `C` Rock Candy Crown, `O` Dune Organ, `G` Grandpa Noodle, `H` Big Hugs, `T` Tilted Teapot.

| Viertel | Mitte (x, z) | Wahrzeichen | Höhe, Spitze | Bewegung hier | Fangstelle |
|---|---|---|---|---|---|
| **1 Drift Village** | (−30, 25) | The Wind Ring (Hauptlandmarke) | 96, y 110 | schlendern, Drachen | Oasis |
| **2 Rock Candy City** | (190, −190) | Rock Candy Crown | 72, y 156 | Spirale hinauf, Rutsche | Sugar Geode (versteckt) |
| **3 Big Sister Dune** | (−90, −190) | Dune Organ | 74, y 118 | surfen | Singing Bowl |
| **4 Ribbon Canyon** | (190, 25) | Grandpa Noodle | 80, y 92 | Brücken, Aufwind | Wind Rocks |
| **5 Huggy Cactus Woods** | (−220, 95) | Big Hugs | 88, y 115 | federn, klettern | Huggy Ring |
| **6 Mirror Flats** | (100, 220) | Tilted Teapot | 76, y 78 | segeln | Tea Room (versteckt) |

## 3. Relief

Tiefster Boden y −34 (Abfluss im Süden), höchster y 115 (Big Sister): **148 Studs Unterschied**. Etwa 30 % der Fläche ist steiler als 40°, etwa 20 % flacher als 5°. Kein Quadrat von 52 × 52 Studs hat weniger als 4 Studs Relief, außer Dorfplatz und Wasser.

### Höhenprofil je Viertel

| Viertel | tiefster, höchster Boden | Schnitt | Höhen in 10 gleichen Schritten |
|---|---|---|---|
| Drift Village | −16, 24 | West nach Ost bei z 25 | 10 · 6 · 1 · 0 · 4 · −3 · −3 · 0 · 4 · 7 · 8 |
| Rock Candy City | −10, 84 | Nord nach Süd durch die Fälle | 30 · 55 · 57 · 84 · 84 · 84 · 84 · 56 · 41 · 12 · −8 |
| Big Sister Dune | 0, 115 | Nord nach Süd bei x −112 | 26 · 53 · 93 · 113 · 88 · 72 · 56 · 25 · 22 · 21 · 15 |
| Ribbon Canyon | −30, 43 | West nach Ost bei z 20 | 9 · 22 · 42 · 39 · 35 · 7 · −23 · 9 · 37 · 37 · 20 |
| Huggy Cactus Woods | −13, 64 | Nord nach Süd bei x −240 | 19 · 11 · 28 · 27 · 22 · 6 · 26 · 63 · 64 · 38 · 4 |
| Mirror Flats | −34, 20 | West nach Ost bei z 215 | −1 · −12 · −16 · −31 · −31 · −31 · −31 · −30 · 2 · 2 · −3 |

### Formen

3 `swell`, 1 `ridge`, 3 `mound`, 3 `terrace`, 20 `plateau`, 4 `canyon`, 2 `basin`, 13 `road`. Zusammen 49 Einträge, Reihenfolge einhalten. Die Formeln stehen im Kopf von `Dunes3Plan.luau`, dieselben im Prüfskript.

| Neue Art | Was sie kann | Wo |
|---|---|---|
| `swell` | Dünenreihen: lang hinauf, kurz hinunter | Grund des ganzen Orts, Süden, Badlands |
| `ridge` | große Düne mit scharfem Kamm, zwei verschieden breite Seiten | Big Sister |
| `terrace` | Tafelberg mit Stufen und welligem Rand | Kandisstadt, Badlands, Nopal-Terrassen |
| `canyon` | gräbt eine Rinne, auf Wunsch mit Sims auf halber Höhe | Ribbon Canyon, Prickle Gulch, Oasenbach, Abfluss |
| `basin` | Krater mit Rand | Oase, Hof vor dem Root Cellar |
| `road` | ebenes Bett entlang eines Weges | alle Wege, darum sind alle Steigungen bekannt |

**Terrain-Kasten:** x und z −360 bis 360, y −72 bis 132. Wolkenboden y −64. Steilhänge ab Steigung 1,25 bekommen das Felsmaterial, aber **nicht** auf Big Sister: Dort bleibt Sand (eigene Zone, Kit braucht dafür eine Ausnahme).

**Rand:** DuneCrest im Nordwesten, Osten und Süden (Kamm mit Flugsand), SandFall im Norden (Sand rieselt über die Kante ins Wolkenmeer), MesaWall im Osten, CactusWall im Südwesten, CloudSea am Abfluss und im Westen. 19 Seiten, Wände wie auf der Wiese.

### Drei Ebenen übereinander

| Ort | Unten | Mitte | Oben |
|---|---|---|---|
| **Narrows** (210, 12) | Bachbett der Schlucht, y −22 | Hängebrücke High Line, y 33 | Sprinkle Isle, y 72 |
| **Geode** (140, −189) | Gang zur Zuckerdruse, y 32 | zweite Terrasse, y 56 | Ribbon Walk aus Kristall, y 74 |
| **Hum Hall** (−112, −190) | Halle in der Düne, y 29 | Rutschhang, y 75 | Kite Isle, y 118 |
| **Big Hugs** (−229, 48) | Root Cellar, y 2 | Waldboden, y 27 | Schulter des Kaktus, y 58, Hut y 112 |
| **Teapot** (236, 218) | Tea Room, y −26 | Sand um die Kanne, y 2 | Deckel, y 62 |

Dazu ohne Wertung: Noodle Spine über der Schluchtmündung und Branch Walk über dem Kaktuswald.

### Höhlen

| Höhle | Halle: Mitte, Boden, Höhe | Zugänge | Was drin ist |
|---|---|---|---|
| **Echo Cave** | (160, 44), y −4, 14 hoch | von den Wind Rocks (120, 14, 30) und vom Bachbett (203, −24, 47) | jeder Ton kommt dreimal zurück, jedes Mal höher |
| **Sugar Geode** | (185, −172), y 32, 18 hoch | hinter dem zweiten Fall (184, 30, −122), Westtor (111, 31, −190), Windschacht (199, −173) zur Spitze | versteckte Fangstelle, Kristallwände |
| **Hum Hall** | (−112, −200), y 29, 22 hoch | vom Singing Bowl (−112, 23, −142) und Nordfenster (−112, 32, −285) | der Sand rieselt in Fäden, der Raum brummt |
| **Root Cellar** | (−222, 60), y 2, 16 hoch | aus dem Gulch (−197, −7, 118) und vom Kraterhof (−197, 8, −22) | leuchtende Wurzeln, Grandma Prickles Bett |
| **Tea Room** | (235, 218), y −26, 17 hoch | vom Seeufer (184, −31, 212) und Windschacht (246, 224) in die Kanne | versteckte Fangstelle, gedeckter Tisch |

Gänge sind 12 bis 14 breit und 12 bis 14 hoch. Über jeder Halle liegen mindestens 5 Studs Boden. Vor dem Bau die Kamera in einem Probegang testen.

### Bögen und Brücken

- **Bögen:** Caramel Gate (−148, 62) am Rundweg, Heart Window (170, −20) in der Schlucht, Pretzel Arch (−34, 220) und Donut Arch (8, 238) am Südweg, Sugar Door (110, −150) am Aufstieg zur Stadt, Sunset Arch (264, 20) am Ostrand, Summit Keyhole (−24, −249) auf dem Kamm, Noodle Ribs (155, 118) über der Schluchtmündung.
- **Caramel Span** (131, −36) bis (189, −60), 14 breit, Fels, y 32 bis 35. Rundweg und Bahn fahren darüber.
- **Noodle Spine** (186, 124) bis (124, 111), 14 breit, das Rückgrat des Fossils. Auch hier fahren Weg und Bahn.
- **High Line** (179, 22) bis (248, −1), 6 breit, 73 lang, 55 Studs über dem Bach. Sie schaukelt nur sichtbar, die Lauffläche bleibt ruhig.
- **Gulch Hop**, **Branch Walk A und B**, **Ribbon Walk**, **Organ Walk**: 6 breit, mit Geländer.

### Schwebende Inseln

| Insel | Mitte, Radius | Hinkommen | Oben |
|---|---|---|---|
| Kite Isle | (−112, 118, −186), 14 | Aufwind WL-03 | Drachenmast, Seilrutsche ins Dorf |
| Sprinkle Isle | (212, 72, 20), 13 | Aufwind WL-04 aus der Schlucht, Candy Line | Streuselwiese, Tea Line zur Kanne |
| Cocoa Isle | (−140, 66, 14), 12 | Federkaktus BC-01 | Kakaopalme, Hängematte |
| Ringlet Isle | (92, 74, −112), 12 | Aufwind WL-07 am Bahnhof | Fernrohr auf die Ringsteine |
| **Mirage Isle** | (114, 2, 226), 17 | mit dem Segelwagen, **nur bei goldenem Licht** | Goldkapsel PD5, Abbild des Dorfs auf dem Kopf |

Mirage Isle ist immer im Datenmodell, sichtbar und fest nur in den letzten zwei Minuten des Tages und den ersten zwei der Nacht. Vorher flirrt die Luft. Verschwindet sie, sinkt sie 6 Sekunden lang sanft aufs Wasser. Niemand fällt.

## 4. Wasser

Ein System von y 84 bis ins Wolkenmeer bei y −64.

1. **Summit Spring** (180, −180): Quelle auf der Stadt, Radius 9.
2. **Syrup Falls** in drei Stufen bei x 180: 84 → 56, 56 → 30, 30 → −7. Hinter der zweiten Stufe geht es in die Druse.
3. **Ribbon Pool** (179, −84): Fallbecken am Kopf der Schlucht.
4. **Ribbon Stream**: 8 breit, fällt auf rund 330 Studs von y −7 auf −30. Man kann überall hindurchwaten.
5. **Oasis** (−6, 8): eigene Quelle. **Oasis Brook** läuft über den Kraterrand nach Südosten in den See. Straßen queren ihn bei (20, 34) und (73, 140) über ein rundes Rohr mit Steg, sonst wäre der Weg ein Damm.
6. **Gulch Trickle**: Rinnsal aus dem Prickle Gulch, ebenfalls zum See.
7. **Mirror Lake**: Oberkante y −30, rund 12.000 Quadrat-Studs, 1 Stud tief, Herzform. Kein Schwimmen, kein Ertrinken.
8. **Cloud Falls** (111, 300): 16 breit, y −30 bis −64, mit Fernblick.

Farbe: Fälle und Bach türkis mit rosa Schaum, der See fast weiß (214, 226, 246) mit Himmelsverlauf. Echte Spiegelung gibt es dort nicht. Für Kanne, Ring und Insel steht je ein blasses, umgedrehtes Abbild unter der Wasserfläche. **Das muss zuerst als Probe gebaut werden.**

## 5. Die sechs Viertel

Szenen, wilde Aliens und Tiere laufen nur im Client und haben keinen Wert. Alle Szenen folgen der Form von `Config/Scenes`: hingehen, begrüßt werden, mitmachen. „Reagiert auf dich“ sind kleine Dinge zum Berühren.

**Dichte:** Im 20 × 20-Feld stehen mindestens 6 Dinge aus 3 Familien. Das geht nur mit Büschel-Meshes: Ein Büschel zählt als mehrere Pflanzen, kostet aber ein Teil. Je Feld also 2 Büschel plus 1 bis 2 Einzelstücke. Auf den Surfhängen übernehmen Sandrippen, Muschelsplitter und Halme im Abstand von 6 Studs zur Bahn.

### 5.1 Drift Village (y −16 bis 24)

- **Gefühl:** ankommen, Tee trinken, Sonne im Gesicht. Zeltdächer in Creme und Koralle spannen sich von Mast zu Mast.
- **Wahrzeichen The Wind Ring** (40, 14, −66): die Form aus dem kleinen Plan, 2,2-fach vergrößert auf 96 Studs. Das Loch misst rund 62. Der Ringweg führt mitten hindurch. Neun Ringsteine (Ø 6 bis 12) kreisen auf Radius 46 zwischen y 105 und 135, eine Runde in 90 Sekunden. Der Schaft ist geschichtet, innen glatt geschliffen, mit drei Aussichtskerben auf der Rückseite.
- **Schauplätze:** Kiosk Bazaar (−28, 58), sieben Segel in Stufen über dem Kiosk. Lollipop Oasis (−6, 8), Krater mit elf Lollipalmen, 18 bis 30 hoch, Kronen als Spiralscheiben, Südwesten offen. Kite Workshop (−96, 78), Turm aus Bambus und Tuch mit Drachen auf jeder Etage.
- **Requisiten:** Teppiche, Kissen, Teegläser, Krüge, Laternenschnüre, Muschelhaufen, Wasserkrüge, Windräder.
- **Verstecke:** Shade Sail (−64, −30), Sitzplatz mit Blick auf Ring und Oase. Unter dem Kiosk (−14, 92), Kriechraum unter den Teppichen mit Splittern. Ring Toe (66, −84), Nische hinter dem Fuß des Rings mit Kapsel PD1.
- **Bewohner:** Mira Mint, Wick, Kiki Kite. **Fangstelle:** `dunes_oasis`.
- **Spielzeug:** BC-05 über den Weg zur Oase, Ankunft der Seilrutschen Kite Line und Hat Line, Rollkugel TP-01 startet nördlich.

| Szene | Ort | Am Tag | In der Nacht | Requisit |
|---|---|---|---|---|
| `village_teatime` | (−48, 0, 72) | 5 stehen an, vorn freut sich einer (Sandoo, Palmoo) | 4 sitzen zusammen (Pebbo, Fennip) | Teewagen 5 × 6 × 3 |
| `village_oasis_bath` | (2, −5, 0) | 5 baden und tauchen (Palmoo, Sandoo) | 4 schwimmen im Kreis (Melodune, Pebbo) | nichts, Wasser 1,4 tief |
| `village_kite_lesson` | (−110, 10,4, 88) | 5 springen der Reihe nach (Breezlo, Kitelo) | 4 sitzen zusammen (Breezlo, Pebbo) | Drachenständer |
| `village_ring_waltz` | (18, 14, −72) | 6 tanzen im Kreis (Breezlo, Sandoo) | 5 tanzen im Kreis (Pebbo, Duskaboo) | Muschelspiel |
| `village_sandcastle` | (22, 0, 58) | 5 sitzen zusammen (Sandoo, Pebbo) | 5 sitzen zusammen (Sandoo, Boldozy) | Sandburg Ø 8, 5 hoch |
| `village_palm_nap` | (−52, 9,4, 0) | 4 spielen Fangen (Fennip, Sandoo) | 5 schlafen als Haufen (Palmoo, Sandoo) | Hängematte |

**Wilde Aliens:** (−70, 2,8, 20) r 22, 4, `roam`; (−6, −5, 8) r 14, 3, `swim`; (−20, 1,1, −40) r 24, 4, `tag`; (40, 2,1, 86) r 20, 4, `herd`; (−70, 12,6, 124) r 18, 4, `herd`.

**Reagiert auf dich:** ShellChimes (4, 3,6, 44), SqueakyBalloons (−10, 0, 80), FanCactus (−104, 9,9, 20), SandDrum (−34, 3,1, −8), FootprintStage (−12, 10,8, −76), RingEcho (56, 14, −52), LanternString (−8, −2, 124), BouncyTent (28, 8,5, 92), PrismPebbles (84, 1,2, −34), KiteStrings (−84, 2,3, 98).

### 5.2 Rock Candy City (y −10 bis 84)

- **Gefühl:** ein Bienenstock aus Kandis. Häuser sind in die Terrassen gewachsen, Fenster leuchten durch Kristall.
- **Wahrzeichen Rock Candy Crown** (182, 84, −198): sieben sechskantige Kandisstäbe, der höchste 72 Studs, leicht nach außen geneigt, unten ein Kranz aus kleinen. Unten satt pink, oben fast klar. Alle 20 Sekunden läuft ein Schimmer hinauf.
- **Aufbau:** Der Aufstieg Candy Stair windet sich einmal rund um den Berg: y 19 am Bahnhof, y 31 im Westen, y 55 im Norden, y 63 im Osten, y 84 oben. Auf jeder Stufe stehen Häuser nur an der Bergseite, die Talseite bleibt Aussicht.
- **Schauplätze:** Crystal Stairs (128, −146), 14 klingende Stufen als Abkürzung. Syrup Falls (180, −116), drei Fälle übereinander. Gumdrop Terraces (268, −236), Hüpfgarten aus halbrunden Geleekuppeln.
- **Requisiten:** Kristallbüschel in drei Größen, Zuckerwürfel, Bonbongläser als Laternen, runde Türen, Leitern, kleine Loren.
- **Verstecke:** Behind Syrup (196, −122), Nische hinter dem Wasser. Sugar Geode, die Fangstelle selbst. Gumdrop Attic (270, −262), Hohlraum in der größten Kuppel mit PD2. Ribbon Deck Nest (128, 70, −196), Plattform am Ende des Kristallstegs.
- **Bewohner:** Bonbon, Captain Choo. **Fangstelle:** `dunes_geode`.
- **Spielzeug:** Windschacht WL-02 aus der Druse auf die Spitze, Aufwind WL-01 aus dem Fallbecken, Syrup Chute SL-01 (212, 85, −166) bis (246, 37, −88), Candy Line zur Sprinkle Isle, BC-07 zur zweiten Terrasse.

| Szene | Ort | Am Tag | In der Nacht | Requisit |
|---|---|---|---|---|
| `city_crystal_choir` | (116, 29, −160) | 4 machen Musik (Melodune, Pebbo) | 5 machen Musik (Melodune, Breezlo) | fünf klingende Kristalle |
| `city_syrup_slide` | (196, 56, −142) | 5 rutschen (Sandoo, Fennip) | 5 sitzen zusammen (Pebbo, Palmoo) | kleine Rutsche, 5 hoch |
| `city_gumdrop_hop` | (264, 30, −244) | 5 springen der Reihe nach (Pebbo, Boldozy) | 5 tanzen im Kreis (Pebbo, Sandoo) | fünf Geleekuppeln, Kreis Radius 5 |
| `city_summit_wish` | (204, 84, −204) | 5 tanzen im Kreis (Breezlo, Kitelo) | 5 sitzen zusammen (Duskaboo, Pebbo) | Wunschschale Ø 3 |
| `city_miners` | (142, 56, −222) | 5 ziehen als Polonaise (Pebbo, Boldozy) | 4 sitzen zusammen (Boldozy, Pebbo) | kleine Lore |
| `city_gate_guard` | (268, 30, −158) | 5 spielen Verstecken (Fennip, Sandoo) | 4 schweben in Blasen (Breezlo, Pebbo) | vier Steine, 3 hoch, Kreis Radius 7 |
| `city_station_band` | (78, 0,1, −100) | 4 machen Musik (Melodune, Palmoo) | 4 machen Musik (Melodune, Pebbo) | Koffer aus Zuckerwürfeln |

**Wilde Aliens:** (118, 35,3, −210) r 16, 4, `roam`; (222, 56, −250) r 20, 4, `sit`; (230, 41,8, −128) r 16, 4, `tag`; (280, 30, −220) r 14, 4, `herd`; (84, 27,3, −236) r 18, 4, `roam`.

**Reagiert auf dich:** PopRocks (100, 29, −214), SodaGeyser (244, 30, −272), CrystalXylophone (150, 50,1, −250), PrismTurntable (284, 30, −186), SugarLantern (214, 30, −112), GumDrops (290, 0, −130).

### 5.3 Big Sister Dune (y 0 bis 115)

- **Gefühl:** hinaufstapfen, Luft holen, die Welt sehen, hinuntersausen.
- **Wahrzeichen Dune Organ** (−150, 44, −158): sieben Steinpfeifen, 30 bis 74 Studs, gestaffelt wie eine Orgel, jede mit einem Mundloch. Bei Wind quillt oben Sand wie Rauch heraus. Der Klang wechselt mit Tag und Nacht.
- **Schauplätze:** Surf Shack (−64, −106), Hütte aus Brettern mit Brettständer und Ergebnistafel. Hum Stage (−90, −142), Muschelbühne am Hang. Summit Sail (−84, −226), ein 26 Studs hohes Segel auf dem Kamm, weit sichtbar, auch von der Rückseite.
- **Requisiten:** Holzpflöcke mit Wimpeln am Kammweg, Sandrippen, Halme, Muschelsplitter, Bretter, Windsäcke.
- **Verstecke:** Hum Hall Niche (−126, 29, −206) mit PD3. North Window (−112, 32, −285), ein Loch zum Wolkenmeer. Sand Castle Room (16, 64, −278), verlassene Riesensandburg am Osthorn.
- **Bewohner:** Hum, Shelly Shred. **Fangstelle:** `dunes_song`.
- **Spielzeug:** drei Surfbahnen (Abschnitt 8), Aufwind WL-03 zur Kite Isle, WL-06 auf den Orgelbalkon, Sandwirbel SW-01, BC-09 zur Orgel, Kite Line ins Dorf.

| Szene | Ort | Am Tag | In der Nacht | Requisit |
|---|---|---|---|---|
| `hum_orchestra` | (−88, 33,2, −136) | 5 machen Musik (Melodune, Sandoo) | 4 machen Musik (Melodune, Pebbo) | Muschelbühne |
| `hum_board_school` | (−52, 13,2, −108) | 5 rutschen (Sandoo, Pebbo) | 4 sitzen zusammen (Sandoo, Breezlo) | Brettständer |
| `hum_summit_flags` | (−99, 113,4, −228) | 5 tanzen im Kreis (Breezlo, Kitelo) | 5 sitzen zusammen (Breezlo, Duskaboo) | Fahnenmast, 14 hoch |
| `hum_sand_angels` | (−8, 41,5, −174) | 5 springen der Reihe nach (Pebbo, Sandoo) | 5 schlafen als Haufen (Pebbo, Sandoo) | nichts |
| `hum_west_race` | (−208, 25,1, −120) | 5 spielen Fangen (Breezlo, Fennip) | 5 sitzen zusammen (Pebbo, Breezlo) | Ziellinie aus Wimpeln |
| `hum_ridge_picnic` | (24, 43,9, −202) | 5 sitzen zusammen (Palmoo, Sandoo) | 4 schweben in Blasen (Breezlo, Pebbo) | Decke Ø 6 |
| `hum_pad_welcome` | (−146, 15, −46) | 5 ziehen als Polonaise (Sandoo, Breezlo) | 5 sitzen zusammen (Pebbo, Sandoo) | Banner „Welcome!“ |

**Wilde Aliens:** (−160, 20,4, −110) r 22, 4, `roam`; (−34, 37,7, −146) r 26, 4, `roam`; (−180, 100,7, −226) r 16, 4, `float`; (−262, 23,4, −90) r 18, 4, `herd`; (−256, 63,9, −190) r 18, 4, `float`; (−20, 75,8, −268) r 14, 4, `sit`; (−244, 32,5, −246) r 16, 5, `float`; (−222, 28,3, −266) r 14, 4, `roam`; (−56, 70,5, −266) r 14, 4, `tag`.

**Reagiert auf dich:** WindSocks (−160, 85,4, −250), GiggleSand (−86, 60,5, −170), SandZither (−238, 61,9, −146), HourGlass (−210, 38,1, −98), PuffPillows (56, 47,6, −258), FlagRow (−270, 15,9, −240), TumbleNest (−272, 20,7, −62), SandHarp (−216, 37,1, −258), CrestSwing (−36, 84,8, −260), CloudBellows (−172, 98,6, −216), SandOwls (58, 52,8, −208).

### 5.4 Ribbon Canyon (y −30 bis 43)

- **Gefühl:** oben Sonne und Weite, unten kühl, eng und bunt gestreift.
- **Wände:** fünf Farbbänder in Wellen, von unten: Flieder, Dunkelrosa, Creme, Koralle, Hellrosa. Die Schlucht ist unten 18 und oben rund 58 breit, bis zu 65 tief, mit einem Sims auf halber Höhe.
- **Wahrzeichen Grandpa Noodle** (208, 12, 140): das Fossil eines freundlichen Langhalses. Der Hals steigt 80 Studs, der Kopf lächelt und trägt eine frische Blüte. Rückgrat und Rippen liegen über der Schluchtmündung und sind Brücke und Bögen. Knochen cremefarben und rund, keine Zähne, geschlossene Augenbögen. Er schläft, er ist nicht gruselig.
- **Schauplätze:** Hoodoo Sweets (82, 38), zwölf Felstürme mit Hüten wie Macarons, Marshmallows und Baisers. Candy Stripe Narrows (214, 24), die engste Stelle, Licht wandert. Dig Site (244, 92), Ausgrabung mit Sieben, Schnüren und Zelt.
- **Requisiten:** Steinstapel, Trittsteine, Blattboote, Schaufeln, Farbtöpfe, Kletterpflanzen am Bach, Wimpel an den Brücken.
- **Verstecke:** Echo Pocket (160, −4, 56). Noodle Belly (178, −20, 98), Hängebett zwischen den Rippen. Rim Burrow (286, 43, 48), Bau mit Fenster und PD4.
- **Bewohner:** Old Pancake, Ribbon, Professor Dusty. **Fangstelle:** `dunes_rocks`, dort bei Nacht auch Razkorn.
- **Spielzeug:** Aufwind WL-04 aus der Schlucht zur Sprinkle Isle, WL-08 auf den Kopf des Fossils, BC-06 am Westrand, Tea Line zur Kanne.

| Szene | Ort | Am Tag | In der Nacht | Requisit |
|---|---|---|---|---|
| `canyon_paddle` | (178, −8, −90) | 5 baden und tauchen (Palmoo, Sandoo) | 4 baden und tauchen (Pebbo, Sandoo) | nichts |
| `canyon_echo_choir` | (160, −4, 40) | 4 machen Musik (Melodune, Breezlo) | 5 machen Musik (Melodune, Pebbo) | Sitzsteine im Bogen |
| `canyon_boat_race` | (208, −23,8, 40) | 4 machen ein Wettrennen (Sandoo, Pebbo) | 4 schwimmen im Kreis (Sandoo, Melodune) | vier Blattboote |
| `canyon_stackers` | (94, 8, 10) | 5 sitzen zusammen (Boldozy, Pebbo) | 5 schlafen als Haufen (Boldozy, Pebbo) | Steinturm, 6 hoch |
| `canyon_diggers` | (246, 28,6, 84) | 5 ziehen als Polonaise (Boldozy, Sandoo) | 5 sitzen zusammen (Boldozy, Pebbo) | Schubkarre |
| `canyon_rim_gazers` | (286, 18,4, −26) | 5 sitzen zusammen (Breezlo, Kitelo) | 5 sitzen zusammen (Breezlo, Duskaboo) | Bank |
| `canyon_spine_parade` | (218, 34,4, 96) | 6 ziehen als Polonaise (Sandoo, Pebbo) | 5 ziehen als Polonaise (Pebbo, Breezlo) | nichts |

**Wilde Aliens:** (150, −13,6, −60) r 10, 4, `sit`; (186, −26,5, 82) r 12, 4, `swim`; (230, 29,8, 60) r 14, 4, `roam`; (140, 34,1, 0) r 18, 4, `roam`; (276, 20,8, 100) r 16, 4, `herd`; (120, 30,2, 78) r 16, 4, `tag`.

**Reagiert auf dich:** EchoHorn (228, 18, −10), RollingStone (248, 42,8, 40), PaintSplash (214, −21,3, 0), NoodleTickle (214, 7,7, 154), StoneFlute (120, 42,4, −20), PebbleSkip (156, −30,1, 128), WhistleRocks (92, 10,1, 92), WindGong (132, 29,9, −52), BridgeBells (196, 35,1, −48).

### 5.5 Huggy Cactus Woods (y −13 bis 64)

- **Gefühl:** ein Dorf, das gewachsen ist. Alles ist weich, Stacheln sind kleine Wattebäusche.
- **Wahrzeichen Big Hugs** (−232, 27, 52): Riesenkaktus, 88 hoch, zwei Arme wie zu einer Umarmung geöffnet, ein schlafendes Gesicht aus zwei Falten, Blütenhut. Neun runde Fenster, die abends warm werden. Drei Balkone.
- **Schauplätze:** Cactus Lofts (−206, 34), drei bewohnte Kakteen mit Ast-Stegen auf y 46 bis 58. Prickle Gulch (−150, 152), grüne Rinne mit Hängebrücke und Farnen. Nopal Terraces (−240, 200), Kuppe mit Scheibenkakteen als Treppen und einem Blütendach.
- **Requisiten:** Kugelkakteen in vier Größen, Säulen, Scheiben, Kaktusfeigen als Laternen, Wäscheleinen, Strickdecken, Blumentöpfe.
- **Verstecke:** Root Cellar (−222, 2, 60). Hug Hat (−232, 112, 52), Nest im Blütenhut. Gulch Hammock (−172, −9, 140).
- **Bewohner:** Grandma Prickle, Curly. **Fangstelle:** `dunes_cactus`.
- **Spielzeug:** BC-01 zur Cocoa Isle, BC-02 und BC-03 bis auf den Hut, BC-04 auf die Nopal-Kuppe, Surfbahn SU-04, Hat Line ins Dorf.

| Szene | Ort | Am Tag | In der Nacht | Requisit |
|---|---|---|---|---|
| `cactus_hug_circle` | (−216, 26,2, 42) | 6 tanzen im Kreis (Palmoo, Fennip) | 5 schlafen als Haufen (Palmoo, Sandoo) | nichts |
| `cactus_juice_bar` | (−138, 1,5, 64) | 5 stehen an, vorn freut sich einer (Palmoo, Sandoo) | 4 sitzen zusammen (Palmoo, Pebbo) | Saftfass mit Theke |
| `cactus_hide` | (−256, 14,6, 96) | 5 spielen Verstecken (Fennip, Pebbo) | 5 schweben in Blasen (Breezlo, Pebbo) | vier Kugelkakteen, 3 hoch, Kreis Radius 7 |
| `cactus_trampoline` | (−284, 28,4, 196) | 5 springen der Reihe nach (Sandoo, Pebbo) | 5 sitzen zusammen (Sandoo, Pebbo) | vier Kissenkakteen Ø 3,4 |
| `cactus_gulch_rafts` | (−140, −9,6, 154) | 4 machen ein Wettrennen (Pebbo, Sandoo) | 4 baden und tauchen (Pebbo, Palmoo) | vier Blütenflöße |
| `cactus_blossom_party` | (−196, 9,7, 14) | 5 tanzen im Kreis (Sandoo, Palmoo) | 6 tanzen im Kreis (Duskaboo, Pebbo) | Blütenlampe, 5 hoch |
| `cactus_gulch_lookout` | (−186, 2,8, 162) | 5 sitzen zusammen (Fennip, Palmoo) | 5 schweben in Blasen (Breezlo, Pebbo) | Kissenkreis |
| `cactus_sunset_bench` | (−270, 26, 244) | 5 sitzen zusammen (Palmoo, Sandoo) | 5 schlafen als Haufen (Palmoo, Sandoo) | lange Bank |

**Wilde Aliens:** (−270, 22,1, 40) r 20, 4, `sit`; (−262, 13, −20) r 22, 4, `roam`; (−120, 8,8, 180) r 20, 4, `roam`; (−226, 26, 262) r 20, 4, `herd`; (−100, 8,3, 0) r 22, 4, `tag`; (−222, 26, 146) r 14, 4, `sit`.

**Reagiert auf dich:** HugCactus (−244, 28,7, 20), BlossomPop (−280, 3,8, 88), DrumBarrels (−188, 15,1, 178), BeadCurtain (−240, 14,8, −40), MarimbaRibs (−124, 4,3, 66), PearLanterns (−290, 6,4, 250), GulchBells (−206, 23,2, 146), SkipStones (−92, 16,4, 142), BottleWhistle (−120, 3,7, 116).

### 5.6 Mirror Flats (y −34 bis 20)

- **Gefühl:** still, weit, ein bisschen verzaubert. Der Himmel liegt auf dem Boden.
- **Wahrzeichen Tilted Teapot** (235, 2, 218): Porzellankanne, 14° gekippt und halb im Sand, 76 hoch, Blaumuster aus Sternen und kleinen Aliens. Tülle nach Westen über den See, Henkel als Bogen nach Osten. Dampf in Herzform alle 15 Sekunden. Ein Riss mit goldener Naht ist der Eingang auf Sandhöhe.
- **Schauplätze:** Music Box (60, 262), eingesunkene Spieldose mit Tanzfläche, sie dreht sich beim Betreten. Jelly Arches (−24, 206), Feld aus fünf Steinbögen in Fruchtgelee-Farben. Sugar Pier (116, 190), Steg mit Segelwagen und Teestand.
- **Requisiten:** Salzkrusten in Sechsecken, Zuckerwürfel, Löffel als Wippe, Tassen als Boote, Notenlaternen, Schilf aus Zuckerstangen.
- **Verstecke:** Tea Room (Fangstelle). Mirage Isle mit PD5. Music Drawer (60, −22, 270), halb offene Schublade der Spieldose.
- **Bewohner:** Lady Steep, Coco. **Fangstelle:** `dunes_teapot`.
- **Spielzeug:** Segelwagen SC-01 und SC-02, Windschacht WL-05 auf den Deckel, Spout Slide SL-02 in den See, Sandwirbel SW-02, BC-08, Rollkugeln TP-02 und TP-03.

| Szene | Ort | Am Tag | In der Nacht | Requisit |
|---|---|---|---|---|
| `flats_skaters` | (100, −30, 232) | 5 machen ein Wettrennen (Sandoo, Breezlo) | 5 schwimmen im Kreis (Melodune, Pebbo) | sechs Bojen |
| `flats_music_box` | (48, −16, 250) | 6 tanzen im Kreis (Melodune, Sandoo) | 5 tanzen im Kreis (Melodune, Pebbo) | nichts |
| `flats_tea_party` | (220, 1,5, 240) | 6 sitzen zusammen (Palmoo, Sandoo) | 5 sitzen zusammen (Pebbo, Palmoo) | Riesentasse Ø 7 als Tisch |
| `flats_arch_tag` | (−42, −9,9, 208) | 5 spielen Fangen (Fennip, Breezlo) | 5 spielen Verstecken (Pebbo, Sandoo) | nichts |
| `flats_salt_painters` | (8, −0,3, 160) | 5 sitzen zusammen (Pebbo, Palmoo) | 5 sitzen zusammen (Pebbo, Breezlo) | vier Staffeleien |
| `flats_sail_dock` | (100, −16, 164) | 5 stehen an, vorn freut sich einer (Sandoo, Breezlo) | 5 sitzen zusammen (Sandoo, Pebbo) | Segelwagen |
| `flats_south_parade` | (−110, 5,6, 246) | 6 ziehen als Polonaise (Palmoo, Boldozy) | 5 schlafen als Haufen (Boldozy, Palmoo) | Trommel Ø 3 |

**Wilde Aliens:** (60, −31, 210) r 16, 4, `swim`; (150, −31, 236) r 16, 4, `swim`; (270, −0,3, 176) r 16, 4, `roam`; (10, −14,9, 268) r 20, 4, `roam`; (−70, 8,3, 266) r 18, 4, `tag`; (196, −14,6, 284) r 12, 4, `herd`; (270, −0,4, 272) r 14, 4, `roam`.

**Reagiert auf dich:** BubbleTea (246, −4,6, 170), SpoonSeesaw (186, −16, 252), SugarCubes (236, −8,1, 284), SaltHopscotch (40, −16, 176), PretzelSwing (−64, −3,7, 238), FrogStones (62, −6,1, 132), SandFlute (−96, 9,7, 222), KeyWinder (84, −17,1, 270).

## 6. Wege

Tempo 16 Studs je Sekunde. Der Sugar Loop ist geschlossen und durchquert oder berührt alle sechs Viertel.

| Weg | Breite | Länge | Sekunden | Höhe | steilste Stelle | Wofür |
|---|---|---|---|---|---|---|
| SugarLoop | 10 | 1188 | 74,3 | −5 bis 40 | 26° | Rundweg durch alle Viertel |
| SouthGate | 10 | 30 | 1,9 | 0 bis 1 | 2° | Dorf → Rundweg |
| WestGate | 8 | 75 | 4,7 | 0 bis 15 | 17° | Landeplatz → Kaktuswald |
| Main | 8 | 63 | 3,9 | −3 bis 0 | 16° | Spawn → Oase |
| RocksRoad | 8 | 169 | 10,6 | 0 bis 14 | 9° | Dorf → Wind Rocks → Echohöhle |
| RingRoad | 8 | 154 | 9,6 | 0 bis 17 | 14° | Oase → durch den Wind Ring → Bahnhalt |
| CrestWalk | 8 | 604 | 37,8 | 15 bis 115 | 32° | über den Kamm der großen Düne |
| CandyStair | 8 | 382 | 23,9 | 19 bis 84 | 18° | Spirale auf die Zuckerstadt |
| CactusTrail | 8 | 378 | 23,6 | 16 bis 62 | 23° | durch den Kaktuswald auf die Nopal-Kuppe |
| SouthTrail | 8 | 295 | 18,4 | −24 bis 46 | 29° | Kaktuswald → Südufer |
| TeapotTrail | 8 | 265 | 16,6 | −25 bis 20 | 15° | um die Teekanne → Südufer |
| CanyonFloor | 7 | 314 | 19,6 | −31 bis −10 | 8° | unten am Bach durch die Schlucht |

- **Freiraum:** 5 Studs am Rundweg, sonst 2. Leuchten alle 34 Studs am Rundweg, 60 Studs auf den Nebenwegen.
- **Wegweiser** mit Bild: Ring, Kristall, Welle, Knochen, Kaktus, Kanne.
- **Vom Spawn zu Fuß, quer übers Gelände, ohne Spielzeug:** Oase 6 s, Wind Rocks 10 s, Singing Bowl 14 s, Huggy Ring 9 s, Eingang der Kannenhöhle 19 s, Kamm 21 s, Eingang der Druse 23 s, Spitze der Stadt 34 s. Das nimmt an, dass man Hänge bis 45° hinaufläuft. Über Wege dauert es länger.
- **Sugar Train:** zwei Züge fahren den Sugar Loop, 2,4 Studs rechts der Mitte, Tempo 18. Eine Runde dauert 66 s plus sechs Halte zu 6 s, also 102 s. Etwa alle 51 s kommt einer. Lok mit Schaufelrad, drei offene Wagen aus Keksdosen, Mitfahren erlaubt. Halte: Drift Village (−60, 104), Cactus Woods (−160, 20), Humming Dunes (−100, −84), Candy City (96, −113), Canyon Rim (264, 32), Mirror Flats (100, 128). Steilste Stelle 26° an der Noodle Spine. Wenn das ruckelt, dort den Weg strecken.

**Übriger Verkehr**

| Was | Strecke | Bemerkung |
|---|---|---|
| Karawane aus fünf „Puffhumps“ | Runde Dorf, Caramel Gate, Westtor | runde Wollwesen mit Höcker, Trommel und Laterne, Tempo 6, Aufspringen beim Letzten |
| Segelfähre | Runde auf dem See um die Mirage Isle | zwei Sandoo steuern |
| Blattboote | den Ribbon Stream hinab | verschwinden unter der Noodle Spine, winzige Fahrgäste |
| Drachenparade | hoch über alle Viertel, y 110 bis 165 | sieben Riesendrachen, vom Anflug aus sichtbar |
| Zuckerbote | Dorf bis Wind Rocks | Lieferbot mit Würfeln |
| Teetassenballon | über dem See, y 48 bis 60 | Lady Steeps Besuch |
| Besucherraketen | alle vier Landefelder | wie auf der Wiese |

## 7. Fangstellen und Verkauf

| Nr. | Spot-ID | Name | Art | Ort (x, y, z) | Radius | Verkauf | Studs | Sekunden |
|---|---|---|---|---|---|---|---|---|
| 1 | `dunes_oasis` | Oasis | sichtbar | (−6, −3, 8) | 24 | Kiosk | 62 | 3,9 |
| 2 | `dunes_rocks` | Wind Rocks | sichtbar | (76, 8, 18) | 16 | Kiosk | 121 | 7,5 |
| 3 | `dunes_song` | Singing Bowl | sichtbar | (−118, 22, −122) | 16 | PipBot_Hum | 21 | 1,3 |
| 4 | `dunes_cactus` | Huggy Ring | sichtbar | (−192, 22, 72) | 14 | PipBot_Prickle | 36 | 2,3 |
| 5 | `dunes_geode` | Sugar Geode | versteckt, +25 % Glück | (185, 32, −172) | 14 | PipBot_Sugar | 114 | 7,1 |
| 6 | `dunes_teapot` | Tea Room | versteckt, +25 % Glück | (235, −26, 218) | 13 | PipBot_Steep | 99 | 6,2 |

Bei versteckten Stellen ist der Weg aus der Höhle eingerechnet. Das Konzept nennt 2 bis 3 Verkaufsstellen, die Wiese hat vier, hier sind es fünf (Kiosk und vier Pip-Bots). So ist keine Stelle weiter als 8 Sekunden weg. Der Kopf entscheidet.

| Stelle | Umgebung | „Hier leben Aliens“ |
|---|---|---|
| Oasis | wie im kleinen Plan, Lollipalmen statt Pompom-Palmen | Schatten im Wasser, nasse Fußspuren |
| Wind Rocks | wie im kleinen Plan, sechs Säulen, Westen offen | Augen in Felslöchern, nachts rote Risse in der größten Säule |
| Singing Bowl | runde Sandmulde, Ringe im Sand pulsieren zum Brummen | ein Hügel wandert unter dem Sand im Kreis |
| Huggy Ring | Lichtung zwischen acht Kugelkakteen | einer der Kakteen blinzelt |
| Sugar Geode | Kristallkuppel, seichtes Glitzerbecken | ein Kristall gähnt |
| Tea Room | Tisch, Tassen, Licht fällt durch den Riss | ein Zuckerwürfel läuft weg |

**Verteilung der Arten.** Anteil am Grundgewicht der Stufe, fett = Heimat. Alte Stellen behalten ihre Arten, neue kommen dazu.

| Art | Stufe | Oasis | Rocks | Song | Cactus | Geode | Teapot |
|---|---|---|---|---|---|---|---|
| Sandoo | Common | **0,75** | 0 | 0,25 | 0,5 | 0 | 0,5 |
| Pebbo | Common | 0,25 | 0,25 | 0 | 0,5 | **0,75** | 0,5 |
| Breezlo | Common | 0 | 0,75 | **0,85** | 0 | 0,25 | 0 |
| Palmoo | Uncommon | **1** | 0 | 0,5 | 0,75 | 0 | 0,75 |
| Boldozy | Uncommon | 0 | **1** | 0,5 | 0 | 0,75 | 0 |
| Fennip | Rare | 0,75 | 0 | 0 | **1,25** | 0 | 0,75 |
| Kitelo | Rare | 0 | **1,25** | 0,75 | 0 | 0,75 | 0 |
| Melodune | Epic | 0,75 | 0 | **1,25** | 0 | 0,75 | 0,75 |
| Duskaboo (nur nachts) | Epic | 0 | 0,75 | 0 | **1,25** | 0,5 | 0 |
| Mirajoo | Legendary | 1 | 1 | 1 | 1 | 1 | **1,5** |
| Razkorn (nur nachts) | Mythic | 0 | wie heute | 0 | 0 | 0 | 0 |

Jede Stelle hat mindestens eine gewöhnliche, eine ungewöhnliche und eine seltene Art. Die Gewichte sind nicht simuliert.

**Belohnung beim ersten Fund** einer versteckten Stelle wie auf der Wiese: Stempel, 1 Moon Cake, Stardust mal `worldMult` (hier 1,5).

## 8. Spielzeug

Alle Flüge laufen als geführte Bögen im Client, wie auf der Wiese. Wer dagegenlenkt, steigt aus.

| Surfbahn | Start | Ziel | Fall | Neigung |
|---|---|---|---|---|
| SU-01 Big Sister Run | (−66, −222) am Segel | (−50, −108) Surf Shack | rund 98 | 27 bis 50° |
| SU-02 Organ Swoop | (−196, −206) | (−176, −100) | rund 73 | 17 bis 46° |
| SU-03 Morning Side | (4, −246) | (26, −134) | rund 71 | 18 bis 40° |
| SU-04 Cactus Tumble | (−226, 196) Nopal-Kuppe | (−160, 162) Gulch | rund 60 | 4 bis 58°, drei Stufen als Sprünge |

- **Surfen:** Am Start steckt ein Brett. Berühren, Tempo 30 bis 48, links und rechts lenken, springen. Der Sand brummt, je schneller desto tiefer. Wer SU-01 mit einem Freund zugleich fährt, bekommt eine Harmonie. Freies Surfen überall auf Big Sister ist eine schöne zweite Stufe.
- **Rutschen (2):** Syrup Chute, zäh und schnell zugleich, hinab zum Canyon Rim Pad. Spout Slide aus der Tülle in den See.
- **Federkakteen (9):** weiche Kugelkakteen, quietschen und schütteln Blüten ab. BC-01 bis BC-09.
- **Aufwinde (8):** Windsäulen aus Sandschleiern mit Papierwindrädern am Fuß. WL-01 bis WL-08.
- **Seilrutschen (4):** Kite Line, Candy Line, Tea Line, Hat Line. Drachen als Griff.
- **Sandwirbel (2):** SW-01 (−30, −150) hebt 46, SW-02 (−70, 190) hebt 40. Sie wandern langsam und kichern. Nie über einem Weg.
- **Rollkugeln (3 Bahnen):** Tumble-Puffs aus Zuckerwatte, man läuft innen mit.
- **Segelwagen (2):** frei steuerbar auf je einer Hälfte des Sees.

**Kette ohne Laufen:** Fallbecken → WL-01 → Druse → WL-02 → Spitze → Candy Line → Sprinkle Isle → Tea Line → Kanne → Spout Slide → Segelwagen → Mirage Isle.

## 9. Bewohner

14 Figuren mit Tagesablauf. Sie gehen zwischen ihren Punkten über die Wege. Punkte in `RESIDENT_ROUTES`. Belohnung 60 bis 80 Stardust, mal `worldMult`.

| Name | Aussehen | Am Tag | In der Nacht | Satz | Auftrag, Lohn | Hinweis |
|---|---|---|---|---|---|---|
| **Mira Mint** | runde Teekatze mit Schürze | gießt Tee ein, wässert die Palmen | schläft am Teewagen | „Hot tea, cool shade!“ | 3 Sandoo, 70 | „Sandoo loves the Oasis best.“ |
| **Wick** | kleiner Roboter mit Laternenkopf | fegt Sand vom Platz (vergeblich) | zündet die Laternen am Rundweg | „I sweep. It comes back.“ | 30 Splitter, 60 | „At night the rocks glow red. Careful!“ |
| **Kiki Kite** | Flatterohren, Schal aus Drachenschwanz | baut und testet Drachen | schläft im Turm | „Wind is just free string!“ | 3 verwehte Drachen finden, 70 | „Kitelo surfs the wind at the rocks.“ |
| **Bonbon** | Roboter aus poliertem Zucker | putzt Kristalle | schaut oben Sterne | „Do not lick the walls. I did.“ | 3 Pebbo, 70 | „Something yawns behind the falls.“ |
| **Captain Choo** | Schaffner, Mütze zu groß | winkt Züge ab | schläft auf dem Koffer | „All aboard! Mostly!“ | alle sechs Halte besuchen, 80 | „The train passes every district.“ |
| **Hum** | langer Wurm mit Frack | dirigiert die Düne | summt an der Orgel | „Shhh. She is tuning up.“ | Orgelmelodie nachspielen, 80 | „Melodune sings in the bowl.“ |
| **Shelly Shred** | Muschel mit Sonnenbrille | wachst Bretter, surft selbst | schläft auf dem Brett | „Bend your knees! Got knees?“ | alle vier Bahnen fahren, 80 | „Look for the board by the big sail.“ |
| **Old Pancake** | flacher Stein mit Bart | stapelt Steine | schläft neben dem Stapel | „Slow. Slower. Perfect.“ | 2 Boldozy, 70 | „Boldozy naps at the Wind Rocks.“ |
| **Ribbon** | Pinselschwanz, voller Farbe | malt Streifen in die Schlucht | schaut Sterne am Rand | „I ran out of pink. Never!“ | 5 Farbtöpfe finden, 70 | „The echo cave has two doors.“ |
| **Professor Dusty** | Roboter mit Tropenhelm | gräbt, misst den Zeh | schläft im Zelt | „He is smiling. Of course he is!“ | 3 verlorene Pinsel, 70 | „Grandpa Noodle likes a view.“ |
| **Grandma Prickle** | runde Kaktusfrau mit Brille | strickt, gießt | schläft im Root Cellar | „Hugs are free, dear.“ | 5 Wollknäuel, 70 | „Duskaboo plays here after dark.“ |
| **Curly** | Einsiedlerkrebs ohne Haus | probiert Häuser an (Eimer, Tasse, Glocke) | schaut Sterne | „Too big. Too small. Too soup.“ | Haus finden, 80, trägt es danach | „Fennip hides in the cactus woods.“ |
| **Lady Steep** | Teekannen-Dame mit Fächer | schenkt aus, tanzt an der Kanne | summt im Tea Room | „One lump or twenty?“ | 10 Zuckerwürfel, 70 | „A warm draft blows from the shore.“ |
| **Coco** | Kokosnuss mit Strohhut | schläft auf dem Steg | tanzt an der Spieldose | „Five more minutes. Or hours.“ | auf der Mirage Isle stehen, 80 | „The island comes when the sky is gold.“ |

`Residents.quest.kind` kennt heute `catch`, `spot`, `item`, `shards`, `discover`. Halte, Bahnen, Melodie und Mirage Isle brauchen eine neue Art `visit` oder werden am Anfang durch `spot` ersetzt.

## 10. Sammeln und Ereignisse

**Sternsplitter** (57 Stellen, davon 6 nur nachts). Eine ganze Runde bringt am Tag 229, nachts 241 Stardust vor `worldMult`. Das ist mehr als im Plan der Wiese (134 und 194). **Vor dem Bau in `tools/pacing_sim.py` prüfen**, sonst die Reihen auf 4 Splitter kürzen.

- **cluster** (19): (−120, 0,1, −20); (72, 1,4, 60); (168, 56, −238); (232, 83,6, −196); (−34, 76,5, −206); (−150, 78,8, −200); (−286, 43,4, −140); (172, −18,8, −10); (150, 7,2, 78); (−288, 9,1, 0); (−150, 19,6, 262); (74, −31, 196); (286, −1,7, 226); (−88, 14,3, 272); (−44, 4,9, 282); (92, 30,6, −262); (160, −16, 262); (206, 30, −270); (236, 38,4, −32).
- **single** (15): (−84, 10,9, −52); (100, 10,9, −68); (180, 30, −272); (120, 26,8, −284); (−236, 55,4, −230); (280, 1,2, 132); (288, 1,4, −52); (−150, 9,8, 116); (−280, 5,1, 134); (116, −32,1, 284); (−86, 6,9, 190); (24, 12,5, −36); (−250, 11,1, −24); (−218, 10, −36); (26, −3,3, 146).
- **trail** (17): (−22, 3,1, −20); (64, 0,1, −14); (110, 23,3, −128); (256, 27,6, −118); (−60, 85,1, −200); (12, 42,4, −190); (−190, 52,1, −160); (206, −16,1, 70); (150, −31, 160); (−250, 27, 110); (−176, 18,8, 196); (140, −31, 226); (−20, 2,8, 150); (−212, 11,3, 262); (−150, 15,2, −14); (98, 2,1, 138); (66, 30,3, −160).
- **nur nachts** (6): (212, 72, 14); (−140, 66, 18); (92, 74, −108); (238, 62, 214); (−105, 118, −190); (196, 88, 138).

**Goldkapseln** (täglich 5)

| Nr. | Ort | Hinweis im Buch |
|---|---|---|
| PD1 | (66, 12,4, −84) | „Between the toes of the ring.“ |
| PD2 | (270, 30, −262) | „Under the biggest gumdrop.“ |
| PD3 | (−126, 29, −206) | „Where Big Sister hums the loudest.“ |
| PD4 | (286, 42,8, 48) | „A burrow with a sunset window.“ |
| PD5 | (114, 2, 226) | „Only there when the sky is gold.“ |

**Sichtungen und Sternschnuppen**

| Viertel | Sichtung 1 | Sichtung 2 | Sichtung 3 | Schauer: Mitte, Radius |
|---|---|---|---|---|
| Drift Village | (−60, 0, 54) | (40, 14, −46) | (−40, 0,9, 98) | (−30, 0,4, 40), 36 |
| Rock Candy City | (202, 84, −196) | (196, 56,7, −254) | (180, 56, −142) | (120, 54,1, −180), 34 |
| Big Sister Dune | (−104, 22, −116) | (−160, 24, −54) | (−150, 44, −160) | (−100, 22, −120), 40 |
| Ribbon Canyon | (256, 36, −78) | (88, 8,9, 22) | (208, 12, 136) | (240, 23,8, 20), 36 |
| Huggy Cactus Woods | (−198, 23,1, 66) | (−196, 8, −34) | (−240, 63,2, 194) | (−200, 23,3, 60), 38 |
| Mirror Flats | (−26, −4, 258) | (84, −31, 214) | (144, −31, 206) | (114, −31, 220), 44 |

Im See liegt der Ring einer Sichtung auf dem Wasser. Vor dem Start prüfen, ob Zug oder Karawane nahe sind.

**Geheimnisse**
1. Die Orgel spielt alle fünf Minuten fünf Töne. Wer sie auf den Klangsteinen am Fuß nachspielt, öffnet eine Sandtür zu 3 Splittern.
2. Hinter dem zweiten Wasserfall wird es dunkel und dann sehr hell: die Druse.
3. Der Weg vom Dorf bis auf den Blütenhut geht nur über drei Federkakteen in Folge.
4. Mirage Isle zeigt das Dorf auf dem Kopf. Unter dem umgedrehten Kiosk winkt ein umgedrehter Pip.
5. Stehen vier Spieler auf der Noodle Spine und winken, seufzt Grandpa Noodle, und seine Blüte bekommt ein Blatt mehr.
6. Nachts führen glühende, kantige Spuren vom Heart Window zu den Wind Rocks. Sie enden plötzlich. Unheimlich, nie bedrohlich.
7. Curly findet am Ende ein Haus: die Schublade der Spieldose, eine Tasse oder den Helm von Dusty, je nach Spieler.

## 11. Tag, Nacht, Wetter und Anflug

| | Tag (Abendsonne) | Nacht (kühl, blau) | Bubble Rain |
|---|---|---|---|
| **Sand** | rosa, lange Schatten | violettrosa, **Rippen glühen hellblau** (150, 190, 255), wo jemand läuft, 3 s lang | nasser Glanz, Blasen rollen Hänge hinab |
| **Dorf** | Segel leuchten durch | Laternenschnüre in Türkis, Oase mit Glühwürmchen | Seifenhaut im Wind Ring, Durchlaufen macht „Plopp“ |
| **Stadt** | Kristalle streuen Farbflecken | Kristalle leuchten von innen, Fenster an | jeder Kristall trägt eine Blase |
| **Düne** | Sandfahnen am Kamm | Surfspur bleibt 10 s als Leuchtband | Blasen als Rampen auf SU-01 |
| **Schlucht** | Lichtstreifen wandert | leuchtende Farbbänder, Glühwürmchen am Bach | Blasen steigen aus der Tiefe auf |
| **Kaktuswald** | Blüten offen | Fenster warm, Nachtblüten öffnen sich | Kakteen tragen Schaumhüte |
| **Mirror Flats** | Himmel im Wasser | Sterne auch unten, Dampf leuchtet | Ringe auf dem ganzen See |

Nachts sind etwa 80 % der wilden Aliens unterwegs (`nightShare`), dafür kommt Duskaboo zu Besuch. Alle Szenen haben eine Nachtfassung. Licht: Werte aus dem kleinen Plan, Abschnitt 3, aber Haze und Glare 0 wie auf der Wiese. In der Schlucht hilft ein kühles Umgebungslicht als Client-Zone.

**Bewegte Dinge** (31 Gruppen, je 8 bis 10 Teile): flags (−46, 0, 62); palms (−6, −5, 8); ringstones (40, 116, −66); pinwheels (−120, 3,5, 40); sandveils (−20, 6,1, −90); falls (180, 56, −130); sparkles (120, 51, −190); bunting (240, 56,8, −240); balloons (262, 30, −140); kites (−110, 120, −200); flags (−200, 88,5, −200); kites (−240, 110, −246); flags (20, 76, −240); tumblepuffs (−230, 20,9, −90); ribbons (170, −17,5, −30); ribbons (210, −24,4, 50); pinwheels (262, 39,8, −10); bunting (250, 28, 90); bobstones (80, 8,6, 24); ribbons (140, −1,1, 110); blossoms (−225, 27, 60); blossoms (−250, 64, 200); blossoms (−250, 13,5, −30); tumblepuffs (−140, 7,9, 190); tumblepuffs (−150, 19,6, 262); sails (114, −31, 220); steam (235, 2, 218); bunting (−30, −4,2, 220); sandveils (20, −3,8, 140); spinners (60, −16, 262); tumblepuffs (250, −4,2, 276).

### Landefelder

| ID | Name | Ort (x, y, z) | Anflug aus | Man landet |
|---|---|---|---|---|
| `pad_village` | Village Pad | (−88, 0, 46) | 160°, über den Südrand | am Dorf, **Platz der eigenen Rakete** wie bisher |
| `pad_rim` | Canyon Rim Pad | (262, 36, −84) | 90°, von Osten | zwischen Stadt und Schlucht |
| `pad_cactus` | Cactus Pad | (−170, 24, −58) | 265°, von Westen | am Fuß der Düne |
| `pad_flats` | Mirror Pad | (−30, −4, 262) | 150°, von Süden | am See, unter der Drachenparade |

Radius 15, eben, 25° Gleitweg, 24 breiter Korridor. Der Korridor bleibt mindestens 6 Studs über Boden und Wahrzeichen. Kreisende Ringsteine, Drachen und Ballon sind **nicht** gerechnet, sie müssen für Raketen ohne Kollision sein.

**Blick beim Sinkflug** (von Süden, Kamera etwa (40, 420, 520) auf (0, 0, −20)):
- unten in der Mitte ein **helles Herz**, das den Himmel spiegelt,
- rechts daneben die Kanne mit Dampf, darüber ein **blaues Band** im Zickzack bis zur Stadt,
- die Stadt als dreistufige Torte mit funkelnden Kerzen,
- oben links die **helle Sichel** der großen Düne mit harter Schattenkante,
- links zwei grüne Flecken, in der Mitte der Ring mit seinen Steinen wie eine Uhr.

Fünf Zeichen in fünf Farben, jedes größer als 100 Studs oder heller als sein Grund. Darum bleiben große Flächen des Sandes ruhig, und Grün gibt es nur an Oase, Gulch und Kaktuswald.

### Sichtlinien

Vom Spawn, von der Oase, der Stadt, dem Kamm, dem Schluchtrand, dem Huggy Ring, der Nopal-Kuppe, der Seemitte, dem Mirror Pad und dem Cactus Pad ist der obere Teil des Wind Ring über dem Gelände frei. Blockiert, wie erwartet, sind der Schluchtboden und der Teapot Trail hinter der Kanne.
Von 90 von 100 Rasterpunkten sieht man mindestens ein Wahrzeichen. **Die Regel „von überall“ ist damit nicht ganz erfüllt.** Blind sind zehn Punkte am äußersten Rand: hinter Big Sister, hinter den Nopal-Terrassen und hinter der Stadt. Dort führen Summit Sail, die Drachenparade, ein Wimpelmast auf der Nopal-Kuppe und die Gumdrops zurück. Bauten und Pflanzen sind in der Rechnung nicht enthalten.

## 12. Regeln gegen Zahlen

| Regel | Soll | Plan |
|---|---|---|
| Höhenunterschied | ≥ 140 | 148 |
| ebene Fläche über 50 × 50 | keine außer Wasser und Platz | keine, flachstes Quadrat hat 4,4 Studs Relief |
| drei Ebenen | ≥ 4 Orte | 5 |
| Wahrzeichen ≥ 70 je Viertel | 6 | 6, von 72 bis 96 |
| Wahrzeichen von überall sichtbar | überall | 90 % der Rasterpunkte, siehe oben |
| Schauplätze, Verstecke, Szenen je Viertel | 3, 3, 4 | 3, 3 bis 4, 6 bis 8 (zusammen 18, 19, 42) |
| Wasser als System | Quelle bis Kante | 4 Fälle, 3 Bäche, See |
| Fangstellen | 4 sichtbar, 2 versteckt | erfüllt, höchstens 7,5 s bis zum Verkauf |
| Rundweg | 60 bis 90 s | 74 s |
| Wegsteigung | ≤ 35° | höchstens 32° (Crest Walk) |
| Bewohner | 12 bis 14 | 14 |
| Lebewesen je Rasterpunkt | ≥ 5 in 70 Studs | mindestens 5, im Mittel 15 am Tag und 13 in der Nacht |
| bewegte Dinge | ≥ 8 | mindestens 8 |
| etwas zu tun | ≤ 30 Studs | an allen 100 Punkten |
| kein toter Weg | ≤ 5 s | höchstens 4,8 s |
| Dichte 6 Dinge je 20 × 20 | überall | **nicht gerechnet**, Rezept in Abschnitt 5 |
| Budget | 600.000 Dreiecke je Blick | geschätzt, Abschnitt 14 |

## 13. Ausgabe des Prüfskripts

`python3 tools/dunes3_check.py`, zuletzt am 31.12.2026. Es liest die Zahlen direkt aus der Luau-Datei.

```text
ok   relief: terrain from -34 to 115, range 148 studs (rule 140)
ok   flat areas: 0 squares of 52 x 52 with less than 4 studs of relief; flattest has 4.4 at (42, -62)
ok   stack Narrows: levels -22 / 33 / 72 at (210, 12)
ok   stack Geode: levels 32 / 56 / 74 at (140, -189)
ok   stack HumHall: levels 29 / 75 / 118 at (-112, -190)
ok   stack BigHugs: levels 2 / 27 / 58 at (-229, 48)
ok   stack Teapot: levels -26 / 2 / 62 at (236, 218)
ok   three levels: 5 places (rule 4)
ok   path SugarLoop: 1188 studs  74.3 s, y   -5 to   40, steepest 26 deg at (121, 114)
ok   path SouthGate:   30 studs   1.9 s, y    0 to    1, steepest 2 deg at (-33, 83)
ok   path WestGate:   75 studs   4.7 s, y    0 to   15, steepest 17 deg at (-116, 41)
ok   path Main:   63 studs   3.9 s, y   -3 to    0, steepest 16 deg at (-36, 38)
ok   path RocksRoad:  169 studs  10.6 s, y    0 to   14, steepest 9 deg at (101, 26)
ok   path RingRoad:  154 studs   9.6 s, y    0 to   17, steepest 14 deg at (31, -26)
ok   path CrestWalk:  604 studs  37.8 s, y   15 to  115, steepest 32 deg at (60, -136)
ok   path CandyStair:  382 studs  23.9 s, y   19 to   84, steepest 18 deg at (238, -169)
ok   path CactusTrail:  378 studs  23.6 s, y   16 to   62, steepest 23 deg at (-214, 186)
ok   path SouthTrail:  295 studs  18.4 s, y  -24 to   46, steepest 29 deg at (-187, 222)
ok   path TeapotTrail:  265 studs  16.6 s, y  -25 to   20, steepest 15 deg at (233, 118)
ok   path CanyonFloor:  314 studs  19.6 s, y  -31 to  -10, steepest 8 deg at (161, -72)
ok   main loop: 74 s (rule 60 to 90), closed
ok   catch spots: 4 visible, 2 hidden, old ids kept
ok   spot dunes_oasis: floor off by 0.6, 62 studs to Kiosk, 3.9 s (rule 15)
ok   spot dunes_rocks: floor off by 0.5, 121 studs to Kiosk, 7.5 s (rule 15)
ok   spot dunes_song: floor off by 0.0, 21 studs to PipBot_Hum, 1.3 s (rule 15)
ok   spot dunes_cactus: floor off by 0.0, 36 studs to PipBot_Prickle, 2.3 s (rule 15)
ok   spot dunes_geode: floor off by 0.0, 114 studs to PipBot_Sugar, 7.1 s (rule 15)
ok   spot dunes_teapot: floor off by 0.0, 99 studs to PipBot_Steep, 6.2 s (rule 15)
ok   landmarks: 6 for 6 districts
ok   landmark WindRing: 96 high, stands on 14, top 110, ground differs by 0 under it, path -22 away
ok   landmark RockCandyCrown: 72 high, stands on 84, top 156, ground differs by 0 under it, path 7 away
ok   landmark DuneOrgan: 74 high, stands on 44, top 118, ground differs by 0 under it, path 58 away
ok   landmark GrandpaNoodle: 80 high, stands on 12, top 92, ground differs by 1 under it, path 12 away
ok   landmark BigHugs: 88 high, stands on 27, top 115, ground differs by 0 under it, path 15 away
ok   landmark TiltedTeapot: 76 high, stands on 2, top 78, ground differs by 0 under it, path 11 away
ok   landing pads: 4
ok   pad pad_village: uneven by 0.0, glide path clears everything by 7
ok   pad pad_rim: uneven by 0.0, glide path clears everything by 7
ok   pad pad_cactus: uneven by 0.0, glide path clears everything by 7
ok   pad pad_flats: uneven by 0.0, glide path clears everything by 6
ok   cave EchoCave: 2 mouths, 0 shafts, rock over the hall 5, mouths off by at most 0.3
ok   cave Geode: 2 mouths, 1 shafts, rock over the hall 14, mouths off by at most 0.4
ok   cave HumHall: 2 mouths, 0 shafts, rock over the hall 27, mouths off by at most 0.1
ok   cave RootCellar: 2 mouths, 0 shafts, rock over the hall 9, mouths off by at most 0.2
ok   cave TeaRoom: 1 mouths, 1 shafts, rock over the hall 11, mouths off by at most 1.0
ok   water: one system from 84 to -64, 4 falls, streams always downhill and 0 to 4 deep
     lake area 12000 square studs
ok   surf SU-01: 98 down on 115 studs, 27 to 50 deg
ok   surf SU-02: 73 down on 108 studs, 17 to 46 deg
ok   surf SU-03: 71 down on 114 studs, 18 to 40 deg
ok   surf SU-04: 60 down on 77 studs, 4 to 58 deg
ok   toys: 34 in 8 kinds, all ends on a surface, all islands and decks reachable
ok   way back: from 100.0 % of the ground one can walk back to the spawn
     walking from the spawn, over the terrain without toys, up to 45 degrees:
     Oasis 6 s, Wind Rocks 10 s, Singing Bowl 14 s, Huggy Ring 9 s, Geode mouth 23 s, Tea Room mouth 19 s, Big Sister crest 21 s, Candy City summit 34 s, Nopal summit 17 s
ok   district village: 3 set pieces, 3 hideouts, 6 scenes, 3 residents, 1 spot, 10 reactives
ok   district city: 3 set pieces, 4 hideouts, 7 scenes, 2 residents, 1 spot, 6 reactives
ok   district hum: 3 set pieces, 3 hideouts, 7 scenes, 2 residents, 1 spot, 11 reactives
ok   district canyon: 3 set pieces, 3 hideouts, 7 scenes, 3 residents, 1 spot, 9 reactives
ok   district cactus: 3 set pieces, 3 hideouts, 8 scenes, 2 residents, 1 spot, 9 reactives
ok   district flats: 3 set pieces, 3 hideouts, 7 scenes, 2 residents, 1 spot, 8 reactives
ok   residents: 14 (rule 12 to 14)
ok   heights: everything placed stands on ground, deck, cave floor or water
ok   sighting ground: 18 places, at most 7 studs uneven across the ring
ok   standing room: bots, scenes, set pieces and residents stand on fairly even ground
ok   something to do: at most 30 studs away at all 100 points of the 60 grid
ok   living beings day: at least 5 within 70 studs, on average 15 (rule 5)
ok   living beings night: at least 5 within 70 studs, on average 13 (rule 5)
ok   moving things: at least 8 within view distance (rule 8)
ok   dead stretches: longest without something new 4.8 s on SugarLoop at (180, -57) (rule 5)
ok   sight of the Wind Ring: free over the terrain from 10 of 12 places, blocked only where expected
ok   sight of any landmark: from 90 % of the 60 grid (goal 90), on average 4.4 of 6 at once
     no landmark in sight from: (-270, -270), (-270, -210), (-270, 210), (-270, 270), (-210, -270), (-150, -270), (-90, -270), (-30, -270), (210, -270), (270, -210)
     WindRing from 74 %, RockCandyCrown from 74 %, DuneOrgan from 66 %, GrandpaNoodle from 77 %, BigHugs from 73 %, TiltedTeapot from 73 %
ok   ids: 201 ids, none twice
image: docs/bilder/dunes3-hoehen.png
PASSED
```

**Was die Rechnung nicht sagt:** Sie nutzt ein Raster von 4 Studs ohne das Rauschen des Terrains. Bauten, Pflanzen und schwebende Teile verdecken und versperren in ihr nichts, und „sichtbar“ bei Lebewesen und bewegten Dingen meint nur den Abstand. Wege aus der Mulde rechnet sie mit 45° und Sprüngen über kleine Stufen. Höchstens 28 wilde und 60 Szenen-Aliens laufen zugleich, die 152 wilden Plätze sind also nie alle besetzt.

## 14. Leistung (geschätzt, nicht gemessen)

| Blick | Terrain | Wahrzeichen und Kulisse | Bauten und Schauplätze | Pflanzen, Steine | Leben | Summe |
|---|---|---|---|---|---|---|
| Spawn nach Nordosten | 80.000 | 75.000 | 110.000 | 150.000 | 90.000 | **505.000** |
| Kamm nach Süden (schwerster) | 120.000 | 85.000 | 110.000 | 170.000 | 80.000 | **565.000** |
| Schluchtboden | 60.000 | 20.000 | 60.000 | 90.000 | 80.000 | **310.000** |
| Stadt, zweite Terrasse | 80.000 | 60.000 | 150.000 | 110.000 | 80.000 | **480.000** |
| Kaktuswald nach Osten | 80.000 | 70.000 | 90.000 | 170.000 | 90.000 | **500.000** |
| Anflug, 420 hoch | 160.000 | 90.000 | 90.000 | 60.000 | 20.000 | **420.000** |

- Je Wahrzeichen höchstens 12.000 Dreiecke, mit Fernfassung unter 1.500. Büschel höchstens 250, kleine Requisiten 150 bis 600.
- Kakteen waren im kleinen Entwurf der größte Posten (146.000). Jetzt: ein Mesh je Kaktus, höchstens 600 Dreiecke, Stachelwatte in der Textur.
- Ab 90 Studs keine Büschel, ab 200 nur Terrain, Wahrzeichen, Säulen. Der Kammblick lebt davon.
- Kristalle: höchstens 12 halbtransparente Teile je Blick, der Rest deckend mit Farbverlauf.
- Lichter: höchstens 12 im Umkreis von 200 Studs. Glühender Sand sind Beams oder Decals, keine Lichter.
- Terrain hat mehr Oberfläche als auf der Wiese (steile Wände). **Zuerst messen.**
- **Zuerst streichen:** Büschel am Rand, zweite Kakteenreihe, Sandschleier, Abbilder im See, Drachenzahl, Blattboote.

## 15. Bau in Etappen (für den PC-Agenten)

Vorher: Platz „Speichertest“ und PlaceId prüfen. Nach jeder Etappe `save_place`.

| Etappe | Inhalt | Tor |
|---|---|---|
| **1 Höhenfunktion** | `swell`, `ridge`, `terrace`, `canyon`, `basin`, `road` in `Kit.heightAt`, Terrain-Slots klären (26 bis 28 plus Zonen) | 20 Punkte in Studio gleichen dem Prüfskript auf 1 Stud (ohne Rauschen) |
| **2 Graubau** | Terrain, Höhlen, Wasser, Brücken, Inseln, Wahrzeichen als Klötze, alle Wege | alle Wege ablaufen, 12 Randproben, Terrain-Dreiecke messen, Anflugbild. **Jacob zeigen** |
| **3 Proben** | Schluchtwand mit Streifen, Spiegelsee, Höhlenkamera, ein Kaktus, ein Kristall | je eine Nahaufnahme, Kritik, dann erst Serie |
| **4 Big Sister** | Sand, Orgel, Surfbahn SU-01, Surf Shack | Surfen macht Spaß, 30 Fahrten ohne Hänger |
| **5 Dorf und Oase** | Ring, Segel, Palmen, Kiosk, Fang und Verkauf | erster Fang, Laufzeiten |
| **6 Schlucht** | Wände, Bach, Brücken, Fossil, Wind Rocks bei Nacht | drei Ebenen im Bild |
| **7 Stadt** | Terrassen, Krone, Fälle, Druse | Spirale ohne Springen |
| **8 Kaktuswald** | Big Hugs, Lofts, Gulch, Terrassen | bis auf den Hut kommen |
| **9 Mirror Flats** | Kanne, Segelwagen, Mirage Isle, Spieldose | Insel erscheint und verschwindet sanft |
| **10 Leben** | Szenen, Zug, Karawane, Bewohner, Splitter, Sichtungen | `tools/liveliness.py` an allen Rasterpunkten |
| **11 Leistung, Nacht, Regen** | Messung am echten Handy, Streichliste | alle Bilder bei Tag, Nacht, Regen |

**Prüfbilder:** Anflug (40, 420, 520) auf (0, 0, −20). Spawn (−70, 10, 85) auf (20, 40, −40). Kamm (−70, 122, −236) auf (40, 0, 120). Schluchtboden (210, −16, 40) auf (212, 30, 4). High Line (240, 44, 2) auf (180, 60, −160). Stadt von unten (110, 26, −108) auf (185, 90, −195). Kaktuswald (−170, 24, 100) auf (−232, 70, 52). Spiegelsee (60, −22, 180) auf (235, 30, 218). Druse (185, 38, −152) auf (185, 40, −185). Wind Rocks bei Nacht (46, 17, 34) auf (80, 12, 12).

**Im Code nötig:** vier neue Spot-IDs in `Config/Sites`, `Aliens.spots`, `Economy.indexRewards`. Blöcke für diesen Ort in `Residents`, `Scenes`, `Critters`, `Traffic`. Spielzeugarten Surf, Aufwind, Sandwirbel, Rollkugel, Segelwagen. Höhen in den Szenen sind Boden, `fixed` nur auf Wasser und Decks.

## 16. Modellfamilien (68 Stück)

Für die Modellierer. Größe in Studs, Dreiecke je Stück als Obergrenze. Stil: rund, dicke Kanten, drei Farbtöne je Stück, unten dunkler. Erst Tonmodell und Silhouette, dann Farbe.

| Nr. | Familie | Viertel | Größe (B × H × T) | Varianten | Anzahl | Dreiecke |
|---|---|---|---|---|---|---|
| 1 | Wind Ring mit Fuß | Dorf | 92 × 96 × 22 | 1 | 1 | 12.000 |
| 2 | Ringsteine, schwebend | Dorf | Ø 6 bis 12 | 3 | 9 | 300 |
| 3 | Rock Candy Crown | Stadt | 34 × 72 × 34 | 1 | 1 | 6.000 |
| 4 | Dune Organ, Pfeifen | Düne | Ø 5 bis 8, 30 bis 74 hoch | 3 | 7 | 1.500 |
| 5 | Grandpa Noodle: Hals und Kopf | Schlucht | 26 × 80 × 40 | 1 | 1 | 9.000 |
| 6 | Grandpa Noodle: Wirbel, Rippen, Schwanz | Schlucht | Rippe 30 × 58 × 4 | 4 | 26 | 500 |
| 7 | Big Hugs | Wald | 52 × 88 × 30 | 1 | 1 | 10.000 |
| 8 | Tilted Teapot mit Innenraum | Flats | 78 × 76 × 48 | 1 | 1 | 12.000 |
| 9 | Zeltsegel mit Masten | Dorf | 12 bis 24 breit, 8 bis 16 hoch | 4 | 24 | 400 |
| 10 | Lollipalme | Dorf | Ø 10, 18 bis 30 hoch | 3 | 18 | 900 |
| 11 | Kite Workshop | Dorf | 14 × 22 × 14 | 1 | 1 | 4.000 |
| 12 | Riesendrachen und kleine Drachen | alle | 3 bis 18 breit | 5 | 40 | 200 |
| 13 | Teewagen, Krüge, Gläser | Dorf | 5 × 6 × 3 | 4 | 14 | 700 |
| 14 | Teppiche, Kissen, Decken | Dorf, Wald | 2 bis 12 breit | 5 | 60 | 120 |
| 15 | Laternenschnur | alle | 16 bis 30 lang | 2 | 34 | 350 |
| 16 | Wegleuchte aus Bonbonglas | alle | 2 × 8 × 2 | 1 | 60 | 300 |
| 17 | Wegweiser mit Bild | alle | 4 × 9 × 1 | 6 | 14 | 300 |
| 18 | Kandis-Haus, in den Fels gebaut | Stadt | 12 × 14 × 10 | 4 | 16 | 1.500 |
| 19 | Kristallbüschel | Stadt, Druse | 2 bis 12 hoch | 5 | 110 | 250 |
| 20 | Crystal Stairs, klingende Stufe | Stadt | 8 × 2 × 4 | 1 | 14 | 150 |
| 21 | Gumdrop-Kuppel | Stadt | Ø 5 bis 16 | 3 | 14 | 300 |
| 22 | Wasserfallstufe mit Felslippe | Stadt, Rand | 12 bis 18 breit | 3 | 4 | 1.500 |
| 23 | Druse, Kristallwand innen | Stadt | 10 × 14 × 4 | 3 | 14 | 900 |
| 24 | Kristallsteg | Stadt | 6 × 3 × 8 je Glied | 2 | 5 | 400 |
| 25 | Zuckerwürfel, Loren, Leitern | Stadt, Flats | 1 bis 5 | 5 | 50 | 150 |
| 26 | Surf Shack mit Brettständer | Düne | 16 × 14 × 14 | 1 | 1 | 3.500 |
| 27 | Sandbrett | Düne, Wald | 2 × 0,5 × 7 | 5 | 20 | 200 |
| 28 | Muschelbühne | Düne | 22 × 12 × 16 | 1 | 1 | 2.500 |
| 29 | Summit Sail | Düne | 14 × 26 × 4 | 1 | 1 | 1.200 |
| 30 | Riesensandburg | Düne, Dorf | 8 und 24 breit | 2 | 2 | 3.000 |
| 31 | Sandrippen und Muschelsplitter | alle | 6 × 0,4 × 4 | 5 | 260 | 80 |
| 32 | Wimpelmast und Windsack | alle | 2 × 12 × 4 | 3 | 60 | 200 |
| 33 | Schluchtwand, gestreift | Schlucht | 24 × 30 × 8 | 6 | 56 | 700 |
| 34 | Hoodoo mit Süßigkeitenhut | Schlucht | Ø 8 bis 14, 14 bis 30 hoch | 6 | 24 | 900 |
| 35 | Wind Rocks, Schichtsäule | Schlucht | Ø 8 bis 14, 10 bis 18 hoch | 4 | 11 | 700 |
| 36 | Felsbogen (Herz, Brezel, Donut, Tor) | alle | 18 bis 22 weit, 16 bis 34 hoch | 7 | 7 | 2.500 |
| 37 | Caramel Span, Felsbrücke | Schlucht | 14 × 10 × 63 | 1 | 1 | 3.500 |
| 38 | Hängebrücke, Glied und Pfosten | Schlucht, Wald, Düne | 6 × 3 × 6 je Glied | 2 | 45 | 220 |
| 39 | Dig Site: Zelt, Siebe, Schnüre | Schlucht | 24 × 14 × 20 | 5 | 9 | 500 |
| 40 | Stein, rund und geschichtet | alle | 1 bis 9 | 6 | 220 | 180 |
| 41 | Steinstapel, wackelnd | Schlucht, Dorf | 2 × 6 × 2 | 3 | 24 | 250 |
| 42 | Kugelkaktus | Wald, alle | Ø 2 bis 8 | 4 | 150 | 450 |
| 43 | Säulenkaktus mit Armen | Wald | 6 bis 34 hoch | 4 | 60 | 600 |
| 44 | Scheibenkaktus, begehbar | Wald | Scheibe Ø 6 bis 12 | 3 | 30 | 500 |
| 45 | Kaktushaus mit Fenstern | Wald | Ø 14, 34 hoch | 3 | 5 | 3.000 |
| 46 | Blüten, Kaktusfeigen, Wattestacheln | Wald | 0,5 bis 3 | 5 | 180 | 90 |
| 47 | Leuchtwurzel | Wald, Höhle | 3 × 12 × 3 | 3 | 18 | 500 |
| 48 | Dünengras und Trockenblumen, Büschel | alle | 3 × 3 × 3 | 6 | 700 | 200 |
| 49 | Farn, Schilf, Seerose am Wasser | Oase, Bäche | 2 bis 6 hoch | 5 | 160 | 200 |
| 50 | Music Box mit Tanzfläche und Schublade | Flats | 24 × 26 × 20 | 1 | 1 | 5.000 |
| 51 | Sugar Pier | Flats | 8 × 5 × 8 je Feld | 2 | 7 | 400 |
| 52 | Segelwagen | Flats | 6 × 12 × 9 | 3 | 7 | 900 |
| 53 | Riesentasse, Untertasse, Löffel | Flats | 6 bis 14 breit | 4 | 14 | 700 |
| 54 | Salzkruste, Sechseck | Flats | 8 × 0,3 × 7 | 4 | 90 | 60 |
| 55 | Schwebeinsel, Unterseite mit Wurzeln | alle | Ø 24 bis 34, 14 hoch | 3 | 5 | 1.800 |
| 56 | Federkaktus (Spielzeug) | alle | Ø 6 bis 8 | 1 | 9 | 700 |
| 57 | Aufwind-Fuß mit Papierwindrädern | alle | Ø 8, 4 hoch | 1 | 8 | 500 |
| 58 | Seilrutschen-Start mit Drachengriff | alle | 6 × 12 × 4 | 1 | 4 | 700 |
| 59 | Tumble-Puff, Rollkugel | alle | Ø 3 und 9 | 2 | 26 | 400 |
| 60 | Rutschenrinne, Sirup und Porzellan | Stadt, Flats | 7 × 3 × 10 je Glied | 2 | 24 | 250 |
| 61 | Sugar Train: Lok, Wagen, Halt | alle | Lok 7 × 9 × 12 | 3 | 14 | 1.500 |
| 62 | Puffhump mit Sattel und Laterne | Dorf | 5 × 7 × 8 | 2 | 5 | 1.200 |
| 63 | Blattboot, Blütenfloß, Teetassenballon | Schlucht, Flats | 2 bis 10 | 3 | 10 | 500 |
| 64 | Landefeld aus Keks mit Lichtern | alle | Ø 30 | 1 | 4 | 1.500 |
| 65 | Pip-Bot-Stand, Dünenfassung | alle | 7 × 9 × 7 | 1 | 4 | 1.500 |
| 66 | Reagierende Kleinteile (53 Orte) | alle | 2 bis 8 | 18 | 53 | 500 |
| 67 | Szenen-Requisiten (Rest der Tabellen) | alle | 1 bis 10 | 14 | 30 | 400 |
| 68 | Bewohner-Zubehör (14 Figuren) | alle | 0,5 bis 3 | 14 | 14 | 400 |

**Reihenfolge der Modellierung:** 33 Schluchtwand, 40 Stein, 42 Kugelkaktus, 48 Büschel, 19 Kristall. Sie bestimmen das Bild am stärksten. Danach die acht Wahrzeichen-Teile 1 bis 8.
Kakteen, Büschel und Steine teilen sich eine Farbtextur, damit viele Stücke in einem Zug gezeichnet werden.

## 17. Offene Punkte

- **Entscheidung Kopf:** fünf Verkaufsstellen statt zwei bis drei. Die Hauptlandmarke ist mit y 110 nicht die höchste (Krone y 156, Big Hugs y 115, Orgel y 118). Sie führt über Lage und Ringsteine bis y 135.
- **Terrain:** Klippen in 4-Stud-Voxeln werden weich. Die Schlucht braucht Wandmodelle davor. Kanten an der Knickstelle der Dünenlinie (feine Strahlen im Höhenbild) glättet das Rauschen vielleicht nicht, dann mehr Punkte setzen.
- **Bahn auf Brücken:** Beide Brücken müssen 14 breit und ohne Buckel sein. Im Plan wölben sie sich um 3 und 4 Studs.
- **Kulisse:** Ringplanet im Loch des größeren Wind Ring neu ausrichten.
- **Wolkenboden** liegt bei y −64 statt −26. Die nahe Kulisse des kleinen Plans fällt weg, ferne Dünen und Tafelberge bleiben und sinken um 38.
- **Namen** „Grandpa Noodle“, „Big Hugs“, „Puffhump“ sind Vorschläge.

