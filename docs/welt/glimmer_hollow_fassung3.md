# Crystal Hollow, Fassung 3 (`glimmer_hollow`)
**Ersetzt durch `glimmer_hollow_fassung4.md` (02.01.2027). Nur noch Ideensammlung.**

Bauplan vom 31.12.2026 für einen Ort von rund 600 × 600 Studs, von Anfang an nach `KONZEPT.md`, Abschnitt 12 („Gelände Fassung 3“ und „Lebendigkeits-Regel“). Weltursprung (0, 0, 3000), Raketenstufe 2.
**Noch nichts davon ist gebaut.** Höhen, Steigungen, Wege, Sicht und Laufzeiten rechnet `tools/hollow3_check.py` aus `world/Hollow3Plan.luau`. In Roblox hat das noch niemand gesehen. Dreiecke sind Schätzungen, Belohnungen Startwerte.
Der kleine Plan [glimmer_hollow.md](glimmer_hollow.md) bleibt gültig für Spawn, Heimat-Landefeld, Kiosk, Alien-Buch und Crystal Garden. Die Kurzfassung in [ausbau-andere-orte.md](ausbau-andere-orte.md) ist hiermit ersetzt, ihre Spot-IDs bleiben.

Bild: `docs/bilder/hollow3-hoehen.png` (Norden oben, 1 Pixel = 1 Stud).

## 0. Vorbilder und Einordnung

**Was eine Fisch-Insel spannend macht** (aus zwei Artikeln, nicht selbst gespielt)
- Orte liegen **ineinander**: Sunstone hat Oberland, zwei Höhlen, eine Kluft und einen Minenschacht mit Loren-Rätsel [1]. Vertigo hat fünf Unterorte [1].
- Geheime Eingänge sind **klein und nah am Weg**: ein paar Stufen unter einem auffälligen Felsen, oder ein schmaler Pfad an der Wand [2].
- Am Ende eines Umwegs wartet immer **etwas**: Totem, Händler oder Rute [2].
- Für uns: jedes Viertel hat oben, innen und unten. Jedes Versteck beginnt höchstens 30 Studs neben einem Weg oder Spielzeug.

**Natur als Vorbild, übertrieben**

| Vorbild | Was echt ist | Bei uns |
|---|---|---|
| Kristallhöhle von Naica | Balken bis 12 m lang und 2 m dick, kreuz und quer [3] | Gem Mine: 12 Balken von 14 bis 22 Studs |
| Druse von Pulpí | begehbarer Hohlraum, 8 m lang, 2 m hoch [3] | der ganze Ort ist eine offene Druse, die Plaza auch |
| Waitomo | zwei Ebenen, dazwischen ein 16 m tiefer Schacht, unten Bootsfahrt unter Leuchtfäden [4] | Root Well, Gem Boats, Worm Hall |
| Cenote | runder Einsturz, senkrechte Wand, hängende Wurzeln (allgemeines Wissen, keine Quelle geprüft) | Moonwell mit Felskranz und Kronleuchtern |
| Karsttürme | schlanke Felsnadeln mit Grün obenauf (allgemeines Wissen) | 14 Türme mit Kappe |
| Basaltsäulen | Sechsecke, stehen wie Orgelpfeifen (allgemeines Wissen) | Organ Steps und Star Organ |

Quellen: [1] [Stealthy Gaming](https://stealthygaming.com/all-fisch-locations-map-coordinates/), [2] [Destructoid](https://www.destructoid.com/all-secret-locations-in-fisch-map-roblox/), [3] [Itechguides](https://www.itechguides.com/the-worlds-biggest-crystals-naica-pulpi-and-more/), [4] [Showcaves](https://showcaves.com/english/nz/showcaves/Glowworm.html). Gelesen über Textzusammenfassungen.

## 1. Idee in zehn Zeilen

1. Der ganze Ort ist eine **aufgebrochene Riesendruse**, die in leuchtendem Nebel steht. Außen dunkle Kruste, innen Licht.
2. Man steht immer in einem Kessel: Wände, Simse und Türme steigen rundum an, darüber nur Sterne.
3. In der Mitte schlägt das **Star Heart**, 158 Studs hoch. Es ist Kompass, Uhr und Nachtlicht zugleich.
4. Alles ist **senkrecht**. Unter fast jedem Weg liegt eine Höhle, über vielen hängt eine Brücke.
5. **Ein Wasser** verbindet alles: heiße Quelle am Ostrand, vier Badebecken, Sturz in den Cenote, Fluss unter dem Dorf, Schlucht, Sturz in den Nebel.
6. Die Wiese hüpft, die Dünen gleiten. **Hier klingt es:** Wer etwas berührt, macht Ton und Licht.
7. Jedes Viertel hat eine eigene Farbe und ein eigenes Instrument. Man hört, wo man ist.
8. Dunkel heißt hier **gemütlich**. Der Weg leuchtet, der Boden bleibt lesbar, nie muss man tasten.
9. Man kann überall hinunterspringen und kommt überall wieder heraus. Nichts tut weh.
10. Überall ist jemand beschäftigt: Boote, Edelsteinzug, Laternenquallen, 26 Szenen, 13 Bewohner.

**Postkarte:** Blick vom Halo (−8, 65, −28) nach Süden: unten die Plaza in ihrer Druse, links der glühende Everbloom über dem Cenote, rechts der warme Hut von Old Lumen, hinten die Orgel auf ihren Stufen, darüber Sterne.

**Eine Minute als neuer Besucher**

| Zeit | Was passiert |
|---|---|
| Anflug | Von oben: dunkler Stein mit leuchtendem Inneren. Vier Landefelder blinken |
| 0 bis 5 s | Spawn auf dem Sims, y 12. Der Moon Gate rahmt das Star Heart. Ein Zug voller Aliens fährt am Hang vorbei |
| 5 bis 15 s | Die Rampe klingt nicht, die Druse schon: Kristallzähne leuchten mit den Schritten auf. Rechts Crystal Garden, erster Fang |
| 15 bis 35 s | Neben dem Garten ein Loch im Boden, der Skylight. Unten fährt ein Boot vorbei. Wer springt, landet im Fluss |
| 35 bis 60 s | Lichtlift zurück, Pad CP-01 wirft auf den Halo, y 60. Von dort sieht man alle sechs Viertel |

## 2. Lageplan

```text
        Norden (−Z). 1 Zeichen = 8 Studs breit, 15 Studs tief
z  −292 |######. ~~~~..^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^#################|
z  −278 |####^...~~~~ .-^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^########|
z  −262 |##^^^... ~~~~..=^^^^^^^^^^^^^^=^^^^^^^^^^^^^b++^^^^^^^^^^^^^^^^^^^^^^^#####|
z  −248 |#^^^^=...~~~~ ..=^^^==================^^^=^^^^=^+==^^^^^^^AAAA^^^^^^^^^^###|
z  −232 |#^^^^=..%%%%%%%%-==========ooo===ooooooo==-===-=^+==-===^^^AAAAAA^^^^^^^^^#|
z  −218 |#^^^^^=...~~~% ..-======%o==-----===--=+oo=====-=+=---=====^^AAAAAAA^^^^^^#|
z  −202 |#^^^^5=-.. ~~~%...=----=%-----....-----+===oo==++==-===========^AAAAA^^^^^#|
z  −188 |^^^^^^==.$.~~G%~~~~     %   ......------+-.--=o=---=======KK=====AAAAA^^^^#|
z  −172 |^^^^^^==...~~~%~~~~    %    ..------...-+-.----oo=--==3==========^AAAAA^^^^|
z  −158 |^^^^^^==...~~~~%..--..-%=-------==-.....-+......=o=-=%=$$+++++++^=^AAAAA^^^|
z  −142 |^^^^^^==...~~%~.......-o--.....====......+-......-oo%-..-------=^++^AAAAA^^|
z  −128 |^^^^^^^=.. ~~~~%.+....-o-..-==.......--..+--==-...%%o..---..-----=^+^AAA^^^|
z  −112 |^^^^^^^=.. ~~~ .%.-++-o-...-==............+.==..%%.-o-......------=^+^^^^^^|
z   −98 |^^^^===^=........%...-o-...   ........  ..+..%%.   .oo...---^^^^--==^+^^^^^|
z   −82 |^^^========--===-%%=.-o-      ..        ..+%%...   .-o-......----===^^d^^^^|
z   −68 |^^^^^=============%-.-o-...         H   .%.  ..==- .-o..........--===^+^^^^|
z   −52 |^^^^=^^^==========%-.-o..  %%%          .+    ...  .o-...........-====^++^^|
z   −38 |^^^^^^^^^=========+=.-o%%----.       ++           ..o-..........--=~~~~=^^^|
z   −22 |^^^^==^^^====U====+%%%--------.      +         ....-o..==.....----==~~==^^^|
z    −8 |^^^^^=^^=========+==-o-----2---.     +         .. .o-.-==---..----====^^==^|
z     8 |^^^^^^==========+===-o-------- ++    +   11      ..o..........-===~~~~=^+^^|
z    22 |^^^^^=========++===--o...---.  ++  +++++        ..o....%%%%% ..-========+^^|
z    38 |^^^^=^^^=====+=====.o-..     ++   $+++++    ..+...o...%~~~~~~%..-~~~-^=+=^^|
z    52 |^^^^^========+===---o.....++.        +.        ...o.. %~~EE~~~ .-~~~-=+-^^^|
z    68 |^^^^=========++---++o.....        ...+...     ....o.%%%%%%%%%%%%---==-+=^^^|
z    82 |^^^======----------..o..    .........S+++aa...  .oo......  ....~4~~--+=^^^^|
z    98 |^^^^=====----------...o..  ..........+.........oo...++.....--$-~~~--+-^^^^^|
z   112 |^^^^^========--.......oo.---..  .....+...  ...o...........+++++++--==^^^^^^|
z   128 |^^^^^^^^=======--........ooo.........+..ooooo+.........--------=======^^^^^|
z   142 |^^^^^^^=====----=^^=.........ooooo............+..---.....-=====^^^^^^^^^^^^|
z   158 |^^^^^^=======----==-..----++.--..-------------.++--....--------=^==^^^^^^^#|
z   172 |#^^^^^^=======-........-++------------------------+----------======^^^^^^^#|
z   188 |#^^AAA^=======--.....-+----------------------------+-------==========^^^^^#|
z   202 |#^^^^^^========----=+=------------==-====---===--$=+=-=^^=============^^^^#|
z   218 |#^^^^^===========++==--------===-================+===6=^^=--==========^^^^#|
z   232 |##^^^^^=========c===================^=====OO=+++=====---==========^^^^^^^##|
z   248 |####^^^^^^^^^^^^===+++++===========^^=====OO=====-=======^^^^^^^^^^^^^^^###|
z   262 |######^^^^^^^^^^^^^^^^========+++++++===^^====^====^^^^^^^^^^^^^^^^^^^#####|
z   278 |########^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^#######|
z   292 |#############^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^##############|
         x−296                              x0                               x+296
```

Legende: `#` außerhalb; leer unter y 5; `.` y 5 bis 25; `-` y 25 bis 45; `=` y 45 bis 70; `^` y 70 bis 100; `A` über 100; `~` Wasser und Fluss; `o` Glimmer Round; `+` andere Wege; `%` Brücken und Wandtreppen; `1` bis `6` Fangstellen; `$` Verkauf; `S` Spawn; `a` bis `d` Landefelder PAD-1 bis PAD-4 (teils vom Weg verdeckt);
`H` Star Heart; `U` Old Lumen; `K` Prism Cathedral; `E` Everbloom; `G` Great Chime; `O` Star Organ. Höhlen sind hier nicht zu sehen, im Bild sind sie gepunktet.

### 2.1 Die sechs Viertel

Grenzen sind Orientierung, keine Wände.

| Viertel | Mitte (x, z) | Höhe | Wahrzeichen (eigene Höhe, Oberkante) | Farbe | Instrument | Fangstelle |
|---|---|---|---|---|---|---|
| **1 Hollow Camp** | (0, 10) | −38 bis 60 | The Star Heart, 158, y 162 | Rosa im Herz, Flieder | Harfe, Herzschlag | Crystal Garden |
| **2 Lantern Caverns** | (−205, −10) | −38 bis 112 | Old Lumen, 116, y 112 | Türkis, warme Laternen | Marimba, Tropfen | Glow Cave |
| **3 Prism Ridge** | (180, −180) | 24 bis 148 | Prism Cathedral, 84, y 148 | Himmelblau, Regenbogen | Glasorgel | Prism Steps |
| **4 Mirror Springs** | (215, 50) | −38 bis 92 | The Everbloom, 108, y 75 | Perlweiß, Wasserblau | Vibraphon, Dampf | Mirror Springs |
| **5 Echo Gorge** | (−180, −210) | −38 bis 128 | The Great Chime, 166 mit Bogen, y 128 | Mint | tiefe Glocke, Echo | Secret Geode (versteckt) |
| **6 Starfall Terrace** | (10, 230) | 12 bis 146 | The Star Organ, 80, y 146 | Pfirsich, Nachtblau | Orgel, Spieluhr | Star Perch (versteckt) |

Das Star Heart bleibt klar das höchste Ding. Seine Oberkante liegt 14 Studs über der Kathedrale, dazu steigt ein dünner Lichtfaden bis y 230. Die anderen fünf erkennt man an Umriss und Farbe.
Beim Great Chime zählt der ganze Bau vom Fluss bis zum Bogen (166). Über seinen Füßen am Plateau sind es noch 60 bis 90.

## 3. Relief

### 3.1 So entsteht das Gelände

80 Formen, in dieser Reihenfolge. Alle Zahlen stehen in `Hollow3Plan.SHAPES`, die Formeln im Kopf der Datei.

1. **`rim`**: Der Kessel. Vom Rand nach innen fallen fünf Stufen: y 95, 70, 45, 25 und 8. Dazwischen Klippen mit rund 60°. Der Verlauf ist gewellt, damit Buchten entstehen und keine Stadiontreppe.
2. **`waves`**: weiche Wellen, ±4 Studs, überall. Auf der Lantern Mesa ±9.
3. **Große Formen**: Glow Knoll (y 36), Lantern Mesa (rund y 56), Prism Ridge (bis y 116) mit Lookout (y 126), Bank der Kathedrale (y 64), Starfall Terrace (y 34 bis 66 in drei Stufen).
4. **Rippen, Krater, Türme**: vier Felsrippen trennen die Viertel und verdecken das nächste. Shard Crater (184, −56), Moss Bowl (−156, 178), Trichter am Skylight (70, 12). 14 Karsttürme, y 42 bis 104.
5. **Wasserformen**: Moonwell, vier Becken, Echo Gorge in zwei Schnitten (oben 70 breit mit Simsen auf y 14, unten 24 breit bis y −38), Seitenarm.
6. **Ebene Plätze**: Plaza, Kiosk, Garten, Fuß des Herzens, Spawn-Sims.
7. **`road`**: Jeder Weg bekommt sein eigenes Bett mit festen Höhen. Darum ist kein Weg steiler als 28°.
8. **Landefelder** zuletzt, ganz eben.

### 3.2 Höhenprofil je Viertel (nur Oberfläche, y in Studs)

| Viertel | Mitte (x, z), Radius | tiefster | 10 % | Mitte | 90 % | höchster | Schnitt West nach Ost, alle 20 Studs | Schnitt Nord nach Süd |
|---|---|---|---|---|---|---|---|---|
| Hollow Camp | (0, 0), 80 | −8 | −1 | 1 | 9 | 36 | 36 / 15 / 2 / −1 / 0 / 0 / 0 / −5 / −4 | 4 / 4 / 3 / 2 / 0 / 0 / 1 / 8 / 12 |
| Lantern Caverns | (−205, −10), 85 | 14 | 32 | 56 | 76 | 98 | 98 / 77 / 71 / 67 / 51 / 56 / 51 / 56 / 30 | 14 / 60 / 52 / 55 / 54 / 49 / 56 / 55 / 56 |
| Prism Ridge | (180, −170), 100 | 6 | 24 | 64 | 106 | 126 | 53 / 41 / 56 / 64 / 64 / 64 / 64 / 55 / 111 / 109 / 96 | 84 / 104 / 106 / 62 / 64 / 64 / 47 / 25 / 26 / 24 / 8 |
| Mirror Springs | (215, 60), 90 | −38 | −37 | 34 | 75 | 99 | 18 / −38 / −33 / −38 / 18 / 34 / 37 / 41 / 94 | 40 / 42 / 48 / 44 / 36 / 26 / 24 / 24 / 56 / 84 |
| Echo Gorge | (−180, −210), 90 | −38 | −38 | 14 | 72 | 97 | 82 / 69 / 14 / −38 / −38 / 14 / 49 / 43 / 48 / 43 | 77 / 15 / 14 / 14 / −21 / −37 / −25 / 4 / 11 |
| Starfall Terrace | (10, 230), 110 | 10 | 22 | 48 | 92 | 99 | 49 / 46 / 47 / 50 / 62 / 69 / 69 / 66 / 66 / 62 / 49 / 46 | 10 / 16 / 34 / 44 / 45 / 57 / 67 / 66 / 90 |

### 3.3 Drei Ebenen übereinander

| Stelle | (x, z) | unten | Mitte | oben |
|---|---|---|---|---|
| heart | (23, −77) | `cave:root_hall` y −38 | `ground` y 5 | `bridge:halo` y 60 |
| west_round | (−122, −29) | `cave:lantern_way` y −2 | `ground` y 32 | `bridge:heart_bridge` y 58 |
| river_west | (−92, −46) | `cave:river` y −38 | `ground` y 6 | `bridge:heart_bridge` y 59 |
| lantern | (−204, −30) | `cave:lantern_hall` y −4 | `ground` y 57 | `landmark:old_lumen` y 94 |
| gorge | (−206, −231) | `ground` y −38 | `bridge:high_ribbon` y 50 | `island:echo_stone_a` y 84 |
| chime | (−183, −194) | `ground` y −38 | `bridge:echo_steps` y −12 | `arch:great_chime_arch` y 128 |
| prism_round | (112, −134) | `cave:mine_way` y 25 | `ground` y 52 | `bridge:prism_bridge` y 64 |
| cathedral | (170, −190) | `cave:gem_mine` y 26 | `ground` y 64 | `landmark:prism_cathedral` y 100 |
| moonwell | (162, 68) | `ground` y −38 | `bridge:moon_arch` y 23 | `landmark:everbloom` y 48 |
| organ | (40, 250) | `cave:maze_b` y 12 | `ground` y 66 | `landmark:star_organ` y 132 |
| gull | (−48, 225) | `cave:maze_a` y 12 | `ground` y 46 | `island:gull_rock` y 96 |

„landmark“ heißt: begehbarer oder sichtbarer Teil des Wahrzeichens über dem Boden, zum Beispiel der Hut von Old Lumen auf y 94 bis 112. Bei Lantern liegt unter der Halle auf y −38 noch der Fluss, das sind vier Ebenen.

### 3.4 Höhlen

Alle Höhlen sind **aus dem Terrain geschnitzt**. Ihr Dach ist der gewachsene Fels, mindestens 10 Studs dick. Nur zwei Dächer bestehen aus Teilen: der Felskranz über dem Moonwell und der Hut von Old Lumen über seinem Schacht.
Tropfsteine, Säulen und Leuchtfäden sind Teile und kommen danach.

| Höhle | Form | Lage | Maße |
|---|---|---|---|
| `river` | Gang | (134, −38, 46) → (96, −38, 40) → (40, −38, −20) → (−8, −38, −64) → (−62, −38, −62) → (−122, −38, −40) → (−184, −38, −46) → (−200, −38, −112) | 26 breit, 19 hoch |
| `root_hall` | Kuppel | (−8, −64) | Boden −38, Radius 40, 24 hoch |
| `skylight` | Schacht | (70, 12) | Radius 8, y −26 bis 6 |
| `root_well` | Schacht | (−26, −84) | Radius 6, y −24 bis 24 |
| `glow_cave` | Kuppel | (−78, −8) | Boden 0, Radius 23, 20 hoch |
| `glow_mouth` | Gang | (−48, 0, 8) → (−64, 0, −1) | 18 breit, 14 hoch |
| `lantern_way` | Gang | (−94, 0, −12) → (−122, −2, −27) → (−170, −4, −27) | 14 breit, 13 hoch |
| `lantern_hall` | Kuppel | (−190, −25) | Boden −4, Radius 28, 34 hoch |
| `lantern_sinkhole` | Schacht | (−192, −20) | Radius 13, y 16 bis 70 |
| `lantern_well` | Schacht | (−174, −36) | Radius 5, y 8 bis 70 |
| `wishing_well` | Schacht | (−190, −46) | Radius 5, y −24 bis 2 |
| `spore_hall` | Kuppel | (−222, 36) | Boden −6, Radius 22, 24 hoch |
| `spore_way` | Gang | (−200, −4, −8) → (−216, −6, 22) | 14 breit, 13 hoch |
| `drip_hall` | Kuppel | (−240, −64) | Boden −2, Radius 20, 22 hoch |
| `drip_way` | Gang | (−208, −4, −36) → (−230, −2, −56) | 14 breit, 13 hoch |
| `drip_out` | Gang | (−240, −2, −76) → (−240, 5, −92) → (−226, 14, −108) | 14 breit, 13 hoch |
| `lantern_out` | Gang | (−222, −6, 52) → (−202, 6, 92) → (−172, 17, 118) → (−146, 22, 122) | 14 breit, 13 hoch |
| `gem_mine` | Kuppel | (168, −188) | Boden 26, Radius 21, 23 hoch |
| `mine_way` | Gang | (92, 24, −112) → (122, 25, −146) → (152, 26, −178) | 14 breit, 13 hoch |
| `mine_well` | Schacht | (180, −176) | Radius 5, y 40 bis 72 |
| `geode_door` | Gang | (−222, 14, −206) → (−246, 14, −206) | 12 breit, 11 hoch |
| `geode` | Kuppel | (−256, −206) | Boden 14, Radius 17, 18 hoch |
| `maze_in` | Gang | (−20, 17, 156) → (−22, 14, 188) | 12 breit, 11 hoch |
| `maze_a` | Gang | (−22, 14, 188) → (−62, 12, 208) → (−32, 12, 244) → (14, 12, 216) → (−22, 14, 188) | 11 breit, 11 hoch |
| `maze_b` | Gang | (14, 12, 216) → (56, 14, 198) → (76, 13, 230) → (38, 12, 250) → (14, 12, 216) | 11 breit, 11 hoch |
| `worm_hall` | Kuppel | (−32, 244) | Boden 12, Radius 16, 18 hoch |
| `maze_well` | Schacht | (56, 198) | Radius 5, y 20 bis 72 |

- Jede große Halle hat **mindestens zwei Ausgänge**. Glow Cave: Mund und Lantern Way. Lantern Hall: Glow Cave, Schacht, Wunschbrunnen, Spore Hall, Drip Hall. Gem Mine: Tunnel und Lift. Irrgarten: Eingang und Lift. Fluss: Moonwell, Skylight, Root Well, Wunschbrunnen, Schlucht.
- Die Secret Geode hat einen Eingang, sie ist nur 34 breit und vom Eingang ganz zu sehen.
- Leitlicht: Im Gang sieht man immer das Licht der nächsten Halle. Boden-Leuchtsteine stehen alle 12 Studs auf der **rechten** Seite Richtung Ausgang.
- Alter Plan der Glow Cave (Wände aus Teilen) entfällt. Lage, Boden und Mund bleiben gleich.

### 3.5 Brücken, Bögen, Inseln

| Brücke | Breite | Verlauf |
|---|---|---|
| `chime_bridge` | 12 | (−112, 46, −150) → (−108, 48, −182) → (−104, 48, −214) |
| `heart_bridge` | 8 | (−150, 56, −18) → (−122, 58, −29) → (−92, 59, −45) → (−43, 60, −62) |
| `halo` | 9 | (28, 60, −64) → (17, 60, −89) → (−8, 60, −100) → (−33, 60, −89) → (−44, 60, −64) → (−33, 60, −39) → (−8, 60, −28) → (17, 60, −39) → (28, 60, −64) |
| `prism_bridge` | 8 | (28, 60, −66) → (70, 63, −98) → (102, 64, −118) → (134, 64, −162) |
| `high_ribbon` | 8 | (−138, 62, −226) → (−154, 69, −227) → (−168, 66, −228) → (−206, 50, −231) → (−248, 65, −238) → (−262, 72, −240) |
| `moon_arch` | 8 | (118, 18, 66) → (160, 23, 69) → (208, 27, 70) |
| `moonstair` | 7 | (136, 17, 70) → (133, 4, 44) → (147, −9, 23) → (173, −22, 21) → (194, −34, 40) |
| `echo_steps` | 7 | (−178, 14, −146) → (−184, −10, −190) → (−198, −34, −236) |
| `vine_walk` | 7 | (−154, 57, −52) → (−154, 70, −76) → (−168, 72, −120) → (−196, 74, −146) |

Bögen: `great_chime_arch` über der Schlucht, `moon_gate` am Rampenfuß, `prism_gate` und `lantern_gate` am Rundweg, `organ_gate` am Terrassenweg, `steam_arch` am Quellenweg. Man geht unter allen hindurch.

| Insel | Mitte (x, y, z) | Radius |
|---|---|---|
| `star_perch` | (128, 112, 222) | 13 |
| `step_1` | (76, 130, 232) | 4 |
| `step_2` | (90, 125, 230) | 4 |
| `step_3` | (103, 119, 227) | 4 |
| `echo_stone_a` | (−206, 84, −232) | 9 |
| `echo_stone_b` | (−240, 100, −214) | 7 |
| `lantern_rock` | (−146, 92, 4) | 9 |
| `prism_shard` | (116, 104, −218) | 9 |
| `nap_rock` | (66, 40, −24) | 9 |
| `bath_rock` | (206, 62, 8) | 8 |
| `gull_rock` | (−48, 96, 226) | 9 |
| `heart_shards` | (−8, 98, −64) | 48 |

`heart_shards` sind neun Scherben, die um das Star Heart kreisen. Sie tragen niemanden. Alle anderen stehen still, sonst fällt man beim Landen.

### 3.6 Rand

| Art | Wo | Was man sieht |
|---|---|---|
| **CrystalWall** | Ecken und je ein Teil aller Seiten | Drusenzähne, 20 bis 44 hoch, innen leuchtend, außen dunkel |
| **StarEdge** | Mitte Norden, Osten, Süden, Westen | niedrige Kante, dahinter Sterne, Nebelmeer, ferne Kristallberge. Alle 60 Studs eine Bank oder ein Fernrohr |
| **RiverGate** | Nordwest, x −252 bis −204 | Der Fluss stürzt 40 Studs in den Nebel |

Unsichtbare Wand wie auf der Wiese, y −84 bis 190, auch vor dem Flusstor. Kulisse: Nebelfläche Ø 2.600 auf y −76, drei andere, dunkle Drusen als Silhouette im Abstand 450 bis 800, Mondplanet Lumi wie im alten Plan.

## 4. Wasser

Ein einziges System, 140 Studs Gefälle von der Quelle bis zum Nebel.

| Teil | Art | Verlauf | Maß |
|---|---|---|---|
| `moonmelt` | Becken | (252, 64, −32) | 32 × 28 |
| `fall_1` | Wasserfall | (247, 64, −16) → (245, 50, −8) | 9 breit |
| `mirror_1` | Becken | (244, 50, 8) | 32 × 28 |
| `fall_2` | Wasserfall | (239, 50, 23) → (236, 36, 32) | 9 breit |
| `mirror_2` | Becken | (232, 36, 48) | 30 × 28 |
| `fall_3` | Wasserfall | (227, 36, 64) → (224, 26, 71) | 10 breit |
| `mirror_3` | Becken | (218, 26, 86) | 36 × 28 |
| `spill` | Bach | (204, 26, 79) → (200, 26, 73) → (195, 18, 67) | 7 breit |
| `moonfall` | Wasserfall | (195, 18, 67) → (188, −36, 62) | 12 breit |
| `moonwell` | Becken | (164, −36, 50) | 68 × 64 |
| `under_river` | Bach | (134, −36, 46) → (96, −36, 40) → (40, −36, −20) → (−8, −36, −64) → (−62, −36, −62) → (−122, −36, −40) → (−184, −36, −46) → (−200, −36, −112) → (−192, −36, −186) → (−229, −36, −304) | 16 breit |
| `echo_spring` | Wasserfall | (−28, 46, −200) → (−36, 23, −196) | 10 breit |
| `echo_brook` | Bach | (−36, 23, −196) → (−84, 6, −182) → (−134, −13, −180) → (−178, −30, −178) | 8 breit |
| `geode_gate` | Wasserfall | (−229, −36, −304) → (−233, −76, −318) | 20 breit |
| `glow_puddle` | Becken | (−78, 0, −8) | 10 × 10 |
| `drip_lake` | Becken | (−240, −1, −64) | 22 × 18 |

- Wasser ist überall **höchstens 2,5 tief** und besteht aus Teilen, wie auf der Wiese. Man watet, niemand schwimmt oder ertrinkt.
- **Becken** sind warm: Dampf, 3 Farben Wasser, Sinterrand mit Muschelstufen. Man rutscht von Becken zu Becken (GT-04).
- **Moonfall** ist der große Klang im Osten: 54 Studs in den Cenote. Dahinter liegt ein Versteck.
- **Unter dem Star Heart** wird der Fluss zur Root Hall. Die Wurzeln schlagen im Herztakt.
- Neben dem Fluss läuft ein Kai auf y −35 (`RiverWalk`). Drei Boote fahren mit 7 Studs/s, eine Richtung dauert rund 85 s.
- **Echo Brook** fällt durch den Seitenarm unter der Chime Bridge hindurch in die Schlucht.

## 5. Die Viertel im Einzelnen

Alle Orte als (x, y, z). y ist gerechnet, vor dem Bau mit `--list` neu ausgeben.

### 5.1 Hollow Camp

- **Gefühl:** ankommen, durchatmen, staunen. Das einzige Viertel mit freier Mitte.
- **The Star Heart** (−8, 4, −64): Kristallgruppe Ø 48. Ein Hauptkristall, 158 hoch, unten 30 breit, mit rosa Kern. Acht Blätter, 40 bis 96 hoch, nach außen geneigt. Zwölf Dornen am Fuß, vorn 14 Studs Lücke. Doppelschlag alle 3 s, bei vier Spielern im Kreis alle 2 s.
- **The Halo:** Ringweg auf y 60, Radius 36. Hinauf per CP-01 oder LL-01, hinunter per GT-01 oder Sprung.

**Schauplätze**
- **`split_geode`** (−2, 0, 22), 70 × 16 × 48 (x, y, z): Die Plaza liegt in einer aufgeschnittenen Riesendruse: zwei Schalenhälften, 16 hoch, Innenseite voller Kristallzähne. Vier breite Lücken für die Wege, nach Norden ganz offen zum Star Heart.
- **`camp_tents`** (−60, 12, 88), 34 × 12 × 24 (x, y, z): Fünf Zelte aus Leuchtstoff, Wäscheleine, Suppentopf.
- **`root_hall`** (−8, −38, −64), 68 × 22 × 68 (x, y, z): Halle unter dem Star Heart: acht leuchtende Wurzeln tragen die Decke, Boote gleiten hindurch.

**Verstecke**
- **`listening_stones`** (62, 2, −54): Zwei Sitzsteine, hier hört man den Herzschlag am lautesten. Splitter.
- **`under_the_ledge`** (−46, −2, 66): Nische unter dem Sims, hinter Leuchtvorhang. Goldkapsel.
- **`root_nook`** (16, −38, −84): Zwischen den Wurzeln des Star Heart, am Fluss. Splitter.
- **`nap_rock_top`** (66, 40, −24): Schwebefels über dem Garten, per Pad CP-09. Aussicht und Splitter.

**Szenen**

| Szene | Ort | Tag | Nacht | Wer | Neu zu bauen |
|---|---|---|---|---|---|
| `camp_choir` | (−6, 0, 14) | macht Musik | tanzt im Kreis | 5 × Chimbo, Glintle | Gestell mit 5 Kristallglocken |
| `camp_soup` | (−60, 12, 88) | steht an | sitzt zusammen | 5 × Prizzle | Suppentopf Ø 5 mit Leuchtdampf |
| `camp_xylo` | (12, 9, 114) | hüpft reihum | hüpft reihum | 4 × Chimbo, Prizzle | nichts |
| `camp_heart_hug` | (18, 4, −36) | sitzt zusammen | schläft als Haufen | 6 × Glintle, Prizzle | nichts |
| `camp_boat_race` | (−8, −36, −62) | macht ein Wettrennen | schwimmt im Kreis | 4 × Glintle | 4 Schalenboote |

- **Requisiten:** Kristallbeete, Zelte, 14 Wegleuchten, Bänke aus Drusenschalen, fünf Karsttürme im Norden (Kletterblick, Nester für Flapsi).
- **Fangstelle:** `hollow_garden` wie im alten Plan. **Spielzeug:** CP-01, CP-02, CP-09, LL-01, LL-02, LL-12, GT-01, XY-01.

### 5.2 Lantern Caverns

- **Gefühl:** Höhlenabenteuer mit Nachtlicht. Unten eng und türkis, oben ein Dorf unter Laternen.
- **Old Lumen** (−192, −4, −20): Ein Riesenlaternenpilz wächst in der Halle, durch das Loch in der Decke, bis über die Mesa. Stiel Ø 14 bis 20, Hut Ø 46 auf y 94 bis 112. Unter dem Hut hängen 40 Laternenwaben, sie glühen wie ein Fenster. Hinauf per LL-05.
- **Höhlenrunde:** Glow Cave → Lantern Hall → Spore Hall → Ausgang am Rundweg (−146, 22, 122). 18 s, Abzweig zur Drip Hall und zur Schlucht.

**Schauplätze**
- **`mushroom_stairs`** (−170, 52, 30), 30 × 18 × 30 (x, y, z): Neun Riesenpilze als Treppe, jeder Hut federt.
- **`spore_bath`** (−222, −6, 36), 40 × 22 × 40 (x, y, z): Pilzhalle mit warmem Leuchtsee und Sporenregen.
- **`lantern_market`** (−224, 55, 8), 34 × 14 × 26 (x, y, z): Drei Stände unter Laternen, Dach aus Pilzhüten.

**Verstecke**
- **`behind_the_drips`** (−254, −2, −70): Hinterzimmer hinter einem Tropfvorhang. Goldkapsel.
- **`hat_attic`** (−200, 94, −20): Dachboden im Hut von Old Lumen, Luke von oben. Splitter.
- **`lantern_rock_top`** (−146, 92, 4): Schwebefels, Absprung vom Hut. Aussicht und Splitter.
- **`spore_shelf`** (−238, −6, 44): Regal hinter den Riesenpilzen. Splitter.

**Szenen**

| Szene | Ort | Tag | Nacht | Wer | Neu zu bauen |
|---|---|---|---|---|---|
| `lantern_trampoline` | (−170, 52, 30) | hüpft reihum | hüpft reihum | 5 × Fungloo | nichts |
| `lantern_stall` | (−224, 55, 8) | steht an | tanzt im Kreis | 5 × Fungloo, Flapsi | Marktstand 6 × 7 × 4 |
| `lantern_bath` | (−222, −6, 36) | springt ins Wasser | schwebt in Blasen | 5 × Fungloo, Glintle | nichts |
| `lantern_dizzy` | (−186, 51, 132) | spielt Fangen | spielt Fangen | 4 × Flapsi | nichts |
| `lantern_nap` | (−240, −2, −52) | schläft als Haufen | sitzt zusammen | 5 × Fungloo | Mooskissen |

- **Requisiten:** Pilzbüschel in vier Größen, Laternen an Ketten, Leitern aus Wurzeln, Moos auf jeder Stufe, Kinderzeichnungen aus Leuchtstrichen an den Wänden. Sie zeigen den Weg zur Schlucht.
- **Fangstelle:** `hollow_cave`. **Spielzeug:** CP-03, LL-03, LL-04, LL-05, GR-02, SP-A.

### 5.3 Prism Ridge

- **Gefühl:** hinauf ins Licht. Kühl, hell, feierlich, aber mit albernen Bergleuten.
- **Prism Cathedral** (172, 64, −184): Sieben gebündelte Kristallsäulen, 50 bis 84 hoch, innen hohl. Ein Wendelweg, 6 breit, führt in zweieinhalb Runden zur Galerie auf y 128. Auf halber Höhe das Rosenfenster. Boden zeigt wandernde Regenbögen.
- **Lookout** (232, 126, −206): höchster Boden des Ortes. Start für die längste Rutsche und das längste Gleitband.

**Schauplätze**
- **`gem_mine`** (164, 26, −186), 42 × 22 × 42 (x, y, z): Kristallkammer wie Naica: 12 Balken von 14 bis 22 Studs quer durch den Raum, Gleise, Loren.
- **`rainbow_mirrors`** (212, 43, −118), 34 × 20 × 24 (x, y, z): Vier drehbare Prismen auf Sockeln, werfen Regenbögen auf die Kathedrale.
- **`lookout_crown`** (232, 126, −206), 24 × 18 × 24 (x, y, z): Kristallkranz auf dem höchsten Punkt, Fernrohr, Startplatz.

**Verstecke**
- **`rose_window`** (170, 112, −198): Sitz im Rosenfenster der Kathedrale. Goldkapsel.
- **`mine_pocket`** (180, 26, −192): Seitenkammer der Mine, krabbelhoch. Splitter.
- **`prism_shard_top`** (116, 104, −218): Schwebescherbe, Absprung vom Band GR-01. Aussicht und Splitter.

**Szenen**

| Szene | Ort | Tag | Nacht | Wer | Neu zu bauen |
|---|---|---|---|---|---|
| `prism_painters` | (212, 43, −118) | sitzt zusammen | sitzt zusammen | 4 × Prizzle | 4 Staffeleien |
| `prism_miners` | (160, 26, −186) | zieht als Polonaise | schläft als Haufen | 5 × Glintle, Chimbo | Lore voller Knöpfe |
| `prism_slide_crew` | (92, 2, −44) | rutscht und schwebt hinauf | sitzt zusammen | 4 × Prizzle, Chimbo | nichts |
| `prism_conga` | (74, 46, −226) | zieht als Polonaise | tanzt im Kreis | 6 × Chimbo, Glintle | nichts |

- **Requisiten:** Prismengruppen, blasse Kristallbäume, Schneisen mit Regenbogenfleck, Gleisreste, Shard Crater mit einem halb versunkenen Stern.
- **Fangstelle:** `hollow_prism` auf der Westseite der Bank. **Spielzeug:** CP-04, CP-05, LL-06, LL-07, GT-02, GR-01.

### 5.4 Mirror Springs

- **Gefühl:** Badetag. Dampf, Plätschern, Spiegelungen, alle haben ein Handtuch.
- **The Everbloom** (164, −33, 50): Kristallblume auf der Insel im Cenote. Der Stängel steigt aus der Tiefe, die Blüte Ø 44 öffnet sich auf y 48 bis 75 über dem Rand. Drei Lagen aus sechs Blättern. Alle 60 s atmet sie eine Dampfwolke aus.
- **Moonwell:** runder Cenote, Ø 64, Rand y 18, Wasser y −36. Wendeltreppe an der Wand, Brücke `moon_arch` quer darüber, neun Kronleuchter.

**Schauplätze**
- **`chandelier_ring`** (164, 12, 50), 76 × 24 × 72 (x, y, z): Felskranz über dem Cenote mit neun hängenden Kronleuchtern aus Kristall.
- **`mirror_garden`** (206, 62, 182), 50 × 14 × 40 (x, y, z): 22 Spiegelkristalle, 6 bis 12 hoch, als kleiner Irrgarten.
- **`steam_pools`** (244, 48, 8), 60 × 30 × 130 (x, y, z): Vier Badebecken in Stufen mit Sinterrändern und Wasserfällen.

**Verstecke**
- **`behind_moonfall`** (192, −34, 58): Hinter dem Wasserfall im Moonwell. Goldkapsel.
- **`petal_bed`** (164, 70, 50): Bett in der Blüte des Everbloom. Splitter.
- **`mirror_middle`** (212, 59, 186): Mitte des Spiegelgartens, nur ein Spiegel ist eine Tür. Splitter.
- **`bath_rock_top`** (206, 62, 8): Schwebende Badewanne, per Pad CP-10. Aussicht und Splitter.

**Szenen**

| Szene | Ort | Tag | Nacht | Wer | Neu zu bauen |
|---|---|---|---|---|---|
| `springs_spa` | (244, 50, 8) | sitzt zusammen | schwebt in Blasen | 5 × Chimbo, Glintle | Handtuchständer |
| `springs_divers` | (172, −36, 66) | springt ins Wasser | schwimmt im Kreis | 5 × Glintle | nichts |
| `springs_mirrors` | (206, 62, 182) | spielt Verstecken | tanzt im Kreis | 5 × Prizzle, Glintle | nichts |
| `springs_ballet` | (232, 36, 48) | schwimmt im Kreis | schwimmt im Kreis | 5 × Chimbo | nichts |

- **Requisiten:** Sinterstufen, Spiegelblätter, Badezuber, Seifenschalen, Perlmuttkiesel, runde Kristallbäume am Hang.
- **Fangstelle:** `hollow_springs` im untersten Becken. **Spielzeug:** CP-06, CP-10, LL-08, GT-04, SP-B.

### 5.5 Echo Gorge

- **Gefühl:** Tief, weit, windig. Wer ruft, bekommt Antwort.
- **The Great Chime** (−193, y 74 bis 108, −193): Glocke aus Kristall, Ø 24, hängt am Felsbogen über der Schlucht. Sie schlägt bei jedem Tag- und Nachtwechsel und wenn jemand an den Seilen zieht. Jeder Schlag lässt die Kristalle der Schlucht von unten nach oben aufleuchten.
- **Drei Ebenen:** Fluss (y −36), Simse (y 14, je rund 12 bis 14 breit), Plateau (y 43 bis 72) mit Hängebrücke.
- **Geheimnis:** Drei Schläge der Glocke öffnen die Tür zur Secret Geode für alle. Einmal gefunden, bleibt sie für diesen Spieler offen.

**Schauplätze**
- **`echo_ledges`** (−228, 14, −166), 20 × 20 × 60 (x, y, z): Simse mit Echotrichtern aus Kristall.
- **`bell_ropes`** (−152, 70, −236), 26 × 30 × 26 (x, y, z): Drei lange Seile zur Glocke, drei Spieler läuten zusammen.
- **`river_gate`** (−224, −36, −286), 30 × 60 × 30 (x, y, z): Tor aus zwei Kristallzähnen, dahinter stürzt der Fluss in den Nebel.

**Verstecke**
- **`secret_geode`** (−256, 14, −206): Versteckte Fangstelle, Tür in der Felswand. Fangstelle.
- **`bell_mouth`** (−193, 76, −193): Im Inneren der Glocke, hinauf über EP-03. Goldkapsel.
- **`brook_cave`** (−48, 17, −190): Hinter dem Wasserfall am Bachanfang. Splitter.
- **`gate_ledge`** (−252, 14, −268): Letzter Sims vor dem Flusstor, Blick in den Nebel. Aussicht und Splitter.

**Szenen**

| Szene | Ort | Tag | Nacht | Wer | Neu zu bauen |
|---|---|---|---|---|---|
| `gorge_echo_class` | (−168, 14, −152) | macht Musik | macht Musik | 4 × Chimbo, Flapsi | nichts |
| `gorge_bellringers` | (−152, 70, −236) | hüpft reihum | schläft als Haufen | 5 × Chimbo | 3 Glockenseile |
| `gorge_kites` | (−244, 14, −258) | spielt Fangen | sitzt zusammen | 4 × Flapsi, Glintle | nichts |
| `gorge_raft` | (−212, −36, −248) | macht ein Wettrennen | schwimmt im Kreis | 4 × Glintle, Fungloo | 4 Schalenboote |

- **Requisiten:** Echotrichter, Windglocken, hängende Ranken, Bänder aus Mintkristall in der Wand, Nester auf den Simsen.
- **Fangstelle:** `hollow_geode`. **Spielzeug:** EP-01 bis EP-04, LL-09, GT-05.

### 5.6 Starfall Terrace

- **Gefühl:** Picknick unter Sternen auf einer riesigen Orgel.
- **The Star Organ** (44, 66, 240): Bündel aus 60 Basaltsäulen, bis 80 hoch, vorn neun leuchtende Pfeifen. Oben die Sternwarte mit offener Kuppel. Von außen sieht sie wie Fels aus.
- **Glühwürmchen-Irrgarten** unter den Terrassen: zwei Schleifen auf y 12 bis 14. An jeder Gabel leuchten die Fäden auf der richtigen Seite dichter.
- **Star Perch** (128, 112, 222): schwebende Insel. Vom Camp aus nur ein heller Stern, der nie funkelt. Weg: Orgel hinauf, drei Trittscherben hinab.

**Schauplätze**
- **`organ_steps`** (2, 55, 214), 46 × 24 × 34 (x, y, z): Basaltstufen in Sechsecken, jede Stufe ein Ton.
- **`worm_hall`** (−32, 12, 244), 32 × 18 × 32 (x, y, z): Bücherei unter tausend Leuchtfäden.
- **`star_camp`** (−96, 45, 222), 36 × 14 × 30 (x, y, z): Lager mit Teleskopen, Decken und Sternfeuer.

**Verstecke**
- **`observatory`** (44, 132, 240): Sternwarte in der Orgel, Tür zwischen den Pfeifen. Aussicht und Splitter.
- **`star_perch`** (128, 112, 222): Versteckte Fangstelle, schwebende Insel. Fangstelle.
- **`worm_library`** (−44, 12, 250): Leseecke der Glühwürmchen. Goldkapsel.
- **`last_bench`** (110, 94, 278): Bank an der Sternenkante. Aussicht und Splitter.

**Szenen**

| Szene | Ort | Tag | Nacht | Wer | Neu zu bauen |
|---|---|---|---|---|---|
| `star_organists` | (2, 55, 214) | hüpft reihum | macht Musik | 5 × Chimbo, Prizzle | nichts |
| `star_wishers` | (−96, 45, 222) | tanzt im Kreis | sitzt zusammen | 6 × Glintle | Sternfeuer, keine Flamme |
| `star_readers` | (−32, 12, 244) | sitzt zusammen | sitzt zusammen | 4 × Flapsi, Fungloo | Bücherstapel |
| `star_parade` | (16, 66, 254) | zieht als Polonaise | schwebt in Blasen | 6 × Prizzle, Chimbo | nichts |

- **Requisiten:** Basaltstufen, Decken, Fernrohre, Leuchtlaternen an Fäden, Wunschbänder an den Kristallbäumen.
- **Fangstelle:** `hollow_perch`. **Spielzeug:** CP-07, CP-08, CP-11, LL-10, LL-11, GT-03, GR-03, SP-C, XY-02.

## 6. Wege und Zeiten

Tempo 16 Studs/s, ohne Spielzeug.

| Weg | Breite | Länge | Sekunden | steilste Stelle | y | Art |
|---|---|---|---|---|---|---|
| GlimmerRound | 10 | 1069 | 66,8 | 24° | 16 bis 54 | Rundweg |
| SpawnRamp | 14 | 86 | 5,4 | 19° | 0 bis 12 |  |
| SouthGate | 8 | 52 | 3,3 | 8° | 12 bis 16 |  |
| PadArm | 8 | 22 | 1,4 | 0° | 12 bis 12 |  |
| KioskArm | 8 | 17 | 1,1 | 0° | 0 bis 0 |  |
| GardenArm | 8 | 24 | 1,5 | 0° | 0 bis 0 |  |
| CaveArm | 8 | 53 | 3,3 | 3° | 0 bis 0 |  |
| WestGate | 8 | 127 | 7,9 | 28° | 0 bis 26 |  |
| EastGate | 8 | 107 | 6,7 | 17° | 0 bis 20 |  |
| NorthGate | 8 | 263 | 16,4 | 18° | 0 bis 52 |  |
| LanternClimb | 7 | 203 | 12,7 | 26° | 26 bis 56 |  |
| GorgeWay | 7 | 72 | 4,5 | 23° | 14 bis 42 |  |
| CathedralWay | 7 | 51 | 3,2 | 19° | 52 bis 64 |  |
| RidgeWalk | 7 | 154 | 9,6 | 24° | 64 bis 92 |  |
| SpringsWay | 7 | 369 | 23,0 | 23° | 16 bis 92 |  |
| StarfallWay | 7 | 167 | 10,4 | 23° | 16 bis 66 |  |
| MesaWay | 7 | 142 | 8,9 | 24° | 18 bis 60 |  |
| StarlineWalk | 6 | 215 | 13,4 | 4° | 60 bis 66 | Trittsteine |
| NorthPadWay | 7 | 114 | 7,1 | 20° | 54 bis 78 |  |
| RiverWalk | 7 | 431 | 26,9 | 0° | −35 bis −35 | Höhle |
| LanternRound | 7 | 294 | 18,4 | 16° | −6 bis 22 | Höhle |
| MazeRound | 7 | 223 | 14,0 | 5° | 12 bis 17 | Höhle |
| MineWay | 7 | 104 | 6,5 | 1° | 24 bis 26 | Höhle |

| Strecke | Studs | Sekunden |
|---|---|---|
| Spawn → Crystal Garden | 83 | 5 |
| Spawn → Glow Cave | 163 | 10 |
| Spawn → Prism Steps über EastGate | 375 | 23 |
| Spawn → Mirror Springs | 293 | 18 |
| Spawn → Star Organ | 280 | 18 |
| Spawn → Rand der Echo Gorge | 459 | 29 |
| Spawn → Lantern Mesa | 310 | 19 |
| Spawn → Star Heart | 120 | 8 |
| Plaza → Nordrand (PAD-2) | 434 | 27 |
| Glimmer Round, ganze Runde | 1069 | 67 |
| Rand zu Rand, Luftlinie | 600 | 38 |

- **Glimmer Round** ist geschlossen, 10 breit, und berührt alle sechs Viertel. Sie steigt von y 16 im Süden auf y 54 im Norden und führt durch zwei Bögen, über die Chime Bridge und unter zwei Hängebrücken hindurch.
- Nach höchstens 2,5 Sekunden kommt auf der Runde etwas Neues (Regel: 5).
- Große Schleifen: Osten (RidgeWalk und SpringsWay), Süden (StarfallWay, StarlineWalk, MesaWay), Westen unter Tage (LanternRound), Mitte unter Tage (RiverWalk).
- Wegweiser mit Bild an neun Kreuzungen: Herz, Laterne, Prisma, Blüte, Glocke, Orgel, Pip.

## 7. Fangstellen und Verkauf

| Nr. | Spot-ID | Name | Art | Mitte (x, y, z) | Radius | Heimat von | „Hier leben Aliens“ |
|---|---|---|---|---|---|---|---|
| 1 | `hollow_garden` | Crystal Garden | sichtbar, alt | (36, 0, 4) | 16 | Prizzle, Chimbo | Ein Beetkristall ist angeknabbert und hüpft alle 8 s |
| 2 | `hollow_cave` | Glow Cave | sichtbar, alt | (−78, 0, −8) | 14 | Fungloo, Flapsi | Augenpaare zwischen den Pilzen |
| 3 | `hollow_prism` | Prism Steps | sichtbar, neu | (136, 64, −178) | 12 | Quartzel | Fußspuren aus Licht laufen allein von Säule zu Säule |
| 4 | `hollow_springs` | Mirror Springs | sichtbar, neu | (218, 24, 86) | 15 | Opalou | Eine bunte Muschel wandert unter Wasser im Kreis |
| 5 | `hollow_geode` | Secret Geode | versteckt, neu | (−256, 14, −206) | 12 | Glintle, Lumello, Starloom | Eine halb gestrickte Sternendecke, die Nadeln wackeln |
| 6 | `hollow_perch` | Star Perch | versteckt, neu | (128, 112, 222) | 11 | Kaleidoo | Muster wandern über den Boden, als blinzle er |

- Vorhandene IDs `hollow_garden` und `hollow_cave` bleiben, die vier neuen folgen demselben Muster.
- Versteckt heißt: keine Lichtsäule, kein Kartensymbol, kein Pfeil. Dafür +25 % Glück, beim ersten Fund Stempel, 1 Moon Cake und 150 Stardust wie auf der Wiese.
- **Kein mythisches Alien an diesem Ort.** Nach `KONZEPT.md` und `Config/Aliens` lebt Glaskrag nur an `lake_ridge` beim Polarlicht. Hier sieht man bei Aurora 8 Sekunden lang seinen kantigen Umriss in einem Spiegelkristall (212, 186). Yodel sagt: „That one lives at Frost Lake.“

**Verkauf** (höchstens 15 s)

| Von | Zu | Studs | Sekunden |
|---|---|---|---|
| Crystal Garden | Kiosk | 72 | 4,5 |
| Glow Cave | Kiosk | 70 | 4,4 |
| Prism Steps | PipBot_Prism | 23 | 1,5 |
| Mirror Springs | PipBot_Springs | 33 | 2,1 |
| Secret Geode | PipBot_Echo | 46 | 2,9 |
| Star Perch | PipBot_Star | 81 | 6,6 |

Der Kiosk im Camp hat alles, die vier Pip-Bots kaufen nur an. Ein Bot steht auf dem Schluchtsims. Er ist zugleich der erste Hinweis auf die Geode: Warum steht hier einer?

**Anteile je Art** (Anteil am Grundgewicht der Stufe, fett = Heimat)

| Art | Stufe | Garden | Cave | Prism | Springs | Geode | Perch |
|---|---|---|---|---|---|---|---|
| Prizzle | Common | **0,75** | 0 | 0,5 | 0,25 | 0 | 0,5 |
| Glintle | Common | 0,25 | 0,25 | 0,5 | 0,5 | **0,75** | 0,5 |
| Fungloo | Common | 0 | **0,75** | 0 | 0,25 | 0,25 | 0 |
| Chimbo | Uncommon | **1** | 0 | 0,5 | 0,5 | 0,25 | 0,75 |
| Flapsi | Uncommon | 0 | **1** | 0,5 | 0,5 | 0,75 | 0,25 |
| Opalou | Rare | 0,75 | 0 | 0,5 | **1,25** | 0,25 | 0,5 |
| Lumello | Rare | 0 | **1,25** | 0,5 | 0 | 0,75 | 0,5 |
| Quartzel | Epic | 0,75 | 0 | **1,25** | 0,75 | 0 | 0,5 |
| Starloom (nur nachts) | Epic | 0 | 0,75 | 0 | 0 | **1,25** | 0,5 |
| Kaleidoo | Legendary | 1 | 1 | 1 | 1 | 1 | **1,5** |

Nachgerechnet, nur mit Stellen-Glück: Quartzel an den Prism Steps 5,0 %, im Garten 3,1 %. Opalou in den Springs 12,3 %. Starloom nachts in der Geode 5,8 %, in der Glow Cave 3,0 %. Kaleidoo am Star Perch 1,6 %, sonst 0,9 bis 1,1 %. Lumello hat seine Heimat in der Glow Cave mit 12,7 %, in der Geode 9,2 %. Am Tag gibt es in Cave und Geode kein episches Alien, der Anteil verteilt sich.

## 8. Sicht und Lichtführung

- **Star Heart:** Auf 98 % des Rundwegs und 86 % der offenen Fläche sieht man es (gerechnet gegen das Gelände, Ziel y 120). Auf 98 % der Fläche sieht man das Herz oder ein anderes Wahrzeichen. Alle vier Landefelder haben freie Sicht.
- **Nicht gerechnet** sind Bäume, Kristallgruppen und Türme aus Teilen. Darum: keine Requisite über 8 Studs im Umkreis von 8 Studs um die Linien Spawn, PAD-2, PAD-3, PAD-4, Orgel und Kathedrale zum Herz.
- **Lichtadern:** Vom Herz laufen sechs Adern im Boden zu den sechs Vierteln, jede in der Farbe des Viertels. Alle 3 s wandert ein Lichtpuls **zum Herz**. Wer sich verirrt, folgt dem Puls.
- **Unter Tage** führen Leuchtsteine und der Wasserlauf. Das Licht am Ausgang ist immer Rosa oder Pfirsich, das der Tiefe Türkis.
- **Gold** nur an Benutzbarem.

## 9. Leben

### 9.1 Wilde Aliens

| Zone | Ort | Radius | Anzahl | Verhalten | Arten |
|---|---|---|---|---|---|
| `PlazaLawn` | (10, 6, 58) | 16 | 4 | Herde | prizzle, chimbo |
| `GardenSide` | (62, −4, −24) | 16 | 3 | streunen | Arten von `hollow_garden` |
| `HeartFoot` | (−36, 2, −44) | 14 | 4 | Fangen | glintle, prizzle |
| `OnHalo` | (−8, 60, −100) | 6 | 3 | sitzen | prizzle |
| `NorthGate` | (60, 7, −98) | 18 | 4 | Herde | chimbo, glintle |
| `BehindHeart` | (−46, 5, −108) | 18 | 4 | Herde | glintle |
| `RootHall` | (−8, −36, −64) | 20 | 4 | schwimmen | glintle |
| `SouthRound` | (−36, 10, 120) | 14 | 3 | streunen | prizzle, chimbo |
| `InGlowCave` | (−78, 0, −8) | 16 | 4 | streunen | Arten von `hollow_cave` |
| `OnKnoll` | (−88, 36, −6) | 14 | 3 | schweben | flapsi |
| `WestSlope` | (−92, 0, 90) | 18 | 4 | Herde | fungloo, glintle |
| `InLanternHall` | (−186, −4, −30) | 18 | 5 | streunen | fungloo, flapsi |
| `MesaTop` | (−230, 62, 24) | 20 | 5 | Herde | fungloo |
| `MesaTag` | (−166, 48, −64) | 12 | 3 | Fangen | fungloo, flapsi |
| `OnLumen` | (−192, 110, −20) | 14 | 3 | sitzen | flapsi, fungloo |
| `WestRim` | (−254, 67, 108) | 20 | 4 | schweben | flapsi |
| `CathedralBench` | (168, 64, −164) | 14 | 3 | streunen | Arten von `hollow_prism` |
| `RidgeHerd` | (212, 42, −126) | 14 | 4 | Herde | prizzle, chimbo |
| `NorthRim` | (116, 88, −261) | 18 | 4 | Fangen | glintle, chimbo |
| `MineWalkers` | (122, 25, −146) | 6 | 3 | streunen | glintle |
| `LookoutSit` | (232, 126, −206) | 8 | 3 | sitzen | prizzle |
| `PadSide` | (250, 68, −54) | 14 | 3 | streunen | chimbo, prizzle |
| `BathersTop` | (252, 64, −32) | 11 | 3 | schwimmen | chimbo |
| `BathersLow` | (218, 26, 86) | 14 | 3 | schwimmen | Arten von `hollow_springs` |
| `Moonwell` | (164, −36, 50) | 26 | 5 | schwimmen | glintle, chimbo |
| `MirrorHerd` | (220, 55, 190) | 20 | 4 | Herde | prizzle, glintle |
| `EastWoods` | (148, 26, 130) | 18 | 4 | Fangen | glintle, prizzle |
| `GorgeFloat` | (−196, 30, −196) | 24 | 4 | schweben | flapsi, glintle |
| `GorgeSwim` | (−204, −36, −226) | 14 | 3 | schwimmen | glintle |
| `GorgePlateau` | (−140, 71, −268) | 18 | 4 | Herde | chimbo, glintle |
| `BrookSide` | (−76, 42, −212) | 14 | 3 | streunen | fungloo, chimbo |
| `SecretGeode` | (−256, 14, −206) | 10 | 3 | streunen | Arten von `hollow_geode` |
| `TerraceLow` | (−56, 34, 180) | 16 | 4 | Herde | prizzle, glintle |
| `TerraceTop` | (−10, 72, 246) | 16 | 4 | Fangen | glintle, chimbo |
| `MazeWalkers` | (40, 12, 248) | 6 | 3 | streunen | flapsi, fungloo |
| `StarMesa` | (−200, 49, 196) | 18 | 4 | Herde | prizzle, flapsi |
| `SouthEast` | (158, 72, 254) | 20 | 4 | Herde | chimbo |
| `OnPerch` | (128, 112, 222) | 9 | 3 | sitzen | Arten von `hollow_perch` |

Höchstens 28 zugleich, wie überall. Nachtgast Starloom an Cave, Geode und Perch.

### 9.2 Bewohner

| Name | Viertel | Aufgabe, Aussehen | Tagesweg (fünf Halte) | Satz | Auftrag, Stardust | Hinweis |
|---|---|---|---|---|---|---|
| **Tink** (`tink`) | Hollow Camp | Kristallstimmer. Stimmgabel als Hut | (20, 0, 24) → (−16, 3, −40) → (0, 13, 114) → (150, 64, −176) → (−56, 12, 86) | „Everything here has a note. You too!“ | Garten-Tonleiter nachspielen, 70 | „Chimbo loves the garden.“ |
| **Cobble** (`cobble`) | Hollow Camp | Köchin. Topf auf dem Kopf, Schürze | (−58, 8, 78) → (−22, 0, 28) → (36, 1, 24) → (−22, 0, 28) → (−64, 12, 86) | „Soup makes you sparkle!“ | 30 Splitter, 60 | „Hungry aliens nibble the garden crystals.“ |
| **Tock** (`tock`) | Hollow Camp | Lorenführer. Kappe, Pfeife, Uhr am Bauch | (−10, 9, 114) → (0, 0, 30) → (98, 16, 80) → (0, 15, 128) → (−10, 9, 114) | „All aboard the gem pods!“ | an drei Halten aussteigen, 60 | „Ride to Echo Halt, then look down.“ |
| **Morel** (`morel`) | Lantern Caverns | Pilzgärtner. Pilzhut mit Zelt, Gießkanne | (−164, 49, 30) → (−196, 55, 40) → (−224, 55, 4) → (−160, 55, −30) → (−164, 49, 30) | „Mushrooms like jokes. Tell one!“ | 3 Fungloo, 70 | „Fungloo sleeps behind the Glow Cave.“ |
| **Glimm** (`glimm`) | Lantern Caverns | Laternenlicht. Laterne auf dem Rücken, lange Stange | (−134, 27, 40) → (−124, 33, −40) → (−118, 42, −100) → (−116, 22, 108) → (−222, 61, −10) | „One lamp, two lamps, all lamps!“ | 12 Laternenknollen anmachen, 60 | „Starloom knits at night, deep in the rock.“ |
| **Prism** (`prism`) | Prism Ridge | Spiegeldreherin. Dreieckskopf, drei bunte Schals | (204, 73, −156) → (180, 64, −172) → (150, 64, −172) → (232, 88, −136) → (204, 73, −156) | „Catch the rainbow, quick!“ | Regenbogen auf das Rosenfenster lenken, 80 | „Quartzel hops on the cathedral steps.“ |
| **Pocket** (`pocket`) | Prism Ridge | Minenkind. Helm mit Lampe, volle Taschen | (158, 26, −190) → (122, 25, −146) → (94, 24, −114) → (122, 25, −146) → (158, 26, −190) | „I found a button! Again!“ | 5 Knöpfe in der Mine, 70 | „The mine has a pocket. Like me.“ |
| **Misty** (`misty`) | Mirror Springs | Dauerbadende. Badehaube, Handtuch | (262, 62, −34) → (258, 48, 10) → (246, 34, 50) → (232, 24, 92) → (262, 62, −34) | „Just five more minutes...“ | 5 Handtücher finden, 70 | „Opalou changes colour in warm water.“ |
| **Old Oar** (`old_oar`) | Mirror Springs | Bootsmann. Schalenboot, Paddel, Bart aus Moos | (140, −35, 38) → (0, −36, −72) → (−121, −35, −48) → (0, −36, −72) → (140, −35, 38) | „The river knows the way.“ | eine Fahrt vom Moonwell bis zum Tor, 60 | „Under the heart, look for the roots.“ |
| **Ding-Dong** (`ding_dong`) | Echo Gorge | Glockenwesen. Glockenkörper, Mütze | (−138, 50, −224) → (−172, 14, −140) → (−148, 28, −116) → (−104, 48, −214) → (−138, 50, −224) | „Ding! Or was it dong?“ | Glocke zu zweit läuten, 80 (allein: dreimal) | „Ring three times. The rock opens.“ |
| **Yodel** (`yodel`) | Echo Gorge | Echosammler. Rucksack voller Gläser | (−222, 14, −160) → (−226, 14, −196) → (−224, 14, −146) → (−222, 14, −160) → (−226, 14, −196) | „Hello-lo-lo! Got it.“ | 4 Echotrichter auslösen, 60 | „One wall sounds hollow.“ |
| **Astra** (`astra`) | Starfall Terrace | Sternwartin. Schlafmütze, Fernrohr | (64, 66, 232) → (90, 60, 226) → (30, 66, 252) → (−20, 66, 262) → (44, 132, 240) | „That star moved. I saw it!“ | ein Alien bei Nacht, 70 | „A star that never twinkles is an island.“ |
| **Hush** (`hush`) | Starfall Terrace | Bücherei-Wurm. Brille, Leuchtschwanz | (−26, 12, 240) → (−62, 12, 208) → (−22, 14, 188) → (14, 12, 216) → (−26, 12, 240) | „Shh. The lights are reading.“ | 3 verirrte Leuchtwürmer holen, 70 | „Left, left, down. Then listen.“ |

- Fünf Halte am Tag, sie gehen die Wege wirklich ab. Alle Zahlen in Stardust, vor `Economy.worldMult`. Glockenauftrag zu zweit oder allein mit drei Zügen, damit niemand warten muss.
- Neue Auftragsarten (Melodie, Laternen, Halte) kennt `Config/Residents` noch nicht. Ohne neuen Code gehen sofort: fangen, Stelle, Fundstück, Splitter, entdecken.

### 9.3 Verkehr

- **Edelsteinzug:** zwei Züge mit je drei offenen Kapseln auf Schienen, Runde 941 Studs in 103 s mit sechs Halten. Man springt auf und ab. Halte: Camp Halt (−5, 20, 118), Lantern Halt (−111, 25, 68), Echo Halt (−98, 23, −108), Prism Halt (83, 30, −141), Springs Halt (95, 11, −3), Starfall Halt (42, 17, 107). Wo die Schiene mehr als 8 Studs über dem Boden liegt, bekommt der Halt eine Treppe oder einen kleinen Lichtlift.
- **Edelsteinboote:** drei Boote auf dem Fluss vom Moonwell bis kurz vor das Flusstor, dort drehen sie um.
- **Laternenquallen:** 21 auf vier Bahnen, y 30 bis 96. Berührt man eine, läuft ihr Licht durch die Fransen.
- **Lichtfunken:** Nachts wandern 60 Funken mit dem Wasser von der Quelle bis zum Nebel.
- **Besucherraketen** auf PAD-2, PAD-3 und PAD-4, etwa alle 105 s.
- **Kleintiere:** Glimmermotten, Shardlings (hüpfende Splitter), Blindfische im Fluss, Nesthocker auf den Türmen.

### 9.4 Bewegungsspielzeug

| ID | Spielzeug | Start | Ziel | Dauer |
|---|---|---|---|---|
| CP-01 | Kristall-Sprungfeld | (−36, 2, −38) | (−36, 60, −42) | 1,9 s |
| CP-02 | Kristall-Sprungfeld | (−118, 29, −14) | (−104, 36, −8) | 0,8 s |
| CP-03 | Kristall-Sprungfeld | (−140, 26, 24) | (−168, 52, 22) | 1,2 s |
| CP-04 | Kristall-Sprungfeld | (104, 50, −160) | (134, 64, −172) | 1,0 s |
| CP-05 | Kristall-Sprungfeld | (208, 74, −152) | (228, 126, −200) | 1,7 s |
| CP-06 | Kristall-Sprungfeld | (150, 18, 100) | (200, 40, 160) | 1,1 s |
| CP-07 | Kristall-Sprungfeld | (30, 18, 146) | (24, 36, 176) | 1,1 s |
| CP-08 | Kristall-Sprungfeld | (24, 44, 182) | (18, 70, 226) | 1,2 s |
| CP-09 | Kristall-Sprungfeld | (66, 2, −50) | (66, 40, −24) | 1,5 s |
| CP-10 | Kristall-Sprungfeld | (230, 51, 16) | (206, 62, 8) | 0,9 s |
| CP-11 | Kristall-Sprungfeld | (−60, 66, 254) | (−48, 96, 226) | 1,3 s |
| EP-01 | Echo-Pad | (−170, 14, −138) | (−228, 14, −150) | 0,7 s |
| EP-02 | Echo-Pad | (−230, 14, −140) | (−132, 34, −110) | 1,1 s |
| EP-03 | Echo-Pad | (−160, 69, −234) | (−206, 84, −232) | 1,0 s |
| EP-04 | Echo-Pad | (−206, 84, −236) | (−240, 100, −214) | 1,0 s |
| LL-01 | Lichtlift | (18, 5, −86) | (20, 60, −84) | 4,0 s |
| LL-02 | Lichtlift | (−26, −38, −84) | (−26, 8, −92) | 3,5 s |
| LL-03 | Lichtlift | (−174, −4, −36) | (−164, 56, −36) | 4,0 s |
| LL-04 | Lichtlift | (−190, −36, −46) | (−190, −4, −40) | 3,0 s |
| LL-05 | Lichtlift | (−166, 50, −14) | (−172, 108, −16) | 4,0 s |
| LL-06 | Lichtlift | (180, 26, −178) | (186, 64, −164) | 3,0 s |
| LL-07 | Lichtlift | (146, 64, −194) | (154, 128, −192) | 5,0 s |
| LL-08 | Lichtlift | (172, −33, 50) | (204, 18, 40) | 4,0 s |
| LL-09 | Lichtlift | (−212, −36, −262) | (−168, 71, −266) | 5,0 s |
| LL-10 | Lichtlift | (56, 14, 198) | (64, 46, 198) | 3,5 s |
| LL-11 | Lichtlift | (24, 66, 256) | (34, 132, 250) | 5,0 s |
| LL-12 | Lichtlift | (68, −36, 10) | (56, −4, 14) | 3,5 s |
| GT-01 | Drusenrutsche, 154 lang | (18, 61, −36) | (16, 2, 44) | 4,8 s |
| GT-02 | Drusenrutsche, 240 lang | (224, 126, −196) | (86, 17, −44) | 7,5 s |
| GT-03 | Drusenrutsche, 217 lang | (28, 134, 234) | (−72, 22, 120) | 6,8 s |
| GT-04 | Drusenrutsche, 113 lang | (234, 66, −20) | (214, 28, 78) | 3,5 s |
| GT-05 | Drusenrutsche, 104 lang | (−172, 56, −234) | (−215, −34, −258) | 3,2 s |
| GR-01 | Gleitband | (238, 127, −212) | (60, 78, −250) | 8,0 s |
| GR-02 | Gleitband | (−186, 110, −2) | (−20, 14, 88) | 9,0 s |
| GR-03 | Gleitband | (56, 134, 226) | (36, 14, 100) | 7,0 s |
| SP-A | Schnellweg Leuchtmoos ×1,75 | (−128, 10) | (−118, −104) |  |
| SP-B | Schnellweg Leuchtmoos ×1,75 | (128, −84) | (104, 30) |  |
| SP-C | Schnellweg Leuchtmoos ×1,75 | (−90, 256) | (−20, 262) |  |
| XY-01 | Xylophon-Weg, 12 Töne | (0, 106) | (0, 136) |  |
| XY-02 | Xylophon-Weg, 15 Töne | (102, 170) | (90, 226) |  |

- **Kristall-Sprungfelder** klingen beim Absprung, jedes hat seinen Ton.
- **Echo-Pads** werfen höher, wenn man im Takt des Echos noch einmal springt, bis zu dreimal.
- **Drusenrutschen** laufen durch aufgeschnittene Kristallröhren. GT-01 und GT-02 haben zwei Bahnen für Wettrutschen.
- **Gleitbänder** ziehen den Spieler an einem Lichtband. Loslassen jederzeit.
- **LL-11** erscheint erst, wenn man die Tür der Sternwarte gefunden hat.

### 9.5 Dinge, die antworten: 109 Stück

| Viertel | Dinge |
|---|---|
| Hollow Camp | 3 × `touch_crystal`, 3 × `chime_flower`, 2 × `hum_stone`, 2 × `glow_beetles` |
| Lantern Caverns | 6 × `puff_mushroom`, 6 × `lantern_bulb`, 6 × `drip_cup`, 5 × `touch_crystal` |
| Prism Ridge | 6 × `prism_spinner`, 6 × `touch_crystal`, 6 × `rainbow_shard`, 5 × `gem_popper` |
| Mirror Springs | 4 × `bubble_vent`, 4 × `mirror_petal`, 3 × `touch_crystal`, 3 × `steam_whistle` |
| Echo Gorge | 6 × `echo_shell`, 5 × `wind_bell`, 5 × `touch_crystal`, 5 × `moss_cushion` |
| Starfall Terrace | 5 × `basalt_key`, 5 × `star_bulb`, 4 × `touch_crystal`, 4 × `wish_dandelion` |

- `touch_crystal`: Kristall leuchtet auf und klingt.
- `chime_flower`: Glasblume öffnet sich, Dreiklang.
- `hum_stone`: Stein summt, solange man draufsteht.
- `glow_beetles`: Käfer schwärmen auf und setzen sich neu.
- `puff_mushroom`: Pilz niest Leuchtsporen.
- `lantern_bulb`: Laterne geht an, bleibt 60 s.
- `drip_cup`: Tropfschale füllt sich, kippt, klingelt.
- `prism_spinner`: Prisma dreht sich, Regenbogen wandert.
- `rainbow_shard`: Splitter wirft Farbkreis auf den Boden.
- `gem_popper`: Edelsteinblase ploppt.
- `bubble_vent`: Dampfblase steigt auf.
- `mirror_petal`: Spiegelblatt winkt mit Lichtfleck.
- `steam_whistle`: Dampfpfeife tutet.
- `echo_shell`: gibt den letzten Emote-Ton zurück.
- `wind_bell`: Windglocke schwingt.
- `moss_cushion`: Mooskissen federt und leuchtet.
- `basalt_key`: Basalttaste sinkt ein, Orgelton.
- `star_bulb`: Sternknolle blinkt in Mustern.
- `wish_dandelion`: Pusteblume aus Licht schickt Funken hoch.

Alle Töne sind fünf Töne einer Pentatonik. Egal, wer was berührt, es klingt nie falsch. Von 813 Prüfpunkten im 20er-Raster hat jeder etwas im Umkreis von 30 Studs.

### 9.6 Sichtungen, Schauer, Kapseln, Splitter

| Viertel | Sichtung 1 | Sichtung 2 | Sichtung 3 | Schauer: Mitte, Radius |
|---|---|---|---|---|
| Hollow Camp | (0, 0, 20) | (−20, 12, 92) | (36, 12, 86) | (20, 40), 36 |
| Lantern Caverns | (−240, 48, 78) | (−192, 55, 36) | (−216, 56, −66) | (−204, 10), 40 |
| Prism Ridge | (162, 23, −114) | (252, 110, −162) | (186, 107, −234) | (176, −150), 34 |
| Mirror Springs | (218, 24, 86) | (244, 48, 8) | (252, 62, −32) | (196, 150), 40 |
| Echo Gorge | (−156, 71, −264) | (−96, 48, −222) | (−120, 73, −264) | (−110, −240), 34 |
| Starfall Terrace | (18, 45, 192) | (−90, 34, 198) | (36, 66, 232) | (−40, 226), 42 |

Drei Sichtungen liegen in Becken. Dort schwebt der Ring auf dem Wasser.

| Viertel | Kapselplätze |
|---|---|
| Hollow Camp | (−46, −2, 66), (16, −38, −84), (68, 40, −28) |
| Lantern Caverns | (−254, −2, −70), (−200, 94, −20), (−238, −6, 44) |
| Prism Ridge | (170, 112, −198), (180, 26, −192), (240, 85, −240) |
| Mirror Springs | (192, −34, 58), (212, 59, 186), (280, 80, 60) |
| Echo Gorge | (−193, 76, −193), (−48, 17, −190), (−262, 65, −276) |
| Starfall Terrace | (−44, 12, 250), (110, 94, 278), (−240, 70, 236) |

- **Splitter:** 42 Stellen: 20 kleine Haufen, 14 einzelne an lohnenden Zielen, 8 Spuren. Grundwert einer vollen Runde 178, wenn ein Einzelstück 5 zählt. Mit Weltfaktor in `tools/pacing_sim.py` prüfen.
- Je Tag fünf Kapseln aus verschiedenen Vierteln.

## 10. Nacht und Wetter

| Zustand | Was sich ändert |
|---|---|
| **Tag** (helle Phase) | Violetter Himmel, viele Sterne. Boden klar lesbar. Everbloom halb offen, Zug voll besetzt |
| **Nacht** (tiefe Phase) | Umgebung eine Stufe dunkler, Adern, Pilze und Fäden 40 % heller. Everbloom ganz offen. Funken wandern mit dem Fluss. Laternen gehen von West nach Ost an, Glimm läuft voraus. Starloom ist da |
| **Aurora** (3 Minuten) | Lichtvorhang über dem Kessel, y 180 bis 300. Star Heart und Halo werden mint. Der Fluss leuchtet grün. Alle Kristalle eines Viertels klingen nacheinander als Welle rund um den Ort. In den Spiegelkristallen sieht man bunte Umrisse |
| **Übergang** | Great Chime schlägt, eine Lichtwelle läuft vom Herz bis zum Rand (4 s) |

Lichtwerte: Startwerte aus dem alten Plan, Abschnitt 3, aber **Haze 0** (Lehre von der Wiese) und Atmosphere Density höchstens 0,3. Sonst verschwinden die Wahrzeichen im Dunst.

## 11. Lichtplan

| Licht | Ort (x, y, z) | Range | Brightness |
|---|---|---|---|
| heart | (−8, 40, −52) | 60 | 1,4 |
| plaza | (−2, 14, 22) | 44 | 1,0 |
| kiosk | (−27, 12, 38) | 24 | 1,0 |
| glow_cave | (−78, 9, −8) | 34 | 1,3 |
| root_hall | (−8, −24, −64) | 50 | 1,3 |
| lumen | (−192, 82, −20) | 60 | 1,3 |
| lantern_hall | (−190, 14, −25) | 44 | 1,3 |
| spore_hall | (−222, 8, 36) | 34 | 1,2 |
| drip_hall | (−240, 10, −64) | 32 | 1,2 |
| cathedral | (172, 90, −184) | 56 | 1,4 |
| gem_mine | (164, 40, −186) | 36 | 1,2 |
| everbloom | (164, 56, 50) | 60 | 1,3 |
| moonwell | (164, −22, 50) | 48 | 1,3 |
| chime | (−193, 70, −193) | 60 | 1,3 |
| gorge_river | (−198, −20, −210) | 48 | 1,1 |
| geode | (−256, 24, −206) | 28 | 1,3 |
| organ | (44, 100, 226) | 60 | 1,3 |
| worm_hall | (−32, 24, 244) | 32 | 1,2 |
| perch | (128, 120, 222) | 26 | 1,0 |
| ridge_pad | (264, 100, −88) | 26 | 1,0 |

20 echte Lichter am ganzen Ort, alle ohne Schatten. Gerechnet: nirgends mehr als 12 im Umkreis von 200 Studs.

| Standpunkt | Lichter in 200 Studs |
|---|---|
| Spawn | 9 |
| Halo | 8 |
| Prism-Bank | 5 |
| Moonwell-Rand | 8 |
| Schlucht, Sims | 10 |
| Mesa | 6 |
| Orgel, Fuß | 3 |
| PAD-4 | 4 |

**So bleibt es lesbar**
1. Grundhelligkeit kommt aus `Ambient` und `OutdoorAmbient`, nicht aus Lampen. Bodenton im Bild mindestens 25 % hell, auch nachts. Mit Bildschirmfoto messen.
2. Leuchtflächen (Neon) höchstens ein Sechstel des Bildes. Neon nur an Kernen, Adern, Kanten, Pilzhüten. Nie an ganzen großen Kristallen.
3. Boden ist immer dunkler als Wege, Wege dunkler als Aliens, Aliens dunkler als Gold.
4. Je Bild höchstens drei Leuchtfarben: die des Viertels, das Rosa des Herzens, Gold.
5. Höhlen: Hallen haben je ein Licht. Gänge haben keines, dort helfen helle Bodensteine und ein heller Wandton.
6. Kein Schwarz. Dunkelster Ton ist (52, 44, 88), und nur außen.

## 12. Landefelder und Blick aus der Luft

| Feld | Name | Ort (x, y, z) | Radius | Weg |
|---|---|---|---|---|
| PAD-1 | Camp Pad | (36, 12, 88) | 14 | PadArm zum Spawn, eigene Rakete, Kiosk 5 s |
| PAD-2 | North Rim | (54, 78, −264) | 15 | NorthPadWay zum Rundweg |
| PAD-3 | Star Mesa | (−166, 60, 226) | 15 | MesaWay und StarlineWalk |
| PAD-4 | Ridge Pad | (264, 92, −88) | 15 | RidgeWalk und SpringsWay |

- Alle vier sind auf ihrer Fläche ganz eben. Keine Brücke, Insel und kein Wahrzeichen ragt in den Kreis plus 8 Studs.
- **Anflug:** Der Sinkflug beginnt über y 400. Man sieht einen dunklen, kantigen Stein im leuchtenden Nebel. Er ist oben offen. Innen liegen fünf Lichtringe (die Kanten der Stufen), in der Mitte das Rosa des Herzens, davon gehen sechs farbige Adern aus.
- **Fünf Zeichen, die man aus 300 Studs erkennen muss:** rosa Mitte, türkiser Kreis des Moonwell, mintgrüner Riss der Schlucht, warmer Hut von Old Lumen, vier grün blinkende Felder.
- Damit die Außenseite nicht nackt ist: 64 Randzähne, dunkle Kruste mit feinen Leuchtrissen, der Wasserfall am Flusstor.
- Flugkorridor am besten von Süden: PAD-3 und PAD-1 liegen vorn, das Herz dahinter. Über y 170 ist außer dem Lichtfaden nichts im Weg.

## 13. Prüfung gegen jede Regel

| Regel | Soll | Ist im Plan | Wie geprüft |
|---|---|---|---|
| Höhenunterschied | 160 | 164 im Gelände, 200 mit Wahrzeichen | gerechnet |
| Keine ebene Fläche über 50 × 50 | außer Wasser, Plaza | 11.105 Fenster geprüft, jedes hat mindestens 6 Studs Unterschied | gerechnet |
| Drei Ebenen | 6 Stellen | 11 | gerechnet |
| Sechs Viertel, je ein Wahrzeichen ab 70 | 6 | 158, 116, 84, 108, 166, 80 | Plan |
| Je 3 Schauplätze | 18 | 18 | Plan |
| Je 3 Verstecke | 18 | 23 | Plan |
| Wasser als System | Fluss, Becken, Sturz in Cenote | 16 Teile, 140 Studs Gefälle | gerechnet |
| Fangstellen | 4 und 2 | 4 und 2 | gerechnet |
| Verkauf | höchstens 15 s | höchstens 6,6 s | gerechnet, Luftlinie zwischen Wegpunkten |
| Wege | höchstens 35° | höchstens 28° | gerechnet |
| Rundweg | 60 bis 90 s | 67 s | gerechnet |
| Etwas zu tun | 30 Studs | 813 von 813 Punkten | gerechnet |
| Kein toter Weg | 5 s | 2,5 s auf der Runde | gerechnet |
| Szenen | 4 je Viertel | 26, je Viertel 4 oder 5 | Plan |
| Bewohner | 12 bis 14 | 13 | Plan |
| Lichter | 12 in 200 Studs | höchstens 12 | gerechnet |
| Landefelder | 3 oder 4 | 4 | gerechnet |
| 5 Lebewesen und 8 bewegte Dinge je Prüfpunkt | überall | **offen**, erst mit `tools/liveliness.py` im Spiel | nicht geprüft |
| 6 Dinge je 20 × 20 Feld | überall | **offen**, Mengen in Abschnitt 16 reichen dafür | überschlagen |
| Kommt man überall heraus | ja | von allen 13.767 Zellen, ohne über 50° zu klettern | gerechnet |

**Ausgabe des Prüfers**

```text
[ok] Relief: terrain from y -38 at (-235, -295) to y 126 at (225, -210), 164 studs (rule 160)
[ok] Flat ground: 11105 windows of 50x50 tested, least height difference 6.0 (rule 6)
       area 344175 square studs, 34% steeper than 40 degrees, 45% flatter than 20 degrees
[ok] Three levels: 11 places (rule 6): heart -38/5/60, west_round -2/32/58, river_west -38/6/59, lantern -4/57/94, gorge -38/50/84, chime -38/-12/128, prism_round 25/52/64, cathedral 26/64/100, moonwell -38/23/48, organ 12/66/132, gull 12/46/96
[ok] Slopes: 23 paths, 4361 studs, steepest 28 degrees (WestGate at (-128, 24, 61), rule 35)
[ok] Main round: 1069 studs, 67 s (rule 60 to 90), y 16 to 54
[ok] Catch spots: 4 visible, 2 hidden, all inside
[ok] Way to sell: garden 4.5, cave 4.4, prism 1.5, springs 2.1, geode 2.9, perch 6.6 s (rule 15)
[ok] Landmarks: star_heart 158 (top 162), old_lumen 116 (top 112), prism_cathedral 84 (top 148), everbloom 108 (top 75), great_chime 166 (top 128), star_organ 80 (top 146)
[ok] Caves: 27 hollows, thinnest roof 10 studs (lantern_way, rule 7)
[ok] Landing pads: 4 pads, uneven by at most 0.0
[ok] Bridges, tubes, toys, islands: 9 bridges, 40 toys, 12 floating pieces, least room above the round 12
[ok] Gem pod rail: 941 studs, 103 s a round, steepest 18 degrees, least room 5.1
[ok] Water and traffic: 16 pieces, one system from y 64 down 140 studs into the mist
[ok] Sight of the Star Heart (y 120, terrain only): 98% of the main round, 86% of the open ground, 98% see it or another landmark, all pads yes
[ok] Something to do: 813 points in a 20 stud grid, 813 have something that reacts within 30 studs
[ok] Life: longest stretch of the round without anything new 2.5 s (rule 5), 26 scenes, 23 hideouts, 18 set pieces, 13 residents, 38 wild zones
[ok] Places: scenes, wild zones, shards, capsules, sightings and residents stand on something
[ok] No traps: from 13767 of 13767 cells there is a way back to the spawn without climbing over 50 degrees
[ok] Light budget: 20 lights, at most 12 within 200 studs at (-100, -100) (rule 12)
       docs/bilder/hollow3-hoehen.png: 680x680, north is up, 1 pixel = 1 stud
RESULT: all checks passed
```

Der Prüfer kennt nur den Plan. Er kennt weder das 4-Stud-Raster des Terrains noch Kamera, Kollision oder Aussehen. Einige Fenster liegen genau an der Grenze von 6 Studs, dort helfen Felsen und Büschel.

## 14. Leistung je Ausschnitt

Alles geschätzt. Grenze 600.000 sichtbare Dreiecke.

| Blick | Terrain | Wahrzeichen und Kulisse | Eigenes Viertel | Nachbarn (rund 35 %) | Leben | Summe |
|---|---|---|---|---|---|---|
| Spawn nach Norden | 95.000 | 62.000 | 90.000 | 120.000 | 90.000 | **457.000** |
| Halo rundum, je Blick | 110.000 | 62.000 | 80.000 | 150.000 | 90.000 | **492.000** |
| Lookout nach Südwest | 130.000 | 62.000 | 70.000 | 170.000 | 90.000 | **522.000** |
| Schlucht unten | 60.000 | 30.000 | 70.000 | 30.000 | 80.000 | **270.000** |
| Lantern Hall | 45.000 | 10.000 | 60.000 | 20.000 | 80.000 | **215.000** |
| Anflug, y 300 | 160.000 | 62.000 | 0 | 140.000 (nur grobe Stufe) | 10.000 | **372.000** |

- **Größtes Risiko ist das Terrain.** Der Kasten ist 720 × 720 × 228 Studs, also rund 1,8 Millionen Zellen. Mehr als 30 % der Fläche ist Steilwand. Nach dem Graubau zuerst messen.
- Requisiten gebündelt: ein Büschel ist ein MeshPart. Kacheln von 64 × 64 wie auf der Wiese. Ziel höchstens 7.500 Instanzen am ganzen Ort.
- Höhlen liegen unter dem Boden und werden trotzdem mitgestreamt. Deko in Höhlen darum als eigene Kacheln `Cave_<id>`, vom Client erst im Umkreis von 90 Studs eingeblendet.
- **Zuerst streichen:** Kieselfelder, zweite Reihe Klippenrippen, jede zweite Glasblume, Kronleuchter 9 auf 5, Laternenquallen 21 auf 12.
- **Nie streichen:** Lichtadern, Wege, Wahrzeichen, Fangringe, Spielzeug.

## 15. Bauen: Reihenfolge und Technik

### 15.1 Etappen für den PC

| Etappe | Inhalt | Tor |
|---|---|---|
| **0 Kit** | neue Formen in `Kit.heightAt`, `Kit.ground` höher, siehe unten | `Kit.heightAt` stimmt an 200 Punkten mit dem Prüfer auf 0,1 überein (außerhalb des Randes ohne Rauschen) |
| **1 Graubau** | Terrain, Höhlen, Wasser, Wege, Brücken, Rand, Wahrzeichen als Klötze | alle Wege ablaufen, Zeiten ±15 %, vier Landungen, Bild aus der Luft. **Jacob zeigen** |
| **2 Mitte** | Star Heart, Halo, Plaza, Camp, Crystal Garden, Root Hall, Lichtadern | Bild vom Spawn, Fang und Verkauf gehen |
| **3 Wasser** | Becken, Moonfall, Moonwell, Fluss, Boote, Everbloom | einmal mit dem Boot bis zum Tor |
| **4 Echo Gorge** | Schlucht, Brücken, Glocke, Geode | drei Ebenen im Bild, Tür öffnet sich |
| **5 Lantern Caverns** | Hallen, Old Lumen, Mesa | Höhlenrunde ohne Verlaufen, Kamera ruhig |
| **6 Prism Ridge** | Kathedrale, Mine, Lookout, GT-02 | Wendelweg ohne Sturz, Rutsche bis unten |
| **7 Starfall Terrace** | Terrassen, Irrgarten, Orgel, Star Perch | Testperson findet den Irrgarten-Ausgang in 60 s |
| **8 Leben** | Zug, Szenen, Bewohner, Quallen, 109 Reaktionen, Splitter | `liveliness.py` überall erfüllt |
| **9 Licht und Leistung** | Nacht, Aurora, Handy, Streichliste | Boden überall lesbar, 30 Bilder auf einfachem Handy |

In jeder Etappe: erst Form einfarbig, dann Leben und Bewegung, dann Farbe und Licht.

### 15.2 Was sich am Kit ändern muss

| Stelle | Änderung |
|---|---|
| `Kit.heightAt` | neue Arten `rim`, `waves`, `spire`, `basin`, `terrace`, `ridge`, `canyon`, `road` mit den Formeln im Kopf des Plans. `rim` braucht den Abstand zum Rand vor den Formen. **Achtung:** `world/Relief3.luau` der Wiese entstand gleichzeitig und kennt `ridge`, `basin`, `spire` und `road` mit anderen Feldern. Nicht mischen. Am einfachsten eine eigene Funktion mit den Formeln aus dem Plan bauen und über das neue Feld `TERRAIN.height` einhängen, wie es dort beschrieben ist. Ergebnisse je Spalte zwischenspeichern, das ist hier fünfmal so teuer wie auf der Wiese |
| `Kit.ground` | Strahl startet heute bei y 120 und reicht 260 weit. Hier Start bei y 150, Länge 260 |
| Höhlenfarbe | Heute bekommt nur Fels unter Boden über y 4 das Höhlenmaterial. Der Fluss liegt unter Boden auf y 0. Bedingung auf „8 Studs unter der Oberfläche“ ändern |
| `Plan.TERRAIN` | Materialien stehen als Text. Beim Laden `Enum.Material[name]` nehmen |
| Rand | neue Arten `CrystalWall`, `StarEdge`, `RiverGate` |
| Terrain-Slots | 39 bis 41 sind ein Vorschlag, Belegung prüfen |
| Spielzeug | Arten `pad`, `lift`, `tube`, `glide` passen auf BouncePad, BubbleLift, Slide, Glider. Neu sind `echo` und `xylophone` |
| Config | vier Spot-IDs in Sites, Aliens und Economy, Gewichte aus Abschnitt 7, Verkehr und Szenen |

### 15.3 Prüfbilder (lokale Koordinaten, FOV 70)

| Bild | Kamera | Blick auf |
|---|---|---|
| A1 Ankunft | (1, 21, 98) | (−4, 50, −40) |
| A2 Luft, Anflug | (0, 330, 420) | (0, 20, −20) |
| A3 Halo nach Süden | (−8, 66, −30) | (20, 40, 200) |
| R1 Root Hall | (30, −30, −50) | (−20, −26, −70) |
| L1 Mesa und Old Lumen | (−150, 62, 40) | (−192, 80, −20) |
| L2 Lantern Hall | (−172, 2, −16) | (−196, 14, −34) |
| P1 Kathedrale | (112, 58, −140) | (172, 100, −184) |
| P2 Lookout | (240, 134, −214) | (0, 40, 0) |
| S1 Moonwell | (120, 26, 78) | (170, 0, 44) |
| S2 Becken hinab | (262, 72, −50) | (218, 26, 86) |
| E1 Schlucht | (−174, 20, −134) | (−196, 40, −220) |
| E2 Flusstor | (−206, −30, −236) | (−230, −30, −300) |
| T1 Orgel | (100, 54, 196) | (44, 100, 240) |
| T2 Worm Hall | (−24, 18, 234) | (−38, 20, 250) |

**Checkliste**
- [ ] Sieht man auf jedem Bild außer R1, L2 und T2 ein Wahrzeichen?
- [ ] Erkennt man auf dem Handy bei halber Helligkeit den Boden und den Weg?
- [ ] Wirkt der Ort gemütlich und nicht unheimlich? Zwei Fremde fragen.
- [ ] Sehen Klippen nach Fels aus und nicht nach Stufen eines Stadions?
- [ ] Hat jedes Bild unten, Mitte und oben etwas?
- [ ] Springt die Kamera in keinem Gang?
- [ ] Bleiben Leuchtflächen unter einem Sechstel?
- [ ] Ist Gold nur an Benutzbarem?

## 16. Modellfamilien: 65

Für die Modellier-Agenten. Jede Familie: Tonmodell, Silhouette prüfen, dann Farbe. Kristalle mit weich gebrochenen Kanten, 5 bis 7 Seiten, nie nadelspitz. Dreiecke sind Obergrenzen.

**Wahrzeichen**

| Nr. | Familie | Größe in Studs | Anzahl | Dreiecke je Stück | Hinweis |
|---|---|---|---|---|---|
| 1 | Star Heart: Hauptkristall, Kern, 8 Blätter, 12 Dornen, Lichtfaden | Ø 48, 158 hoch | 1 | 9.000 | Neon nur Kern und Adern, Doppelschlag alle 3 s |
| 2 | Halo: Ringweg mit 9 kreisenden Scherben | Ring Ø 72, 9 breit | 1 | 4.000 | Weg steht still, nur Scherben kreisen |
| 3 | Old Lumen: Stiel, Hut mit Laternenwaben, Dachboden | Hut Ø 46, 116 hoch | 1 | 9.000 | Hut begehbar, Unterseite warm |
| 4 | Prism Cathedral: 7 Säulen, Wendelweg, Rosenfenster, Galerie y 128 | Ø 44, 84 hoch | 1 | 14.000 | Wendel 6 breit, höchstens 25° |
| 5 | Everbloom: Stängel, 3 × 6 Blütenblätter | Blüte Ø 44, 108 hoch | 1 | 7.000 | öffnet sich nachts ganz |
| 6 | Great Chime: Felsbogen, Glocke, Klöppel | 108 weit, Glocke Ø 24, 34 hoch | 1 | 8.000 | Glocke schwingt 6° |
| 7 | Star Organ: Basaltsäulen, Pfeifen, Sternwarte | Ø 34, 80 hoch | 1 | 10.000 | Tür zwischen den Pfeifen |

**Schauplätze**

| Nr. | Familie | Größe in Studs | Anzahl | Dreiecke je Stück | Hinweis |
|---|---|---|---|---|---|
| 8 | Druse, aufgeschnitten: Schalenhälfte mit Zähnen | 70 × 16 × 24 | 2 | 3.500 | außen dunkel und rau, innen glatt |
| 9 | Zelt aus Leuchtstoff | Ø 9, 8 hoch | 5 | 600 | 3 Farben |
| 10 | Herzwurzel | 22 bis 30 lang, 4 dick | 8 | 500 | Adern als Neon |
| 11 | Riesenpilz, begehbar | Hut Ø 8 bis 14, 4 bis 18 hoch | 22 | 900 | Hut federt, 3 Formen |
| 12 | Marktstand mit Pilzdach | 6 × 7 × 4 | 3 | 900 |  |
| 13 | Minenbalken aus Kristall (Naica) | 14 bis 22 lang, 3 dick | 12 | 60 | quer durch den Raum |
| 14 | Gleis und Lore | Segment 8, Lore 5 × 4 × 4 | 10 und 3 | 300 |  |
| 15 | Prisma auf Drehsockel | 7 breit, 14 hoch | 4 | 400 | Regenbogen als Beam |
| 16 | Aussichtskranz | Ø 24, 18 hoch | 1 | 1.200 |  |
| 17 | Felskranz des Cenote | Ring Ø 84, 8 tief, 6 Stücke | 1 | 3.000 | kein Terrain, Unterseite sichtbar |
| 18 | Kronleuchter aus Kristall | Ø 9, 14 hoch | 9 | 700 | schwingt 3° |
| 19 | Spiegelkristall | 3 breit, 6 bis 12 hoch | 22 | 80 | Reflectance 0,25, kein Glass |
| 20 | Sinterbecken, Rand | Ø 26 bis 32, 3 hoch | 4 | 900 | Stufen wie Kalkterrassen |
| 21 | Echotrichter | Ø 6, 7 hoch | 6 | 350 |  |
| 22 | Glockenseil mit Griff | 1 dick, 30 lang | 3 | 120 |  |
| 23 | Flusstor, zwei Zähne | 10 breit, 60 hoch | 2 | 500 |  |
| 24 | Basaltstufe, Sechseck | Ø 6, 2 bis 24 hoch | 46 | 36 | gebündelt zu 6 Stück |
| 25 | Bücherregal der Würmer | 8 × 7 × 2 | 4 | 700 | Bücher als ein Stück |
| 26 | Teleskop | 3 breit, 6 hoch | 4 | 400 | zeigt letzte Ansage |

**Landschaft**

| Nr. | Familie | Größe in Studs | Anzahl | Dreiecke je Stück | Hinweis |
|---|---|---|---|---|---|
| 27 | Kristallgruppe, 5 Formen | Höhe 3 bis 14, 3 bis 7 Spitzen | 260 | 180 | eine Farbe je Viertel |
| 28 | Einzelkristall, 3 Formen | Höhe 1 bis 5 | 300 | 40 |  |
| 29 | Felsblock, 4 Formen | 2 bis 12 | 220 | 150 |  |
| 30 | Felskappe für Karsttürme | Ø 16 bis 26, 8 hoch | 14 | 600 | bricht die runde Kante, Büschel obenauf |
| 31 | Klippenrippe, senkrecht | 6 breit, 18 bis 28 hoch | 90 | 160 | an jeder Stufe, versetzt |
| 32 | Randzahn der Druse | 10 bis 18 breit, 20 bis 44 hoch | 64 | 120 | von außen dunkel, innen leuchtend |
| 33 | Leuchtpilz-Büschel, 4 Formen | 1 bis 5 hoch | 240 | 260 | nur jeder vierte Hut Neon |
| 34 | Glasgras-Büschel, 3 Formen | Ø 5, 2 hoch | 520 | 90 | je Büschel 7 Halme in einem Stück |
| 35 | Kristallfarn und Rankenbusch, 3 Formen | 2 bis 5 | 260 | 160 |  |
| 36 | Moospolster mit Blüten | Ø 6, 0,6 hoch | 280 | 70 |  |
| 37 | Kieselfeld | Ø 6, 0,5 hoch | 260 | 60 |  |
| 38 | Glasblume, 4 Formen | 2 bis 6 hoch | 220 | 120 |  |
| 39 | Kristallbaum mit runder Krone | 14 bis 26 hoch | 46 | 700 | weiche Form, kein Stachel |
| 40 | Tropfstein, hängend und stehend, 4 Formen | 3 bis 16 lang | 170 | 70 | nie über einem AlienAnchor |
| 41 | Felssäule, durchgehend | Ø 5 bis 9, 19 bis 34 hoch | 18 | 300 | in Hallen und am Fluss |
| 42 | Leuchtfäden der Glühwürmchen | Matte 12 × 12, 3 lang | 24 | 240 | Funkeln als Textur, nicht als Licht |
| 43 | Schwebefels | Ø 14 bis 26, 10 tief | 7 | 500 | Unterseite mit Kristallzähnen |
| 44 | Trittscherbe | Ø 8, 3 tief | 3 | 160 | erscheint im Herzschlag heller |
| 45 | Felsbogen, klein, 3 Formen | 24 bis 48 weit, 24 bis 36 hoch | 5 | 700 |  |

**Technik**

| Nr. | Familie | Größe in Studs | Anzahl | Dreiecke je Stück | Hinweis |
|---|---|---|---|---|---|
| 46 | Kristall-Sprungfeld | Ø 6 bis 8 | 11 | 300 | goldener Rand |
| 47 | Echo-Pad | Ø 6 bis 8 | 4 | 350 | goldener Rand, 3 Ringe |
| 48 | Lichtlift: Sockel, Strahl, Kopf | Ø 8 | 12 | 350 | Tag BubbleLift |
| 49 | Drusenrutsche, Segment | 7 breit, 8 lang, 2 Formen | 75 | 180 | oben offen, Kristallzähne außen |
| 50 | Gleitband, Startmast | 3 breit, 14 hoch | 3 | 300 |  |
| 51 | Kristallplatten des Xylophons | 5 × 0,6 × 2 bis 4 | 27 | 24 |  |
| 52 | Edelsteinzug: 3 Kapseln | je 5 × 5 × 6 | 2 Züge | 900 | offen, Sitz für 2 |
| 53 | Schiene und Stütze | Segment 16, Stütze 6 bis 24 | 60 | 140 |  |
| 54 | Haltestelle mit Schild | 10 × 8, 9 hoch | 6 | 600 |  |
| 55 | Edelsteinboot | 5 × 9, 4 hoch | 3 | 700 | Schale einer halben Druse |
| 56 | Hängebrücke, Segment | 8 breit, 8 lang | 96 | 150 | Seile als Beam |
| 57 | Kai und Wandtreppe, Segment | 7 breit, 8 lang | 80 | 60 |  |
| 58 | Landefeld, dazu Rampe und Lampen | Ø 28 bis 30 | 3 neu | 3.000 | wie Kit, Kristallrand |
| 59 | Pip-Bot-Stand, umgefärbt | Ø 7, 9 hoch | 4 | 2.500 | aus dem Kit der Wiese |
| 60 | Wegleuchte, Laterne an Kette | 1,5 breit, 5 hoch | 60 | 160 | kein eigenes Licht |
| 61 | Wegweiser mit Bild | 3 breit, 8 hoch | 9 | 300 |  |

**Kleines Leben**

| Nr. | Familie | Größe in Studs | Anzahl | Dreiecke je Stück | Hinweis |
|---|---|---|---|---|---|
| 62 | Reagierende Dinge, 19 Sorten | 1 bis 4 | 109 | 200 | Tabelle 5.5 |
| 63 | Laternenqualle | Ø 4, 7 hoch | 21 im Plan, höchstens 8 sichtbar | 350 | nur im Client |
| 64 | Szenen-Requisiten, 11 Sorten | 2 bis 7 | 14 | 400 | Spalte „Neu zu bauen“ |
| 65 | Bewohner, 13 Figuren | 4 bis 6 hoch | 13 | 2.500 | je höchstens 28 Teile |

## 17. Eigene Kritik und offene Punkte

| Punkt | Stand |
|---|---|
| „Leblos“ | Dichte an Reaktionen gerechnet. Lebewesen und Bewegung erst im Spiel messbar |
| „Nicht nur flach“ | 34 % der Fläche sind steiler als 40°, 45 % flacher als 20°. Risiko eher zu viel Klippe. Wer sich verklettert, kann springen |
| Klettern | Roblox lässt Figuren standardmäßig sehr steile Hänge hinauflaufen. Dann sind Klippen keine Hindernisse. Vorschlag `MaxSlopeAngle` 55, im Graubau testen. Der Prüfer rechnet mit 50 |
| Verlaufen unter Tage | Testen mit jemandem, der den Plan nicht kennt. Ziel: aus jeder Halle in 40 s hinaus |
| Schachtel-Eindruck | Der Rand ist grob ein Quadrat. Buchten, Rippen, Türme und vier offene Kanten brechen das. Auf Bild A2 prüfen |
| Star Heart mit 158 Studs | Vom Spawn sehr groß im Bild. Wirkt es wuchtig, zuerst Blätter kürzen, nicht den Kern |
| Lichtgrenze | Genau 12 an der engsten Stelle. Neue Lichter nur im Tausch |
| Terrain-Kosten und Höhlen-Streaming | ungemessen |
| Tempo von Zug, Booten, Rutschen | Startwerte |
| Alte Bauskripte | `world/glimmer_hollow.luau` liefert Kiosk, Buch, Garten. Rand, Hügel und Höhlenwand daraus nicht übernehmen |
