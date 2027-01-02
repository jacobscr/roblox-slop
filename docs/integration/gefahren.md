# Gefahren: Ertrinken, Lava, Stürme, tödliche Zonen, Schutzanzug

Anlass, Jacob wörtlich (02.01.2027, 02:37): „man soll auch sterben können durch wettereinflüsse aber bei der starterinsel noch nicht sondern erst weiter weg damit man so sachen auch unerreichbarer machen kann. und ertrinken oder an lava soll man auch sterben können“.
**Stand: ohne Studio geprüft, noch nie im Spiel gelaufen.** Branch `claude/project-thread-8wsieh`, Basis 96722a2.

## 1. Regeln
| Gefahr | Wo | Ablauf |
|---|---|---|
| Ertrinken | überall, auch Bubble Meadow | Kopf mehr als 1,2 Studs unter Wasser: Luft reicht 20 s, danach 6 s bis zum Tod. Schwimmen und Fangen an der Oberfläche kostet nichts. Ein Auftauchen füllt in 3 s. |
| Lava | überall, wo sie liegt | tot nach 1,2 s. Kurz darüberspringen geht. |
| Stürme | Pink Dunes, Crystal Hollow, Frost Lake | alle 10 Minuten, 30 s Vorwarnung, 75 bis 90 s lang. Ein Dach (bis 60 Studs darüber) oder eine Höhle schützt ganz. Nie zugleich mit Bubble Rain oder Aurora. |
| Hitze, Kälte, schlechte Luft | Flächen, die der Weltbau setzt, nie auf Bubble Meadow | dauernd, Hitze nur am Tag. Damit werden Orte schwer erreichbar. |

- **Tod kostet nur den Weg:** zurück zum Spawn des Orts, Tiere und Sternenstaub bleiben, das Leckerli eines offenen Fangs kommt zurück.
- **Sicher:** an Bord, 8 s nach dem Spawn, und vor Wetter im Umkreis von 45 Studs um den Spawn.
- **Bubble Meadow** ist im Code gesperrt (`Hazards.isDeadly`, Raketenstufe 0): Auch eine versehentlich gesetzte Zone tut dort nichts.
- **Schutzanzug** (`suit`, neue Linie am Kiosk, Wahl des Koordinators, von Jacob noch nicht bestätigt): verlängert die Zeit im Wetter. Gegen Wasser und Lava hilft er nicht.

| Stufe | Name | Preis | Zeit | übersteht ganz |
|---|---|---|---|---|
| 0 | Day Clothes | 0 | ×1 | keinen Sturm im Freien |
| 1 | Dust Coat | 900 | ×1,7 | Sandsturm |
| 2 | Storm Suit | 7.000 | ×2,7 | Static Storm |
| 3 | Polar Suit | 33.000 | ×4,2 | Blizzard |

Alle Zahlen stehen in `Config/Hazards` und `Config/Gear`, die Rechnung in `Logic/HazardRules`. Preise nach der Rechnung des Fangsystem-Threads: knapp über dem Schiff für denselben Ort, damit man zuerst ankommt (`tools/pacing_sim.py`).

## 2. Was der Weltbau setzt
| Tag auf einem Part | Attribute | Wirkung |
|---|---|---|
| `HazardLava` | keine | das Volumen brennt. Ohne Kollision bauen, oben bündig mit dem sichtbaren Spiegel, mindestens 3 dick |
| `HazardClimate` | `Kind` = `heat`, `cold` oder `gas`, freiwillig `Seconds` | das Volumen ist tödlich |
| `HazardShelter` | keine | innen schadet kein Wetter: Feuerstelle, Hütte, Schleuse |

Parts unsichtbar, verankert, `CanCollide` und `CanQuery` aus. Gedrehte Parts gehen. Gelände aus `CrackedLava` ist ohne Tag tödlich, darum nie als Schmuck verwenden.

**Wie schwer wird ein Ort?** Zu Fuß kommt man ohne Unterstand `16 × (Seconds × Anzug + tödlich)` Studs weit (`HazardRules.reach`):

| `Seconds` | Art | ohne Anzug | Stufe 1 | Stufe 2 | Stufe 3 |
|---|---|---|---|---|---|
| 4 | cold, heat | 128 | 173 | 237 | 333 |
| 6 (Vorgabe gas) | gas | 144 | 211 | 307 | 451 |
| 8 | cold, heat | 192 | 282 | 410 | 602 |
| 10 (Vorgabe cold) | cold | 224 | 336 | 496 | 736 |
| 12 (Vorgabe heat) | heat | 256 | 390 | 582 | 870 |

Regeln: Der **Weg** zählt, nicht die Luftlinie. Liegt ein `HazardShelter` auf halber Strecke, füllt sich die Anzeige dort in 8 s wieder auf. Hilfen wie Aufwind, Seilrutsche und Bahn kürzen ab: entweder außerhalb enden lassen oder mitrechnen.
Gefahr muss man vorher sehen: flimmernde Luft, Reif, Dampf oder Glut am Rand. Kein Pflichtweg, kein Kiosk, kein Landefeld und keine Aufgabe für Anfänger in einer Zone. Dach oder Höhle höchstens 300 Studs Weg von jeder Stelle (30 s Vorwarnung plus Reserve).

**Vorschlag Pink Dunes** (Lage entscheidet der Weltbau):
- **Sandsturm** kommt ohne Zutun. Jedes Viertel braucht ein bis zwei gut sichtbare Dächer: Segeldächer, Lehmhäuser, Canyon, Höhlen. Der Wind kommt wie im Bauplan aus Westen.
- **Hitze** am Tag auf der Great Dune oberhalb der letzten Bretterhütte, `Seconds` 6 bis 8. Nachts ist der Gipfel frei: zwei Wege zum selben Ziel, Anzug oder Nacht.
- **Lava** passt zum Basalt: ein schmaler Glutspalt an einer versteckten Stelle (zum Beispiel vor der Engine Room), über den man springen muss. Nicht am Hauptweg.
- **Später:** Crystal Hollow schlechte Luft in der tiefsten Höhle, Frost Lake Kälte auf dem Grat und im Eiswal, Feuerstellen als Unterstand.

## 3. Dateien
Neu: `Config/Hazards`, `Logic/HazardRules`, `Tests/HazardRules.spec`, `Services/HazardService`, `Controllers/HazardController`, `UI/DangerHud`, `tools/test_hazard_service_lune.luau`, `tools/playtest/hazard_a.luau`, `hazard_b.luau`.
Geändert, jeweils wenige Zeilen: `Types`, `Defaults`, `Stats`, `Config/Gear`, `Config/Strings` (Block `hazard.*`, `stat.shield`), `GearService` (`SuitLevel`), `ConditionService.now()`, `DebugService` (`storm`, `hazard`), `LightingController.setStorm`, `State`, `Kit` (Symbol), `App`, beide `Main`, `KioskUpgrade` (Block `suit` in `STATS`), `probe.server.luau`.
Kein neues Remote: Der Server schreibt Spieler-Attribute `HazardAir`, `HazardExposure`, `HazardDanger`, `HazardDiedOf`. Der Sturm folgt der gemeinsamen Uhr (`Hazards.stormAt`), der Client rechnet ihn selbst aus.

**Schiffsregel** (Jacob, 02:46, Regel in `docs/KONZEPT.md` 15, Technik in `docs/TECHNIK.md` 17.1). Neu: `Tests/ShipFit.spec`, `tools/test_ship_service_lune.luau`, `tools/playtest/space_s.luau`.
Geändert: `Logic/ShipFit`, `Config/Flight` (`strain`), `FlightService`, `TravelService`, `FlightController`, `TravelController`, `HazardController`, `DangerHud`, `FlightHud`, `KioskUpgrade` (Zeile der Rakete), `Config/Gear`, `Strings`, `part4`, `flight_x`.
Enthält den Stand der Sternkarte (`claude/project-thread-4bn678`, 421ad22).

## 4. Einbau
1. Branch mergen. Mit dem Fangsystem-Thread kann nur `KioskUpgrade`, `Strings`, `Types`, `Stats` und `Gear` zusammenstoßen: beide Blöcke behalten.
2. `sync.py`, dann `sync.py --test` (`HazardRules.spec`: 1.721 Prüfungen).
3. `server_plan.py hazard_a` (Wasser, Lava, Bubble Meadow) und `server_plan.py hazard_b` (Sturm, Dach, Anzug, geht mit der alten Fassung der Dünen).
   Dazu `flight_test.py ORDNER space_s flight_x` (Schiff ohne Heat Shield, dann mit).
4. Danach einmal die üblichen Teile, vor allem Fangen im See (`grounds`) und der Kiosk auf dem Handy: dort ist eine Zeile mehr.
5. Ansehen: `SP_DebugTimeOffset` oder `debug("storm", 5)` startet den Sturm. Sandsturm bei Tag und Nacht, unter einem Dach, Warnung auf dem Handy, Bildrate im Sturm (260 bis 300 Körner je Sekunde).

## 5. Was nur Studio zeigen kann
- **Kopfhöhe beim Schwimmen.** Der wichtigste Punkt: H2 misst 30 s an der Oberfläche. Verliert man dort Luft, `water.depth` in `Config/Hazards` erhöhen, der Messwert `headBelowSurface` steht im Ergebnis.
- Ob `ReadVoxelChannels` im Spiel auf dem Server `LiquidOccupancy` liefert (nur in gefluteten Höhlen gebraucht).
- Ob Dichte, Farbe und Körner gut aussehen. Werte: `air`, `wind`, `grain` je Sturm.

- **Sturzflug von Hand:** Ohne Heat Shield durch das Tor von Pink Dunes, Nase steil nach unten, Boost, am Feld landen. Gerechnet bleiben von 20 s rund 3 bis 8 s übrig. Zu leicht oder zu schwer: `strain.hold[1]` in `Config/Flight`.

## 6. Offen
- **Schiffsteile sieht man** (seit Version 458): `scout_parts`, `ranger_parts`, `ring_parts` und die Glut des Engine Heater, angesteckt von `tools/rocket_stock.py` (`PARTS`).
- **Klang der Hülle** (Knarren, Alarm) fehlt: Attribut `ShipStrain`, 0 bis 1.
- **Anzug sieht man** (seit Version 458): `SuitController` liest `SuitLevel`, `Util/SuitFit` passt jedes Teil an das Körperteil an (R15 und R6), Stoff aus `PaintIds.suits`. Modelle: `tools/suits.py stock`. Prüfen: `tools/suit_test.py`. An Bord meldet `HazardController` keinen Sturm (`aboard`).
- **Klang** fehlt: Sturm als Schleife je Ort, dumpf unter einem Dach, Warnton, Luftblasen, Zischen der Lava. Gehört dem Klang-Thread, Zustand über `HazardController.changed`.
- Sternkarte könnte „Sandstorms“ am Ort zeigen: Name über `Hazards.storms.bySite[siteId]`.
