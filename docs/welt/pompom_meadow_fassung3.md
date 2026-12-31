# Bubble Meadow, Gelände Fassung 3 (`pompom_meadow`)

Bauplan vom 31.12.2026 nach `KONZEPT.md`, Abschnitt 12. Die Daten stehen in `world/Meadow3Plan.luau`, die Formeln in `world/Relief3.luau`.
**Nichts davon ist gebaut, nichts lief in Studio oder in einem Luau-Programm.** Alle Zahlen hier hat `tools/relief3_check.py` gerechnet (0 Fehler). Was geschätzt ist, steht als Schätzung da.
So wird es eingebaut: `docs/integration/meadow3.md`. Bild der Höhen: `docs/bilder/relief3-hoehen.png` (1 Pixel = 1 Stud).
Koordinaten: Studs ab Ortsursprung, x nach Osten, z nach Süden, Norden = −z, y 0 = Dorfplatz.

## 1. Idee in zehn Zeilen
1. Aus der flachen Wiese wird eine Insel wie ein Freizeitpark: Ringsum steigt das Land, in der Mitte liegt das Dorf.
2. Vor dem Spieler steht immer etwas Hohes: ein Hang, eine Klippe, ein Wahrzeichen.
3. Das Dorf bleibt, wo es ist, auf Höhe 0. Es liegt jetzt auf einer Terrasse über See und Fluss.
4. Im **Westen** steht ein Berg, der ein einziger gewundener Weg ist. Oben wächst der King Mushroom.
5. Im **Süden** steigen Blumenterrassen zu einem Kamm auf 50. Dahinter fällt das Land ins Wolkenmeer.
6. Im **Norden** liegt der Wald auf einem Sockel, dahinter zwei Klippen. Eine Schlucht schneidet hindurch.
7. Im **Nordosten** liegt ein Hochplateau auf 96. Dort entspringt das Wasser und fällt in drei Stufen.
8. Im **Osten** liegt der See 26 Studs unter dem Dorf in einem Krater. In ihm ist noch ein tieferes blaues Loch.
9. Unter all dem liegen sechs Höhlen, die mindestens zwei Ausgänge haben. Darüber hängen neun schwebende Inseln.
10. Alle Kanten sind weich und rund. Steil ist nur, was Klippe sein soll.

## 2. Übersicht
Ein Zeichen = 8 × 16 Studs, links steht z, x läuft von −296 bis 296.
Ziffern = Höhe durch 10. Kleine Buchstaben = unter null (a bis 10 tief, b bis 20, c bis 30). `~` = Wasser, `#` = außerhalb.

```
 -296 |################22222222222222223333333333333322211255689999999999998######|
 -280 |#####222222222333334444444444444444444433333333322557999999999999999999####|
 -264 |##2222233333333333444444P4444O44444444433333333324569999999~~~~~~9G999999##|
 -248 |##222333333333333333444444433444444332222223333112559~~~8899999999999999997|
 -232 |#12223333333333333333333333333333333222221100~~~N03557998899999999998899985|
 -216 |#01222333332222222223332222222211100000~~~~~00000001455677766~~~~5577787553|
 -200 |#0012222223222211122211111000~~~~~~~~~000111211100000115666311~~~1147775210|
 -184 |#00001122222222212221110a~~~~00001111111111111111100000555521~~V~1136663000|
 -168 |00000221111111112221110~~a011111C1111111111111111110002444301accb1015554000|
 -152 |000120111222211112211a~~a11111111111111111222211111Q01333410b~~~~c004444000|
 -136 |001100111122221111210~~a211111111111111111222211111022232100b~~~~c002433100|
 -120 |001100000000000011111a~a01111111111111110011000000000aaabb00b~~~~c000333200|
 -104 |001000000000000000110a~~000000000000000000000000000000000bcc~~~~~~ba0122210|
  -88 |000000000100035555110a~~a0000000000000000000000000000000a~~~~~~~~~~~~b02220|
  -72 |000024444444555F55211a~~a00000000000000T000000000000000c~~~~~~~~~~~~~~~a221|
  -56 |0014448444455555410110a~a00000000000000000000000000000c~~~~~~~~~B~~~~~~~011|
  -40 |0133799999996555520000a~ba0000000U0000000000000000000b~~~~~~~~~~~~~~~~~~~11|
  -24 |0335889999K99756640000b~ba000000000000000000000000000c~~~~~~~~~~cccccccc~11|
   -8 |0335888999999766630000b~ba000000000000000000000000000c~~~~~~~~~cccccLcccc00|
    8 |0233788889986666511000b~b0000000000000000000000000000c~~~~~~~~~ccccccccc~~c|
   24 |0022247777777662111000b~ba000R00000000000000000000000a~~~~~~~~~~~~cccc~~~~~|
   40 |000022222333111110000ab~b00000000000000000000000000000b~~~cccc~~~~~~~~~c000|
   56 |000000011211110000000a~~b00000000000000000000000000000bc~~~~~~~~H~~~~~b0111|
   72 |000000000000000000000ab~ba00000000000X000000000000000b~~bac~~~~~~~~~b022221|
   88 |0122001000000000000000b~~a000000000000000M000000000ab~~b00000aaaa0123322210|
  104 |2222222222211100000000a~~ba00000000000000000000000b~~ba01122233333333331000|
  120 |32222222222211000000000ab~~b000000a000000000000ab~~~b0011122233333211000000|
  136 |1211111111111110000000000a~~~~~baaaaaaaaabbbbb~~~bb000000000000111100000000|
  152 |000000000000000110000000000aabb~~~~~~~~~~~~~~bba000000000000000111110000000|
  168 |000000000000111000000000000000000000000000000000000000000000001111110000000|
  184 |000000111121111111111110111100000000000000000000aaaaaaa01111111111111100000|
  200 |#0011112222221111122222212222222211111111111110aaa00aaaa111111122221221000#|
  216 |#1112222233222222223222222222332222222222221110aaa0Zaaaa112222222222221110#|
  232 |#11222333333333333334333333334433333322222222221aaaaaaa22222S2333333222111#|
  248 |#11223334444444444444444444444W4443344443333333332222333333333333332222110#|
  264 |##22233444444444444444444444445554444444333333333333333333333333333222111##|
  280 |##22233334444444444444444444444444444444333333333333333333333222222222111##|
  296 |#############333333333333333333333333333322222222222222222222##############|
```

| Zeichen | Ort | | Zeichen | Ort |
|---|---|---|---|---|
| X | Spawn | | K | King Mushroom |
| T | Great Dream Tree | | F | Fairy Ring |
| R | Rocket Port | | P | Pompom Titan |
| M | Market Street | | C | Canopy Village |
| U | Bubble Clock Tower | | O | Hollow Stump |
| W | Grand Pinwheel | | V | Three-Step Falls |
| Z | Tulip Maze | | G | Bubble Geysers |
| S | Sunflower Towers | | N | Little Falls |
| L | Spire Lighthouse | | Q | PipBot am Wasserfallweg |
| B | Blue Well | | H | Sweetheart Arch |

Höhen zum Merken: Dorf 0, Fluss −4 bis −19, Seewasser −26, Seeboden −28,5, blaues Loch −48, Wolkenmeer −76, Feldkamm 50, Waldhügel 42, Berggipfel und Quellplateau 96.

## 3. Die sechs Viertel

### Dorf (Mitte, Höhe 0)
- **Boden:** Der Dorfplatz bleibt eben (Ellipse 172 × 136). Alles andere ist gewölbt. Der Baum steht auf einem 7 hohen Hügel.
- **Warum es Spaß macht:** Im Osten endet das Dorf an einer Klippe. Man sieht von oben auf den See. Im Westen und Süden läuft der Fluss in einer 10 bis 15 tiefen Schlucht vorbei.
- **Darunter:** der Root Cellar, eine Halle unter dem großen Baum. Ein Tunnel führt zur Seeklippe, einer zur Schlucht.
- **Darüber:** Crown Nest auf 104, von dort die Seilrutsche zum Leuchtturm.
- **Neu:** Aussichtsbalkon über dem See bei (127, 26). Darunter ein trockenes Versteck.

### Pinwheel Fields (Süden, 0 bis 50)
- **Boden:** vier Terrassen mit welligen Kanten, je rund 10 bis 12 hoch. Oben der Kamm mit der Windmühle.
- **Warum es Spaß macht:** Der TerraceWay klettert in 9 Sekunden von 3 auf 48. Auf jeder Stufe sieht man mehr. Oben öffnet sich hinten das Wolkenmeer.
- **Darunter:** der Honey Cellar. Der Mole Run führt vom Labyrinth durch den Berg an den Fluss.
- **Darüber:** zwei Petal Isles auf 56 und 70, erreichbar mit zwei Hüpfpilzen.
- **Labyrinth:** liegt in einer Mulde, also sieht man es beim Kommen von oben. Die Tulip Slide endet darin.
- **Runter:** Terrace Slide (46 Studs tief) von der Windmühle bis fast an den Hauptweg.

### Sugar Lake (Osten, −48 bis 36)
- **Boden:** ein Krater mit steiler Wand. Der Rand steigt im Süden bis 36 und ist im Osten offen.
- **Warum es Spaß macht:** Man läuft oben auf dem Rand um den See herum und sieht immer Leuchtturm, Wasserfall und Baum. Oder man geht den BeachPath hinunter und über den Steg.
- **Drei Wege auf drei Höhen:** Steg am Wasser, Pearl Bridge zur Terrasse des Leuchtturms auf 14, Randweg bis 36.
- **Darunter:** Blue Well und Blue Grotto auf −49. Ein zweiter Tunnel steigt zur Südbucht.
- **Darüber:** Pearl Isle auf 44, erreichbar über ein Seerosenblatt. Dazu der Felsvorsprung Diver's Lip.

### Pompom Forest (Norden, 15 bis 44)
- **Boden:** ein Sockel auf 15 hinter dem Dorf, dann zwei Klippen bis 42. Die Schlucht des Flusses teilt ihn.
- **Warum es Spaß macht:** Man kommt vom Dorf den Hang hoch, steht plötzlich an der Schlucht und geht auf einer Hängebrücke 25 Studs über dem Wasser.
- **Drei Ebenen:** Flussbett bei −1, Hängebrücke bei 23, Kronenweg bei 40.
- **Darunter:** Glow Mushroom Cave mit zwei Türen in der Schlucht. Ein Blasenlift führt in den Hollow Stump hinauf.

### Mushroom Hill (Westen, 8 bis 96)
- **Boden:** Der Weg windet sich 1,65-mal um den Berg, 572 Studs lang und höchstens 26° steil. Zwischen zwei Windungen liegen Klippen von rund 53 Studs.
- **Warum es Spaß macht:** Nach jeder Viertelrunde schaut man in ein anderes Viertel. Der Aufstieg dauert 36 Sekunden. Der Gipfel ist flach (Radius 24) für den King Mushroom.
- **Abkürzung:** Hüpfpilz BM-01 zum Fairy Ring auf 53, dann über drei Spore Isles bis 104.
- **Darunter:** Spore Crystal Cave im Berg, beide Türen an der ersten Windung.
- **Runter:** Summit Slide, 221 Studs lang und 124 tief, über Hauptweg und Fluss bis an den Dorfrand. Oder die Seilrutsche ZB-02 in den Wald.

### Bubble Falls (Nordosten, −28 bis 97)
- **Boden:** ein Hochplateau mit zwei Felsmauern, die nach Süden zum See laufen. Dazwischen drei Stufen mit Becken.
- **Warum es Spaß macht:** Der FallsClimb steigt neben dem Wasser in 9 Sekunden von 13 auf 88. Oben sprudelt die Quelle zwischen Geysiren.
- **Drei Ebenen:** Bubble Grotto hinter dem untersten Fall (−24), mittleres Becken (12,5), Rainbow Arch (71).
- **Hintertür:** ein Gang von der Grotte bis hinter die Little Falls.
- **Darüber:** drei Bubble Isles bis 118.
- **Runter:** Wet Slide in den See, Seilrutsche ZB-03 in den Wald.

## 4. Drei Ebenen übereinander (Regel: mindestens vier Stellen)
| Stelle | (x, z) | unten | Mitte | oben |
|---|---|---|---|---|
| Falls | (205, −194) | −24 Grotte | 12,5 Becken | 71 Felsbogen |
| Tree | (16, −66) | −26 Root Cellar | 7 Dorf | 104 Crown Nest |
| Mountain * | (−220, −18) | 16 Spore Cave | 96 Gipfel | 146 Hut des King Mushroom |
| Stump * | (−66, −250) | 3 Glow Cave | 44 Hügel | 64 Dach des Stumpfs |
| Lighthouse | (243, −18) | −49 Blue Grotto | −25 Strand | 14 Terrasse |
| Ravine | (−22, −203) | −1 Fluss | 23 Hängebrücke | 40 Kronenweg |
| Terraces | (38, 206) | −7 Honey Cellar | 20 Terrasse | 56 Petal Isle |
| Lake | (176, 14) | −28,5 Seeboden | 12 Pearl Bridge | 46 Pearl Isle |

Bei den Stellen mit * kommt die obere Ebene erst mit dem Wahrzeichen. Die anderen sechs zählt das Skript auch ohne King Mushroom und Stumpf.
Ehrlich dazu: Beim Leuchtturm bringt der Fels des Leuchtturms die Terrasse mit. Beim See liegt die Brücke rund 20 Studs neben der Insel, nicht genau darunter.

## 5. Wasser als System
```
Quelle (205, 91.5, -274)
 |- Fall_1  34 -> oberes Becken 58 -> Fall_2 44 -> mittleres Becken 14 -> Fall_3 40 -> unteres Becken -26 -> See
 |- Little Stream -> Little Falls 34 + 46 -> Ribbon River (792 Studs)
      Wald (Schlucht) -> Westseite des Dorfs -> Süden des Dorfs -> RiverFall 8 -> See
See -26 -> Outflow im Osten, 46 hoch -> Wolkenmeer
Teich im Dorf -> dünnes Rinnsal über die Dorfklippe -> See
```
- Der Fluss läuft überall bergab, von 6 auf −19. Kein Buckel staut ihn. Kein Becken ist an der Seite offen.
- Am Flussbett entlang kann man vom Wald bis in den Süden gehen (RiverWalk).
- Das Wasser besteht aus Teilen, nicht aus Terrain-Wasser. Die Figur läuft also auf dem Seeboden und schwimmt nicht. Das war in Fassung 2 genauso.

## 6. Wege
Der **Hauptweg** ist eine Runde: LoopWest, RavineBridge, LoopEast, CandyBridge. **1.226 Studs, 77 Sekunden** bei Tempo 16, Höhe 0 bis 32. Die Blasenbahn fährt genau darauf.
Was man auf der Runde erlebt (Sekunden ab der Südostecke):

| s | Ort | y | Was dort kommt |
|---|---|---|---|
| 0 | CandyBridge Süd | 3 | Blick in die Flussschlucht, Abzweig zu See und Ostkamm |
| 5 | unter den Terrassen | 1 | Labyrinth links unten, Petal Isle darüber |
| 7 | SouthBridge | 2 | Blick zum Dream Tree, Aufstieg zur Windmühle |
| 14 | PinwheelArm | 5 | Abzweig zur Fangstelle Pinwheel Field |
| 17 bis 22 | Westkurve | 6 bis 9 | der Pilzberg füllt das Bild |
| 25 | WestBridge | 7 | Hängebrücke ins Dorf, Start des Bergwegs |
| 28 bis 35 | am Bergfuß nach Norden | 9 bis 21 | Spore Isles oben, Schlucht rechts |
| 41 bis 47 | Waldstufe | 32 | Titan, Hollow Stump, Kronenweg, Hängebrücke |
| 50 | RavineBridge | 26 | 23 Studs über dem Fluss, Little Falls dahinter |
| 58 | Wasserfallweg | 13 | Abzweig FallsClimb und BeachPath |
| 60 bis 70 | Dorfklippe | 7 bis 0 | See, Leuchtturm und Wasserfall in einem Bild |
| 73 | CandyBridge Nord | 2 | wieder über die Schlucht |

Nach dem Plan liegt damit höchstens alle 8 Sekunden ein neuer Ort. Die Regel „alle 5 Sekunden etwas Neues“ schaffen erst Szenen und Requisiten. **Das ist nicht gemessen.**

- 32 Wege, zusammen rund 5.020 Studs. Dazu 11 Brücken mit rund 805 Studs und 7 Wege unter Tage.
- Kein Weg ist steiler als 35°. Am steilsten: PinwheelArm 33°, SpringRound 30°, FallsClimb und RimSouth 29°, LoopEast 28°.
- Jeder Weg schneidet sich sein eigenes Bett. Seine Steigung im Plan ist darum die Steigung im Spiel.

**Zeiten vom Spawn** (kürzester Weg zu Fuß, ohne Spielzeug): Pinwheel Field 11 s, Windmühle 12 s, Strand 15 s, Leuchtturm 17 s, Stumpf 23 s, Fairy Ring 29 s, Quelle 29 s, Gipfel 36 s.
Die Rechnung erlaubt auch Querfeldein, Springen in die Tiefe und Klettern bis 50°. Auf den Wegen dauert es länger.

**Verkauf nah an jeder Fangstelle** (Regel 15 s): Blumen 3,3 s, Teich 5,2 s, Pinwheel 3,0 s, Mushroom Ring 2,6 s, Crown Nest 7,5 s nach dem Sprung, Grotte 13,4 s. Dafür gibt es einen vierten PipBot an der Quelle.

## 7. Plätze der Wahrzeichen
y ist die Bodenhöhe. Radius ist der Platz am Boden. Genaue Werte und Drehung: `Plan.LANDMARK_SLOTS`.

| Viertel | Ort | x, y, z | Radius | Höhe | Spitze |
|---|---|---|---|---|---|
| Dorf | **Great Dream Tree** | 16, 7, −66 | 38 | 110 | 117 |
| Dorf | Rocket Port | −65, 0, 22 | 46 | 38 | 38 |
| Dorf | Market Street | 34, 0, 94 | 32 | 21 | 21 |
| Dorf | Bubble Clock Tower | −30, 0, −48 | 11 | 47 | 47 |
| Felder | **Grand Pinwheel** | −60, 50, 256 | 21 | 90 | 140 |
| Felder | Tulip Maze | 110, −0.6, 208 | 33 | 8 | 7 |
| Felder | Sunflower Towers | 182, 29, 226 | 13 | 46 | 75 |
| Felder | Canal Water Wheels | 44, −16.5, 148 | 7 | 24 | 8 |
| See | **Spire Lighthouse** | 245, −25, −6 | 30 | 86 | 61 |
| See | Sweetheart Arch | 215, −28.5, 58 | 21 | 36 | 8 |
| See | Stilt Boardwalk | 144, −28.5, −12 | 10 | 16 | −12 |
| See | Blue Well | 216, −48, −57 | 17 | 17 | −31 |
| Wald | **Canopy Village** | −40, 15, −142 | 60 | 120 | 135 |
| Wald | Pompom Titan | −106, 42.7, −262 | 13 | 104 | 147 |
| Wald | Hollow Stump | −64, 44, −264 | 12 | 22 | 66 |
| Wald | Rope Bridge Crossing | −4, 0, −207 | 8 | 42 | 42 |
| Berg | **King Mushroom** | −220, 96, −18 | 24 | 81 | 177 |
| Berg | Fairy Ring | −174, 53, −76 | 16 | 12 | 65 |
| Berg | Spore Crystal Gate | −182, 15.5, 35 | 6 | 18 | 34 |
| Berg | Spore Isles (auf der Insel) | −210, 90, −124 | 13 | 20 | 110 |
| Fälle | **Three-Step Falls** | 205, 12.5, −186 | 60 | 120 | 132 |
| Fälle | Bubble Geysers | 232, 95.6, −266 | 11 | 30 | 126 |
| Fälle | Rainbow Arch | 205, 12.5, −194 | 10 | 46 | 58 |
| Fälle | Little Falls | 86, 6, −236 | 8 | 84 | 90 |

**Drehung des King Mushroom:** Der Slot steht auf yaw 36, dann zeigt die Tür zum Ende des Spiralwegs. Mit der Option `deck = 234` zeigt das Rutschendeck nach Osten, zur Rutsche SL-01 bei (−168, 135, −18).

## 8. Sichtlinien
Gerechnet an 98 Punkten, nur mit dem Boden. **Bäume und schwebende Inseln fehlen in der Rechnung**, in Wahrheit sieht man also weniger.

| Wahrzeichen | Spitze sichtbar von |
|---|---|
| Great Dream Tree | 88 % |
| King Mushroom | 88 % |
| Three-Step Falls | 88 % |
| Grand Pinwheel | 87 % |
| Canopy Village | 86 % |
| Spire Lighthouse | 78 % |

Der Leuchtturm schneidet am schlechtesten ab, weil der See tief liegt. Wer das ändern will, macht den Turm höher.
Alle elf Aussichtspunkte in `Plan.VIEWPOINTS` sehen, was sie sehen sollen. Vom Spawn sieht man Dream Tree und King Mushroom.
Auf den vier Linien in `Plan.SIGHT` darf kein Baum höher als 8 Studs stehen.

## 9. Rundgang gegen die Regeln
| Regel | Ergebnis | Erfüllt |
|---|---|---|
| Höhenunterschied mindestens 140 | 145 (−48 bis 97) | ja, aber nur mit dem blauen Loch. Trockenes Land allein: 124. Mit King Mushroom reicht es bis 177 |
| Keine ebene Fläche über 50 × 50 außer Wasser und Dorfplatz | 0 Fenster | ja, aber knapp: Die flachste Stelle bei (68, −16) schwankt um genau 2,0, das ist die Grenze im Skript |
| Drei Ebenen an mindestens 4 Stellen | 8, davon 6 ohne Gebäude auf dem Boden | ja |
| Klippen, Schlucht, Bögen, Plateau, Terrassen, Höhlen mit 2 Ausgängen, Inseln | alles da | ja |
| Wasser von der Quelle bis zum Wolkenmeer | eine Kette, nichts gestaut | ja |
| Je Viertel ein Wahrzeichen ab 70 Studs | 81 bis 120 | ja |
| „Von überall sichtbar“ | 78 bis 88 % | **nicht ganz** |
| 3 mittlere Schauplätze je Viertel | je 3 | ja |
| 3 Verstecke je Viertel | Dorf 4, sonst je 3 | ja |
| Dichte: 6 Dinge in jedem 20 × 20-Feld | nicht Teil dieses Plans | **offen** |
| Verkauf in 15 s | höchstens 13,4 s | ja |
| Niemand sitzt fest | 0 Fallen, alles zu Fuß erreichbar | gerechnet, nicht gespielt |

Hangverteilung: 33 % fast eben (unter 5°), 24 % sanft, 21 % steil, 21 % Klippe.

## 10. Reihenfolge für den Bau
Erst grau, dann schön. Nach jedem Schritt ansehen, erst dann weiter. Einzelheiten stehen in `docs/integration/meadow3.md`.

1. **Graues Relief:** nur Terrain, Grenze und Spawn. Einmal ablaufen, Bilder von den Aussichtspunkten.
2. **Höhlen:** Sie entstehen im selben Bau. Jeden Eingang und jede Decke von innen ansehen.
3. **Wege und Brücken:** danach das Ablaufskript. Hier entscheidet sich, ob das Relief taugt.
4. **Wasser:** Quelle, Becken, Fälle, Fluss, See, Abfluss.
5. **Fangstellen, PipBots, Kiosk:** damit das Spiel wieder läuft.
6. **Wahrzeichen**, eins nach dem anderen, das im Dorf zuerst.
7. **Spielzeuge:** Hüpfpilze, Lifte, Rutschen, Seilrutschen.
8. **Mittlere Schauplätze, Pflanzen, Szenen, Verkehr.**
9. **Ganz zuletzt die Felsen in der Luft** (`Relief3.stampSolids`).

## 11. Leistung
- Terrain: 32.400 Säulen × 48 Schichten = **1.555.200 Zellen**, vorher 1.166.400. Das sind ein Drittel mehr.
- `Relief3.heightAt` prüft 50 Landformen und 22 Wegbetten je Säule. Jede Form hat einen Kasten, darum wird das meiste übersprungen. Das kostet nur beim Bauen, nicht im Spiel. Bauzeit nicht gemessen.
- Wege: Eine Vereinigung ist immer eben und endet, wo der Boden abweicht. An Hängen entstehen darum viele kleine. Der Bergweg ist der schlimmste Fall.
  Wird es zu viel, malt man Bergweg und Randwege mit dem Terrain-Slot des Wegs, statt Teile zu legen.
- Die neuen Teile kommen fast nur von den Baukästen in `world/meadow3`. Ihre Zahlen stehen in deren Dokumenten, zum Beispiel King Mushroom 441 Teile.
- Klippen verdecken viel. Das hilft beim Budget von 600.000 sichtbaren Dreiecken. Von Gipfel und Quelle sieht man aber fast alles. **Dort zuerst messen.**

## 12. Risiken, ehrlich
1. **Voxel sind 4 Studs groß.** Kanten werden runder als im Bild. Klippen sehen nach 75 bis 80° aus, nicht senkrecht. Schmale Simse können verschmelzen.
2. **Höhlendecken:** Über der Blue Grotto liegen nur 9 Studs, über Glow Cave und Honey Cellar 11. Ein Loch in der Decke ist möglich. Dann den Boden der Höhle 2 bis 4 tiefer setzen.
3. **Höhlen in Klippen:** Eingänge fransen aus. Torbögen aus den Baukästen verdecken das.
4. **Schwebender Fels** nutzt `ReadVoxelChannels` mit Material-Slots. Ob das so geht, ist **ungetestet**. Notlösung: `terrain:FillBall` oder Inseln aus Teilen.
5. **Klettern:** Roblox erlaubt von sich aus 89°. Dann läuft man jede Klippe hoch. Der Plan setzt 50° voraus.
6. **Streaming:** Auf Rutschen und Seilrutschen ist man schnell. Fehlt der Boden am Ziel noch, fällt man durch. Ziele vorladen.
7. **Three-Step Falls ist breiter als die Schlucht.** Die Seiten stecken in den Felsmauern, seine zwei Holzwege stoßen an meine Mauern. FallsClimb ersetzt sie.
8. **Felsen, Brücken und Decks stören Strahlen von oben.** `Kit.ground` und Szenen treffen dann das Obere statt den Boden.
9. **Rauschen am Rand** (`math.noise`) kann das Python-Skript nicht nachrechnen. Es wirkt nur außerhalb der Grenze.
10. **Fassung-2-Sachen am Dorfrand** (Bäume, PodHouseE) stehen auf leicht anderem Boden und müssen neu aufgesetzt werden.
