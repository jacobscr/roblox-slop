# Weltraum-Modelle

Stand 31.12.2026. Code in `world/space/`. **Noch nicht in Roblox Studio gebaut.** Geprüft ist nur mit einem Nachbau der Roblox-Befehle auf
einem Rechner ohne Studio: Der Code läuft dort durch, Teile sind gezählt, einfache Bilder sind gerendert und angesehen. Licht, Glas, Neon,
echtes CSG, Typprüfung und Leistung sind offen.

Alles ansehen: `require(ordner.space).preview(workspace)`. Baut 3.017 Teile in Reihen mit Schildern auf Höhe 3.000. Einzelne Reihen:
`preview(workspace, { only = { "Rockets" } })`. Reihen: Rockets, Finds, Asteroids, GardensAndSigns, Race, LargeDrift, WhaleAndStation, Moons,
Nebulae, Backdrop, Globes. Danach den Ordner `SpaceGallery` löschen.

## 1. Regeln für den Einbau
- Aufruf immer `build(parent, at, options)`. Vorne ist −Z. Jeder Bauer nimmt bei Bedarf einen `seed`, gleiche Zahl heißt gleiches Ergebnis.
- Alles ist verankert und ohne Kollision. **Ausnahme Rakete:** nichts verankert, alles an `Hull` geschweißt, nur `Hull` hat Kollision und Masse.
  `{ anchored = true }` gibt ein Ausstellungsstück. **Ausnahme Station:** Boden, Stege, Landefelder, Geländer und Möbel sind fest.
- Die Modelle setzen keine Spiel-Tags. Tags kommen an die Marker (unsichtbare Teile). Nur `SP_Moving` ist schon gesetzt.
- Bewegung steht als Attribut am Teil oder Modell: `Spin`, `Sway`, `Bob`, `Pulse`, `Scroll`, `Thrust`. Bedeutung steht oben in `Forms.luau`.
  **Es gibt noch keinen Controller, der sie liest.** `ScenicController` nutzt andere Namen (`SP_Move`, `Motion`).
- Gold heißt weiter nur „kannst du benutzen“.

**Achtung, zwei Größen für die Planeten:** Der Auftrag nennt 700 und 800 Studs Radius. `SpaceZones` und `Flight` rechnen mit **420**. Ohne Angabe
baut `Globes` 700 und 800. Für das Spiel nach heutigem Stand `{ radius = SpaceZones.globeRadius }` übergeben, sonst fliegen Schiffe im Planeten.
Die Lichttore passen dann mit `Beacons.build(..., { height = 160 })`. Der Kopf muss entscheiden, welche Zahl gilt.

## 2. Maße und Teile
Gezählt sind sichtbare Teile. Größe ist Breite × Höhe × Länge in Studs.

| Stück | Aufruf | Größe | Teile | Grenze | Marker |
|---|---|---|---|---|---|
| Little Hopper | `Rockets`, `tier = 0` | 7 × 12 × 13 | 28 | 60 | `Hull`, `SeatPoint`, `BeamMount`, `CabinLight` |
| Dune Skipper | `tier = 1` | 14 × 12 × 16 | 34 | 60 | gleich |
| Star Jumper | `tier = 2` | 21 × 12 × 19 | 44 | 60 | gleich |
| Aurora Express | `tier = 3` | 17 × 15 × 25 | 56 | 60 | gleich |
| Pompom | `Globes`, `planet = "pompom"` | Radius 700 | 261 | 350 | `Site_<siteId>` |
| Glimmer | `planet = "glimmer"` | Radius 800 | 273 | 350 | `Site_<siteId>` |
| Lichttor offen, gesperrt | `Beacons`, `locked` | 120 breit, 250 hoch | 30, 35 | 40 | `GateVolume`, `NamePoint` |
| Monde Lumi, Pim und Pam, Crumb, Lost Moon | `Moons`, `kind` | 180 bis 260 | 38, 25, 27, 22 | 40 | keine |
| Pip Station | `Station` | 210 × 150 × 224 | 767 | 900 | siehe Abschnitt 5 |
| Asteroid | `Asteroids`, `shape`, `size`, `dress` | 14, 42, 110 | 5 bis 8 | 8 | keine |
| Garten: Insel, Pilze, Glocken, Laternenbaum | `Asteroids.garden`, `kind` | 60 oder rund 20 | 36, 13, 19, 16 | 40 | keine |
| Nebelwolke | `Nebula`, `palette`, `scale` | 556 × 260 × 336 | 17 | 20 | keine |
| Komet | `Drift.comet` | 78 × 74 × 267 | 36 | 40 | keine |
| Schwarm-Wirbel | `Drift.shoal`, `color`, `scale` | 80 breit | 32 | 40 | `SpotPoint` |
| Wurmloch | `Drift.wormhole` | 124 breit | 38 | 40 | `WarpVolume` |
| Kapsel | `Drift.capsule` | 13 | 10 | 40 | keine |
| Splitter | `Drift.shards` | 29 breit | 20 | 40 | 5 × `ShardPoint` |
| Polarlicht | `Drift.aurora` | 522 × 105 × 93 | 36 | 40 | keine |
| Sonnensegler | `Drift.solarSail` | 40 | 19 | 40 | keine |
| Spielzeugsonde | `Drift.probe` | 48 × 28 × 12 | 27 | 40 | keine |
| Papierlaternen | `Drift.lanterns` | 90 lang | 27 | 40 | keine |
| Rennring, Start, Ziel, Fotorahmen | `Course`, `kind` | Öffnung 56 | 34, 25, 37, 13 | 40 | `RingVolume` |
| Bojen, 11 Bilder | `Signs`, `icon` | 29 × 37 | 25 bis 30 | 40 | keine |
| Sternwal | `Whale` | 168 × 105 × 210 | 154 | 300 | `FeedPoint`, `RideAlong_L`, `RideAlong_R`, `BellyLight` |
| Kulisse: Sternhaufen, Galaxie, Mama, Mint, Twins, Ember | `Backdrop`, `kind`, `scale` | 340 bis 670 | 36, 29, 33, 5, 12, 4 | 40 | keine |

Fällt CSG aus, baut jedes Stück aus einfachen Teilen weiter. Dann haben Asteroiden bis 11, Glimmer 348 und die Station 781 Teile.

## 3. Raketen im Vergleich
Gleiche Familie wie die Rakete auf dem Landeplatz: cremefarbenes Ei, bunte Nase, goldenes Bullauge mit Wangen, dunkle Düsen. Hier liegt sie waagerecht.

| Stufe | Leitidee | Umriss | Düsen | Flamme | Neu gegenüber der Stufe davor |
|---|---|---|---|---|---|
| 0 Little Hopper | Häschen | runde Bohne mit zwei Ohren und großen Füßen | 2 | 2,6 | Stummelschwanz, Federn an den Füßen |
| 1 Dune Skipper | Katamaran | flach und breit, zwei Kufen, gestapeltes Segel | 2 außen | 3,6 | Flügel, Scheinwerfer, doppelt so breit |
| 2 Star Jumper | klassische Sternenrakete | gepfeilte Flügel, V-Leitwerk, Stern auf der Nase | 3 | 5 | Zusatzraketen, Leuchtkanten |
| 3 Aurora Express | kleiner Zug mit Heiligenschein | großer Ring hinten, zwei Kuppeln, Krone | 2 große | 6,5 | Platz für den Begleiter, Lichtbänder |

- Farben kommen aus `Config/Gear`. Ausnahme Stufe 0: Silber wäre neben dem cremefarbenen Rumpf fad, deshalb das Koralle vom Landeplatz.
  Die Rakete am Boden (`Kit.rocketVisual`) hat bei den Stufen 1 bis 3 noch andere Farben. Eine Seite sollte angeglichen werden.
- Pivot ist der Boden unter der Mitte. `Hull` reicht bis zu den Sohlen, die Rakete steht also auch, wenn die Beine ausgeblendet sind.
- Attribut `Tier` ist gesetzt, so sucht es der `FlightService` im Ordner `StarPalsRockets`.
- Flammen (`Flames`, Attribut `Thrust`) sitzen halb in der Düse. Nur `Size.Z` ändern, nie verschieben.
- `Hull/ThrusterL` und `Hull/ThrusterR` sind Attachments. Hinten ist +Z.

## 4. Stück für Stück
**Pompom.** Bonbonplanet mit Bändern wie Zuckerguss, Pompom-Wäldern, einem Riesenbaum und Wirbeln aus Softeis. Ein Ring aus Seifenblasen dreht sich schräg darum.
*Kritik soll prüfen:* Liest man Wiese und Dünen aus 3.000 Studs als zwei Länder? Flimmern die Bänder?

**Glimmer.** Dunkle Kristallwelt mit leuchtenden Rissen, Eiskappe und Vorhang aus Polarlicht. Crystal Hollow hat eine Krone aus Kristallen, Frost Lake einen jadegrünen See.
*Prüfen:* Ist die Nachtseite noch zu erkennen? Leuchten die Risse zu stark?

Beide Planeten haben drei Hüllen: `CloudShell`, `Air_01`, `Air_02`. Der Client kann `CloudShell` beim Eintritt dichter machen. Die Hüllen liegen mindestens
35 Studs auseinander, damit nichts flimmert (bei Radius 420 noch 18). Die Landeplätze liegen in den Richtungen der Tore aus `SpaceZones`.

**Lichttor.** Lichtsäule mit Ring, durch den man von oben hineinfliegt. Gesperrt ist es grauviolett, im Ring hängt ein goldenes Vorhängeschloss.
*Prüfen:* Erkennt man den Unterschied aus 1.000 Studs?

**Monde.** Lumi schläft mit Nachtmütze, Pim und Pam teilen sich einen Schal, Crumb ist ein angebissener Keks. Der Lost Moon ist cremeweiß, neben ihm brennt eine Laterne.
*Prüfen:* Sind die Gesichter aus 500 Studs lesbar?

**Asteroiden.** Acht weiche Kartoffelformen mit echten Kratern: Potato, Bean, Peanut, Donut, Pear, Boomerang, Cheese, Clover. Dazu vier Kleider: schlicht, Kristall, Bonbon, Garten.
Durch den großen Donut passt jede Rakete (Loch 27, breiteste Rakete 21). *Prüfen:* Sehen die Nähte zwischen den Kugeln in Studio weich aus?

**Gärten.** Die Insel hat Teich, Laternenbaum, Pilz und Glockenblume, Wasser tropft ins All. Die drei kleinen Stücke passen auf große Asteroiden.
*Prüfen:* Trägt das Leuchten den Ort, wenn sonst nichts da ist?

**Nebelwolke.** Sieben große weiche Formen, zwei Schleier, acht Funken, in Rosa, Türkis und Violett. Im Test mit 600.000 Blicklinien lagen nie mehr als vier Schichten
hintereinander. Zwei Wolken nicht überlappen lassen. *Prüfen:* Sind die Ränder zu hart?

**Komet.** Der große Bruder des schlafenden Kometen vom Frost Lake, mit Schneemütze. Drei Stränge Schweif, darin laufen Funken nach hinten (`Scroll`).
*Prüfen:* Wirkt er schnell, obwohl er schläft?

**Schwarm-Wirbel.** Zwei Arme aus Lichtfischen kreisen um die Mitte. Farbe nach Art oder Zone, für 90 Studs Radius `scale = 2.2`. *Prüfen:* Verdeckt er das Alien?

**Wurmloch.** Zwei Spiralen drehen gegeneinander um ein dunkles Auge. *Prüfen:* Lädt es ein, oder macht es Angst?

**Kapsel, Splitter.** Goldene Kapsel in einer Blase, vierzackige Sterne aus gekreuzten Eiern. *Prüfen:* Sieht man sie aus 150 Studs?

**Polarlicht.** Welliger Vorhang mit hellem Saum. Für 800 Studs Höhe etwa `scale = 8`. *Prüfen:* Stören die Stufen am oberen Rand?

**Sonnensegler, Spielzeugsonde.** Eine Papierblume, die allein segelt. Eine alte Sonde mit Pflaster, Knick im Flügel und Blume in der Schüssel. *Prüfen:* Lächelt man?

**Papierlaternen, Fotorahmen.** Laternenkette für den Hafen und goldener Rahmen mit Kamera, beides aus dem Weltraum-Konzept. *Prüfen:* Hängen die Laternen sichtbar an etwas?

**Rennstrecke.** Goldener Ring mit Lampen, Startbogen mit drei Ampeln (`Countdown` 3 bis 1), Ziel als kariertes Halbrund. *Prüfen:* Erkennt man den nächsten Ring im Flug?

**Bojen.** Rundes Bild auf einem Schwimmer, von beiden Seiten lesbar, ohne Text: Planet, Nebel, Asteroid, Komet, Kristall, Polarlicht, Tiefe, Station, Wal, Rennen, Verkauf.
*Prüfen:* Versteht ein Kind jedes Bild?

**Sternwal.** Breites Lächeln, große Augen, Leuchtlinien am Bauch. Auf dem Rücken fahren fünf winzige Freunde in einem Garten mit. Flossen und Schwanz sind eigene Modelle mit `Sway`.
*Prüfen:* Reißt der Schwanz am Gelenk auf, wenn er schwingt?

**Kulisse.** Flache leuchtende Farben, damit sie wie gemalt aussieht. „Mama“ ist der Ringplanet vom Himmel über Pompom. *Prüfen:* Lenkt sie von echten Zielen ab?

**Himmel (Wunsch, kein Bild erstellt).** Blauviolett statt schwarz, unten etwas heller, ein breites weiches Band in Pflaume und Türkis. Wenige große Sterne, keine harten Punkte,
denn helle Punkte sind hier Splitter. Weicher Nebel gehört in dieses Bild, nicht in Teile.

## 5. Pip Station
Eine runde Halle unter Glas, sechs Stege wie Sternstrahlen, darunter ein drehender Ring mit kleinen Gärten. Oben schaut Pips Kopf heraus, er ist das Wahrzeichen.

| Marker | Wo | Wofür |
|---|---|---|
| `DockPoint_1` bis `DockPoint_6` | Mitte der Landefelder, 97 Studs außen | Tag `LandingPad`. Attribut `PadId` = `station_1` bis `station_6` ist gesetzt, `SiteId` fehlt noch |
| `PlazaSpawn` | in der Halle | Ankunft zu Fuß |
| `KioskSpot`, `BoardSpot` | auf dem roten Teppich, vor der Auftragstafel | Kiosk und Aufträge |
| `HarbourVolume` | Würfel, 420 breit | Zone Hafen |
| `RescueVolume` | Scheibe 110 unter dem Boden | wer herunterfällt, kommt zurück auf die Plaza |

- Türen 13 breit, 11 hoch. Stege 12 breit mit unsichtbaren Wänden. **Die Landefelder sind am Rand offen**, deshalb ist `RescueVolume` nötig.
- Bänke sind nur Form, noch keine Sitze. Der Ring dreht mit 3 Grad je Sekunde und berührt weder Stege noch Felder.
- *Prüfen:* Erkennt man Pip aus 1.500 Studs? Fühlt sich die Halle bewohnt an, bevor Bewohner da sind?

## 6. Selbstkritik: die drei schwächsten Stücke
1. **Nebelwolke.** Kugeln haben harte Ränder. Aus der Ferne sieht man sich schneidende Kreise statt Watte. Teile können das nicht besser. Abhilfe: Nebel in den Himmel malen,
   die Teile nur nah am Spieler nutzen, dazu weiche Partikel.
2. **Polarlicht.** Der Vorhang besteht aus geraden Platten. Oben sieht man Stufen, an den Stößen helle Streifen. Mit Beams wäre er weicher, dafür fehlt eine Textur.
3. **Asteroiden.** Donut und Clover sind Kugelhaufen mit sichtbaren Nähten, aus der Nähe wirken sie wie Trauben. Ein echtes Mesh wäre besser. Schlichte Brocken brauchen immer einen verzierten als Nachbarn.

## 7. Tonmodell-Test (alles in einer Farbe)
Einfarbig gerendert und angesehen sind die Stücke mit *. Die übrigen Zeilen beurteilen die Form aus den farbigen Bildern.

| Stück | Umriss | Urteil |
|---|---|---|
| Little Hopper* | Hase mit Kuppel | klar |
| Dune Skipper* | breites Boot mit Stapel am Heck | klar, Segel könnte auch ein Schwanz sein |
| Star Jumper* | Flieger mit Fühlern | klar von oben, von vorn schmaler als gedacht |
| Aurora Express* | Zug im Ring | der stärkste der vier |
| Pompom* | Kugel mit Bäumchen am Rand und Blasenring | klar |
| Glimmer* | Kugel mit Zacken und Vorhang | gut, Zacken nur an wenigen Stellen |
| Lichttor | Stab mit Ring | klar, gesperrt erst durch das Schloss |
| Lumi* | Schlafmütze | sofort |
| Pim und Pam, Crumb, Lost Moon | zwei Kugeln, Kugel mit Biss, Kugel mit Lampe | Biss nur von einer Seite sichtbar |
| Pip Station* | Kreisel mit Roboterkopf | sofort |
| Asteroiden | acht verschiedene Klumpen | Potato und Bean ähneln sich |
| Garteninsel* | schwebende Insel mit Baum | sofort |
| Nebelwolke* | Kreise | schwach |
| Komet* | Kugel mit Fahne | gut, Gesicht fehlt im Umriss |
| Schwarm, Wurmloch* | Spirale, Blütenkranz | Wurmloch braucht Drehung und Farbe |
| Kapsel, Splitter | Ei in Blase, vier Zacken | klar |
| Polarlicht | Band | nur mit Farbe |
| Sonnensegler* | vierblättrige Blume | sofort |
| Spielzeugsonde* | Dose mit Blume und krummem Flügel | sofort |
| Laternen, Fotorahmen | Kette, Rahmen | klar |
| Rennring, Start, Ziel | Ring, zwei Tore | Start und Ziel brauchen Farbe |
| Bojen* | Lupe mit Flügeln | alle gleich, das Bild macht den Unterschied |
| Sternwal* | Wal mit Garten | sofort |
| Kulisse | Ringplanet, Spirale, Doppelkugel | Ember und Mint sind einfache Kugeln |

## 8. Beim ersten Bau in Studio prüfen
1. CSG: Kristall, Kuppel, Schale, Kekse und acht Felsen. Steht in der Ausgabe „built from plain parts“, ist eine Form ausgefallen.
2. `Model:ScaleTo` bei den Planeten mit Radius 420, auch bei den eiförmigen Teilen.
3. Rakete: hebt sie sauber ab, sitzt der Kopf in der Kuppel (ausgelegt auf 1,5 Studs Sitzversatz aus `Config/Flight`)?
4. Bild je Reihe aus `preview`, dazu Dreiecke und Zeit je Bild, besonders Station und beide Planeten zusammen.
