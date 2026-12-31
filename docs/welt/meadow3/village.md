# Pip Village, Modelle für Gelände Fassung 3

Code: `world/meadow3/village/`. **Nichts davon lief in Studio.** Geprüft wurde nur mit einem selbst geschriebenen Luau-Nachbau in Python
(nicht im Repo): Er führt die Dateien aus, zählt Teile und zeichnet einfache Bilder. Was er nicht prüfen kann, steht ganz unten.

## Benutzen
```lua
local Village = require(World.meadow3.village)
Village.dreamTree(parent, CFrame.new(x, y, z) * CFrame.Angles(0, yaw, 0), { seed = 3 })
Village.activate(root)   -- schaltet die vorbereiteten Bewegungen ein (Tag SP_Move)
Village.preview(parent)  -- alles nebeneinander mit Schildern, Kamera von -Z
```
- Jeder Bauer: `(parent, at, opts) -> Model`. `at` liegt auf dem Boden in der Mitte. Vorne ist −Z. Der Pivot ist genau `at`.
- `opts`: `seed`, `variant`, bei Requisiten auch `color` und `accent`, beim Bodenbewuchs `scale`.
- Ohne `variant` wählt `seed` die Form. Gleicher Seed ergibt das gleiche Modell. `Shape.activate` nur einmal am Ende aufrufen.
- Einbau: `village` ist ein ModuleScript mit den anderen sechs Modulen als Kindern, im Ordner `meadow3`, dieser neben `Kit` und `MeadowPlan`.
- Farben: `Plan.COLORS` und vier Zusatzfarben (`WOOD`, `LAMP`, `BUBBLE`, `INK` aus Kit). `Kit.GOLD` kommt nicht vor, Gold bleibt für Benutzbares.

## Maße und Teile
Teile sind gezählt. Dreiecke sind die Schätzung aus `Kit.stats` (Kugel 500, Zylinder 120), geschnitzte Formen mit 400 angesetzt.

| Stück | Größe (B × T × H) | Teile | Dreiecke | Lichter | Budget |
|---|---|---|---|---|---|
| Great Dream Tree | 81 × 75 × 110, Blasen bis 135 | 442 | 107.000 | 5 | 450 |
| Rocket Port | 97 × 61 × 39 | 144 | 36.000 | 4 | 160 |
| Market Street | 65 × 56 × 20 | 155 | 39.000 | 4 | 160 |
| Bubble Clock Tower | 25 × 22 × 47 | 137 | 39.000 | 1 | 160 |
| Requisiten, 14 Familien, 45 Formen | siehe unten | 3 bis 14 | 36 bis 5.100 | 0 bis 1 | 14 |
| Bodenbewuchs, 5 Familien, 15 Formen | bis 5 breit | 1 bis 3 | 400 bis 1.400 | 0 | 3 |

## Great Dream Tree (Wahrzeichen)
**Idee:** Ein dicker, schlafender Baum mit rosa Wolkenkrone, dessen Träume als Blasen aufsteigen. Man geht unter seinen Wurzeln durch, in ihn hinein und auf ihm hinauf.

- **Weg nach oben:** Rampe 1 beginnt vorne auf der +X-Seite (Winkel 50°), läuft hinten herum auf Deck 1 (y 26). Rampe 2 führt zurück auf Deck 2 (y 46), Rampe 3 auf Deck 3 (y 64).
  Steigungen 17,8°, 15,9° und 26,1°. Von Deck 3 geht ein Blasenlift ins Nest (y 97).
- **Wurzeln:** vier Bögen zum Durchgehen, vier flache Wurzeln. **Raum:** Ø 19, 14 hoch, mit Bett, Tisch, Hockern und Lampe. Die Tür ist 8 breit.
- **Optionen:** `seed` ändert Laternenlängen, Blattkissen und Pilzgrößen. Die Hauptform bleibt gleich.
- **Anker:** `SpotDisc` (Ø 14, versteckte Fangstelle im Nest), `Deck_1` bis `Deck_3`, `NestFloor`, `NestLift` (Model mit `LiftBase` und Attachment `LiftExit`),
  `LiftTop`, `RoomCentre`, `DoorPoint`, `Face`, `Swing/SwingSeat`, `SnoreBubble`, `Dream_01` bis `Dream_05`.
- **Lift:** Aufbau und Attribute wie `Big.bubbleLift`. Es fehlt absichtlich das Tag `BubbleLift`, das setzt der Einbau, sobald der Lift geprüft ist.
- **Standort:** Mitte des Wahrzeichen-Platzes. Das Gesicht schaut zum Spawn. Der Boden soll auf Radius 18 flach sein, bis Radius 34 höchstens 2 Studs fallen.
- **Kritik:** Liest man das Gesicht vom Spawn aus? Bleibt die Kamera in Raum und Krone ruhig? Wirken die Wurzelbögen wie Holz oder wie Beine?

## Rocket Port
**Idee:** Drei Landefelder sind riesige Blüten in Koralle, Lila und Blau. Aus der Luft erkennt man sie sofort, ein Pilzturm mit Schutzbrille passt auf.

- **Felder:** Mitten bei (−29, 5), (0, −15), (29, 5), Oberkante 2, 1,4 und 3. Rampen 18,4° zum gemeinsamen Vorplatz.
- **Anker:** `Pad_1` bis `Pad_3` (Attribut `PadId`), darin je `PadDisc` (Ø 24, flach). Dazu `CrewPoint`, `TowerDoorPoint`, `Beacon`, `FuelBubble_01` bis `_03`.
  Das Tag `LandingPad` und `SiteId` setzt der Einbau.
- **Beweglich:** vier Fahnen, Windsack, Treibstoff in den Blasen. `seed` ändert hier nichts.
- **Standort:** offene, ebene Fläche 100 × 64, 60 bis 90 Studs vom Baum. Der Himmel über den Feldern muss frei sein.
- **Kritik:** Erkennt man die Blüten aus 300 Studs Höhe? Stören die vorderen Fahnen beim Anflug?

## Market Street
**Idee:** Sechs Buden und Häuser stehen im Halbkreis um einen Pavillon, jedes mit eigener Form: Pilz, Bonbonrollen, Kuppelhaus, Teekanne, schiefes Doppelhaus, Ballonwagen.
Statt Schrift tragen drei Buden Schilder mit einem kleinen Ding darauf.

- **Optionen:** `seed` dreht die Reihenfolge der Buden. Einzeln: `Village.stall(parent, at, { variant = 1 .. 6 })` (16 bis 23 Teile) und `Village.bandstand` (26 Teile).
- **Anker:** `StallPoint_1` bis `StallPoint_6` (dort steht der Kunde), `CounterPoint` je Bude, `StagePoint` (Band-Szene), `GatePoleL` und `GatePoleR` für Wimpelketten.
- **Standort:** offene Seite (−Z) zum Hauptweg, 45 bis 70 Studs vom Baum.
- **Dazu stellen:** Kisten, Kübel und Bänke aus den Requisiten. Sie sind nicht fest eingebaut, damit das Budget hält. Ohne sie wirkt der Platz leer.
- **Kritik:** Verdeckt der Pavillon die Teekanne? Die Häuser sind nicht begehbar.

## Bubble Clock Tower
**Idee:** Ein dicker Wecker mit zwei Glocken sitzt auf einer rosa Flasche. Vier Hörner pusten Blasen, oben leuchtet ein Mond in einer Glaskugel.

- **Anker:** `HandHourFront`, `HandMinuteFront`, `HandHourBack`, `HandMinuteBack` (Pivot in der Uhrmitte), `HornPoint_1` bis `_4`, `BellPoint`, `DoorPoint`, `EarBellL`, `EarBellR`.
- **Uhrzeit:** Beide Zeiger drehen vorbereitet, 12 zu 1. Für echte Spielzeit setzt der Client die Pivots selbst.
- **Standort:** an der Gabelung zwischen Markt und Hafen, 40 bis 60 Studs vom Baum, Uhr zum Spawn. `seed` ändert hier nichts.
- **Kritik:** Kann man die Zeit aus 100 Studs ablesen? Der Balkon ist Dekoration ohne Aufgang.

## Requisiten (`Props.luau`)

| Familie | Formen | Teile je Form |
|---|---|---|
| `lantern` | Glockenblume, Papierball, Leuchtpilze | 9, 6, 6 |
| `streetLamp` | gerade, Hirtenstab, Zwilling (11 bis 13 hoch) | 6, 9, 9 |
| `bench` | Stamm, Sofa, Pilztisch mit Hockern (echte `Seat`) | 8, 9, 12 |
| `fence`, `fenceBetween` | Latten, Rundholz, Seil und Pilze | 8, 6, 7 je Feld |
| `gate` | Blütenbogen, Mondtor, Bonbontor (8 frei) | 14, 7, 9 |
| `signpost` | zwei Arme, drei Arme, ein großer Arm | 9, 12, 6 |
| `mailbox` | Alien, Häuschen, Schnecke | 8, 7, 7 |
| `flowerTub` | Kübel, Trog, Tasse, Raketenkegel | 8, 8, 11, 8 |
| `crates` | Kiste, Stapel, Fass, Fass mit Obst, Pakete | 3, 9, 3, 9, 5 |
| `cart` | Blumen, Blasentank, Pakete mit Schirm | 13, 11, 12 |
| `well` | Pilzdach, Bogen mit Stern, Blasen (`WellPoint`) | 11, 13, 11 |
| `bridge`, `bridgeBetween` | Holz, Blatt, Keks (16 lang, steilste Stelle 22°) | 13, 7, 13 |
| `stones`, `stonesBetween` | Stein, Pilzkappe, Keks | 1 bis 2 je Stein |
| `bunting`, `buntingBetween` | Wimpel, Lampen, Papierbälle | 8 bis 13 |

- **Von Punkt zu Punkt:** Die Formen mit `Between` nehmen Weltpunkte. `fenceBetween` und lange `stonesBetween` überschreiten 14 Teile, ein Zaunfeld bleibt am besten um 7 lang.
- **Brücken:** Bei `bridgeBetween` addiert sich ein Höhenunterschied der Enden zur Wölbung. Unter 12° Gefälle bleibt alles unter 35°.
- **Standort:** Straßenlampen alle 25 bis 30 Studs am Weg, Laternen am Hauseingang, Wegweiser an jeder Gabelung, Kisten nur an Buden und Hafen.
- **Kritik:** Lampen mit Punktlicht zählen. Mehr als acht Lichter im Blick vermeiden.

## Bodenbewuchs (`Cover.luau`)
Familien: `tuft`, `flowers`, `pebbles`, `mushrooms`, `bush`, je drei Formen.

`Village.scatter(parent, { x1, x2, z1, z2 }, density, rng, heightAt)`
- `density` = Dinge je 20 × 20 Studs. `heightAt(x, z)` gibt Höhe und Normale zurück, `nil` heißt: hier wächst nichts (Weg, Wasser, Haus). Alles in Weltmaßen.
- Die Pflanzen stehen in kleinen Gruppen mit ähnlicher Farbe und halten Abstand.
- **Für die Dichte-Regel 12 nehmen.** Gemessen auf 200 × 200 ohne Lücken: Dichte 8 ergibt im schlechtesten Feld nur 2 Dinge, Dichte 12 ergibt 6 (Mittel 11).
- **Drei Familien je Feld sind nicht sicher:** Einzelne Felder hatten auch bei Dichte 12 nur 2. Dort helfen Requisiten.
- **Achtung Leistung:** Dichte 12 kostet geschätzt 9.600 Dreiecke je 20 × 20. Das ganze Dorf (Radius 100) käme auf rund 750.000. Also nur an Wegen und Plätzen so dicht, dazwischen Dichte 4 bis 5 oder das gemalte Gras.

## Bewegung
`Shape.move` schreibt `Spin`, `Sway` oder `Bob` und dazu dieselben Werte in den Worten des ScenicControllers (`Motion`, `Axis`, `Speed`, `Amount`, `Seconds`, `Range`).
Ein Tag wird **nicht** gesetzt. Grund: `SP_Moving` zählt schon als Messmarke für Dinge, die sich wirklich bewegen, und würde stehende Teile mitzählen.
`Village.activate(root)` setzt `SP_Move`, dann übernimmt der vorhandene Controller. Er bewegt höchstens 140 Teile zugleich, der Bewuchs sollte deshalb meist stehen bleiben:
`activate` auf die Bauten anwenden, nicht auf den Ordner `GroundCover`.

## Selbstkritik: die drei schwächsten Stücke
1. **Wurzelbögen des Baums.** Zylinder mit Kugeln in den Knicken sehen von nah wie Rohre aus, die vier Bögen erinnern an Spinnenbeine. Zweiter Durchgang: je Bogen eine Union mit stärkerer Verjüngung und eine Gabelung am Fuß.
2. **Marktplatz.** Die Buden sind gut, aber zwischen ihnen liegt viel glatter Sand. Zweiter Durchgang: Pflastermuster, feste Kübel und Kisten, Häuser mit einem begehbaren Raum.
3. **Kisten und Fässer.** Harte Kanten zwischen lauter runden Dingen. Zweiter Durchgang: gerundete Ecken mit `Kit.board`.

Außerdem: Die Krone hat viele ähnlich große Kugeln. Eine flachere Unterseite und zwei große Lücken würden sie eigenständiger machen.

## Tonmodell-Test (alles in einer Farbe)
- **Dream Tree:** breite Wolke auf dickem Hals, unten gespreizte Wurzeln, rechts und links je eine Schale, oben ein Kringel. Eindeutig, das Gesicht bleibt durch die Schatten der Wülste sichtbar.
- **Rocket Port:** drei flache Blüten, dahinter ein Pilz auf einem Teller. Der Turm trägt das Bild. Die Felder verlieren ohne Farbe ihren Innenkreis, die Blütenblätter bleiben.
- **Market Street:** Reihe aus Pilz, Rollen, Kuppel, Kanne, Doppelkuppel und Traube. Von vorne verdeckt der Pavillon die Kanne fast ganz.
- **Clock Tower:** Wecker mit zwei Ohren auf einer Flasche, vier dünne Hörner. Das klarste Stück von allen.
- **Requisiten:** Lampen, Tore, Wagen, Brunnen und Briefkästen erkennt man sofort. Pakete und Fass sind ohne Farbe schwer zu trennen.
- **Bewuchs:** Pilz, Blume und Busch sind klar. Die flachen Steine und das Blumenkissen ähneln sich.

## Geprüft und offen
**Im Nachbau geprüft:** alle Dateien laufen durch. Die Stücke stehen gedreht und verschoben gleich. Gleicher Seed ergibt das gleiche Modell. Kein Teil ist dünner als 0,2, alles ist verankert.
Es gibt keine sichtbaren deckungsgleichen waagerechten Flächen und keine verschachtelten Bewegungen. Boden, Stufen und Kopffreiheit stimmen auf Rampen, Decks, Nest, Tür, Wurzelbögen, Feldern, Markt und Brücken.
Ohne CSG entsteht der Baumfuß aus Teilen (dann 454 Teile, 4 über dem Budget).

**Offen, nur in Studio prüfbar:** echte CSG-Ergebnisse und Dreiecke, `--!strict`-Meldungen, Kamera im Baumraum und in der Krone, Lift durch die Krone, Sitze, Glas vor Glas, Licht bei Nacht, Bildrate.
