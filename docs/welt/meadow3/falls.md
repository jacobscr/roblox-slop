# Bubble Falls (Nordosten): Modelle

Code: `world/meadow3/falls/`. Alle Teile entstehen im Code, ohne Mesh-IDs, Texturen und Text.
Aufruf: `build(parent, at, opts)`. `at` liegt am Boden in der Mitte, vorne ist -Z. Alles ist verankert.

**Stand der Prüfung:** Noch nie in Roblox Studio gelaufen. Der Code lief in einem kleinen Nachbau von Luau außerhalb des Repos. Dort wurden Teile gezählt, Wege abgetastet und Bilder berechnet. Echtes CSG, Kollision, Licht, Partikel und Leistung sind ungeprüft.

## 1. Formensprache

Fast alles besteht aus drei CSG-Grundformen. Jede wird einmal gebaut und dann kopiert.

| Form | Aussehen | Wofür |
|---|---|---|
| `loaf` | Kissen mit runden Kanten | Fels, Grasplatten, Wasserzungen, Bretter |
| `cake` | Pfannkuchen mit bauchigem Rand | Säulen, Terrassen, Inseln |
| `bowl` | `cake` mit Mulde | Becken, Krater, Quelle |

- Scheitert CSG, werden daraus Eier und Zylinder. Der ganze Bezirk steht dann trotzdem, sieht aber runder und billiger aus.
- Fels hat 3 Töne: hell, mittel, dunkel. Vier eigene Akzente: `glow`, `sunny`, `moss`, `foam`. Alles andere kommt aus `Plan.COLORS`.
- Gold trägt nur das Fernrohr, weil man es benutzen kann.
- Bewegung steht als Attribut am Teil (`Spin`, `Sway`, `Bob`, `Scroll`, `Pulse`, dazu `Seconds` und `Phase`), Tag `SP_Moving`. Einen Controller dafür gibt es noch nicht. `SP_Moving` ist hier auch an Ruhendem, bis er da ist: Das Messskript darf diese Teile erst dann als bewegt zählen.

## 2. Wahrzeichen: Triple Falls

`tripleFalls(parent, at, { seed, walks, basin, spring, rainbow })`

- **Idee:** Eine Klippe in drei Stufen, das Wasser springt im Zickzack hinunter und wird von Fall zu Fall breiter. Man steigt über Holzstege auf und geht dabei hinter dem mittleren Fall durch.
- **Größe:** rund 176 breit, 132 tief (z -58 bis 74), Plateau auf 120, Felsnadel bis etwa 142. Fälle: 35, 43 und 40 Studs hoch, 14, 20 und 28 breit.
- **Teile:** 672 in der Grundfassung, 655 bis 687 über acht Startwerte. Obergrenze ist 700.
- **Ankerpunkte:** `PlateauPoint`, `Shelf1Point`, `Shelf2Point`, `BehindMiddleDrop`, `BasinFront`. In jedem Fall `FallLip` und `FallFoot`, an jedem Steg `WalkStart` und `WalkEnd`.
- **Platz:** als freistehendes Modell, Front zum See. Zum Platz im Plan siehe Abschnitt 11. Unten vor dem Becken 20 Studs frei lassen.
- **Wichtig für das Gelände:** Seiten und Rückseite sind offen. Das Gelände muss an die drei Stufen anschließen: y 40 ab z 44, y 84 ab z 58, y 120 ab z 74. Der untere Steg beginnt bei (-86, 0,4, -12).
- **Wege:** Unterer Steg höchstens 32,9 Grad, oberer 34,2 Grad. Abgetastet: Kopffreiheit überall, größte Stufe 0,8 Studs. Vom Absatz auf 84 zum Plateau gibt es keinen Weg im Modell.
- **Kritik soll ansehen:** Zickzack von vorne, Nahtstellen der Stufen, Blick vom Weg hinter dem Fall.

| Baustein | Aufruf | Teile |
|---|---|---|
| Klippe | `cliffWall(parent, points, height, rng, opts)` | je 100 Studs: 89 bis 108 bei Höhe 40, 76 bis 90 bei Höhe 25 |
| Wasserfall | `fall(parent, top, bottom, width, opts)` | 42 bei Breite 14, 61 bei Breite 28 |
| Becken | `plungePool(parent, at, rx, rz, opts)` | 26 bei 24 x 16 |
| Wassertreppe | `cascadeSteps(parent, from, to, width, opts)` | 5 je Stufe |
| Bach | `brook(parent, points, width, opts)` | 48 je 100 Studs, 24 ohne Ufersteine |
| Felssäule, Hängepflanze | `pillar`, `vine` | 4 bis 9, 5 bis 6 |

- **Klippe:** Punkte laufen von links nach rechts, von vorne gesehen. Schichten und Säulengruppen wechseln sich ab, sonst sieht die Wand wie eine Reihe Sofas aus. `calm` hält Fels hinter Wasser ruhig, `clear` macht Platz für Stege, `open` lässt eine Höhle frei.
- **Wasser:** geschlossener blauer Körper, davor runde Zungen in drei Blautönen, eine Glasschicht, weiße Streifen, dicker Schaum. Der Körper ist undurchsichtig und kostet kein Overdraw. `back = true` gibt auch der Rückseite Zungen.
- **Partikel und Beams** haben keine Textur-ID. Partikel zeigen darum das Standard-Glitzern. Für Nebel in Studio eine Textur setzen oder `mist = false`.

## 3. Mittlere Schauplätze

### Raum hinter den Fällen
`behindRoom(parent, at, { exit, outside, seed })`
- **Idee:** Eine runde lila Höhle mit Wasservorhang als Tür, warmen Blasenlampen und Muschelsesseln. Draußen rauscht es, drinnen glimmt es.
- **Größe:** innen 32 Durchmesser, Decke 18. Mit Felsmantel rund 46 breit und 26 hoch. **Teile:** 121, ohne Mantel (`outside = false`) 85.
- **Ankerpunkte:** `SpotDisc` (flach, 14 breit, Mitte (0, 0,2, 4)), `CapsuleNook` (hinten in der Nische), `SeatPoint_01` bis `_03`, `MainDoor`, `SecondExit`, `RoomLight1` und `2`.
- **Platz:** in eine Klippe mit `open` und `openHeight = 16`, Tür zum Wasser. Im Standard von Triple Falls ist der Raum **nicht** eingebaut. Er passt hinter Fall 3, wenn das Gelände dort hohl ist.
- **Kollision:** Die Schale braucht `PreciseConvexDecomposition`, weil man darin läuft. In Studio als Erstes prüfen.
- **Kritik soll ansehen:** Deckenhöhe über der Scheibe, Licht, ob der Vorhang neugierig macht.

### Blasengeysire
`geyser(parent, at, { size = 1..4, seed })`, `sinterTerrace(parent, at, { scale, seed })`, `geyserField(parent, at, { seed })`
- **Idee:** Weiche Kegel von Creme über Rosa bis Flieder spucken Blasen. Dazwischen stufen sich runde Becken wie Zuckerschalen.
- **Größe:** Kegel 8, 13, 19, 27 breit und 3,4 bis 15,5 hoch. Terrasse 24 x 26. Feld etwa 74 x 60.
- **Teile:** Geysire 14, 19, 26, 30. Terrasse 29. Feld 145.
- **Ankerpunkte:** `GeyserMouth` mit `Geyser` (Sekunden zwischen zwei Ausbrüchen) und `Push` (Wurfhöhe), `LaunchPoint`.
- **Platz:** flacher Boden neben dem Becken, 40 bis 80 Studs vor der Klippe.
- **Kritik soll ansehen:** Wirken die Kegel gewachsen oder gestapelt?

### Blaseninseln
`island(parent, at, { size = 1..3, seed, bubble })`
- **Idee:** Kleine Inseln schweben in riesigen Glasblasen. Aus der größten läuft Wasser durch die Hülle ins Freie.
- **Größe:** Blase 20, 32, 46. **Teile:** 27, 33, 44. `at` ist der tiefste Punkt der Blase.
- **Ankerpunkte:** `IslandTop`, `ArrivalPoint`, `SecretPoint`.
- **Platz:** 20 bis 60 Studs über dem Boden, gestaffelt vor der Klippe. Die Hülle hält niemanden auf.
- **Kritik soll ansehen:** Liest sich die Blase vor hellem Himmel?

### Felsbögen
`arch(parent, at, { span = 24..64, height, seed, plants })`, `archPair(parent, at, { gap, seed })`
- **Idee:** Dicke Felsbögen, unten dunkel und oben hell, mit einem Grasweg auf dem Rücken. Zwischen zwei Bögen hängt eine Rankenbrücke.
- **Größe:** Breite 1,54 mal Spannweite, Weg auf Höhe plus 9. Weg 13 breit, höchstens 16 Grad. **Teile:** 50 bis 64, Paar 148.
- **Ankerpunkte:** `TopLeft`, `TopRight`, `TopMiddle`, `Passage`.
- **Platz:** über den Bach oder als Tor zur Schlucht. Die Enden müssen an Klippe oder Hang stoßen, eigene Rampen gibt es nicht.
- **Kollision:** Jeder Stein ist für sich konvex. Man kommt ohne aufwendige Zerlegung durch. Die Passage war in der Abtastung frei.
- **Kritik soll ansehen:** Gewachsener Fels oder Mauerwerk?

## 4. Felsfamilien

Aufruf: `falls.boulder(parent, at, { variant = 1..3, scale, seed })`. Pivot am Boden, außer wo anders genannt.

| Familie | Idee | Größe | Teile | Platz | Darauf achten |
|---|---|---|---|---|---|
| `boulder` | runde Brocken, einer, zwei oder vier | 9 bis 15 breit | 2, 3, 5 | Fuß der Klippe | sitzt er im Boden? |
| `pancakes` | gestapelte Steine, einer lehnt | bis 16 hoch | 4, 7, 5 | Ufer, Aussicht | Schieflage |
| `spire` | Nadel mit Grashut oder Wackelstein | 22 bis 30 hoch | 5, 8, 5 | Rand der Schlucht | Umriss |
| `ledgeSlab` | Absatz in der Wand, `at` = Laufhöhe an der Wand | 14, 20, 26 breit | 4, 5, 6 | Klippe | Anschluss hinten |
| `steppingStones` | flache Steine, höchstens 3 Studs Lücke | 5 bis 7 breit | 1, 3, 5 | Bach, Becken | Sprungweite |
| `pebbleBed` | helle Kiesel | 8 bis 14 breit | 5, 6, 7 | Ufer | nicht zu leer |
| `rockStairs` | 6 Stufen, steigen nach -Z, 28 Grad | 9 oder 12 breit, 10 hoch | 6, 6, 8 | Hang | Kurve |
| `crystalVein` | weiche Kristalle mit leuchtendem Herz | 8 bis 15 hoch | 6, 7, 8 | Höhle, Schatten | zu viel Neon? |
| `mossyCap` | Stein mit Mooshaube | 8 bis 13 breit | 3, 5, 6 | feuchte Stellen | Haube zu groß? |
| `overhang` | Vordach mit Grastropfen, `at` = Laufhöhe an der Wand | 15 bis 26 breit | 6, 7, 8 | über Wegen | Tropfen |

## 5. Requisiten und Wege

| Stück | Idee | Größe | Teile | Ankerpunkte | Platz, darauf achten |
|---|---|---|---|---|---|
| `bubbleVent` | kleine Öffnung, aus der Blasen steigen | 5, 7, 9 breit | 6, 8, 11 | `VentMouth` | überall am Wasser |
| `springHead` | Quelle aus drei Schalen | 20 breit, 16 hoch | 14 | `SpringSource` | Plateau, Anfang des Bachs |
| `waterPlants` | Rohrkolben, Seerosen, Blasenknollen | 5 bis 8 | 8, 6, 6 | keine | `at` = Wasserlinie |
| `bubbleCluster` | Blasen kleben am Fels, Rücken +Z | 5 bis 9 | 7, 9, 11 | keine | Wand; 4 Glasschichten übereinander |
| `lampBubble` | warmer Kern in Glas, 1 und 2 stehen, 3 hängt | 5 bis 8 | 4, 4, 3 | `LampCore` | Höhle, Weg |
| `rainbow(parent, at, span)` | zarter Bogen | frei | 6 | `RainbowFeet` | neben, nicht vor dem Wasser |
| `lookoutDeck` | runder Balkon mit Fernrohr | 14,6 breit | 14 | `TelescopePoint` | Klippenrand |
| `cliffWalk(parent, points, width)` | Holzsteg mit Streben und Seil | ab 6 breit | 83 je 100 Studs | `WalkStart`, `WalkEnd` | Wand links in Laufrichtung |
| `ropeRailing(parent, points)` | Seilgeländer mit unsichtbarer Wand | 3,4 hoch | 47 je 100 Studs | keine | Kanten |
| `vineBridge(parent, a, b, width)` | Hängebrücke aus Ranken | bis 40 geprüft | 45 bei 40 | keine | Lücken 0,6 |

## 6. Bodendecker

`coverPiece(parent, kind, at, scale, rng)` baut 1 bis 3 Teile. Arten: `mossCushion`, `grassTuft`, `pebbles`, `fern`, `bubbleBud`, `bellFlower`, `shell`, `sinterDrop`.

`scatter(parent, area, density, rng, heightAt, kinds)` streut in Vierergruppen in einer Ellipse. `density` ist Stück je 100 Quadratstuds, 3 bis 6 wirkt dicht. `heightAt(x, z)` gibt Höhe und Normale zurück, oder nil für Weg, Wasser und Wand.

## 7. Galerie

`falls.preview(parent)` stellt alles in Reihen auf, rund 1.900 Teile. Die Kamera steht bei -Z. Jede Gruppe ist ein Ordner mit ihrem Namen und dem Attribut `Label`. Schilder stehen keine in der Welt.

## 8. Selbstkritik: die drei schwächsten Stücke

1. **Felsbogen.** Die Füße sind drei kantige Blöcke, und die Bogensteine lassen sich zählen. Er wirkt noch gebaut statt gewachsen. Nächster Schritt: Füße aus versetzten Säulen, Steine stärker verschmelzen.
2. **Triple Falls von vorne.** Die Stufen liegen übereinander wie bei einer Torte. Horn und verschobene obere Stufe helfen, reichen aber nicht ganz. Nächster Schritt: die obere Stufe weiter zur Seite schieben und einen Bogen über die Schlucht setzen.
3. **Raum von außen.** Allein stehend sieht er wie ein Topf mit grünem Deckel aus. Innen ist er stark. Er gehört in eine Klippe, dann fällt der Mantel weg.

Dazu: Der Wasserfall lebt erst, wenn `Scroll` animiert ist. Im Stand sind die Streifen starre Zapfen.

## 9. Tonmodell-Test (alles in einer Farbe)

| Stück | Umriss | Lesbar? |
|---|---|---|
| Triple Falls | Treppenberg mit dickem Turm rechts, Nadel oben, schrägen Stegen | ja; das Wasser verliert ohne Farbe viel, nur Rippen und Schaum bleiben |
| Klippe | wellige Oberkante mit Tropfen, Säulen in drei Höhen | ja |
| Raum | runder Topf mit Torbogen | schwach |
| Geysir | gestufter Kegel mit Perlenkette nach oben | ja |
| Terrasse | Haufen flacher Schüsseln | ja |
| Blaseninsel | Kreis mit Kreisel und Pilzbaum darin | ja, wenn die Glashülle sichtbar bleibt |
| Bogen | breites Tor mit gewölbtem Dach | ja, aber eher Brücke |
| Nadel, Pfannkuchen | Kegel aus drei Steinen, Steinmännchen | ja |
| Kristall | Fächer aus Fingern | ja |
| Quelle | dreistufiger Brunnen | ja |
| Kiesel, Trittsteine | flache Punkte | nur von oben |

Der Test ist aus den Rechenbildern beschrieben, nicht aus Studio.

## 10. In Studio zuerst prüfen

1. `preview` in einem leeren Place. Meldet die Ausgabe „no carved“, ist CSG gescheitert.
2. Dreiecke von `loaf`, `cake` und `bowl` ablesen. Danach entscheiden, ob das Budget von 100.000 für den Bezirk hält. Gemessen ist es nicht.
3. Naht am `loaf` zwischen Kugeln und Zylindern. Zeigt sie Flecken, `SmoothingAngle` ändern.
4. Alle Wege ablaufen, dann den Raum mit der Kamera.

## 11. Abgleich mit `world/Meadow3Plan.luau`

Der Plan kam erst dazu, als die Modelle fertig waren. Daraus folgt:
- **`tripleFalls` passt nicht in den Platz `ThreeStepFalls`.** Der Platz hat Radius 60, das Modell ist 176 breit. Es bringt außerdem eigene Klippen und Absätze mit, die der Plan aus Terrain formt.
- **Besser im Ort:** `fall(parent, lip, foot, width)` direkt mit den Punkten aus `falls` im Plan. Alle sechs Fälle liefen im Nachbau ohne Fehler, je 37 bis 61 Teile. Dazu `cliffWall` entlang der Terrainkante, mit `calm` hinter dem Wasser, und `plungePool` nur, wo das Terrain kein Becken hat.
- Der Plan legt alle drei Stufen bei x 205 übereinander. Der Zickzack des Modells geht dabei verloren. Wer ihn will, verschiebt `Fall_1` und `Fall_3` um 10 bis 12 Studs.
- **Inseln:** `BubbleIsle_1` bis `_3` sind 26 bis 34 breit. Dafür passt `size = 3`, mit `at` 19,8 unter der Höhe `top` aus dem Plan.
- Die Schale von `behindRoom` ist nicht mit der Grotte im Plan abgeglichen.
