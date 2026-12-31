# Frost Lake, Fassung 3 (`glimmer_lake`)

Bauplan vom 31.12.2026 für den vierten und letzten Landeplatz, nach `KONZEPT.md`, Abschnitt 12 (Lebendigkeits-Regel, Gelände Fassung 3) und 13 (Landen).
**Noch nichts davon ist gebaut.** Alle Zahlen stehen in `world/Lake3Plan.luau` und sind mit `tools/lake3_check.py` gerechnet. In Studio ist nichts gemessen.
Der kleine Entwurf [glimmer_lake.md](glimmer_lake.md) wird der Kern. Spawn, Hauptlandefeld, Kiosk (40, 64), Buch-Tafel (56, 72), Komet, Ice Holes, Aurora Ridge und Cocoa Bench bleiben an ihrem Platz.

## 0. Was wir von Fisch und von echtem Eis nehmen

**Fisch.** Die Nordexpedition ist der passende Vergleich, weil sie auch ein Eisberg zum Hochklettern ist.
- Der Berg hat Stufen mit eigenen Namen, von rund 133 bis 1.142 Höhe. Fast jede Stufe hat ein Lager, ein paar eine eigene Fangstelle [1]. Darum hat bei uns jede Höhenstufe ein Ziel, nie nur Weg.
- Die beste Fangstelle liegt abseits: Leitern hinab, dann ein Loch neben einem Busch, dann ein Sprung [2]. So liegen auch Owl Loft und Hush Falls.
- Kälte und Sauerstoff töten dort [1]. **Das übernehmen wir nicht.** Hier ist Kälte nur Deko, und überall steht etwas Warmes.

**Eisformen**, die wir verniedlicht nachbauen:

| In echt | Bei uns |
|---|---|
| Eisfall: zerbrochenes Eis, wo ein Gletscher über eine Kante fließt [3] | Icefall Climb, Treppe aus schiefen Eistürmen |
| Serac: einzelner Eisturm auf dem Gletscher [3] | Serac Street, dicke runde Türme mit Schneemütze |
| Gletscherspalte [3] | Creak und Snap auf dem Gletscher, Blue Crack zum Durchlaufen |
| Moulin: Schacht, in den Schmelzwasser stürzt [3] | Moulin Slide, Wendelrutsche in die Grotte |
| Presseisrücken, Eisberge, Fjord, Sinterterrassen (eigenes Wissen, keine Quelle) | Eisplatten auf dem See, Berg Garden, Seeform, Steam Terraces |

Quellen: [1] [games.gg, Northern Expedition](https://games.gg/roblox/guides/fisch-northern-expedition-guide-how-to-reach-the-summit/), [2] [Pro Game Guides, Glacial Grotto](https://progameguides.com/roblox/how-to-get-into-the-glacial-grotto-in-fisch-northern-expedition/), [3] [Alaska.org, Glacier Terminology](https://www.alaska.org/advice/glacier-terminology), [4] [DevForum, Glass](https://devforum.roblox.com/t/transparent-glass-makes-other-transparent-parts-not-render/2705195). Gelesen als Textauszug, nicht selbst gespielt.

## 1. Die Idee in zehn Zeilen

1. Ein gefrorener Fjord auf einer Kristallwelt, still und groß, mit Polarlicht darüber.
2. In der Mitte schläft ein kleiner Komet im Eis. Sein gefrorener Schweif reicht 118 Studs hoch und zeigt überall, wo man ist.
3. Auf dem Eis läuft man nicht, man **gleitet**: 28 statt 16 Studs pro Sekunde, mit weichem Drift.
4. Unter dem Eis führen gläserne Röhren durch ein Aquarium. Fische und ein freundlicher Seewal schwimmen vorbei.
5. Über dem Eis stehen Gletscherwände mit begehbaren Simsen und Eisbrücken von Berg zu Berg.
6. Im Westen sitzt eine Eule, so groß wie ein Berg. Man steigt in ihr hinauf und schaut aus ihren Augen.
7. Im Norden steht der Gletscher mit einem gefrorenen Wasserfall. Dahinter liegt eine blaue Grotte.
8. Im Süden ist es warm: Ein riesiger Kupferkessel gießt heißes Wasser in dampfende Becken.
9. Im Osten klingt alles: Eiswald, Eisharfe und ein Horn, das im Wind singt. Im Südosten thront eine begehbare Schneekugel über den Rodelhängen.
10. Weißblau ist die Welt, warm sind die Lichter. Kein Ort ist gefährlich: Wer fällt, landet lachend.

**Darin anders als die anderen Orte:** Bubble Meadow hüpft, Pink Dunes weht, Crystal Hollow leuchtet in der Enge. Frost Lake gleitet durch die Weite. Nur hier gibt es eine große, schnelle Fläche und eine ganze Welt darunter.

**Postkarte:** Vom Kettle Pad nach Norden. Vorn Dampf und rosa Laternen, dahinter das jadegrüne Eis mit dem Kometenschweif, links die Eule mit goldenen Augen, hinten die Gletscherkrone unter Polarlicht.

**Die erste Minute**

| Zeit | Was passiert |
|---|---|
| Anflug | Durch die Wolken: ein leuchtender See, von Eis umringt. Der Pilot wählt eines von vier Feldern. |
| 0 bis 6 s | Spawn auf dem Platz. Kakaomarkt, Musik, Komet genau voraus. Nach 5 Sekunden steht man an den Ice Holes. |
| 6 bis 20 s | Das Eis trägt und beschleunigt. Ein Segelboot fährt vorbei. Unter einem klaren Fenster schwimmt ein Schatten. |
| 20 bis 60 s | Fang, Verkauf am Kiosk, dann sieht man Licht in der blauen Tür am Ufer: der Weg unter das Eis. |

## 2. Lageplan

`x` nach Osten, `z` nach Süden, y 0 = Oberkante Eis. Höhenbild: `docs/bilder/lake3-hoehen.png` (Rot = Wahrzeichen, Gold = Fangstelle, Violett = versteckte Stelle oder Brücke, gepunktet = Tunnel, Rosa = Rundweg).

```text
        north (-Z). 1 sign = 8 studs wide, 15 studs deep
z  -300 |#################^MMMMMMMMMMMMMMMMMMMMMMMMMMMMMMMMMMMMMM#####################|
z  -285 |######^^^^^^^^^^^^MMMM^MMM^^MMMMMLMMMMMMMMMMM^^MMMMMMMM^^^==....~~~~...######|
z  -270 |###===^^^^++++++++++++MMMM^^MMMMMMMMMMMMMMM+nnn++MMMM^M^^==-~~~~~~~~~~~~#####|
z  -255 |##=====^++^^^^^^^^MMM++++nnnn+++MMMMM+++++++^^MM+MPMMMM^^=~~~~~~~~~~~~~~~~###|
z  -240 |##=====++^^^^^^^^^M^MMMMMM^^MMM+++++++MMMMMMM^MMM^MMMMM^=~~~~~~~v~~~~~A~~~~##|
z  -225 |##====++=======^^^MMMMMMM^^^MMMMMMMMMMM^MMMMM^^MMMMMMM^^~~~~v~~~~~~~~~~~~~~~#|
z  -210 |##===++=========^^^^MMMMMMMMM^MMMMMMMM^^6^^^MMMMMMM^^^^.~~v~~~~nAn~~~~~~~~~~#|
z  -195 |#=====+++==========^^^^++++++++++++++nnnnnnnn+++++++^==~~~~~~~n~~~nnn~~~~~~~#|
z  -180 |#=======+++===++++++++++++++++++++++++++nn++++++++++==.~~~~~nn~~~~~~nnA~~~~~#|
z  -165 |#-------==++++---------oo..~~~~~~~~~~~~~~~~~B~~~~..~~~~~~~nA~~~~~~~~~~~~~~~~#|
z  -150 |#....----++-++++++...oooooooooooooooooooooooooooo~~~~~~~nnn~~~~~~~~~~~~~~v~~#|
z  -135 |#......+++.......++oo.~~~~~~~v~~~v~~v~~A~~~~~~~~oo~~~L~n~~~~~~~~~~~~~~~v~~~.#|
z  -120 |#.....++...........-o.~~~~~~~~~~~~~~~~~~~~~~~~nnnnnn~~~~~~~~~~~~~~~~~~~~~~..#|
z  -105 |#....++..--=====-...oo~~v~~~~~A~~~~~~~~~~~~~~~A~~~o~~~~~~~~~~~~~~~~~v~~~....#|
z   -90 |#...++---=^^^^^^nnnn.o.~~~~~vi~v~~~~~~~~~~~~~~~~~~oo~~~~~~~....~~~~~~--==-..#|
z   -75 |#..++--=^^^^^^^^^^=nnnni~~~~~~~~~~~~~~~~~v~~v~~v~~~o.........=^^^^^^^^^^^^=-#|
z   -60 |..-+-=^^^^MMMMMM^^^^=-oo..~~~~~~~~~~L~~~~~~~~~~~~..o..-===--^nn^^^L^^^^^^^^-#|
z   -45 |..-+=^^^^MMMMMMMMM^^^=-o.....~~~~~~~~~~~~~~~.------oo-nnnnnnnn^++^^^^^^^^^^=#|
z   -30 |..++^^^^MMMMMMMMMMM^^^-o.....~v~~~~~~~~~v~~~~---2-nnnnn+=+==-=++^^^^^==^^^^=#|
z   -15 |..+=^^^^MMMMM5MMMMM^^^+o....~~~~v~~~~~~~~~v~~.-+--..o.=++=+++++.---...-=^^^=#|
z    +0 |..+-=^^^MMMMMMMMMM^^^^-o.....~~v~~~~~~~~~~~v~..+-...ooooo..............nnn==#|
z   +15 |..++=^^^^^MMMMMMM^^^^--o.....~~~~~~1~~~~~~~~~~~+........ooo...........nn-===#|
z   +30 |..-+.-=^^^^^^^^^^^^=-.oo......~~~~~~~~~~~~~~~~.+..........ooo--------nn-====#|
z   +45 |...+...--=^^B^^^^=-...o-.........~~~~..~~...++++.........--ioo-------n--====#|
z   +60 |...+-....-^^^^^^^-....o-..............+..++K+.....-----------oo----=====-===#|
z   +75 |...-++.............+++oo..........P+++++++.........--====----oo++----===----#|
z   +90 |.....+++......+++++....o-..............S...........---------oo---+++--------#|
z  +105 |.......++++++++.........o.............++.................-ooo-------+++--...#|
z  +120 |#.......++...............oooooo.oooooooooo.............oooo++-------.--P--..#|
z  +135 |#...---++...---..............+oo......++..oooooooooooooo-----++++++------...#|
z  +150 |#----=++-----------------..+++.........+-............------------==++----...#|
z  +165 |#--==++===========----3---++...........+++..........------===========++----.#|
z  +180 |##--==++============----B++..........-++-+++--......---======^^^^^====++---.#|
z  +195 |##======+=============--++---......--++-----++++-.-----====^B^^^^^^^==+=---##|
z  +210 |##======++============++-++--.....-+++-------++++++++++++++++^^4^^^+++=----##|
z  +225 |##=======+==L=======++===-+++-..+++-----------n-.-------===^^^^^^^^^===----##|
z  +240 |###======++===+=^=++=====---P+++-.---------...-nn--------===^^^+^^^====----##|
z  +255 |###=======+++=++++=======-------------.......---nnnnn-----++++++=======--####|
z  +270 |######=================---------------.......-----=+nn++++-------------######|
z  +285 |##########============----------------........--------...-------------#######|
z  +300 |#############=#############################............######################|
        x-304                               x0                                 x+304
```

Legende: `#` außerhalb; `~` Eis; `.` Boden unter y 12; `-` y 12 bis 32; `=` y 32 bis 60; `^` y 60 bis 100; `M` ab y 100; `o` Rundweg; `+` andere Wege; `n` Brücke oder Eisbogen; `v` Presseis; `A` Eisberg; `i` schwebende Insel; `1` bis `6` Fangstellen (Abschnitt 6); `S` Spawn; `P` Landefeld; `K` Kiosk; `B` Pip-Bot; `L` Wahrzeichen (verdeckt manchmal ein `P`, `5` oder `4`).

| Viertel | Mitte (x, z) | Wahrzeichen, Höhe | Akzentfarbe | Fangstelle |
|---|---|---|---|---|
| **1 Cocoa Harbor** mit Steam Terraces | (−70, 150) | The Tall Kettle, 74 | Kupfer | Steam Springs |
| **2 Comet Fjord**, das ganze Eis | (60, −95) | The Sleepy Comet, 118 (Hauptlandmarke), dazu Aurora Lighthouse, 72 | Mint | Ice Holes |
| **3 Hush Mountain** | (−200, −30) | der Eulenberg selbst, 136 | Pflaume | Owl Loft (versteckt) |
| **4 Glacier Crown** | (−20, −230) | The Blue Crown, 172 über dem Eis | tiefes Gletscherblau | Hush Falls (versteckt) |
| **5 Aurora Ridge** mit Chime Forest | (180, 0) | The Great Horn, 84 auf y 76 | Violett | Aurora Ridge |
| **6 Snowglobe Slopes** | (175, 200) | The Snow Globe, 74 auf y 66 | Schalrot | Snow Globe |

## 3. Relief

Das Gelände reicht von y −24 (Seegrund) bis y 172 (Spitze der Krone). Begehbar ist y −20 bis y 142. Rund 351.000 Quadrat-Studs liegen im Rand, 20 % davon sind Eis.

```text
Schnitt West nach Ost bei z = −20 (Eule, See, Aurora Ridge)
y 170 |                                                                             |
y 155 |                                                                             |
y 140 |                                                                             |
y 125 |                                                                             |
y 110 |        ###########                                                          |
y  95 |       ############                                                          |
y  80 |     ################                                                        |
y  65 |    ##################                                                  ###  |
y  50 |    ##################                                       ##        ##### |
y  35 |    ##################                                #############    ##### |
y  20 |  ####################                                ##############  ###### |
y   5 |############################~~~~~~~~~~~~~~~~~############################### |
       x−304                               x0                                 x+304

Schnitt Nord nach Süd bei x = 20 (Gletscher, See, Dorf, Hügel)
y 170 |                                                                             |
y 155 |                                                                             |
y 140 |                                                                             |
y 125 |                                                                             |
y 110 |                                                                             |
y  95 | ###########                                                                 |
y  80 | ###########                                                                 |
y  65 | #############                                                               |
y  50 | #############                                                               |
y  35 | ##############                                                              |
y  20 | ###############                                              #####          |
y   5 | ###############~~~~~~~~~~~~~~~~~~~~~~~~~~~~################################ |
       z−304                               z0                                 z+304

Schnitt West nach Ost bei z = 212 (Terrassen, Hügel, Schneekugel)
y 170 |                                                                             |
y 155 |                                                                             |
y 140 |                                                                             |
y 125 |                                                                             |
y 110 |                                                                             |
y  95 |                                                                             |
y  80 |                                                                             |
y  65 |                                                            ##########       |
y  50 |       #  #####   ##                                     #############       |
y  35 |   ###################                             ####################      |
y  20 |  ##########################      ###  ##### ##  #########################   |
y   5 |  #########################################################################  |
       x−304                               x0                                 x+304
```

| Viertel | Höhe der begehbaren Flächen | Profil in Worten |
|---|---|---|
| Cocoa Harbor | 0 bis 58, Kesseldach 132 | Platz auf y 2, dann Terrassen alle 11 Studs: Becken auf 11, 22, 34 und 46, Kessel auf 58. Nach Süden Hügel bis 30 mit Mulden dazwischen. |
| Comet Fjord | −20 bis 34, Insel 74 | Röhren auf −20, Eis auf 0, Eisberge 9 bis 34, Brücken 20 bis 35. |
| Hush Mountain | 12 bis 122, Ohren 152 | Fuß auf 12 bis 20, Rückweg auf 30, Flügelsimse auf 62, Loft auf 94, Nest zwischen den Ohren um 122. |
| Glacier Crown | 0 bis 142, Spitze 172 | Wand in drei Stufen: 34, 68 und 104. Oben wellig mit zwei Spalten bis 66. Im Westen der Eisfall als Treppe. |
| Aurora Ridge | 2 bis 84 | Grat in drei Stufen: 18, 44 und 76. Dazwischen schneidet der Blue Crack bis auf y 2. Eiswald um 27, Randgrat 36 bis 84. |
| Snowglobe Slopes | 14 bis 66, Kugel bis 140 | ein runder Berg, von allen Seiten anders steil, drei Abfahrten, ein Tunnel darunter. |

**Flach ist nur, was flach sein muss:** der Platz (Kasten 168 × 76 um (8, 77)) und das Eis. Überall sonst hat jedes Feld von 50 × 50 Studs mindestens 4 Studs Relief. Wellen in zwei Größen liegen auf allen Flächen, gebaute Flächen (Landefelder, Becken) sind höchstens 34 breit.

**Neue Formarten.** Die Luau-Datei erklärt jede als Formel: `swell` (Wellen), `terrace` (Stufen), `cliff` (Wand mit Vieleck als Kante), `ridge` (Grat), `canyon` (Schlucht), `basin` (Becken), `spire` (Spitze), `trail` (Weg formt den Boden). `mound`, `plateau` und `ramp` bleiben wie in `Kit`. Gerechnet wird in dieser Reihenfolge: `SHAPES`, `PATHS`, `SHAPES_LATE`.

### 3.1 Drei Ebenen übereinander

Diese Stellen liegen **genau** senkrecht übereinander. Das Prüfskript sucht die Böden selbst.

| Stelle | (x, z) | unten | Mitte | oben |
|---|---|---|---|---|
| S1 behind the falls | (20, −187) | 2 | 34 | 69 |
| S2 berg bridge A | (84, −121) | −20 | 0 | 26 |
| S3 berg bridge B | (149, −148) | −20 | 0 | 28 |
| S4 berg bridge C | (189, −188) | −20 | 0 | 34 |
| S5 berg bridge D | (230, −198) | −20 | 0 | 32 |
| S6 inside the owl | (−202, −20) | 20 | 94 | 122 |
| S7 rainbow arch | (143, −36) | 12 | 44 | 66 |
| S8 under the kettle | (−186, 218,5) | 23 | 48 | 79 |
| S9 snow globe | (200, 191) | 39 | 66 | 84 |
| S10 trestle | (93, 256) | 24 | 37 | 50 |

S1: Grotte, Sims, Swallow Bridge. S2 bis S5: Röhre, Eis, Eisbrücke. S6: Eulenhalle, Loft, Nest. S7: Echo Gallery, Gratstufe, Rainbow Arch. S8: Warm Cellar, Terrasse, Spout Walk. S9: Zahnradkeller, Boden der Kugel, Balkon. S10: Schlittentunnel, Hang, Bockbrücke.

### 3.2 Höhlen und Tunnel

- **Falls Cave** (20, 2, −206), Kuppel Ø 52, 25 hoch. Drei Zugänge zu Fuß: zwischen Vorhang und Fels von beiden Seiten in den Mund, Whisper Crack von Westen, Falls Street von unten. Dazu der Moulin von oben.
- **Eule:** Tür zwischen den Füßen (−122, −20), Halle Ø 44 und 34 hoch, Wendelweg 435° von y 20 auf 94, Ausgang auf den Südflügel bei y 62, Loft Ø 36, zwei Augen als Fenster, Kamin zum Nest.
- **Echo Gallery:** aus dem Blue Crack (134, 6) unter der zweiten Gratstufe zum See (134, −96).
- **Warm Cellar:** von den Steam Springs (−134, 180) unter dem Kessel durch zur Westterrasse (−252, 182).
- **Globe Cellar** (196, 140) bis (206, 270) und **Pipe Tunnel** (86, 224) bis (92, 288).
- Gänge sind 11 bis 14 breit und 11 bis 14 hoch. Das ist weniger als der Wunsch aus `ausbau-andere-orte.md` (14 breit, 16 hoch). **Kamera im Graubau zuerst hier prüfen**, notfalls verbreitern.

### 3.3 Brücken, Bögen, Inseln

| Bauwerk | Punkte (x, y, z) | Breite |
|---|---|---|
| SwallowBridge | (50, 68, −190) → (20, 69, −187) → (−10, 68, −190) | 9 |
| CreakBridge | (−102, 104, −260) → (−90, 105, −260) → (−78, 104, −260) | 7 |
| SnapBridge | (44, 104, −264) → (56, 105, −264) → (68, 104, −264) | 7 |
| QueensBalcony | (−54, 142, −262) → (−40, 142, −258) → (−26, 142, −262) | 12 |
| HarpBridge | (92, 18, −34) → (110, 27, −35) → (128, 32, −34) | 8 |
| RainbowArch | (196, 76, −56) → (170, 74, −48) → (144, 66, −38) → (126, 60, −40) | 9 |
| HaloArch | (246, 30, 40) → (256, 44, 16) → (278, 58, −4) | 8 |
| BergBridgeA | (66, 26, −114) → (84, 26, −120) → (102, 20, −126) | 8 |
| BergBridgeB | (136, 20, −138) → (149, 28, −148) → (162, 30, −162) | 8 |
| BergBridgeC | (178, 30, −178) → (188, 35, −190) → (198, 34, −204) | 8 |
| BergBridgeD | (218, 34, −204) → (236, 31, −190) → (250, 22, −180) | 8 |
| SpoutWalk | (−190, 78, 226) → (−180, 80, 214) → (−196, 82, 204) | 7 |
| GlobeRing | (200, 84, 190) → (222, 84, 212) → (200, 84, 234) → (178, 84, 212) → (200, 84, 190) | 7 |
| BobDeck | (228, 88, 226) → (236, 88, 226) | 10 |
| TrestleBridge | (66, 35, 232) → (92, 50, 256) → (120, 40, 264) | 8 |
| FeatherWalk | (−176, 62, −90) → (−150, 70, −82) → (−126, 78, −74) | 7 |

Schwebende Inseln: Tailend (−70, 74, −90) im Kometenschweif, Mooncrumb (170, 58, 44) über der Schlucht, Featherfloe (−120, 78, −72) am Ende des Feather Walk. Alle 20 bis 22 breit, Unterseite spitz. Der Rainbow Arch endet frei in der Luft: Sprungbrett auf die zweite Gratstufe.

## 4. Eis und Wasser

### 4.1 Das Eis
- Oberkante y 0, 2 dick, jadegrün, **deckend**. Nur acht runde Fenster (Radius 8 bis 14) sind klar. Durch sie sieht man in die Röhren.
- Darunter ist **kein Wasser**, sondern ein leerer, dunkelblauer Raum bis y −24 mit Pflanzen, Lichtfischen und Lichtstrahlen. Niemand kommt hinein. Es sieht aus wie Wasser und kostet fast nichts.
- **Presseis** (7 Stück, 4 bis 9 hoch): schräge Platten in Reihen, alle 30 Studs eine Lücke von 12. Man kann hindurchlaufen, darüberspringen oder dahinter sitzen.
- **Eislöcher** (8 Stück): dunkle, leicht dampfende Scheiben mit Rand. Niemand fällt hinein. SteamPond (−52, 30) bleibt offen, weil dort der warme Bach ankommt.
- Kein Feld von 80 × 80 Studs reinem Eis ist leer. Gerechnet, siehe Abschnitt 13.

| Eisberg | Mitte | Radius | Oben auf y | Weg hinauf |
|---|---|---|---|---|
| LanternBerg | (120, −128) | 25 | 20 | Stufen im Westen, Lift von unten |
| SeahorseBerg | (60, −112) | 13 | 26 | Brücke |
| MittenBerg | (170, −170) | 15 | 30 | Brücke |
| CakeBerg | (208, −214) | 17 | 34 | Brücke, Geysir |
| SnailBerg | (258, −174) | 13 | 22 | Brücke |
| ButtonBerg | (−64, −112) | 11 | 14 | Stufen, Schneepuff |
| PillowBerg | (6, −128) | 7 | 9 | Stufen |
| FarBerg | (254, −242) | 12 | 28 | Schneekanone |

Die Brücken bilden mit SK-02 eine eigene Runde: LanternBerg, MittenBerg, CakeBerg, SnailBerg, auf dem Eis zurück.

### 4.2 Unter dem Eis

| Röhre | Punkte (x, y, z) |
|---|---|
| BlueDoor | (−108, 6, 58) → (−86, −6, 45) → (−64, −17, 28) → (−36, −20, 6) → (−22, −20, −34) → (−16, −20, −62) |
| FishStreet | (−16, −20, −62) → (6, −20, −104) → (58, −20, −116) → (120, −20, −128) |
| ShipStreet | (120, −20, −128) → (166, −20, −160) → (204, −20, −138) |
| FallsStreet | (6, −20, −104) → (20, −20, −136) → (14, −18, −156) → (4, −15, −178) → (0, 2, −206) |
| BergStreet | (166, −20, −160) → (206, −20, −206) → (246, −20, −196) |

Räume: CometBelly (−16, −62), Lantern Well (120, −128), Ship Hold (204, −138), Aquarium (246, −196). Eingänge: **Blue Door** am Westufer (−108, 58), Falls Cave, Lift im Leuchtturm, Luke im Schiff. Kein Ende ist eine Sackgasse ohne Belohnung: Im Aquarium sitzt Bluebelle, und alle 40 Sekunden schwimmt der Seewal am großen Fenster vorbei.

Die Decke der Röhre bleibt überall unter dem Eis. Falls Street steigt erst im Fels hinter dem Wasserfall auf.

### 4.3 Wasserlauf
1. **Kalt:** MeltRun entspringt unter der Blue Crown, läuft über den Gletscher und fällt in den Moulin. Unten sammelt er sich in der Falls Cave und fließt unter das Eis.
2. **Frozen Falls** (20, −178): 38 breit, drei Vorhänge von y 104 über 68 und 34 bis 0. Zwischen Eis und Fels bleiben 6 Studs Gang. Am Tag tropft er.
3. **Warm:** Der Tall Kettle gießt bei (−182, 217) aus der Tülle ins oberste Becken. Der WarmBrook läuft durch vier Becken, unter dem Rundweg durch und in den SteamPond.
4. **Schlucht:** CrackBrook läuft durch den Blue Crack zum See.
5. **Abfluss:** Im Osten bei (300, −170) kippt das Eis als gefrorener SeaFall über die Kante ins Wolkenmeer.

### 4.4 Gleiten
- Auf dem Eis gilt Tempo 28 statt 16. Man beschleunigt in 0,8 s, bremst in rund 1 s und driftet weich in der Kurve. Kein Umfallen.
- In jedem Fangring, auf dem SkateRink-Rand und 4 Studs vor jedem Ufer gilt normale Haftung. So bleibt das Fangen ruhig.
- `Calm` schaltet das Driften ab, das Tempo bleibt.
- Der kleine Entwurf wollte kein Rutschen. Hier ist es geändert: Rutschen ist jetzt der Kern des Ortes, aber immer steuerbar.

## 5. Die sechs Viertel

### 5.1 Cocoa Harbor mit den Steam Terraces
**Gefühl:** nach Hause kommen. Kakao, Dampf, rosa Laternen.
**Wahrzeichen: The Tall Kettle** (−206, 58, 228), 74 hoch. Ein bauchiger Kupferkessel auf einem gemauerten Ofen, in dem man wohnt: runde Fenster, Deckel als Dach, Henkel als Balkon. Der Deckel hebt sich alle 20 Sekunden und pustet eine Dampfwolke. Aus der Tülle läuft das heiße Wasser für alle Becken.
**Drei Schauplätze**
- **Cocoa Market** (30, 96): neun Stände um einen Kakaokessel, Lichterketten. Hier steht die Bühne aus drei Bechern.
- **Bath House** (−152, 160): Dampfhaus mit runden Fenstern und Handtuchleine direkt an den Steam Springs.
- **Sled Station** (−30, 136): kleiner Bahnhof des Schlittenzugs mit Bogendach.

**Fangstelle:** Steam Springs (−132, 22, 166). Warmes Becken, flach, mit glatten Steinen. Ein Handtuch wandert über den Rand und hat Ohren.
**Kleinteile:** Schneetannen mit Schals, Fässer, Schlitten, Eimer, Dampfritzen, Trittsteine, Badeenten, Laternenpfähle.
**Verstecke**
- **CocoaBench** (−88, 9,2, 16): die Bank aus dem kleinen Entwurf, warm und windstill.
- **WarmCellar** (−200, 24, 222): Tunnel hinter dem Becken der Steam Springs, führt unter den Kessel.
- **SpoutNest** (−196, 82, 204): Ende des Spout Walk, Blick auf den Wasserstrahl.
- **TowelLoft** (−262, 34,6, 172): Absatz am Hinterausgang des Warm Cellar.

**Szenen**

| Szene (id) | Ort (x, y, z) | Wie viele | Am Tag | In der Nacht |
|---|---|---|---|---|
| `harbor_kettle_band` | (20, 2,2, 104) | 4 | macht Musik | macht Musik |
| `harbor_cocoa_queue` | (46, 2, 88) | 5 | steht an und freut sich vorn | sitzt zusammen |
| `harbor_big_bath` | (−100, 11, 138) | 5 | badet und spritzt | badet und spritzt |
| `harbor_lantern_party` | (−52, 4,6, 104) | 5 | hängt Laternen auf | tanzt im Kreis |
| `harbor_nap_pile` | (−178, 46, 214) | 4 | sitzt zusammen | schläft als Haufen |
| `harbor_snowball_targets` | (0, 21,6, 186) | 4 | wirft Schneebälle auf Ziele | schaut in den Himmel |

**Bewohner:** Cocoa Joe, Mimi Steam, Conductor Toot. **Spielzeug:** SL-03, GL-09, PF-04, SC-03, SP-01.
**Antwortet auf den Spieler:** FogHorn (58, 72), LanternPost (−14, 106), MarshmallowPit (62, 120), SnowPalKit (−62, 74), SteamVents (−134, 206), DuckPool (−160, 192), PineShake (−32, 182), HotStones (−118, 246), KettleWhistle (−236, 236), ScarfPines (−180, 284), SouthDrums (0, 240), SnowSwing (−14, 276), TreatBell (2, 54), PadLanterns (−58, 250), GiggleDrift (−110, 280).
**Ton:** Klavier und Glöckchen, Gluckern, Kesselpfeifen alle 5 Minuten.

### 5.2 Comet Fjord
**Gefühl:** loslaufen und nicht mehr aufhören wollen.
**Hauptlandmarke: The Sleepy Comet** (−16, 0, −62), 118 hoch. Kopf und Gesicht wie im kleinen Entwurf (Ø 22,5). Der Schweif ist neu verlängert: Er schwingt nach Nordwesten bis (−88, 118, −104) und trägt die Insel Tailend. Alle 8 Sekunden läuft ein Licht den Schweif hinauf.
**Zweites Wahrzeichen: Aurora Lighthouse** (120, 20, −128), 72 hoch. Schlanker Turm aus Eisringen auf dem LanternBerg. Sein Lichtfächer dreht sich in 12 Sekunden. Beim Polarlicht bündelt er die Farben.
**Drei Schauplätze**
- **Ship Snuggle** (204, −138): ein hölzernes Spielzeugschiff, 60 lang, Mast 48, schief eingefroren. Rutsche aus dem Bullauge, Netz am Mast, Glocke, Luke nach unten.
- **Skate Rink** (26, −50): gefegte Bahn 44 × 30 mit Laternenpfählen.
- **Whale Window** (246, −20, −196): runder Raum unter dem Eis.

**Fangstelle:** Ice Holes (−22, 0, 8), unverändert.
**Kleinteile:** Eisschollen, Schneewehen, Fahnen, Angelhocker, Eiszapfen an jedem Berg, Schlittschuhspuren.
**Verstecke**
- **CometBelly** (−16, −20, −62): unter dem Kometen, sein Bauch leuchtet warm durch die Decke.
- **CaptainsCabin** (204, −20, −138): Luke im Schiffsrumpf, mit dem Lift hinunter.
- **Tailend** (−70, 74, −90): Insel im Kometenschweif, nur mit der Schneekanone.
- **FarBerg** (254, 28, −242): der letzte Eisberg, nur mit der Schneekanone.

**Szenen**

| Szene (id) | Ort (x, y, z) | Wie viele | Am Tag | In der Nacht |
|---|---|---|---|---|
| `fjord_skate_circle` | (26, 0, −50) | 6 | läuft Schlittschuh im Kreis | läuft Schlittschuh im Kreis |
| `fjord_bubble_fishing` | (58, 0, −134) | 4 | angelt Blasen aus dem Eisloch | angelt Blasen aus dem Eisloch |
| `fjord_pal_race` | (−50, 0, −156) | 5 | rutscht auf dem Bauch um die Wette | zieht mit Laternen vorbei |
| `fjord_ship_crew` | (198, 0, −120) | 5 | klettert im Schiff und winkt | tanzt im Kreis |
| `fjord_comet_lullaby` | (−2, 0, −44) | 5 | sitzt zusammen | schläft als Haufen |
| `fjord_bay_hockey` | (246, 0, −122) | 6 | spielt Fangen | spielt Fangen |
| `fjord_berg_divers` | (226, 0, −246) | 4 | springt der Reihe nach | sitzt zusammen |

**Bewohner:** Skipper Slide, Keeper Glow, Captain Snuggle, Bluebelle. **Spielzeug:** SK-01, SK-02, BT-01, BT-02, SC-01, SC-02, PF-05, GL-06, GL-07, GL-10, SP-02.
**Antwortet auf den Spieler:** ChimePlates (70, −62), PenguinBowling (−76, −136), BubbleHole (178, −118), FrostFlowers (6, −108), CrackMelody (−52, −66), MittenSqueeze (182, −184), FoamCorner (170, −270), IceTelescope (280, −150), RimWindow (290, −90).
**Ton:** Das Eis singt. Jede Schlittschuhkurve gibt einen leisen Ton, Vollbremsung ein Glissando.

### 5.3 Hush Mountain
**Gefühl:** leise sein, weil jemand schläft.
**Wahrzeichen: Hush Mountain** (−202, −20), 136 hoch. Eine sitzende Schnee-Eule: runder Bauch, zwei Flügel als Simse, Kopf mit zwei Federohren. Das Gelände gibt die Masse. Gesichtsscheiben, Schnabel, Augenringe, Brustfedern und Krallen sind Modelle. Die Augen sind echte Fenster (y 97) und leuchten golden zum See.
**Drei Schauplätze**
- **Owl Hall** (−202, 20, −20): Halle mit Eulenuhr, Teppichen und einer Lampe aus Zweigen. Außen herum steigt der Wendelweg.
- **Feather Ribs** (−150, 44): fünf Federn aus Eis bilden Bögen über dem Westweg.
- **Pine Town** (−250, 96): vier Hütten in Riesentannen, warme Fenster.

**Fangstelle:** Owl Loft (−200, 94, −20), versteckt. Federpolster, Mondlicht durch die Augen. Von außen sieht man nur, dass drinnen Licht brennt. Hinweis von Pinny: „She keeps the best seat behind her eyes.“
**Kleinteile:** Riesentannen, Eulensteine, Nistkästen, Federn, Lampen, Schneehauben.
**Verstecke**
- **OwlNest** (−204, 135,5, 2): zwischen den Ohren, durch den Kamin im Loft.
- **Featherfloe** (−120, 78, −72): schwebende Insel, über den Feather Walk.
- **SnoreHollow** (−286, 32,9, −20): hinter der Eule, hier hört man sie schnarchen.
- **NorthWing** (−206, 62, −92): Absatz unter dem Flügel, mit dem Schneepuff vom Rückweg.

**Szenen**

| Szene (id) | Ort (x, y, z) | Wie viele | Am Tag | In der Nacht |
|---|---|---|---|---|
| `owl_scarf_knit` | (−190, 20, −8) | 4 | sitzt zusammen | schläft als Haufen |
| `owl_feather_tag` | (−142, 6,6, 62) | 4 | spielt Fangen | tanzt im Kreis |
| `owl_wing_watch` | (−188, 62, 52) | 4 | sitzt zusammen | schaut in den Himmel |
| `owl_pine_lamps` | (−238, 30, 104) | 4 | hängt Laternen auf | zieht mit Laternen vorbei |
| `owl_hide_seek` | (−270, 25,3, −100) | 5 | spielt Verstecken | schläft als Haufen |

**Bewohner:** Pinny. **Spielzeug:** SL-02, GL-05, PF-01.
**Antwortet auf den Spieler:** SnowOwlets (−150, −72), PineLamps (−270, 124), FluffDrift (−176, 104), HootStone (−262, 44), IcicleComb (−190, −128), OwlDoorMat (−124, 4), SnowGeyser (−246, −66), EmberBowl (−240, −172), FeatherCurl (−240, 0), ShelfLedge (−210, 150), ShoreOwlet (−90, −30), SnowDoorway (−140, −140), WestTelescope (−290, 70), BeakKnocker (−140, −20).
**Ton:** tiefes Atmen alle 7 Sekunden, weiches „Huu“, Uhrwerk in der Halle.

### 5.4 Glacier Crown
**Gefühl:** winzig sein und trotzdem hinaufkommen.
**Wahrzeichen: The Blue Crown** (−40, −280), Spitze y 172. Vier runde Eistürme bilden eine Krone. Oben brennen blaue Lichter wie in einem Schloss. Davor der gefrorene Wasserfall über drei Stufen.
**Drei Schauplätze**
- **Frozen Falls** (20, −174): drei Eisvorhänge, dahinter der Gang.
- **Serac Street** (−240, −238): schiefe, dicke Eistürme links und rechts vom Aufstieg.
- **Ice Organ** (20, 2, −228): Wand aus Eiszapfen in der Grotte. Jeder Zapfen ist ein Ton.

**Fangstelle:** Hush Falls (20, 2, −208), versteckt. Blaue Grotte, flacher Schmelzwasserteich, oben fällt Licht durch den Moulin. Hinweis von Doctor Drip: „I hear water. Behind the ice!“
**Drei Wege nach oben:** Icefall Climb zu Fuß; Sims 34, GL-01, Swallow Bridge, GL-02; von der Eule über den Rückweg. **Schnell hinunter:** SL-01, SL-06, ZP-02.
**Kleinteile:** Eiszapfen in drei Größen, Wächten aus Schnee, Messstangen, Zelte in warmen Farben, Eisblumen.
**Verstecke**
- **Moulin** (34, 4, −222): blauer Schacht mit Wendelrutsche, von der Gletscherkante.
- **WhisperCrack** (−60, 2, −194): enger Gang aus der Grotte nach Westen.
- **CreakBottom** (−88, 66, −246): Boden der westlichen Spalte, ein Geysir bringt einen zurück.
- **QueensBalcony** (−40, 142, −258): der höchste Platz im ganzen Spiel.

**Szenen**

| Szene (id) | Ort (x, y, z) | Wie viele | Am Tag | In der Nacht |
|---|---|---|---|---|
| `crown_icicle_choir` | (8, 2, −218) | 4 | macht Musik | macht Musik |
| `crown_pal_builders` | (−6, 100,1, −240) | 5 | baut ein Schneewesen | sitzt zusammen |
| `crown_ledge_slide` | (−68, 34, −184) | 4 | rutscht auf dem Bauch um die Wette | zieht mit Laternen vorbei |
| `crown_serac_picnic` | (−240, 73,7, −236) | 4 | macht Picknick | schaut in den Himmel |
| `crown_aurora_camp` | (78, 104,4, −244) | 5 | sitzt zusammen | schaut in den Himmel |

**Bewohner:** Shard, Doctor Drip. **Spielzeug:** SL-01, SL-06, GL-01 bis GL-04, ZP-02.
**Antwortet auf den Spieler:** SeracBells (−206, −204), WindFlags (−124, −284), MeltLadle (−62, −270), CrownMirror (8, −278), LedgeChimes (−4, −184), SeracMaze (−186, −232), RulerPole (−250, −222), FrostDoor (−178, −186), PadFlags (116, −236), IcicleOrgan (−280, −200).
**Ton:** oben Wind und Fahnen, in der Grotte Tropfen mit langem Hall.

### 5.5 Aurora Ridge mit Blue Crack und Chime Forest
**Gefühl:** alles klingt.
**Wahrzeichen: The Great Horn** (224, 76, −60), 84 hoch. Ein geschwungenes, gedrehtes Eishorn wie bei einem Steinbock, aber glatt und rund. Bei Wind summt es. Beim Polarlicht wandern die Farben darin, und für 8 Sekunden sieht man Glaskrags Umriss.
**Drei Schauplätze**
- **Blue Crack** (150, 8): Eisspalte zum Durchlaufen, 160 lang, Boden 14 breit, mit Bach und warmen Lampen in den Wänden. Der Rundweg führt hindurch.
- **Ice Harp** (110, 27, −35): Eissaiten über der Harp Bridge. Wer darüber läuft, spielt.
- **Chime Forest** (214, 72): vierzig Bäume aus Kristalleis, jeder mit eigenem Ton.

**Fangstelle:** Aurora Ridge (76, 18, −34), unverändert, mit den sieben Eishörnern. **Glaskrag nur hier und nur beim Polarlicht.**
**Kleinteile:** Kristallbäume in vier Größen, Splitter, Eisblumen, Lampen, Papierschiffchen, Windspiele.
**Verstecke**
- **EchoGallery** (144, 12, −40): Tunnel vom Blue Crack zum See.
- **Mooncrumb** (170, 58, 44): schwebende Insel über der Schlucht.
- **CrackCellar** (256, 10,4, 12): hinter dem gefrorenen Fall am Ende der Schlucht.
- **HaloSeat** (256, 44, 16): Mitte des Halo Arch, Beine baumeln lassen.

**Szenen**

| Szene (id) | Ort (x, y, z) | Wie viele | Am Tag | In der Nacht |
|---|---|---|---|---|
| `ridge_harp_players` | (90, 18, −28) | 3 | macht Musik | macht Musik |
| `ridge_chime_dance` | (216, 27,4, 80) | 5 | tanzt im Kreis | tanzt im Kreis |
| `ridge_crack_boats` | (176, 2,3, 10) | 4 | lässt Schiffchen fahren | lässt Schiffchen fahren |
| `ridge_aurora_watch` | (206, 76, −58) | 5 | sitzt zusammen | schaut in den Himmel |

**Bewohner:** Harpa. **Spielzeug:** SL-05, GL-08, GL-11, PF-02, ZP-01.
**Antwortet auf den Spieler:** ShoreIcicles (58, 4), WarmLamp (110, −56), EchoWall (220, 12), HornVent (240, −44), ChimeRing (238, 56), RimBench (286, 60), WhalebackSwing (118, 74), FlowerCrystals (126, 14).
**Ton:** fünf Töne einer Tonleiter, darum klingt nichts falsch.

### 5.6 Snowglobe Slopes
**Gefühl:** Ferien. Hinauf, hinunter, noch mal.
**Wahrzeichen: The Snow Globe** (200, 66, 212), 74 hoch. Glaskugel Ø 64 auf geschnitztem Sockel mit Stern oben (Kugelmitte y 90). Türen im Westen, Süden und Osten. Drinnen steht eine winzige Bubble Meadow mit Mama Pompoms Baum, 14 hoch, und es schneit immer.
**Drei Schauplätze**
- **Bob Tower** (232, 226): Startturm der Bobröhre, 24 hoch, mit Lift.
- **Snow Pal Parade** (110, 230): zwanzig Schneewesen in einer Reihe, jedes mit anderem Hut.
- **Igloo Row** (160, 152): fünf Iglus mit echten Türen.

**Fangstelle:** Snow Globe (200, 66, 212), sichtbar, mitten in der Kugel.
**Kleinteile:** Schlitten, Fähnchen, Schneetannen, Zäune, Schneebälle, Waffelwagen, Skibrillen.
**Verstecke**
- **GlobeCellar** (200, 40, 212): Tunnel unter der Kugel, man sieht die Zahnräder, die es schneien lassen.
- **GlobeRing** (200, 84, 234): Balkon innen in der Schneekugel.
- **TrestleCamp** (94, 24, 252): Schlittentunnel unter der Bockbrücke.
- **LastIgloo** (176, 31,8, 156): das Iglu mit einem zweiten Zimmer.

**Szenen**

| Szene (id) | Ort (x, y, z) | Wie viele | Am Tag | In der Nacht |
|---|---|---|---|---|
| `slopes_sled_race` | (232, 65,8, 200) | 5 | rodelt um die Wette | rodelt um die Wette |
| `slopes_pal_contest` | (110, 24,8, 230) | 5 | baut ein Schneewesen | tanzt im Kreis |
| `slopes_puff_party` | (172, 33,3, 160) | 5 | springt der Reihe nach | springt der Reihe nach |
| `slopes_globe_visitors` | (206, 66, 200) | 4 | sitzt zusammen | schläft als Haufen |
| `slopes_cocoa_stop` | (152, 21,8, 128) | 4 | steht an und freut sich vorn | sitzt zusammen |

**Bewohner:** Frosty Fred, Baker Bun. **Spielzeug:** SL-04, SD-01, SD-02, PF-03, GL-12.
**Antwortet auf den Spieler:** SledDogs (124, 126), GateBell (250, 150), PuffField (214, 158), SnowRoller (140, 276), HatStand (96, 206), PineBand (242, 118), TobogganPile (40, 210), StarSled (220, 280), EdgeBench (272, 256).
**Ton:** Blechbläser, Schellen, Jubel am Ziel. In der Kugel spielt eine Spieluhr das Lied von Bubble Meadow.

## 6. Fangstellen und Verkaufen

| Nr. | Spot-ID | Name | Art | Mitte (x, y, z) | Radius | Heimat von | Verkauf |
|---|---|---|---|---|---|---|---|
| 1 | `lake_holes` | Ice Holes | sichtbar | (−22, 0, 8) | 16 | Plungo, Lunafin | Kiosk, 5,6 s |
| 2 | `lake_ridge` | Aurora Ridge | sichtbar | (76, 18, −34) | 14 | Auroo, Glaskrag | Kiosk, 7 s |
| 3 | `lake_springs` | Steam Springs | sichtbar | (−132, 22, 166) | 14 | Chillop, Sealumi | PipBot_Steam, 1,5 s |
| 4 | `lake_globe` | Snow Globe | sichtbar | (200, 66, 212) | 14 | Flurrbo, Glissy | PipBot_Scarf, 1,5 s |
| 5 | `lake_owl` | Owl Loft | **versteckt**, +25 % Glück | (−200, 94, −20) | 12 | Mittsy, Hushoo | PipBot_Hoot, 9 s |
| 6 | `lake_falls` | Hush Falls | **versteckt**, +25 % Glück | (20, 2, −208) | 14 | Polaroo | PipBot_Drip, 4,2 s |

- Neue IDs: `lake_springs`, `lake_globe`, `lake_owl`, `lake_falls`. Sie ersetzen die Vorschläge `lake_pines`, `lake_crater` und `lake_whale` aus `ausbau-andere-orte.md`. `lake_globe` bleibt, ist aber jetzt sichtbar statt versteckt, weil eine 74 Studs hohe Kugel kein Versteck ist.
- Versteckte Stellen: keine Lichtsäule, kein Symbol auf der Karte. Beim ersten Betreten Stempel und Belohnung wie auf der Wiese.
- Fünf Verkaufsstellen statt zwei bis drei. Grund: Der Ort hat fünf getrennte Höhen. Alle Bots kaufen nur an.
- Von überall im Dorf sind es höchstens 10 Sekunden zum Kiosk.

**Gewichte je Stelle** (fett = Heimat). Jede Stelle hat mindestens eine gewöhnliche, eine ungewöhnliche und eine seltene Art. Das prüft `lake3_check.py` nicht, es ist von Hand an der Tabelle geprüft.

| Art | `lake_holes` | `lake_ridge` | `lake_springs` | `lake_globe` | `lake_owl` | `lake_falls` |
|---|---|---|---|---|---|---|
| Chillop | 0,8 | 0 | **1** | 0 | 0 | 0,8 |
| Flurrbo | 0,5 | 0,5 | 0 | **1** | 0,5 | 0,5 |
| Mittsy | 0 | 0,8 | 0,5 | 0,5 | **1** | 0 |
| Plungo | **1** | 0 | 0,8 | 0 | 0 | 0,8 |
| Glissy | 0 | 0,8 | 0 | **1** | 0,8 | 0 |
| Sealumi | 0,8 | 0 | **1,2** | 0 | 0 | 0,8 |
| Hushoo | 0 | 0,8 | 0 | 0,8 | **1,2** | 0 |
| Lunafin | **1,2** | 0 | 0,5 | 0 | 0 | 0,8 |
| Auroo | 0 | **1,2** | 0 | 0,5 | 0,8 | 0 |
| Polaroo | 1 | 1 | 1 | 1 | 1 | **1,5** |
| Glaskrag | 0 | **1** | 0 | 0 | 0 | 0 |

Lunafin kommt nur nachts. Glaskrag zählt nur beim Polarlicht. Diese Werte sind Startwerte und müssen in die Tests für `Logic/Luck`.

## 7. Wege und Laufzeiten

Der **Rundweg** hat 1.087 Studs: 68 Sekunden zu Fuß, 62 Sekunden, wenn man das Eisstück gleitet. Er führt vom Platz am Terrassenfuß entlang, vor der Eule vorbei, hinunter aufs Eis, unter der Gletscherwand entlang, durch den Blue Crack, am Chime Forest hinauf und über die Hänge zurück. Steilster Weg: 28,9° (Icefall Climb).

| Strecke | Studs | Sekunden zu Fuß (16) | mit Schlittschuhen auf dem Eis (28) |
|---|---|---|---|
| Spawn → Ice Holes | 82 | 5,1 | 5,1 |
| Spawn → Aurora Ridge | 147 | 9,2 | 9,2 |
| Spawn → Steam Springs | 200 | 12,5 | 12,5 |
| Spawn → Snow Globe | 263 | 16,5 | 16,5 |
| Spawn → Hush Falls (über das Eis) | 296 | 18,5 | 17,4 |
| Spawn → Owl Loft (zu Fuß) | 634 | 39,6 | 39,6 |
| Spawn → Leuchtturm | 271 | 17 | 15,6 |
| Spawn → Great Horn | 314 | 19,6 | 19,6 |
| Spawn → Gletscherkante oben (zu Fuß) | 802 | 50,2 | 50,2 |
| Aurora Ridge → Great Horn | 168 | 10,5 | 10,5 |
| Snow Globe → Kiosk | 323 | 20,2 | 20,2 |
| Hush Falls → Whale Window (unter dem Eis) | 373 | 23,3 | 23,3 |

Kürzester Weg über Wege, Tunnel und Brücken, ohne Spielzeug. Mit Lift und Rutsche geht es schneller.

| Weg | Breite | Länge | Punkte (x, y, z) |
|---|---|---|---|
| Main | 10 | 18 | (8, 2, 84) → (4, 2, 66) |
| RidgeRamp | 10 | 144 | (8, 2, 80) → (44, 2, 54) → (74, 2, 44) → (74, 18, −12) → (76, 18, −24) |
| KioskArm | 8 | 9 | (24, 2, 68) → (33, 2, 65) |
| PadArm | 8 | 27 | (6, 2, 80) → (−21, 2, 80) |
| KettleClimb | 8 | 201 | (−60, 9, 128) → (−88, 17, 160) → (−112, 25, 198) → (−146, 37, 230) → (−182, 58, 262) → (−192, 58, 246) |
| KettlePadArm | 7 | 50 | (−112, 25, 198) → (−84, 30, 226) → (−80, 30, 236) |
| LanternLane | 8 | 209 | (8, 2, 84) → (0, 8, 122) → (14, 18, 164) → (−14, 25, 206) → (−46, 28, 232) → (−80, 30, 236) |
| WestClimb | 8 | 172 | (14, 18, 164) → (58, 28, 200) → (106, 40, 208) → (148, 54, 204) → (172, 66, 210) |
| GlobeClimb | 8 | 184 | (150, 22, 122) → (222, 40, 136) → (262, 54, 178) → (248, 66, 212) → (232, 66, 214) |
| SouthLane | 6 | 191 | (58, 28, 200) → (70, 36, 240) → (110, 38, 266) → (160, 46, 262) → (196, 60, 254) → (200, 66, 240) |
| OwlDoor | 8 | 20 | (−121, 13, 0) → (−124, 16, −20) |
| WestShelf | 6 | 285 | (−128, 16, 70) → (−176, 24, 92) → (−232, 30, 112) → (−262, 34, 160) → (−240, 40, 196) → (−226, 58, 246) → (−206, 58, 254) |
| BackOfTheOwl | 6 | 315 | (−232, 30, 112) → (−276, 30, 70) → (−286, 34, 0) → (−280, 30, −70) → (−250, 32, −128) → (−216, 38, −162) |
| IcefallClimb | 8 | 269 | (−150, 15, −135) → (−216, 38, −162) → (−262, 62, −208) → (−226, 84, −264) → (−160, 104, −264) |
| CrownWest | 8 | 62 | (−160, 104, −264) → (−98, 104, −260) |
| CrownTop | 8 | 135 | (−80, 104, −260) → (−46, 104, −240) → (6, 104, −250) → (46, 104, −264) |
| CrownEast | 8 | 18 | (66, 104, −264) → (84, 104, −262) |
| LedgeLow | 8 | 332 | (−216, 38, −162) → (−176, 34, −182) → (−122, 34, −173) → (−68, 34, −184) → (−30, 34, −175) → (−4, 34, −184) → (44, 34, −184) → (66, 34, −173) → (104, 34, −180) |
| LedgeHighEast | 7 | 55 | (104, 68, −194) → (64, 68, −188) → (50, 68, −192) |
| LedgeHighWest | 7 | 111 | (−10, 68, −192) → (−32, 68, −190) → (−70, 68, −200) → (−118, 68, −188) |
| RidgeStep2 | 7 | 37 | (128, 32, −34) → (140, 40, −16) → (152, 44, −26) |
| RidgeStep3 | 7 | 72 | (152, 44, −26) → (172, 52, −14) → (194, 64, −20) → (204, 76, −44) |
| ChimeArm | 6 | 76 | (190, 26, 70) → (222, 28, 88) → (256, 30, 108) |
| LoopSouth | 10 | 433 | (0, 8, 122) → (−60, 9, 128) → (−108, 12, 112) → (−128, 16, 70) → (−121, 13, 0) → (−120, 12, −44) → (−138, 16, −100) → (−150, 15, −135) → (−118, 7, −158) → (−92, 0, −156) |
| LoopIce | 12 | 239 | (−92, 0, −156) → (−40, 0, −150) → (20, 0, −152) → (82, 0, −146) → (98, 0, −98) → (104, 0, −86) |
| LoopCrack | 10 | 415 | (104, 0, −86) → (109, 2, −40) → (116, 4, −4) → (150, 7, 10) → (176, 17, 38) → (190, 26, 70) → (172, 24, 104) → (150, 22, 122) → (108, 14, 140) → (56, 9, 134) → (0, 8, 122) |

- Auf dem Eis gibt es keine Wegplatten, nur Laternenpfähle alle 24 Studs.
- Wege sind festgetretener Schnee mit Rand aus Schneewulst. Leuchten in Rosa, alle 34 Studs, versetzt. Sie tragen kein Licht.
- An jeder Kreuzung ein Wegweiser mit Bild: Kessel, Komet, Eule, Krone, Horn, Kugel.

## 8. Leben

### 8.1 Bewohner (13)

| Name | Start | Tut | Tagesweg (x, z) | Auftrag | Stardust |
|---|---|---|---|---|---|
| **Cocoa Joe** | (34, 2, 92) | rührt im Kakaokessel | (34, 92) → (8, 84) → (0, 122) → (−30, 130) | 5 Marshmallows finden | 60 |
| **Mimi Steam** | (−120, 19,8, 152) | reicht Handtücher | (−120, 152) → (−88, 160) → (−60, 128) → (−88, 160) | 3 Chillop fangen | 70 |
| **Conductor Toot** | (−34, 8,6, 128) | fährt mit dem Schlittenzug | (−34, 128) → (0, 122) → (56, 134) → (150, 122) | eine ganze Runde mitfahren | 60 |
| **Skipper Slide** | (6, 0, −26) | läuft Achter auf dem Eis | (6, −26) → (26, −56) → (−46, −100) → (−40, −40) | durch 10 Tore gleiten | 60 |
| **Keeper Glow** | (130, 20, −120) | putzt die Lampe im Leuchtturm | (130, −120) → (96, −130) → (82, −146) → (96, −130) | bei einer Sichtung dabei sein | 80 |
| **Captain Snuggle** | (214, 0, −122) | wartet auf Tauwetter und hat es nicht eilig | (214, −122) → (232, −140) → (222, −160) → (186, −142) | 3 Plungo fangen | 70 |
| **Bluebelle** | (238, −20, −192) | singt mit dem Seewal | (238, −192) → (206, −206) → (166, −160) → (204, −138) | ihre Melodie nachspielen | 80 |
| **Pinny** | (−196, 20, −30) | zieht die Eulenuhr auf | (−196, −30) → (−150, −20) → (−121, 0) → (−128, 70) | 5 Lampen reparieren | 70 |
| **Shard** | (−52, 102,2, −236) | misst den Gletscher mit dem Lineal | (−52, −236) → (6, −250) → (46, −264) → (84, −262) | 15 Splitter sammeln | 60 |
| **Doctor Drip** | (36, 0, −162) | zählt Eiszapfen und fängt immer neu an | (36, −162) → (20, −172) → (20, −196) → (−40, −150) | 2 versteckte Stellen finden | 80 |
| **Harpa** | (188, 23,9, 62) | stimmt die Klangbäume | (188, 62) → (222, 88) → (256, 108) → (176, 38) | 5 Bäume in Reihenfolge spielen | 70 |
| **Frosty Fred** | (118, 24,6, 216) | Schneewesen, sucht seine Nase | (118, 216) → (148, 204) → (172, 210) → (106, 208) | die Nase finden | 70 |
| **Baker Bun** | (158, 23,8, 128) | verkauft Sternwaffeln | (158, 128) → (222, 136) → (150, 122) → (108, 140) | 3 Flurrbo fangen | 70 |

Tageslauf: am Tag am Startpunkt, am Abend der zweite und dritte Punkt, nachts der vierte. Wechsel zu Fuß, sodass immer jemand unterwegs ist. Bei Polarlicht bleiben alle stehen und schauen für 10 Sekunden hoch.
Marshmallows, Nase und Lampen liegen als `QuestItem` an Orten aus `REACTIVES` des Viertels. „Mitfahren“, „Tore“ und „Melodie“ brauchen neue Auftragsarten, siehe Abschnitt 15.

### 8.2 Wilde Aliens (25 Zonen, höchstens 28 gleichzeitig)

| Zone | Mitte | Radius | Anzahl | Verhalten | Arten |
|---|---|---|---|---|---|
| Plaza | (−8, 2, 96) | 24 | 4 | Herde | Mittsy, Flurrbo |
| Pools | (−120, 22, 160) | 30 | 5 | streift umher | Chillop |
| TerraceTop | (−226, 56,4, 206) | 28 | 4 | streift umher | Chillop, Mittsy |
| SouthHills | (−30, 13,6, 240) | 38 | 5 | Fangen | Flurrbo, Mittsy |
| OldBay | (10, 0, −20) | 28 | 5 | rutscht auf dem Bauch | Glissy, Chillop |
| MidIce | (−40, 0, −110) | 32 | 5 | rutscht auf dem Bauch | Glissy, Plungo |
| BergGarden | (176, 0, −190) | 34 | 5 | rutscht auf dem Bauch | Glissy |
| FarBay | (262, 0, −206) | 28 | 4 | Herde | Plungo |
| FishStreet | (58, −20, −116) | 26 | 5 | schwimmt unter dem Eis | Plungo |
| OwlFeet | (−136, 39,8, −52) | 24 | 5 | Herde | Mittsy |
| PineTown | (−244, 30, 104) | 32 | 5 | streift umher | Mittsy, Flurrbo |
| OwlBack | (−276, 39,2, −40) | 26 | 5 | Fangen | Mittsy, Flurrbo |
| OwlTop | (−190, 121,8, −20) | 14 | 3 | streift umher | Mittsy |
| Icefall | (−230, 45,5, −200) | 34 | 5 | Fangen | Flurrbo |
| GlacierWest | (−130, 103,4, −270) | 28 | 5 | Herde | Chillop, Flurrbo |
| GlacierEast | (20, 106,8, −268) | 30 | 5 | rutscht auf dem Bauch | Glissy, Flurrbo |
| Crack | (146, 6,6, 8) | 26 | 4 | streift umher | Mittsy, Glissy |
| Whaleback | (112, 30,6, 72) | 30 | 5 | rutscht auf dem Bauch | Flurrbo, Glissy |
| Chimes | (226, 25,5, 72) | 34 | 5 | streift umher | Glissy, Mittsy |
| HornStep | (214, 76, −40) | 22 | 4 | Herde | Mittsy |
| RimWall | (280, 58,6, 0) | 24 | 3 | streift umher | Glissy |
| SledField | (130, 28,6, 180) | 32 | 5 | rutscht auf dem Bauch | Flurrbo, Glissy |
| GlobeHill | (244, 35,9, 236) | 28 | 5 | Fangen | Flurrbo |
| SouthTrestle | (110, 37,8, 262) | 28 | 4 | streift umher | Mittsy, Flurrbo |
| PadHill | (268, 14,8, 150) | 24 | 4 | streift umher | Flurrbo, Mittsy |

Nachts schläft ein Teil, dafür kommt Lunafin unter dem Eis dazu. An den acht Fenstern sieht man ihn von oben.

### 8.3 Verkehr
- **3 Eissegelboote** kreuzen über den See, Tempo 20 bis 24. Zwei weitere stehen zum Selberfahren bereit (BT-01, BT-02): aufsteigen, lenken, höchstens Tempo 40. Alle halten sich vom Ufer fern.
- **Schlittenzug:** Lok wie eine Teekanne, vier Schlitten, fünf Halte, fährt den ganzen Rundweg. Man darf mitfahren.
- **3 Laternenballons** über Dorf, Gletscher und Hängen.
- **Pal Parade:** zwölf kleine Wesen im Gänsemarsch über den Platz. Pinguinartig im Gang, aber eigene Aliens mit Antennen.
- **Seewal** unter dem Eis, Runde am Aquarium. Dazu Besucherraketen auf allen vier Feldern.

### 8.4 Sichtungen und Sternschnuppen

| Viertel | Sichtung 1 | Sichtung 2 | Sichtung 3 | Schauer: Mitte, Radius |
|---|---|---|---|---|
| Cocoa Harbor | (52, 5,1, 106) | (−56, 7,1, 214) | (−236, 55, 254) | (−30, 160), 40 |
| Comet Fjord | (44, 0, −30) | (−66, 0, −148) | (264, 0, −212) | (40, −90), 45 |
| Hush Mountain | (−150, 6,2, −104) | (−256, 6,9, 116) | (−194, 62, 56) | (−240, 90), 36 |
| Glacier Crown | (−24, 104, −244) | (−130, 107,5, −246) | (104, 106,4, −240) | (−20, −250), 34 |
| Aurora Ridge | (142, 44, −34) | (232, 28,5, 90) | (132, 23,7, 62) | (210, 80), 38 |
| Snowglobe Slopes | (140, 51,4, 204) | (230, 39,4, 252) | (236, 43,1, 144) | (140, 220), 44 |

### 8.5 Sternsplitter (44) und Goldkapseln (5)
- **Pebble** (3 kleine): 01 (−46, 3,4, 54); 02 (74, 5,7, 104); 03 (−140, 9,6, 130); 04 (−66, 10,5, 184); 05 (30, 8,6, 156); 09 (40, 0, −104); 10 (−100, 0, −100); 11 (20, 0, −4); 12 (214, 0, −172); 18 (−160, 5,7, −100); 19 (−250, 6,3, 64); 20 (−152, 5,4, 90); 24 (−122, 34, −173); 25 (62, 34, −174); 26 (−190, 84,5, −280); 27 (30, 104,1, −284); 32 (92, 4,6, 20); 33 (262, 25,1, 40); 34 (150, 27, 86); 39 (60, 8,2, 170); 40 (180, 20,2, 280); 41 (120, 25,6, 196).
- **Star** (1 großer): 06 (−284, 33, 206); 07 (30, 1,9, 284); 13 (284, 0, −240); 14 (150, 0, −190); 15 (−64, 14, −112); 21 (−290, 8,2, −140); 22 (−204, 62, −92); 28 (−276, 43,7, −254); 29 (120, 104, −290); 30 (−20, 68, −200); 35 (288, 65,1, −20); 36 (254, 81,1, −70); 42 (282, 21,7, 214); 43 (60, 17,7, 268).
- **Twinkle** (nur nachts): 08 (−148, 44, 250); 23 (−200, 129,2, −44); 31 (−110, 107,9, −226); 38 (286, 12,2, 96).
- **Trail** (5 in der Luft, 3 bis 8 Studs über dem Ort): 16 (−34, 0, −78); 17 (240, 0, −190); 37 (170, 39,5, −50); 44 (140, 25,8, 166).

Werte wie auf der Wiese mal `Economy.worldMult`. Ob das zum Tempo passt, muss `tools/pacing_sim.py` zeigen.

- G1 (−200, 24, 222): „Under the tea it is warm.“
- G2 (246, −20, −204): „The whale looks right at it.“
- G3 (−204, 135,5, 2): „Between two ears nobody hears you.“
- G4 (−88, 66, −246): „Fall into the creak.“
- G5 (200, 40, 204): „Someone has to make the snow.“

### 8.6 Der Boden antwortet
- **Schnee:** Fußspuren bleiben 20 Sekunden (höchstens 40 je Spieler, nur Client). Jeder Schritt pufft. Aus 10 Studs Fallhöhe bleibt ein Abdruck in Körperform.
- **Eis:** Schritte klingen wie Glas, tiefer in der Seemitte. Bei Tempo über 20 sprühen Eisfunken.
- **Tiefschnee** in Mulden: Man sinkt 1 Stud ein, wird nie langsamer.
- **Tannen** werfen ihre Schneehaube ab, wenn man sie berührt. Sie wächst in 30 Sekunden nach.

## 9. Bewegungsspielzeug (36)

Alle Sprünge und Rutschen laufen geführt im Client, mit sicherer Landung.

| Spielzeug | Art | Start | Ziel | Sekunden |
|---|---|---|---|---|
| SL-01 Moulin Slide | Rutsche, Röhre | (34, 104, −232) | (34, 2, −214) | 6 |
| SL-02 Feather Slide | Rutsche | (−184, 62, 62) | (−96, 6, 96) | 5 |
| SL-03 Pool Hop | Rutsche | (−176, 56, 200) | (−134, 23, 172) | 4 |
| SL-04 Bobsled Tube | Rutsche, Röhre | (232, 88, 226) | (66, 4,1, 100) | 9 |
| SL-05 Horn Run | Rutsche, Röhre | (200, 76, −72) | (92, 0, −104) | 6 |
| SL-06 Falls Chute | Rutsche, Röhre | (84, 104, −226) | (122, 1, −160) | 6 |
| SD-01 Globe Sled Run | Bahn | (178, 66, 196) | (84, 7,1, 146) | 8 |
| SD-02 South Sled Run | Bahn | (174, 66, 228) | (122, 30, 248) | 6 |
| SK-01 Big Eight | Bahn | (−4, 0, −30) | am Platz | 18 |
| SK-02 Bay Sweep | Bahn | (156, 0, −120) | (280, 0, −200) | 10 |
| GL-01 Geyser | Lift | (104, 34, −180) | (104, 68, −194) | 3 |
| GL-02 Geyser | Lift | (−118, 68, −188) | (−118, 104, −208) | 3 |
| GL-03 Crown Breath | Lift | (−32, 104, −246) | (−34, 142, −259) | 4 |
| GL-04 Creak Geyser | Lift | (−88, 66, −250) | (−76, 107,5, −248) | 3 |
| GL-05 Owl Chimney | Lift | (−212, 94, −20) | (−204, 121,3, −16) | 3 |
| GL-06 Lighthouse Lift | Lift | (120, −20, −128) | (120, 20, −118) | 4 |
| GL-07 Ship Hatch | Lift | (204, −20, −138) | (204, 0, −138) | 3 |
| GL-08 Crack Geyser | Lift | (150, 7, 10) | (150, 44, −12) | 3 |
| GL-09 Tea Steam | Lift | (−160, 34, 192) | (−186, 80, 220) | 4 |
| GL-10 Cake Geyser | Lift | (208, 0, −234) | (208, 34, −222) | 3 |
| GL-11 Echo Lift | Lift | (144, 12, −40) | (152, 44, −26) | 3 |
| GL-12 Bob Tower Lift | Lift | (232, 66, 216) | (232, 88, 222) | 3 |
| PF-01 Snow Puff | Schleuder | (−236, 7,7, −124) | (−212, 62, −92) | 1,2 |
| PF-02 Snow Puff | Schleuder | (186, 20,9, 50) | (174, 58, 44) | 1,3 |
| PF-03 Snow Puff | Schleuder | (208, 66, 224) | (200, 84, 234) | 1,2 |
| PF-04 Snow Puff | Schleuder | (−88, 17, 160) | (−112, 24, 190) | 1 |
| PF-05 Snow Puff | Schleuder | (−46, 0, −106) | (−64, 14, −112) | 1 |
| SC-01 Snow Cannon | Schleuder | (−20, 0, −96) | (−70, 74, −90) | 2,4 |
| SC-02 Snow Cannon | Schleuder | (206, 34, −220) | (254, 28, −242) | 2 |
| SC-03 Harbor Cannon | Schleuder | (62, 2, 92) | (150, 37,2, 180) | 3 |
| ZP-01 Lantern Line | Seilbahn | (200, 76, −40) | (52, 2, 84) | 8 |
| ZP-02 Balcony Zip | Seilbahn | (−26, 142, −262) | (112, 20, −134) | 9 |
| BT-01 Ice Sail Boat | Boot | (−60, 0, 22) | (−40, 0, 34) | frei |
| BT-02 Ice Sail Boat | Boot | (150, 0, −122) | (164, 0, −112) | frei |
| SP-01 Spinning Mug | Karussell | (66, 2, 82) | am Platz | frei |
| SP-02 Spinning Floe | Karussell | (−34, 0, −118) | am Platz | frei |

- **Moulin Slide** ist die Rutsche, die man sich merkt: zweieinhalb Runden durch blaues Eis, 100 Studs hinab, Landung in der versteckten Grotte.
- **Bobröhre:** vier Plätze, schnellster Weg vom Berg ins Dorf. Halb offene Rinne, nur in Kurven geschlossen, damit die Kamera frei bleibt.
- **Schlittenbahnen** SD-01 und SD-02: breite Hänge mit Zeitnahme, kein Verlierer, nur eigene Bestzeit.
- **Geysir-Lifte** bestehen aus einem Dampfring am Boden, einer weißen Säule und einem weichen Kissen oben.

## 10. Sicht und Anflug

Von neun der elf Prüfpunkte sieht man die Schweifspitze (y 108) frei über dem Gelände: Spawn, beide Terrassenplätze, Slope Pad, Snow Globe, Great Horn, Glacier Pad, Leuchtturm und Westweg. Nicht sichtbar ist sie vom Südflügel und hinter der Eule. Dort führen Tall Kettle und das Schnarchen. Modelle und Bäume sind nicht mitgerechnet.
**Freihalten:** keine Tannen über 10 Studs in einem 16 Studs breiten Streifen vom Spawn, vom Kettle Pad und vom Slope Pad zum Kometen, je 90 Studs weit.

### 10.1 Landefelder

| Landefeld | Ort | Anflug |
|---|---|---|
| HarborPad | (−34, 2, 80) | Hauptfeld, von Süden über die Terrassen |
| GlacierPad | (100, 104, −262) | von Nordosten über das gefrorene Meer, höchstes Feld |
| SlopePad | (262, 30, 116) | von Osten unter dem Great Horn vorbei |
| KettlePad | (−76, 30, 244) | von Südwesten durch den Dampf des Kessels |

### 10.2 Bild beim Sinkflug
1. **Aus den Wolken (Höhe 600):** Ein leuchtend jadeblauer See, darin der helle Strich des Schweifs. Ringsum Weiß, an drei Seiten Eiswände, im Nordosten offenes Packeis.
2. **Höhe 300:** Man liest die Formen. Eulenkopf von oben mit zwei Ohren, vier Turmspitzen, das Horn, die glänzende Kugel, Dampf im Südwesten.
3. **Höhe 120:** Laternenlinien führen zu den Feldern. Jedes Feld hat einen Lichtring in der Farbe des Viertels.

Von oben zählt Farbe mehr als Form. Darum: Eis leuchtet (Seegrund am Rand heller als in der Mitte), Wege sind rosa gepunktet, Dampf markiert Wärme, Dächer sind farbig. Beim Anflug nur Fernstufe der Modelle laden.
Frei halten: über jedem Feld ein Trichter, unten Radius 20, oben Radius 60 auf 200 Höhe. Balloon Harbor und Balloon Slopes weichen aus, wenn ein Feld belegt ist. Das Kettle Pad liegt 130 Studs vom Kessel entfernt.

### 10.3 Rand und Kulisse
Vier Gründe, warum es nicht weitergeht: **GlacierWall** (Norden und Nordwesten, noch höheres Eis), **FrozenSea** (Nordosten, Packeis bis zum Horizont, flache Eisblöcke vor der Wand), **IceDrop** (Osten, Süden und Westen, Abbruch über Wolken), **SnowPines** (Süden, Südosten und Westen, verschneiter Hang).
Kulisse: vier Fjordberge, drei ferne Eisberge, zwei Monde Pim und Pam. Die fernste Ecke des Meereises liegt rund 1.350 Studs vom Ursprung, unter der Grenze von 1.400.

## 11. Nacht, Polarlicht, Schneefall

| | Tag | Nacht | Polarlicht (Ereignis) | Schneefall |
|---|---|---|---|---|
| Himmel | heller Abend, Sterne schwach | tiefblau, beide Monde | 16 Bänder von Westen über Norden bis Osten, Mint bis Violett | graublau, weich |
| Eis | jadegrün, klar | dunkler, Risse leuchten | Farbflecken wandern über das Eis | matte Schneeschicht, Spuren bleiben 60 s |
| Eule | Augen matt | Augen golden | Augen werden mintgrün | Schneemütze |
| Blue Crown | hellblau | Lichter in den Türmen | die Krone brennt in Farben | nur Lichter |
| Kessel | Dampf weiß | Feuer im Ofen | Dampf nimmt die Farben an | Dampf doppelt so hoch |
| Leben | alle wach | ein Teil schläft, Laternenzug, Lunafin | alle schauen hoch, Glaskrag möglich | Schneewesen wachsen, Schneeballspiel |
| Musik | Klavier | Celesta, langsamer | Chor | gedämpft |

Der Schneefall ist nur Deko, etwa alle 12 Minuten für 2 Minuten, nie zugleich mit dem Polarlicht. Er hat keine Wirkung auf Glück. Wer ihn als Wetter mit eigener Variante will, muss `Conditions` ändern.
Weiß auf Weiß vermeiden: Schnee nie heller als (234, 243, 252), Schatten blau, jedes Viertel hat seine warme Farbe. Gold nur an Benutzbarem. Ausnahme: die Augen der Eule, denn sie zeigen auf eine Fangstelle.

## 12. Lichtplan

21 dynamische Lichter am ganzen Ort, höchstens 12 im Umkreis von 200 Studs. Keines wirft Schatten.

| Licht | Ort | Reichweite |
|---|---|---|
| Kiosk | (40, 9, 64) | 30 |
| Market | (30, 12, 96) | 36 |
| HarborPad | (−34, 8, 80) | 28 |
| Springs | (−132, 27, 166) | 30 |
| KettleFire | (−196, 64, 212) | 44 |
| Comet | (−10, 9, −46) | 40 |
| CometBelly | (−16, −10, −62) | 30 |
| Lighthouse | (120, 84, −128) | 60 |
| ShipCabin | (204, 8, −138) | 32 |
| Aquarium | (246, −10, −196) | 32 |
| OwlHall | (−202, 38, −20) | 40 |
| OwlLoft | (−196, 104, −20) | 34 |
| PineTown | (−250, 46, 100) | 36 |
| FallsCave | (20, 16, −208) | 40 |
| Crown | (−40, 132, −254) | 50 |
| AuroraCamp | (80, 110, −244) | 28 |
| Ridge | (76, 24, −34) | 28 |
| Crack | (150, 16, 8) | 34 |
| Horn | (216, 90, −54) | 46 |
| Chimes | (216, 40, 78) | 40 |
| Globe | (200, 90, 212) | 52 |

Alles andere leuchtet nur scheinbar: Laternen, Fenster und Wegpfähle sind Neon. Der Fächer des Leuchtturms und das Polarlicht sind Beams. Der Mangel an Licht im Dorf (nur Kiosk und Markt) ist Absicht, dort sorgen helle Fenster und Schnee.

## 13. Prüfung gegen jede Regel

Ausgabe von `python3 tools/lake3_check.py`:

```text
ok   relief: ground from y -24 to y 172 = 196 studs (rule 160)
ok   reachable relief: from y -20 (tube) to y 142 (deck) = 162 studs
     size: 350,725 square studs inside the border, 69,975 of them ice (20 %)
ok   no flat 50x50 field: 2012 fields on land tested, 0 with less than 4 studs of relief []
ok   no hole in the land: 0 land cells away from the lake lie below the ice []
ok   no empty 80x80 ice: 126 fields of pure ice tested, 0 without a feature []
ok   three stacked levels: 10 of 10 places found by calculation (rule 5) []
ok   roof over the caves: domes keep 3 studs of ground above them []
ok   tubes under the ice: every roof at y -2 or lower where there is ice above []
ok   path slope: steepest 28.9 degrees on IcefallClimb, next [('RidgeStep3', 27.8), ('WestClimb', 25.9), ('LoopCrack', 24.6)] (rule 35)
ok   slope of tunnels and bridges: steepest 31.0 degrees in FallsStreet
ok   bridges meet the ground: both ends of 12 bridges []
ok   main loop: 1087 studs, 68 s walking, 62 s with skates on the 239 studs of ice (rule 60 to 90)
ok   selling: lake_holes 5.6 s, lake_ridge 7.0 s, lake_springs 1.5 s, lake_globe 1.5 s, lake_owl 9.0 s, lake_falls 4.2 s (rule 15) []
ok   landmarks: SleepyComet 118, AuroraLighthouse 72, TallKettle 74, HushMountain 136, BlueCrown 172, GreatHorn 84, SnowGlobe 74 (rule 70, at least one per district) []
ok   catch spots: 6 spots, 2 hidden, all inside the border on their floor []
ok   landing pads: 4 pads, level on a radius of 14 studs []
ok   everything on its floor: 270 placed things []
ok   per district: SET_PIECES 3/3/3/3/3/3; HIDEOUTS 4/4/4/4/4/4; SCENE_ANCHORS 6/7/5/5/4/5; SIGHTINGS 3/3/3/3/3/3; residents 13
ok   toys: 36 toys start and end on a floor, slides fall and stay above the ground []
ok   ice traffic: every route on the ice stays on it and clear of the bergs []
     68 % of the land is flatter than 35 degrees, the rest is hillside, ledge or wall
ok   something to do: 52 walkable raster points, 0 farther than 30 studs from the next thing []
     93 % of the whole area has a thing within 30 studs; raster points on steep ground without one: []
ok   somebody to see: planned beings within 70 studs: least 5.0, below 5 at [] (walls not considered)
ok   no dead path: longest stretch without a thing within 25 studs: 36 studs = 2.3 s, LanternLane at (-42, 229) (rule 5 s)
ok   lights: 21 in total, at most 12 within 200 studs, at (60, -60) (rule 12)
ok   sight lines: tail of SleepyComet (y 108) seen from 9 of 11 points, hidden from ['owl south wing', 'back of the owl']

ALL CHECKS PASSED
```

Die Prüfung ist auch ein Schreibschutz: Wer eine Zahl ändert, lässt sie danach laufen.

| Regel | Ergebnis |
|---|---|
| Rund 600 × 600 | 608 × 606 über alles, 350.725 Quadrat-Studs |
| Höhe mindestens 160 | 196 im Gelände, 162 begehbar |
| Keine ebene Fläche über 50 × 50 | 0 von 2.012 Feldern. Als eben gilt weniger als 4 Studs Unterschied. Felder, die zu mehr als einem Viertel auf Eis oder Platz liegen, zählen nicht |
| Eis nie leer | 0 von 126 Feldern (80 × 80) |
| Fünf Stellen mit drei Ebenen | 10 |
| Sechs Viertel mit Wahrzeichen ab 70 | 7 Wahrzeichen, 72 bis 172 |
| 3 Schauplätze, 3 Verstecke, 4 Szenen je Viertel | 3, 4, und 4 bis 7 |
| 4 sichtbare, 2 versteckte Fangstellen | erfüllt |
| Verkauf unter 15 s | höchstens 9 s (Owl Loft) |
| Rundweg 60 bis 90 s | 68 s |
| Steigung höchstens 35° | Wege 28,9°, Tunnel 31° |
| 12 bis 14 Bewohner | 13 |
| Alle 30 Studs etwas zu tun | alle Rasterpunkte, 93 % der ganzen Fläche |
| 5 Lebewesen in 70 Studs | geplant an jedem Rasterpunkt, der schwächste hat genau 5. Verdeckung ist nicht gerechnet |
| Kein toter Weg über 5 s | längste Lücke 2,3 s |
| 12 Lichter je Ausschnitt | höchstens 12, genau an der Grenze |
| 6 Dinge je 20 × 20-Feld | **nicht gerechnet**, das ist Aufgabe der Streuung (Abschnitt 16) |
| 8 bewegte Dinge im Blick | **nicht gerechnet**, erst mit `tools/liveliness.py` messbar |

**Bekannte Schwächen**
- 32 % des Landes sind steiler als 35°. Das ist gewollt (Wände, Simse), heißt aber: Dort braucht es Simse, Rutschen und Klettergriffe, sonst wirkt es wie eine Mauer.
- Die Eule besteht im Gelände nur aus runden Plateaus. Ohne die Modelle für Gesicht und Flügel sieht sie aus wie eine Torte. Diese Modelle zuerst bauen.
- 5 Lebewesen am schwächsten Punkt sind knapp. Fällt eine Szene weg, ist die Regel dort verletzt.
- Der Umriss des Sees ist noch recht rund. Schneewehen und Eisbrocken müssen die Uferlinie brechen.

## 14. Leistung

**Durchsichtiges Eis ist teuer.** Regeln, hart:
1. Höchstens **drei** durchsichtige Schichten hintereinander in jedem Blick.
2. Das Eis ist deckend. Nur die acht Fenster sind durchsichtig.
3. Das Material `Glass` **nicht** benutzen: Andere durchsichtige Dinge und Partikel verschwinden dahinter, laut Roblox ist das so gewollt [4]. Stattdessen `SmoothPlastic` mit `Transparency`.
4. Wände der Röhren: je Abschnitt nur drei Scheiben durchsichtig, Rippen und Boden deckend.
5. Die Schneekugel ist aus einer Schale mit Innenseite. Schnee darin sind Partikel (60), nicht Flocken-Teile.
6. Gletscher, Eisberge und Vorhänge sind deckend mit Farbverlauf und hellen Kanten.

| Blick | Durchsichtige Schichten | Rechnung |
|---|---|---|
| in der Röhre zum Fenster | 2 | Röhrenwand, Eisfenster |
| vom Eis durch ein Fenster | 2 | Eisfenster, Röhrendecke |
| quer durch die Schneekugel | 2 bis 3 | Vorderseite, Rückseite, Partikel |
| hinter dem Wasserfall hervor | 1 | dünne Stellen im Vorhang |
| Becken mit Dampf | 2 | Wasser, Dampf |

**Dreiecke je Blick** (geschätzt, Grenze 600.000)

| Blick | Gelände | Wahrzeichen und Kulisse | Bauten und Deko | Leben | Summe |
|---|---|---|---|---|---|
| Spawn nach Norden (Eis, Komet, Gletscher) | 95.000 | 75.000 | 190.000 | 60.000 | **420.000** |
| Kettle Pad nach Norden (Postkarte, schwerster Blick) | 120.000 | 90.000 | 260.000 | 65.000 | **535.000** |
| Queen's Balcony nach Süden | 150.000 | 95.000 | 170.000 | 40.000 | **455.000** |
| Chime Forest | 70.000 | 40.000 | 280.000 | 60.000 | **450.000** |
| Röhre unter dem Eis | 25.000 | 15.000 | 60.000 | 40.000 | **140.000** |
| Anflug aus Höhe 300 | 180.000 | 95.000 | 120.000 | 0 | **395.000** |

Instanzen: Ziel unter 8.000 am Ort. Streaming in Kacheln wie auf der Wiese. `Persistent` sind nur die sieben Wahrzeichen in Fernstufe und die Kulisse. Was unter dem Eis liegt, laden und zeichnen, wenn jemand in der Röhre ist oder höchstens 40 Studs von einem Fenster steht.
**Gelände:** Kasten 720 × 720, von y −48 bis 184. Das sind 58 Lagen Voxel statt 36 auf der Wiese. Schreibzeit und Speicher zuerst messen.
**Zuerst streichen:** Streuschnee, zweite Baumreihe am Rand, kleine Splitter, dritter Ballon, Papierschiffchen, Aquariumfische halbieren. **Nie streichen:** Wege, Fangringe, Wahrzeichen, Brücken, Röhren.

## 15. Was sich im Code ändern muss (für den Kopf)
- `Kit.terrain`: neue Formarten, Reihenfolge mit `PATHS` und `SHAPES_LATE`, eigener Kasten. `Kit.Shape` und `Kit.Path` sind dafür zu eng (Wege haben hier Höhen, `Vector3` statt `Vector2`).
- Terrain-Slots: 32 bis 34 gibt es. Neu nötig: Blaueis für Höhlen, Seegrund, Fels für die Eule, Weg-Schnee. Freie Nummern erst prüfen.
- `Config/Sites`, `Aliens.spots`, `Economy.indexRewards`: vier neue Spot-IDs. Die Gewichte brauchen `Logic/Luck`. Alte Buch-Belohnungen bleiben gültig.
- Gleiten: neuer Client-Teil mit Zonen `SP_Skate`. Der Server muss Tempo 28 und in Booten 40 erlauben.
- Neue Auftragsarten für Bewohner: `ride`, `gates`, `melody`. Bis dahin einfache Ersatzaufträge aus `Residents` nehmen (`shards`, `catch`, `item`).
- `liveliness.py` und die Szenen-Daten kennen nur Bubble Meadow. Neue Verhaltensarten: `skate_circle`, `bubble_fishing`, `belly_race`, `build_snow_pal`, `float_boats`, `sled_race`.

## 16. Bau in Etappen (für den PC-Agenten)

Nach jeder Etappe Bilder, Kritik, `save_place`. Kein Schritt gilt als fertig ohne Playtest.

| Etappe | Inhalt | Tor |
|---|---|---|
| **1 Zwei Proben** | Terrain-Kasten mit allen Formen, sonst nichts. Dazu 40 Studs Röhre mit Fenster | Schreibzeit, Speicher und Bildrate gemessen, Kamera in der Röhre gut |
| **2 Graubau** | Höhlen, Eis, Eisberge, Brücken, Röhren, Wege, Rand, Wahrzeichen als Klötze | alle Wege abgelaufen, Zeiten ±15 %, zehn Ebenen-Stellen betreten. **Jacob zeigen** |
| **3 Gleiten** | Tempo, Drift, Haftungszonen, zwei Boote | macht 5 Minuten Spaß ohne Ziel, auch am Handy |
| **4 Kern und Hafen** | Platz, Markt, Kessel, Becken, Spot 3 | Spawnbild besser als der kleine Entwurf |
| **5 Fjord** | Komet, Leuchtturm, Schiff, Presseis, Aquarium | höchstens drei durchsichtige Schichten, gemessen |
| **6 Leben, erste Runde** | alle Szenen, wilde Zonen, Verkehr, auch mit Platzhaltern | `liveliness.py` an jedem Punkt. Leben kommt vor Feinschliff |
| **7 Eule** | Gesicht, Flügel, Halle, Loft, Spot 5 | auf 64 Pixel sofort als Eule erkennbar |
| **8 Gletscher** | Wasserfall, Grotte, Moulin, Krone, Spot 6 | Rutsche ohne Hängenbleiben, zehnmal |
| **9 Grat und Klangwald** | Horn, Harfe, Schlucht, Spot 2 | Glaskrag nur beim Polarlicht |
| **10 Hänge** | Kugel, Bob, Schlitten, Iglus, Spot 4 | Bobfahrt zu viert |
| **11 Anflug, Nacht, Feinschliff** | vier Landefelder, Polarlicht, Schneefall, Streuung, Ton | alle Bilder in vier Lichtlagen, echtes Handy |

**Streuung:** je 20 × 20-Feld mindestens 6 Dinge aus 3 Familien: Schneehaufen oder Wehe, Eissplitter oder Brocken, Tanne, Frostblume oder Grasbüschel mit Reif. Auf dem Eis zählen Risse, Schollen, Spuren und Eisblumen.

**Prüfbilder** (Kamera lokal, FOV 70)

| Bild | Position | Blick auf |
|---|---|---|
| A1 Ankunft | (10, 11, 98) | (0, 20, −20) |
| A2 Postkarte | (−76, 38, 262) | (−20, 40, −60) |
| A3 Übersicht | (0, 230, 330) | (0, 20, −60) |
| F1 auf dem Eis | (40, 6, 0) | (−30, 40, −90) |
| F2 Berg Garden | (150, 44, −148) | (230, 20, −210) |
| U1 Röhre zum Kometen | (−24, −13, −30) | (−16, −12, −62) |
| U2 Aquarium | (236, −12, −190) | (262, −12, −204) |
| O1 Eule vom Loop | (−96, 18, 10) | (−180, 90, −20) |
| O2 aus dem Auge | (−176, 102, −30) | (0, 30, −70) |
| G1 Wasserfall | (20, 8, −120) | (20, 60, −190) |
| G2 in der Grotte | (20, 9, −186) | (20, 12, −228) |
| G3 Balkon | (−40, 148, −256) | (20, 0, 40) |
| R1 Schlucht | (112, 10, −20) | (150, 16, 10) |
| R2 Klangwald | (180, 34, 60) | (230, 44, 84) |
| S1 Kugel | (150, 62, 200) | (200, 98, 212) |

## 17. Modellfamilien

Jede Familie geht durch Tonmodell, Silhouetten-Kritik, Farbe und Licht. Dreiecke sind Obergrenzen je Stück. Größen in Studs (breit × hoch × tief).

### Wahrzeichen (je 1 Stück)

| Nr. | Familie | Größe | Dreiecke |
|---|---|---|---|
| 1 | Sleepy Comet: Kopf, Gesicht, Schweif aus 14 Segmenten, Bauch unter dem Eis | 90 × 118 × 60 | 14.000 |
| 2 | Aurora Lighthouse mit Lampenhaus und Fächer | 18 × 72 × 18 | 8.000 |
| 3 | Tall Kettle: Ofen, Bauch, Deckel, Tülle, Henkel, Innenraum | 46 × 74 × 40 | 14.000 |
| 4 | Eulenteile: Gesichtsscheiben, Schnabel, Augenringe, Brustfedern, Flügel, Krallen | Kopf 72 breit, Flügel je 60 × 50 | 16.000 |
| 5 | Blue Crown: Verkleidung für vier Türme, Balkon, Lichter | 90 × 70 × 40 | 12.000 |
| 6 | Frozen Falls: drei Vorhänge mit Lücken und Zapfen | 38 × 104 × 12 | 10.000 |
| 7 | Great Horn | 36 × 84 × 22 | 6.000 |
| 8 | Snow Globe: Sockel, Schale, Stern, winzige Wiese | 64 × 74 × 64 | 16.000 |

### Schauplätze und Bauten

| Nr. | Familie | Größe | Stück | Dreiecke |
|---|---|---|---|---|
| 9 | Ship Snuggle mit Innenraum | 60 × 48 × 20 | 1 | 14.000 |
| 10 | Marktstand, 3 Fassungen, und Kakaokessel | 8 × 9 × 6 | 9 und 1 | 1.500 |
| 11 | Bath House | 22 × 18 × 16 | 1 | 6.000 |
| 12 | Sled Station und kleine Haltestelle | 26 × 13 × 12 | 1 und 4 | 4.000 |
| 13 | Eulenhalle: Uhr, Zweiglampe, Teppiche, Geländer der Wendel | 40 × 34 × 40 | 1 | 10.000 |
| 14 | Feather Rib, Eisfeder als Bogen | 30 × 26 × 4 | 5 | 1.500 |
| 15 | Baumhütte mit Riesentanne | 20 × 34 × 20 | 4 | 5.000 |
| 16 | Eisorgel und Eisharfe | 18 × 20 × 6, 30 × 26 × 6 | je 1 | 4.000 |
| 17 | Bob Tower | 14 × 24 × 14 | 1 | 3.500 |
| 18 | Iglu, 2 Fassungen | 12 × 9 × 14 | 5 | 1.200 |
| 19 | Zelt in warmen Farben | 8 × 7 × 8 | 6 | 700 |
| 20 | Blue Door, Eingangspavillon | 16 × 18 × 14 | 1 | 3.000 |

### Eis und Gelände

| Nr. | Familie | Größe | Stück | Dreiecke |
|---|---|---|---|---|
| 21 | Eisberg, 4 Formen (Laterne, Seepferd, Torte, Knopf), begehbar | 14 bis 50 breit, 9 bis 34 hoch | 8 | 4.000 |
| 22 | Presseisplatte, 5 Formen | 6 × 5 × 2 | 110 | 60 |
| 23 | Seracturm, 3 Formen mit Schneemütze | 8 × 20 × 8 | 26 | 400 |
| 24 | Eisbrücke und Eisbogen als Baukasten (Anfang, Mitte, Ende, Geländer) | 8 breit, 8 lang | 60 Stücke | 500 |
| 25 | schwebende Eisinsel | 22 × 18 × 22 | 3 | 1.500 |
| 26 | Röhre als Baukasten (gerade, Kurve, Rampe, Rippe, Fenster) | 13 × 13 × 12 | 48 Stücke | 500 |
| 27 | runder Raum unter dem Eis mit großem Fenster | 24 bis 34 breit | 4 | 3.500 |
| 28 | Eiszapfen, 3 Längen, als Reihe | 2 bis 10 lang | 140 | 80 |
| 29 | Eiswand-Rippe zum Brechen der Gletscherwand | 14 × 34 × 8 | 40 | 250 |
| 30 | Beckenrand aus Sinterstein und Dampfritze | 6 × 2 × 4 | 70 | 120 |

### Pflanzen, Kleinteile

| Nr. | Familie | Größe | Stück | Dreiecke |
|---|---|---|---|---|
| 31 | Schneetanne, 4 Größen, eine mit Schal | 6 bis 24 hoch | 240 | 700 |
| 32 | Klangbaum aus Kristalleis, 4 Größen | 8 bis 34 hoch | 40 | 900 |
| 33 | Schneehaufen, Wehe, Wächte | 3 bis 14 breit | 500 | 120 |
| 34 | Eisbrocken und Splitter, 5 Formen | 0,5 bis 6 | 700 | 60 |
| 35 | Frostblume, Eisblume, Reifgras | 1 bis 3 hoch | 900 | 60 |
| 36 | Schneewesen (Snow Pal), 4 Körper, 8 Hüte | 4 bis 9 hoch | 45 | 600 |
| 37 | Laterne: Pfahl, Hänge, Kette, Boje auf dem Eis | 2 bis 9 hoch | 170 | 250 |
| 38 | Wegweiser mit Bild, Bank, Fass, Eimer, Decke, Fahne, Zaun | 2 bis 8 | 160 | 200 |
| 39 | Steineulchen und Nistkasten | 3 bis 5 hoch | 18 | 400 |
| 40 | Unterwasserwelt: Eisalgen, Leuchtkorallen, Muscheln | 2 bis 10 hoch | 90 | 150 |

### Fahrzeuge, Spielzeug, Tiere

| Nr. | Familie | Größe | Stück | Dreiecke |
|---|---|---|---|---|
| 41 | Eissegelboot | 9 × 14 × 12 | 5 | 1.200 |
| 42 | Schlittenzug: Teekannen-Lok, Wagen | 7 × 8 × 10 | 1 und 4 | 1.800 |
| 43 | Laternenballon | 12 × 18 × 12 | 3 | 1.200 |
| 44 | Bobrinne als Baukasten, Bob, Schlitten | 7 breit, 12 lang | 40 Stücke, 4, 10 | 400 |
| 45 | Rutschrinne aus Eis für SL-01, 02, 03, 05, 06 | 6 breit, 8 lang | 70 Stücke | 300 |
| 46 | Schneekanone, Schneepuff, Geysir-Ring, Karussell | 5 bis 9 breit | 3, 5, 12, 2 | 1.200 |
| 47 | Seewal, freundlich, mit Laterne an der Stirn | 26 × 9 × 10 | 1 | 4.000 |
| 48 | Lichtfische und Bodentiere (Schneehüpfer, Eisschnecke) | 0,5 bis 2 | 60 | 120 |

**48 Familien.** Reihenfolge: 4, 1, 6, 3, 8, 21, 26, 29, 31, 34, dann der Rest nach Bauetappe. Bewohner (13) und Aliens kommen aus `AlienBuilder` und `ResidentBuilder` und zählen nicht mit.

## 18. Annahmen und Ungeprüftes
- **Nie in Roblox gelaufen.** Das Prüfskript rechnet mit der Höhenfunktion. Voxel von 4 Studs runden Simse, Spalten und dünne Dächer ab. Besonders gefährdet: Sims 34 über der Grotte, Boden zwischen Owl Loft und Nest, Creak und Snap (8 bis 9 breit).
- Geprüft sind die Dächer nur bei den drei Kuppeln, nicht bei allen Tunneln. Tunnelmünder liegen absichtlich offen.
- `Lake3Plan.luau` wurde von Python gelesen, nicht von Luau. Es gibt hier keinen Luau-Compiler.
- Tempo 28, Drift, Belohnungen, Gewichte und Dreiecke sind Startwerte.
- Das Höhenbild zeigt nur Gelände und Eisberge, keine Modelle.
- Kälte tut nie weh, und Fallen auch nicht. Das muss im Code sichergestellt sein.
