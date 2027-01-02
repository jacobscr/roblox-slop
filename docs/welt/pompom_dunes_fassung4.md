# Pink Dunes, Fassung 4 (`pompom_dunes`): gültiger Bauplan

Stand 02.01.2027. Anlass, Jacob wörtlich (02:32): „für die nächsten planeten setze alles um was du hier von umgebungs und terrain bulding gelernt hast. es sieht richtig gut aus. also die umgebung hat es in sich“.
**Noch nichts gebaut.** Mengen sind Startwerte. Bei Widerspruch gilt: diese Datei, dann `docs/STIL.md`, dann `docs/stil/welten.md` Abschnitt 3, dann [Fassung 3](pompom_dunes_fassung3.md).

## 0. Größe und Dichte: etwa halb so viel Fläche wie Bubble Meadow

Jacob, 02.01.2027, 02:46: „die nächsten planeten müssen gar nicht so groß sein wie der. Also wie du willst“. Entscheidung des Kopfes: **420 × 420 Studs** statt 592 × 600, **vier Viertel** statt sechs.
**Dichte wie Bubble Meadow, nicht dichter** (Jacob, 02.01.2027, 02:48: „Es muss aber nicht unbedingt dichter sein, die Orte. Ich finde die Dichtheit auch ganz gut“). Kleiner heißt weniger Dinge, nicht dieselbe Menge auf weniger Platz.
Ein Rundgang dauert etwa 50 Sekunden. Die Riesen behalten ihre Größe und stehen näher, dadurch wirkt der Ort höher. Die Formen aus `world/Dunes3Plan.luau` dienen als Vorlage, **Lage und Höhen werden neu gerechnet** (Abschnitt 4), in eine neue Datei `world/Dunes4Plan.luau`.
Crystal Hollow und Frost Lake werden ebenso klein geplant.

**Zugang:** Der Ort kostet nichts. Ob man hinkommt, hängt davon ab, was das Schiff aushält (Hitze und Sand). Das regeln der Gefahren-Thread und die Sternkarte, nicht das Gelände.

## 1. Was aus Fassung 3 bleibt und was wegfällt

| Bleibt | Fällt weg |
|---|---|
| Formen und Ideen aus `world/Dunes3Plan.luau`, Höhenunterschied mindestens 130 | Zucker, Kandis, Kakteen mit Gesicht, Teekanne, Spieldose, alle alten Namen (neue: `welten.md`) |
| Wege und Steigungen, aber Breite wie auf der Bubble Meadow | alle Szenen und „wilden Aliens“: Fangbare Tiere laufen nicht frei herum |
| Wasserlauf von der Quelle bis zum Wolkenmeer | vier Landefelder. Es gibt **eins**, `pad_village` |
| drei Höhlen (Hidden Geode, Hum Hall, Engine Room), zwei Bögen, eine Naturbrücke. Eingänge nach `STIL.md`, „Höhleneingänge“ | Federkakteen, Katapulte, Sandwirbel, Rollkugeln |
| fünf besondere Fangplätze als Landmarken | Herzform des Sees, Farben aus `Dunes3Plan.COLORS` |
| Mirage Isle bei goldenem Licht | Leuchten alle 34 Studs: Lampen nur an Türen, Treppen, Brücken und Halten |

## 2. Leitbild

**Ein Meer aus Sand, aus dem schwarzer Basalt ragt.** Bubble Meadow ist grün, dicht und senkrecht. Pink Dunes ist weit, trocken und schräg: lange Linien, harte Schattenkanten, viel Himmel.
Wer aus einer engen, kühlen Schlucht auf den Kamm tritt, soll kurz stehen bleiben.

- **Ruhe und Reichtum wechseln sich ab.** Die Wiese lebt von Dichte. Hier wirken große ruhige Sandflächen, und daneben liegen wenige sehr reiche Stellen: Oase, Schlucht, Nebelhain.
  Ruhig heißt nicht leer: Sandrippen, Flugsand am Kamm, Wolkenschatten, Spuren, ein halb verschütteter Fels. Nie eine glatte, ebene Fläche im Bild.
- **Drei Helligkeiten in jedem Bild:** dunkler Basalt vorn, Sand in der Mitte, blasse Tafelberge hinten.
- **Farbe:** Sand in Lachs und Ocker, nie bonbonrosa. In jedem Bild etwas Basalt. Grün gibt es nur, wo Wasser oder Nebel ist.
- **Eine Geschichte, die man sieht:** Der Wind kommt aus Westen. Darum liegen steile Dünenseiten, Sandfahnen, Türen, Segel und schiefe Pflanzen alle in derselben Richtung. Das ist die wichtigste Regel für jede Platzierung hier.

## 3. Was wir von der Bubble Meadow übernehmen

1. **Gelände zuerst, Modelle an die Kanten.** Masse aus `Highland` (Schichten, Überhänge, Bodenart nach Hang, Höhe und Wasser), davor Wandmodelle, unten Geröllfuß.
2. **Wasser in Stufen:** jede Strecke waagrecht, dazwischen Schwellen und Fälle, dunkler nasser Rand am Ufer, jede begehbare Fläche gegen den Wasserspiegel gemessen.
3. **Ein Riese je Viertel,** den man von weit sieht, und Wege, die immer auf einen zulaufen. Hinter Biegungen verdeckt und wieder freigeben.
4. **Mehrere Ebenen übereinander:** unter der Brücke, auf der Brücke, auf der Insel darüber.
5. **Viele Modelle, jedes selten.** Jede Gruppe ist ein kleiner Ort, an dem jemand etwas tut, und steht einmal auf der Karte.
6. **Ferne in Schichten:** nahe Tafelberge, mittlere Türme, blasse Kette, Wolkenmeer. Als Dichtegitter mit harten Kanten, nicht als Höhenfeld.
7. **Technik im Baukasten-Stil** als Gegensatz zur Natur, Häuser der Bewohner aus dem, was am Ort liegt.
8. **Flächen zum Fangen wachsen aus dem Gelände** (`tools/grounds.py`), nicht von Hand gezeichnet.
9. **Messen und ansehen:** `placement.py`, `check_feet`, `check_cover`, Wege ablaufen, Bilder aus dem laufenden Spiel, Tag und Nacht.

**Was der Prüfer auf der Wiese bemängelt hat, hier von Anfang an besser:** große Felswände nicht leer lassen (Bänder, Risse, Nischen, Sandfahnen auf Simsen); Landefeld mit Aufbau, damit es von fern nicht flach wirkt;
kein Spielgerät mehr als zweimal gleich; große Blätter von nah nicht kantig; Kleintiere modelliert statt schlicht.

## 4. Viertel

Koordinaten ab Ortsmitte, x nach Osten, z nach Süden, Rand bei ±210. Startwerte, das Relief entscheidet.

| Viertel | Mitte (x, z) | Riese | Gefühl | Wer arbeitet hier | Bewegung |
|---|---|---|---|---|---|
| **Drift Village** mit Oase | (−20, 35) | The Wind Ring, 96, um (30, −45) | ankommen im Windschatten | Händler, Segelmacher, Brunnenwart | Kite Line kommt an |
| **The Great Dune** | (−85, −130), Kamm bei y 95 | Dune Organ, 74 | hinaufstapfen, sehen, hinuntersausen | Windmesser, Bretterbauer | zwei Surfbahnen |
| **Ribbon Canyon** | (125, −20), von (115, −140) bis (95, 95) | The Rose Spires, 72, am Kopf der Schlucht über den Amber Falls; The Longneck, 80, an der Mündung | oben Hitze, unten kühl und gebändert | Ausgräber, Steinschleifer, Pegelmesser | Hängebrücke, Aufwind im Schacht, Canyon Line |
| **Mirror Flats** | (55, 150) | The Fallen Hull, 76, um (135, 150) | still, der Himmel liegt am Boden | Salzsammler, Bergungstrupp | ein Segelwagen |

- **Im Westen** um (−155, 60) ein Hain im Nebel mit **The Old Sentinel** (88) und dem Thorn Ring. Kein eigenes Viertel, aber ein Ziel.
- **Im Osten** um (180, 5) **The Ember Cleft** (Abschnitt 5a).
- Quartz Town entfällt als Stadt. Ein paar in den Fels gebaute Häuser mit Quarzbändern stehen unter den Rose Spires.
- **Bewohner:** acht Roboter aus mindestens fünf Bauarten. Jeder hat eine Arbeit, ein Werkzeug und einen Weg zwischen zwei Orten, die dazu gehören.
- **Kleinleben, nicht fangbar:** Sandläufer-Käfer am Dünenfuß, Libellen am Wasser, ein hoher Vogelzug, Fledermäuse abends an den Höhlen. Keine Art davon ähnelt einem Fangtier.
- **Spielzeug insgesamt:** zwei Surfbahnen, ein Segelwagen, zwei Seilrutschen, zwei Aufwinde. Keine Bahn. Erst nach dem Gelände.

## 5. Fanggründe

Auf der Wiese ist hohes Gras das Wasser. Hier gibt es dafür etwas Eigenes: **weichen Sand.** In Mulden und im Windschatten sammelt sich feiner, dunklerer Sand. Er rieselt, zieht langsame Wellen, und manchmal wandert ein Buckel hindurch.
Man kann darübergehen, sinkt knöcheltief ein und wird nicht gebremst. Fester Sand ist hell, gerippt und still: dort fängt man nichts.

| Lebensraum (`id`, `key`) | Name | Deckung | Wo und warum | Anteil am Land |
|---|---|---|---|---|
| `dunes_sand`, `sand` | Soft Sand | weicher Sand | Mulden zwischen Dünen, Windschatten von Fels | 14 % |
| `dunes_grass`, `grass` | Dry Grass | hohes Trockengras | Dünenfuß, Wegränder mit wenig Wind | 8 % |
| `dunes_sentinel`, `sentinel` | Sentinel Woods | Unterwuchs, Kugelpflanzen | Nebelseite im Westen | 7 % |
| `dunes_scree`, `scree` | Hoodoo Scree | Geröll, Basaltsäulen | unter Türmen und Wänden | 6 % |
| `dunes_canyon`, `canyon` | Canyon Floor | Farne, nasse Steine, Bach | Schluchtsohle | 3 % |
| `dunes_oasis`, `oasis` | Oasis and Brook | Schilf, Wasser | Oase, Oasenbach | Wasser |
| `dunes_salt`, `salt` | Salt Lake | flaches Wasser, Salzkrusten | Mirror Flats | Wasser |
| `dunes_cave`, `cave` | Caves | Quarz, Tümpel, Flugsand | drei Höhlen | klein |

- 18 bis 24 Gründe (kleinerer Ort), sonst wie in `KONZEPT.md` §14: 35 bis 45 % der begehbaren Fläche, von 95 % der Wegpunkte höchstens 60 Studs.
- **Lesbarkeit entscheidet:** Weicher und fester Sand müssen aus 40 Studs und nachts zu unterscheiden sein. Das wird in der Stilprobe mit einem frischen Prüfer getestet, bevor Flächen ausgerollt werden.

**Arten je Lebensraum** (fett = Heimat). Gewichte, Kraftbedarf und Bedingungen legt der Thread zum Fangsystem fest, hier steht nur, wer wohin passt.

| Lebensraum | Arten |
|---|---|
| Soft Sand | **Sandoo**, Pebbo, Palmoo, Fennip, **Melodune** |
| Dry Grass | **Breezlo**, Sandoo, Palmoo, **Fennip** |
| Sentinel Woods | Pebbo, Breezlo, Palmoo, Fennip, **Duskaboo** (nachts) |
| Hoodoo Scree | **Pebbo**, Breezlo, **Boldozy**, **Kitelo** |
| Canyon Floor | Pebbo, Boldozy, Kitelo, Melodune |
| Oasis and Brook | Sandoo, Breezlo, **Palmoo**, Fennip |
| Salt Lake | Sandoo, Breezlo, Palmoo, **Mirajoo** (bei goldenem Licht) |
| Caves | Pebbo, Boldozy, Melodune, Duskaboo |
| nur The Ember Cleft, nachts | **Razkorn** |

Besondere Plätze: Oasis, Singing Bowl, Thorn Ring (sichtbar), Hidden Geode, Engine Room (versteckt). Wind Rocks geht im Hoodoo Scree auf.
Angezeigt werden je Fanggebiet nur die Aliens, unbekannte als Fragezeichen, **nie die Seltenheit** (Jacob, 02.01.2027, 02:46).

## 5a. Gefahren: je weiter draußen, desto schwerer erreichbar

Jacob, 02.01.2027, 02:37: „man soll auch sterben können durch wettereinflüsse aber bei der starterinsel noch nicht sondern erst weiter weg damit man so sachen auch unerreichbarer machen kann. und ertrinken oder an lava soll man auch sterben können“.
Regeln, Schaden und Ausrüstung macht der Thread zu den Gefahren. Hier steht nur, was das Gelände dafür braucht.

| Zone | Wo | Gefahr | Schutz im Gelände |
|---|---|---|---|
| sicher | Drift Village, Oase, Landefeld, alle Wege bis 90 Studs vom Dorf | keine | Basalt im Westen hält den Wind ab |
| ausgesetzt | Great Dune ab halber Höhe, offene Sandflächen, Badlands im Osten | Sandsturm | alle 60 bis 80 Studs ein Unterschlupf, den man sieht: Felsnische, Segeldach, Höhle |
| heiß | Mirror Flats am Tag | Hitze | Schatten unter Rumpf und Steg, das Wasser am Salt Pier |
| tödlich | **The Ember Cleft**, Ostrand des Ribbon Canyon um (180, 5) | Lava | nur der Weg über die Säulenköpfe, 4 bis 6 Studs breit, Sprünge höchstens 8 Studs |

- **The Ember Cleft:** ein Basaltgang ist aufgerissen, unten steht Glut. Etwa 50 Studs lang, 16 bis 24 breit, Lava 12 Studs unter dem Rand. Hinten liegt ein Absatz. **Nur dort lebt Razkorn**, nachts. 
  Lage und Höhe im Relief prüfen, ohne den Rundweg zu stören.
- **Technik:** Tags und Werte stehen in `docs/integration/gefahren.md`, Abschnitt 2. Ember Cleft: `HazardLava`, oben bündig mit der Glut, mindestens 3 dick. Mirror Flats: `HazardClimate`, `Kind = heat`, `Seconds = 12`, mit `HazardShelter` unter Rumpf und Steg.
  Gipfel der Great Dune: `heat`, `Seconds = 8`, nachts frei, die letzte Bretterhütte ist der Unterstand. `CrackedLava` nur in der Spalte, nie als Schmuck.
- **Ein bis zwei gut sichtbare Dächer je Viertel,** kein Punkt weiter als 300 Studs Weg von einem (bei uns meist unter 80). Wind aus Westen. Reichweite vor dem Setzen mit `HazardRules.reach` nachrechnen.
- Die Salzebene muss trotz Hitze schon mit Tageskleidung von Schatten zu Schatten begehbar sein.
- **Man sieht jede Gefahr vorher:** dunkler, warmer Fels und Hitzeflimmern vor der Spalte, eine Sandwand am Horizont vor dem Sturm. Keine Gefahr direkt an einem Hauptweg, am Landefeld oder an einem Startpunkt.
- **Seltenes liegt hinter Gefahr,** Gewöhnliches nie. Wer alles sammeln will, muss hinaus, wer spielen will, nicht.

## 6. Stilprobe zuerst

**Ausschnitt:** etwa 130 × 130 Studs um (45, 5): Ostrand der Oase, weicher Sand in der Mulde, Wind Rocks und Hoodoo Field, im Hintergrund der Wind Ring und die Große Düne als Masse.
Darin ist alles, was den Ort ausmacht: Wasser, weicher und fester Sand, Basalt, gebänderter Sandstein, ein Riese, Pflanzen, eine Gruppe der Bewohner, ein Stück Technik.

Gebraucht werden etwa 30 Modelle: 6 Basalt (Säulengruppe, Bruch, Platte, Turm mit Kappe, Wandstück, Geröll), 5 Sandstein (Wand, Band, Nische, Bogen, Turm), Wind Ring, 3 Fächerpalmen in drei Altern, Schilf, 4 Trockengräser,
2 Kriechwurzeln, 2 Sandrippen, Sandfahne am Fels, Brunnen mit Pumpe, Segeldach, Händlerplatz, Staubfilter, ein Lehmhaus.

**Fünf Bilder, immer dieselben Kameras, Tag, goldenes Licht und Nacht:** Blick beim Ankommen, Oase am Wasser, Fuß der Wind Rocks, weicher gegen festen Sand aus 40 Studs, Blick zurück zum Ring.

**Bestanden, wenn** ein frischer Prüfer ohne Vorwissen sagt: ein Ort auf einem anderen Planeten, keine Süßigkeiten; er zeigt ohne Hilfe auf den weichen Sand; keine Ausschlussgründe aus `STIL.md`; Aussehen mindestens 7,5.
Die Bilder gehen an den Kopf. Er zeigt sie Jacob, gewartet wird nicht, wenn nichts dagegen spricht.

## 7. Reihenfolge

1. Plan-Zahlen in die Form von `Highland.Spec` bringen, neue Formen `swell`, `ridge`, `terrace`, `canyon`, `basin` rechnen, Relief als Karte prüfen (ohne Studio).
2. Stilprobe (Abschnitt 6).
3. Gelände ganz, Wasser, Ferne, Licht, Wege. Alle Wege ablaufen. Speichern.
4. Viertel für Viertel, jedes mit Prüfung und Speicherstand: Drift Village, Ribbon Canyon mit Ember Cleft, The Great Dune, Mirror Flats mit dem Hain.
5. Fanggründe und die zehn Arten nach `docs/stil/heldenstuecke.md` (Razkorn ist fertig).
6. Roboter, Kleinleben, Spielzeug, Klang (mit dem Klang-Thread).
7. Kritikerrunde, alle Tests, zwei Spieler, Handy nachgestellt.

**Grenzen:** höchstens 600.000 Dreiecke je Blick, 60 Bilder je Sekunde am PC, Bubble Meadow und Weltraum bleiben unberührt. Alte Fassung des Orts erst entfernen, wenn die neue an derselben Stelle steht und eine gespeicherte Version als Rückweg da ist.

## 8. Offen

- Übergang weicher zu festem Sand: Terrain ist 4 Studs fein. Zuerst mit eigener Bodenart plus Rippenmodellen am Rand probieren.
- Bewegung im weichen Sand: wandernde Wellen als flaches Modell mit laufender Textur oder als Partikel. In der Stilprobe beides messen.
- Spiegelsee: echte Spiegelung fehlt. Zuerst als Probe bauen, sonst flacher, heller See mit Himmelsverlauf.
- Große Düne ohne Felsmaterial am Steilhang: Ausnahme in der Bodenregel nötig.
