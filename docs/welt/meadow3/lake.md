# Sugar Lake (Osten): Modellbaukasten

Code: `world/meadow3/lake/`. `init.luau` gibt alle Bauer in einer Tabelle zurück. `preview(parent, origin?)` stellt alles beschriftet in Reihen auf (Ordner `LakeGallery`, 1.739 Teile).
Farben kommen aus `Plan.COLORS`. Dazu vier Akzente: `lamp` (warmes Licht), `peach` (Planken), `foam` (Schaum), `glow` (Licht unter Wasser).

## Stand der Prüfung
- **Nichts davon lief bisher in Studio.** Kein Playtest, kein echtes CSG, keine Leistungsmessung.
- Der Code lief in einem kleinen Luau-Nachbau außerhalb des Repos, mit nachgemachten Roblox-Teilen. Er ersetzt keinen Typ-Check von Luau (`--!strict` ist ungeprüft).
- Damit geprüft: läuft ohne Fehler, Teilezahlen, alles verankert, kein Teil dünner als 0,2, gedrehter und verschobener Aufbau ergibt dasselbe Bild, Ersatzform ohne CSG baut auch.
- Laufwege abgetastet (Boden, Stufenhöhe, 5 Studs Kopffreiheit): Steg bis Galerie, Hüttenplatz, Plankenweg, Grotte, Eingang, Tunnel, Bogen, Nische. Höchste Stufe am Leuchtturm: 1,0.
- Bilder für die Kritik kamen aus einem einfachen Strahlenzeichner. Licht und Farbe sehen in Roblox anders aus. Partikel und Beams waren darin nicht zu sehen.

## Aufruf
`Lake.<Modul>.<Bauer>(parent, at, opts)`. `at` ist die Mitte des Fußes, vorn ist −Z. Bei Wasserstücken liegt `at` auf der Wasseroberfläche.
`opts`: `seed` oder `rng`, dazu je Stück `size`, `height`, `width`, `depth` (wie tief Fels und Stelzen unter `at` weitergehen), `variant`, `scale` (nur Requisiten).
Ketten nehmen Weltpunkte: `Boardwalk.path`, `Grotto.tunnel`, `Water.steppingStones`, `Water.shoreFoam`.
Jedes Modell trägt das Attribut `PartCount`. Begehbare Böden haben den Tag `SP_Ground`.

## Übersicht

| Stück | Bauer | Größe (Studs) | Teile |
|---|---|---|---|
| Helter-Skelter-Leuchtturm | `Lighthouse.build` | 86 hoch, Fels Ø 34, mit Haus und Steg rund 60 × 75 | 435 |
| Felsnadel 20, 35, 50 | `SeaStacks.stack` | Ø 13, 17, 22 | 42, 57, 91 |
| Felsbogen | `SeaStacks.arch` | 42 breit, 33 hoch, Öffnung 20 × 21 | 77 |
| Plankenweg | `Boardwalk.path` | frei, Bohle alle 3 Studs | 79 auf 38 Studs |
| Plattform, Hütte, Wassertreppe | `platform`, `hut`, `stairs` | Ø 20, Ø 17, 7 breit | 34, 43, 17 |
| Steg-Ensemble | `Boardwalk.build` | rund 25 × 70 | 156 |
| Grottenraum | `Grotto.room` | Ø 34, 17 hoch | 103 (ohne CSG 166) |
| Grotteneingang | `Grotto.entrance` | Muschel 21 breit, 12 tief | 38 |
| Blasentunnel | `Grotto.tunnel` | innen 12 breit | 39 auf 50 Studs |
| Wasserfall | `Water.waterfall` | Standard 20 × 30 | 97 |
| Abfluss ins Wolkenmeer | `Water.outflow` | Standard 24 × 44 | 71 |
| Seefläche | `Water.surface` | frei, höchstens 2048 | 10 bei 60 × 40, höchstens 70 |
| Uferschaum, Ring, Trittsteine | `shoreFoam`, `ripple`, `foamRing`, `steppingStones` | frei | rund 1 je 3 Studs, 1, 6 bis 18, 2 bis 4 je Stein |

## Die großen Stücke

### Leuchtturm (Wahrzeichen)
- **Idee:** Der Zuckerstreifen des Turms ist der Weg nach oben, wie bei einer Kirmesrutsche. Oben löst er sich vom Turm und landet seitlich auf der Galerie.
- **Optionen:** `seed`, `depth` (Standard 10).
- **Ansatzpunkte:** `SpotDisc` (flache Scheibe Ø 14 am Stegende), `BoatMooring`, `RestLedge1`, `RestLedge2`, `KeeperDoor`, `GalleryView`, `LampCenter`, `BeamRotor` (Modell mit `Spin`), `Lens` (Neon).
- **Platz:** Mitte des Wahrzeichen-Platzes im See, Steg (−Z) zum Dorf drehen. 46 Studs freies Wasser nach vorn, 40 nach rechts.
- **Kritiker schaut auf:** Übergang vom Band zur Galerie, Ruhe der Felsbänder, ob der Streifen aus 200 Studs lesbar ist.

### Felsnadeln und Bogen
- **Idee:** Weiche Felsbänder wie gestapelte Macarons, schmale Taille, breite Schulter, grüne Kappe. Simse winden sich als Sprungweg nach oben.
- **Optionen:** `size` 20, 35 oder 50, `seed`, `depth`.
- **Ansatzpunkte:** `TopView`, `ShardNook` (nur 50, Nische unter Sims 7, man lässt sich von Sims 6 fallen), `ArchTop`, `ArchPass`.
- **Platz:** 60 bis 110 Studs vom Leuchtturm, nie direkt dahinter. Drei Größen als Gruppe. Der Bogen steht über einem Weg oder einer Bootsrinne.
- **Kritiker schaut auf:** Lücken zwischen den Simsen (rund 3 Studs, 5,3 hoch), Kollision im Bogen. Nur der Bogen nutzt `PreciseConvexDecomposition`.

### Plankenweg
- **Idee:** Ein krummer Weg auf Stelzen, der jeder Linie folgt. Hütte, Plattform und Treppe hängen daran.
- **Optionen:** `points`, `width`, `rng`, dazu `depth`, `rail` (`both`, `left`, `right`, `none`), `lanterns`. Ab 35° warnt der Bauer.
- **Ansatzpunkte:** `PathStart`, `PathEnd`, `SpotDisc`, `CastPoint`, `Keeper`.
- **Platz:** vom Weststrand um die Nadeln herum, 40 bis 80 Studs vor dem Leuchtturm.
- **Kritiker schaut auf:** Fugen in engen Kurven, Anschluss an die Plattform.

### Grotte, Eingang, Tunnel
- **Idee:** Eine Riesenmuschel am Ufer führt über Stufen in einen Glastunnel auf dem Seegrund. Er endet in einem runden Raum mit Blasenfenstern und Schatznische.
- **Optionen:** `seed`, beim Eingang `height` (Tiefe, Standard 12).
- **Ansatzpunkte:** `EntranceTop`, `EntranceFoot`, `TunnelStart`, `TunnelEnd`, `DoorOutside`, `AirDoor`, `RoomCenter`, `TreasureNook`.
- **Platz:** Eingang am Ufer auf Land, der Weg geht nach +Z hinein. Das Gelände braucht dort ein Loch von 13 × 24. Über dem Raum müssen 18 Studs Wasser oder Fels liegen.
- **Kritiker schaut auf:** Licht im Raum, Sicht durch die Fenster, Kamera in der Kuppel.

### Wasser
- **Idee:** Kein Wasser aus Platten. Runde Stränge rollen über die Kante, brechen auf drei Stufen, werfen Schaum auf und fallen breiter weiter.
- **Optionen:** `height`, `width`, `seed`.
- **Ansatzpunkte:** `SprayFoot`, `SprayLip`, `BehindTheFall`, `SpillView`.
- **Platz:** Fall an der Kraterwand, +Z zeigt in den Fels. Abfluss am Ostrand, −Z zeigt ins Wolkenmeer.
- **Wichtig:** Schichten sind `SmoothPlastic` mit Transparenz. `Glass` versteckt andere durchsichtige Teile dahinter. Deshalb verschwindet die Seefläche hinter Blasen und Tunnelglas.
- Keine Textur-IDs. Partikel zeigen das Standardbild von Roblox, Beams sind reine Verläufe.
- **Kritiker schaut auf:** obere Kante der Stränge, Schaum am Fuß, Nähte im Abfluss.

## Requisiten (`Props`, 12 Familien, 39 Varianten)

| Familie | Varianten | Teile |
|---|---|---|
| `boat` | Ruderboot, Blasen-Tretboot, Floß | 11, 11, 11 |
| `buoy` | Ball, Glockenturm, Flagge | 3, 8, 5 |
| `shell` | Fächer, Schnecke, Kegel, Muschel mit Perle | 6, 8, 6, 7 |
| `sugarCoral` | Geweih, Kandis, Hirn, Fächer | 9, 9, 8, 7 |
| `reeds` | Rohrkolben, Halme, Bogen | 10, 7, 9 |
| `lilyPad` | Paar, mit Blüte, mit Knospe, Riesenblatt (begehbar) | 2, 8, 5, 13 |
| `cargo` | Kisten, Netz voller Blasen, Fass mit Tau | 9, 7, 7 |
| `beach` | Schirm, Handtuch, Liegestuhl | 13, 7, 9 |
| `sandcastle` | Burg, Torte, Eimer | 14, 10, 5 |
| `driftwood` | Stamm, Äste, Wurzelbogen | 5, 3, 9 |
| `pebbles` | Türmchen, Streu, Nest | 5, 6, 11 |
| `lifeRing` | schwimmend, am Pfosten, Stapel | 8, 11, 11 |

**Bodendecker (`Cover`):** 9 Arten mit 1 bis 3 Teilen. Mischungen: `SAND`, `LAWN`, `EDGE`.
`Cover.scatter(parent, { center, rx, rz }, density, rng, heightAt, mix)`: `density` zählt je 20 × 20 Studs. `heightAt(x, z)` gibt Höhe und Normale zurück, `nil` heißt: hier wächst nichts.

## Bewegung
Die Attribute sind nur Haken, noch bewegt sich nichts: `Spin` (Grad je Sekunde), `Sway` (Grad), `Bob` (Studs), `Scroll` (Studs je Sekunde nach unten, mit `ScrollSpan` und `ScrollTop`), `Pulse` (Sekunden), `Delay`, `Blink`.
Alle diese Dinge tragen `SP_Moving`. **Das Messskript zählt sie dann schon als bewegt, obwohl sie stehen.** Bis der Controller da ist, `Lake.Util.countMotion = false` setzen.

## Selbstkritik: die drei schwächsten Stücke
1. **Wasserfall:** Am oberen Rand sehen die Stränge noch wie Orgelpfeifen aus. Ohne Bewegung und Gischt wirkt er wie Zuckerguss.
2. **Grottenraum von außen:** Er bleibt eine Kugel mit Beulen. Er braucht Fels oder Sand, der ihn halb zudeckt.
3. **Felsnadeln:** Die drei Größen sind sich ähnlich, die Bänder wirken gestapelt. In der Gruppe drehen und verschieden tief setzen.

Weitere Risiken: Roblox gibt eiförmigen Teilen mit Kollision einen Kasten als Kollision. Das betrifft Findlinge am Bogen, Eckfelsen am Abfluss und Bootsschwimmer. Der große Turm braucht viele Einzelteile, die Dreiecke sind nicht gemessen.

## Tonmodell-Test (eine Farbe)
Gerendert wurden Leuchtturm, Nadel 50, Bogen, Fall, Eingang und Steg-Ensemble. Der Rest ist aus den Farbbildern beurteilt.
- **Leuchtturm:** sofort lesbar. Dicker Fuß, schlanker Turm, gedrehtes Band, Zwiebeldach, kleines Haus als Gegengewicht.
- **Nadel 50:** Kelch mit Baum obenauf. Nadel 35 und 20 sind kürzere Kelche.
- **Bogen:** klares Tor mit dicken Beinen und Wulst als Dach.
- **Steg-Ensemble:** runde Hütte und runde Bühne lesen sich gut, der Weg dazwischen bleibt dünn.
- **Eingang:** aufgeklappter Fächer, eindeutig eine Muschel.
- **Fall:** ohne Farbe schwach, senkrechte Säulen zwischen zwei Felstürmen. Er lebt von Farbe, Schaum und Bewegung.
- **Grottenraum:** Halbkugel mit Bullaugen. **Tunnel:** Reihe von Reifen.
- **Abfluss:** Vorhang über einer Wolkenbank.
- **Requisiten:** am besten Tretboot, Schirm, Torte, offene Muschel. Am schwächsten Kieselstreu und Kegelschnecke.
