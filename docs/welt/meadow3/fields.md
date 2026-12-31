# Pinwheel Fields (Süden): Modelle

Code: `world/meadow3/fields/`. Jede Datei baut eine Familie. `init.luau` sammelt alle Bauer und hat `preview(parent, at?)` für die Galerie.
Jeder Bauer: `build(parent, at: CFrame, options)`. Der Pivot liegt am Boden in der Mitte des Fußes, vorn ist −Z.

## Prüfstand
- **Nicht in Studio gelaufen.** Kein Playtest, keine Messung der Leistung, kein echtes CSG.
- Der Code lief in einem kleinen selbst gebauten Luau-Nachbau mit nachgemachten Roblox-Teilen. Damit sind geprüft: Fehlerfreiheit, Teilezahl, Pivot, Mindestdicke 0,2, gleiche Saat ergibt gleiches Ergebnis, flächengleiche Teile (Stichprobe mit Strahlen).
- Mit Strahlen nachgemessen: Rampe und Balkon der Mühle lückenlos, über dem Kopf mindestens 7,7 Studs. Mitte des Irrgartens für eine 3 Studs breite Figur erreichbar. Treppen der Terrassen enden auf 0,02 genau an der Terrasse.
- Die Bilder für die Kritik kamen aus einem einfachen Strahlenzeichner. Licht und Farbe sehen in Roblox anders aus.

## Übersicht

| Stück | Aufruf in `builders` | Größe (Studs) | Teile |
|---|---|---|---|
| Grand Pinwheel | `windmill` | Ø 50, 90 hoch | 437 |
| Flower Terraces, Bausatz | `flowerTerraces`, `terraceWall`, `terraceStairs`, `planter`, `bench` | 5 Stufen, 35 hoch, Fächer 100° | je Stufe 78 bis 153, ohne Blumen |
| Sunken Maze | `sunkenMaze` | Ø 66, mit Heckentieren Ø 80 | 159 |
| Sunflower Towers | `sunflowerTower` | 30, 45, 60 hoch | 90, 106, 118 (Seilbahn plus 5) |
| Windräder klein | `pinwheel` 1 bis 5 | 7 bis 17 hoch | 7 bis 14 |
| Windsack | `windsock`, 4 Farben | 10 hoch | 6 |
| Drachen | `kite` 1 bis 3 | 16 bis 26 hoch | 9 bis 14 |
| Scarecrow Friends | `scarecrow` 1 bis 3 | 9 hoch | 12 bis 13 |
| Wasserräder | `waterWheel` 1 bis 3 | Ø 7, 9, 13 | 9 |
| Schleuse, Wassersturz, Becken, Pumpe | `sluice` 1 bis 3, `spill`, `basin`, `pump` 1 bis 3 | klein | 8 bis 14 |
| Kanal | `channel(parent, points, options)` | 3 breit innen | 2 je 6 Studs |
| Gießkannen | `wateringCan` 1 bis 3 | 4, 4 und 13 hoch | 7 bis 9 |
| Schubkarren, Saatsäcke | `wheelbarrow` 1 bis 3, `seedSacks` 1 bis 3 | 7 lang, 3 hoch | 4 bis 13 |
| Hum Pods | `humPod` 1 bis 3 | 6 bis 10 hoch | 8 bis 14 |
| Pompom-Ballen | `pomBale` 1 bis 4 | 5 bis 8 hoch | 4 bis 9 |
| Zäune, Tore, Bögen | `fence`, `gate`, `gardenArch`, je 1 bis 3 | Feld 8 lang, Bogen 11 hoch | 5 bis 13 |
| Wegweiser | `signpost` 1 bis 3 oder eigene `arrows` | 7 bis 11 hoch | 6 bis 11 |
| Heckentiere | `hedgeAlien` 1 bis 4 | 7 bis 9 hoch | 10 bis 11 |
| Blumen | `flower`, `flowerRow`, `scatter` | 2 bis 4 hoch | 2 bis 4 |

Jedes Modell trägt seine Teilezahl im Attribut `Parts`.

## Grand Pinwheel (Wahrzeichen)
**Idee:** Ein Bonbon-Turm mit Blütenkragen, und vorn dreht sich ein gefaltetes Papierwindrad mit acht Blättern. In der Nabe sitzt ein stilles Gesicht mit den großen Augen der Aliens, darum ist es eine Figur und nicht nur ein Gebäude.
- **Rundgang:** Hof, offene Tür, Mühlraum mit Mahlwerk, Säcken und Lampe. Außen führt eine Rampe (19°) in einer Dreiviertelrunde auf den Balkon in 27 Studs Höhe. Der Balkon umfasst 270 Grad.
- **Optionen:** `pond` (Mühlteich, braucht ebenen Grund bei Radius 34, 110°), `face`, `bunting`. Alle an, wenn nichts gesagt wird.
- **Anschlüsse:** `DoorPoint`, `RampStart`, `BalconyView`, `RoomSecret` (Platz für Splitter oder Kapsel hinter dem Mahlwerk). Unsichtbare Teile.
- **Bewegung:** `Rotor` (`Spin` 24, Achse Z), `Works` (Mahlwerk, `Spin` 20, Achse Y), `WeatherVane` (`Sway` 35, Achse Y), Wimpelketten, Wasserrad.
- **Stand:** Mitte des Platzes auf der Hügelkuppe, Vorderseite zum Dorf. Der Hof reicht 6,4 tief in den Boden, die Kuppe darf also abfallen. Flach sein sollten Ø 50.
- **Kritik soll schauen auf:** Verdeckt das untere Blatt die Balkontür zu stark? Wirken die acht Blätter aus 300 Studs noch wie ein Windrad?

## Flower Terraces
**Idee:** Der Hang ist ein Fächer aus Stufen, jede mit zwei Blumenreihen in eigener Farbe. In der Mitte springt Wasser von Stufe zu Stufe bis in ein Becken mit Wasserrad.
- **Ein Plan für alles:** `Terraces.plan({ tiers, rise, depth, inner, degrees })` liefert Radien, Höhen, Treppen und Reihen. `Terraces.heightAt(plan, x, z)` liefert die Geländehöhe im Raum des Pivots und `nil` außerhalb. **Das Gelände muss aus dem gleichen Plan gebaut werden**, sonst schweben die Reihen.
- **Aufruf:** `build` baut alle Stufen, `tier(parent, at, plan, index, options)` nur eine. Option `flowers = "near" | "mid" | "far"`; ohne sie kommen nur Mauern und Wasser. `fill = true` nur für die Galerie.
- **Einzelteile:** Mauer mit `radius`, `degrees`, `height`, `gaps`. Treppe 32° mit unsichtbarer Rampe. Kanal und Wassersturz stehen in `WaterWorks`.
- **Größe:** Vorgabe 5 Stufen, je 7 hoch und 17 tief. Breite unten 156 Studs. Für einen kleineren Hang `inner` und `degrees` senken.
- **Anschlüsse:** `Step_01` ist die unterste Stufe jeder Treppe, `Water` und `Bed` gehören zum Becken unten.
- **Stand:** Fuß des Hangs, offen nach −Z. Am schönsten zwischen Dorfweg und Mühle, damit man über die Reihen hinauf zum Windrad sieht.
- **Kritik soll schauen auf:** Stoßstellen zwischen Gelände und Mauerfuß, Wassersturz, Wechsel der Reihenfarben.

## Sunken Maze
**Idee:** Drei Ringe aus dicken Hecken mit Wolkenkante um einen Brunnengarten. Durch runde Gucklöcher sieht man die Mitte, aber nicht den Weg.
- **Optionen:** `heightAt` setzt jede Hecke einzeln auf den Grund der Mulde, `sculptures = false` lässt die vier Heckentiere weg.
- **Anschlüsse:** `SpotDisc` in `MazeFountain`, flache Scheibe Ø 14, Oberkante 0,45. Attribut `SpotRadius` = 7. Zugang nur von hinten (180°).
- **Wege:** Außen drei Bögen (10°, 130°, 250°), mittlerer Ring zwei Lücken, innerer eine. Drei Sackgassen.
- **Stand:** Mulde mit mindestens Ø 80, Boden 5 bis 8 tiefer als der Rand. Von einem Weg am Rand soll man hineinsehen.
- **Kritik soll schauen auf:** Ist der Gang bei Schulterkamera weit genug? Sieht die Hecke von innen lebendig aus?

## Giant Sunflower Towers
**Idee:** Man klettert über Blätter an einem dicken Stiel hoch und steht in einer Blüte. Die Blütenblätter sind das Geländer.
- **Optionen:** `size` 1 bis 3, `zip` (Seilbahn-Galgen), `turn` (Winkel des ersten Blatts), `seed`.
- **Anschlüsse:** `ZipAnchor` (goldene Kugel unter dem Balken, nur mit `zip = true`), `Deck` mit Attribut `DeckDiameter`. Am Modell stehen `DeckHeight` und `ArrivalDegrees`.
- **Sprünge:** von Blatt zu Blatt höchstens 4,3 hoch und 7,7 Studs von Mitte zu Mitte. Das sind rund 2 Studs Lücke.
- **Stand:** Gruppe aus allen drei Größen, 35 bis 45 Studs Abstand, die größte hinten. Seilbahn von Größe 2 zum Dorf oder zur Mühle.
- **Kritik soll schauen auf:** Untersicht. Vom Boden sieht man viel Kelch und wenig Gesicht der Blüte.

## Blumen
Zehn Arten: daisy, tulip, pom, spike, bell, swirl, lolly, poppy, cosmos, fluff. Je 2 bis 4 Farben, nie Gelb. Bodenpflanzen mit je einem Teil: tuft, tall, clover, sprout, pebble.

| `flowerRow` auf 100 Studs, 4 breit | Teile | Wofür |
|---|---|---|
| `near` | 189 (tulip), 271 (die meisten), 353 (lolly) | bis 30 Studs neben einem Weg |
| `mid` | 189 | 30 bis 80 Studs |
| `far` | 50 | alles dahinter |

- `flowerRow(parent, points, kind, rng, heightAt, options)`: Punkte in Weltkoordinaten. Optionen: `lod`, `width`, `variant`, `gaps`, `chunk`, `scale`. Jedes Stück von 24 Studs ist ein eigenes Modell mit `Along`, damit eine Welle durch die Reihe laufen kann.
- `scatter(parent, area, density, rng, heightAt)`: `density` = Dinge je 10 × 10 Studs. 1,5 erfüllt die Dichte-Regel, 4 ist eine üppige Wiese (64 Dinge, rund 100 Teile auf 40 × 40). `area.keepOut` hält Wege frei.
- `heightAt(x, z)` gibt die Höhe in Weltkoordinaten zurück.

## Requisiten
- **Windräder:** Papier, Blüte, Zwilling, Doppelrad, Stern mit Lampen. Hören auf `Spin`. An Wegen alle 20 bis 30 Studs eines, das Doppelrad nur an Kreuzungen.
- **Drachen, Windsack:** schwingen um Pflock oder Mast. Freie Kuppen, nie unter Bäumen.
- **Scarecrow Friends:** winken mit einem Arm (`WaveArm`, `Sway`). Mitten in den Reihen, Blick zum Weg.
- **Wasser:** Räder drehen sich um X. Schleusen stehen quer im Kanal, Modell `Gate` hebt sich (`Bob`).
- **Gießkannen, Karren, Säcke:** als kleine Szenen gruppieren. Die Riesenkanne (Variante 3) ist ein Blickfang für eine Feldecke.
- **Hum Pods:** Zuhause der Hummbos, nahe der Fangstelle. **Ballen:** in Dreiergruppen, der schlafende Ballen (4) nur einmal.
- **Zäune:** `fenceLine(parent, points, options, heightAt)` setzt Felder an einer Linie entlang. Pfosten bleiben am Hang senkrecht.
- **Wegweiser:** `arrows = { { icon, yaw } }`. Bilder: wheel, shell, mushroom, tree, heart, sunflower. `yaw` 0 = −Z, 90 = +X.
- **Kritik soll schauen auf:** Größe neben der Figur, und ob jede Variante wirklich anders wirkt.

## Bewegung und Einbau
- Attribute `Spin` (Grad je Sekunde, dazu `SpinAxis`), `Sway` (Grad, dazu manchmal `SwayAxis`), `Bob` (Studs), Tag `SP_Moving`.
- Der heutige `ScenicController` hört auf `SP_Move` und andere Attribute. Mit `Shapes.LIVE = true` schreiben die gleichen Aufrufe diese Form. Vorher das Limit von 140 bewegten Teilen und das Verbot verschachtelter `SP_Move` beachten.
- **Achtung beim Messen:** `SP_Moving` zählt im Messskript als Bewegung. Solange nichts die Attribute abspielt, wäre die Zahl zu hoch.
- Lehnt Studio ein CSG ab, baut `Shapes.fused` die gleiche Form aus Einzelteilen und warnt. Die Teilezahl steigt dann deutlich: Mühle 553, Irrgarten 438, Sonnenblumen bis 253. Dann die Ursache beheben und nicht so ausliefern.

## Selbstkritik: die drei schwächsten Stücke
1. **Wassersturz (`spill`).** Fünf runde Säulen sind besser als eine Platte, sehen von nah aber noch wie Rohre aus. Er braucht Partikel am Fuß und eine bewegte Textur oder Beams.
2. **Terrassenmauer.** Efeu, Findlinge und runde Kappe helfen. Die langen Steinfelder dazwischen bleiben glatt, und bei großem Radius wiederholt sich der Rhythmus alle drei Felder.
3. **Sonnenblume von unten.** Aus der Ferne stark, am Fuß sieht man vor allem Kelch und Stiel. Eine leicht geneigte Blüte wäre schöner, macht aber den Ankunftspunkt schwieriger.

Dazu: Einzelne Kritzel an Kanten sind möglich, zum Beispiel am Gartenbogen Variante 3. Die Stichprobe fand dort nur einen Treffer.

## Tonmodell: Umriss in einer Farbe
- **Mühle:** Große achtblättrige Blume auf einem Kegel mit breitem Kragen. Sofort lesbar, auch klein. Die Wetterfahne verschwindet von vorn hinter den Blättern.
- **Terrassen:** Stufenkegel mit schrägen Treppen. Ohne Blumen eher Pyramide als Garten, die Reihen sind für den Umriss nötig.
- **Irrgarten:** Flache Ringe mit Wolkenkante und drei Bögen. Von der Seite niedrig, er wirkt erst von oben.
- **Sonnenblumen:** Stiel mit Blattstufen und Krone. Klar als Pflanze lesbar, Größe 1 und 3 unterscheiden sich nur in der Höhe.
- **Windräder:** Papierrad und Stern eindeutig. Blüte und Doppelrad lesen sich eher als Blume.
- **Drachen:** Schmetterling am stärksten, die Raute am einfachsten.
- **Scarecrow Friends:** Schneemann-Form mit winkendem Arm. Der Hut trennt Variante 1 klar, der Blattkranz Variante 3.
- **Hum Pods:** Teigstapel und Dreierturm eindeutig. **Ballen:** Rolle, nur das Schlafgesicht braucht Farbe.
- **Wasserrad, Schleuse, Bogen, Zaun:** klar. **Gießkanne 1:** Von vorn verdeckt die Brause den Körper, darum schräg aufstellen.
- **Schubkarre, Säcke:** von vorn klumpig, von der Seite gut. **Wegweiser:** Pfeile klar, die kleinen Bilder brauchen Farbe.
