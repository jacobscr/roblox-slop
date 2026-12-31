# Pompom Forest: Modellbaukasten

Code: `world/meadow3/forest/`. `init.luau` gibt alle Bauer in einer Tabelle zurück. `preview(parent, origin)` stellt alles beschriftet in Reihen auf.
Farben kommen aus `Plan.COLORS`. Dazu vier Akzente: `GLOW_ROSE`, `GLOW_MINT`, `LANTERN`, `DEEP_BARK`.

**Stand der Prüfung:** Nichts davon lief bisher in Studio. Ein selbst geschriebener Luau-Nachbau außerhalb des Repos hat alle Bauer ausgeführt, die Teile gezählt, die Laufwege abgetastet und einfache Bilder gerendert. Alle Teilezahlen hier stammen aus diesem Lauf. Echtes CSG, Kollision, Licht und Leistung sind ungeprüft.

## Regeln zum Einsetzen
- Aufruf: `build(parent, at, opts)`. Vorne ist -Z. Der Drehpunkt liegt am Boden in der Mitte.
- **Ausnahmen beim Drehpunkt:** Ranken und das hängende Pal-Nest hängen am Haken. Decks, Häuser und Ausguck sitzen auf ihrer Lauffläche. Beim hohlen Stamm ist es der Gehboden innen.
- **Aufruf mit Punkten:** `ropeBridge`, `ravineBridge`, `rootTunnel`, `lanternString` und `lift` nehmen Weltpunkte.
- Gleicher `seed` ergibt das gleiche Modell.
- **Bewegung:** Die Attribute `Sway`, `Bob` und `Spin` sind gesetzt, wo sich etwas bewegen soll. `Spin` nutzt bisher kein Teil. Das Tag `SP_Moving` steht nur als Vorschlag im Attribut `MoveTag`. Grund: `tools/playtest/liveliness.luau` zählt dieses Tag als echte Bewegung. Solange kein Skript die Teile bewegt, wäre die Messung falsch.
- **Laden:** `tools/build_world.py` kennt bisher nur flache Module. Es muss den Ordner `meadow3/forest` mit Untermodulen anlegen. `init.luau` ist das ModuleScript `forest`, die anderen Dateien sind seine Kinder. `Kit` und `MeadowPlan` liegen zwei Ordner höher.

## Zuerst klären: Platz im Gelände
| Platz in `Meadow3Plan` | Vorgabe | Passt dazu |
|---|---|---|
| `PompomTitan` | Radius 13, Höhe 104 | `giantTree` mit `height = 104, trunk = 17`. Die Wurzeln reichen bis Radius 22. Am Hang `sink` erhöhen. |
| `CanopyVillage` | Radius 6, Höhe 72, vier kleine Decks | **Passt nicht.** Das Dorf braucht am Boden Radius 73 und in der Höhe Radius 85. Es ist 120 hoch. |
| `RopeCrossing`, `NorthRopeBridge`, `CanopyCrossing` | Brückenpunkte | `ropeBridge` und `anchorTower` |
| `HollowStump` | Radius 12, Höhe 22 | Kein eigenes Stück in diesem Baukasten. `Big.stump` bleibt. |

Vorschlag: Das Dorf bekommt einen eigenen Platz mit freiem Radius von etwa 75. Sonst baut man aus `giantTree`, `deck` und `ropeBridge` eine kleine Fassung auf `Plan.DECKS`.

---

## 1. Wahrzeichen

### Canopy Village (`canopyVillage`)
- **Idee:** Drei Riesenbäume tragen ein Dorf auf drei Ebenen. Man läuft im Kreis nach oben und schaut am Ende vom Ausguck über das ganze Land.
- **Größe:** 120 hoch, Stämme etwa 60 bis 72 auseinander. Decks auf 30, 55 und 80, Ausguck auf 90.
- **Teile:** 880. Fernfassung (`far = true`): 29.
- **Optionen:** `heightAt` (Boden unter den Bäumen, der Treppe und dem Lift), `seed`, `palettes` für A, B, C, `far`.
- **Anschlüsse:** `LiftBase`, `LiftTop`, `ZipAnchor`. Decks heißen `DeckA30` bis `DeckB80`.
- **Weg:** Treppe A auf 30, Brücke zu B, Brücke zu C, Treppe C auf 55, Brücke zu A, Treppe A auf 80, Brücke zu B, Steg zum Ausguck.
- **Hang:** Die erste Treppe gleicht bis zu 9 Studs Höhenunterschied aus. Mehr geht nicht.
- **Platz:** Hauptplatz des Waldes. Die Vorderseite zeigt zum Weg aus dem Dorf.
- **Für die Kritik:** Hält der Umriss von weitem? Verdecken die Wolkenkronen die Decks? Ist die Kamera auf Ebene 80 unter der Krone noch angenehm?

| Baustein | Teile | Größe | Hinweise |
|---|---|---|---|
| `giantTree` | 91 (fern 5) | 100 bis 120 hoch, Krone etwa 62 breit | `boughs`, `clear` (keine Wurzeln vor der Treppe), `sink`, `knotYaw` |
| `deck` | 35 bis 42 | Radius 14 bis 16 | `gaps` für Durchgänge, `hatch` für eine Treppe von unten |
| `ropeBridge` | 20 bis 41 | frei | Durchhang höchstens 17 % der Länge |
| `spiralStair` | 31 bis 36 | 31 Grad steil | `trunkAt` gibt die Mitte des Stamms auf jeder Höhe |
| `treehouse` | 14 zu, 19 offen | 11 oder 17 breit | `open = true` hat einen Raum mit Bett und Lampe |
| `crowsNest` | 28 | 17 breit | Fernrohr, Fahne, Fluff am Rand |
| `lift`, `zipPost`, `lanternString` | 9, 4, 7 bis 11 | | goldene Teile sind benutzbar |

---

## 2. Mittlere Schauplätze

### Root Tunnel (`rootArch`, `rootGateway`, `rootTunnel`)
- **Idee:** Dicke Wurzeln wölben sich aus dem Boden und werden zu Toren. Mehrere hintereinander ergeben einen geflochtenen Gang mit leuchtenden Knospen.
- **Größe:** Bogen etwa 22 breit und 15 hoch, Durchgang knapp 10 breit. Tor 24 breit und 21 hoch.
- **Teile:** Bogen 29, Tor 40, Tunnel mit 40 Studs 133. Für längere Gänge mehrere Tunnel bauen.
- **Optionen:** `span`, `height`, `thickness`, `twist`, `buds`, `moss`, `segments`, `strand`, `toes`. Beim Tunnel auch `dense`.
- **Anschlüsse:** `GateLamp` am Tor. Knospen heißen `..._Bud_1`.
- **Platz:** Tor am Waldeingang, 40 bis 60 Studs vor dem Dorf. Tunnel vom Dorf hinunter zur Schlucht.
- **Für die Kritik:** Sieht der Bogen gewachsen aus oder wie ein Rohr?

### Ravine Bridge (`ravineBridge`, `anchorTower`, `hollowLog`)
- **Idee:** Eine lange Hängebrücke schwankt zwischen zwei Pompom-Toren. Daneben liegt ein hohler Baum, durch den man hindurchläuft.
- **Größe:** Brücke 70 lang, Tore 17 hoch. Stamm 40 lang, 15 dick, innen 8,4 breit begehbar.
- **Teile:** Brücke 89, ein Tor 14, Stamm 17. Ohne CSG hat der Stamm 28.
- **Optionen:** `sag`, `cap`, `width`. Beim Stamm `scale` und `bark`.
- **Anschlüsse:** `Threshold` am Tor, `Floor` im Stamm.
- **Kollision:** Nur der hohle Stamm nutzt `PreciseConvexDecomposition`, weil man innen und oben läuft.
- **Platz:** Brücke über die breiteste Stelle der Schlucht. Stamm eine Ebene tiefer, dann liegen zwei Wege übereinander.
- **Für die Kritik:** Bleibt man am Übergang vom Rand zur Brücke hängen? Kommt genug Licht in den Stamm?

### Glow Mushroom Cave (`glowCave` und Einzelteile)
- **Idee:** Unter dem Wald leuchten Pilze und Harztropfen in Rosa und Mint. In der Mitte liegt eine helle Scheibe für die Fangstelle, dahinter ein Teich.
- **Größe:** gedacht für eine Höhle mit Radius 26 und Decke auf 22.
- **Teile:** 156 komplett. Pilzgruppe 24, Harzkristalle 8, Ranken 16, Teichrand 9, Fangscheibe 3, Eingang 50.
- **Optionen:** `radius`, `ceiling`, `seed`, `entrance`. Bei Gruppen `cool` (Mint statt Rosa), `scale`, `count`.
- **Anschlüsse:** `SpotDisc` (14 Studs), `Water`, `Holder` an der Decke.
- **Platz:** Höhle `GlowCave` unter dem Wald. Der Eingang liegt bei -Z.
- **Für die Kritik:** Lenkt das Leuchten von der Fangstelle ab? Ist der Weg vom Eingang frei?

---

## 3. Pflanzen und Dinge
Jede Familie hat drei Varianten (`variant = 1 bis 3`). Alle nehmen `scale`, `seed` und `rng`.

| Familie | Idee | Größe | Teile | Platz | Für die Kritik |
|---|---|---|---|---|---|
| `tree` round | Breiter Pompom, der ruhige Grundbaum. Er füllt die Fläche. | 17 bis 21 hoch | 10 bis 11, fern 3 | überall | zu viele gleiche nebeneinander? |
| `tree` tall | Gestapelte Pompoms wie ein Eisbecher. Gibt dem Wald Zacken. | 25 bis 31 hoch | 9 bis 10, fern 4 | hinten, am Hang | Schneemann-Eindruck? |
| `tree` twin | Gabelstamm mit großer und kleiner Krone. Rahmt Wege ein. | 20 bis 24 hoch | 10, fern 5 | Wegbiegungen | Lücke zwischen den Kronen lesbar? |
| `tree` weeping | Flacher Schirm mit weichen Quasten. Sie sollen später schwingen. | 18 bis 22 hoch | 14, fern 4 | Schlucht, Teich | hängen die Quasten an der Krone? |
| `sapling` | Junger Baum, noch wackelig. Zeigt, dass der Wald wächst. | 4 bis 7 hoch | 3 bis 4, fern 2 | Lichtungen | |
| `bush` | Weiches Kissen in Petrol, eine Variante blüht. | 5 bis 8 breit | 4 bis 6 | an Stämmen | hebt er sich vom Rasen ab? |
| `fern` | Wedel aus einem Herz, eine Variante mit Kringeln. | 6 bis 8 breit | 7 bis 9 | Schatten, Höhle | |
| `vine` | Ranke mit Blättern, Blüten oder Leuchtknospe. | Länge frei | 5 bis 8 bei Länge 10 | Äste, Decks, Felskanten | |
| `giantLeaf` | Riesenblatt zum Draufspringen. Als Treppe setzbar. | 13 bis 19 lang | 6 bis 8 | vor Kanten | Kreisform zu deutlich? |
| `toadstool` | Fliegenpilz, Variante 3 ist ein Riese. | 4 bis 9 hoch | 6 bis 8 | Wegrand | |
| `berryShrub` | Strauch mit dicken Beeren. | 5 breit | 8 bis 10 | Wegrand | |
| `log` | Liegender Stamm, Variante 1 schläft. | 9 bis 14 lang | 8 bis 10 | quer am Weg | Gesicht zur Wegseite drehen (-X) |
| `stump` | Baumstumpf, Variante 1 schaut dich an. | 5 bis 7 breit | 10 bis 14 | Lichtungen | |
| `mossStone` | Fliederstein mit Mooskappe. | 4 bis 9 breit | 3 bis 5 | Hang, Bach | |
| `palNest` | Rundes Nisthaus für kleine Pals. | Haus 3,6 breit | 7 bis 10 | Wege, Äste | |
| `swing` | Schaukel zwischen Pompom-Pfosten. Der Sitz ist ein eigenes Modell. | 11 hoch | 8 bis 9 | Aussicht | |
| `hammock` | Gestreifte Hängematte. | 15 lang | 9 bis 11 | bei Häusern | |

**Waldboden** (`tuft`, `clover`, `fluff`, `twig`, `mushroom`): 1 bis 3 Teile je Stück.
`scatter(parent, area, density, rng, heightAt, opts)` verteilt sie auf einem gewackelten Raster. `density` zählt Stücke je 20 x 20 Studs. `heightAt(x, z)` gibt die Bodenhöhe oder `nil`. `opts.free` hält Wege frei. Ab 50 Grad Steigung steht nichts.

---

## 4. Leistung
- **Das Dorf ist zu schwer.** Mit den Schätzwerten aus `Kit.stats` kommt es auf rund 200.000 Dreiecke. Davon sind etwa 135.000 Kugeln und Eier. Das Waldviertel hat laut altem Plan 170.000 insgesamt, `optik-und-ki-optik.md` nennt 30.000 für ein Wahrzeichen.
- Vor dem Einbau in Studio messen, was eine Kugel wirklich kostet. Danach entscheiden: Fernfassung zeigen oder Kronen zu je einem Netz zusammenfassen.
- Ein naher Baum kostet geschätzt 3.700 bis 4.400 Dreiecke. Die Obergrenze in `optik-und-ki-optik.md` ist 3.000. Ein ferner kostet 1.100 bis 1.600. Empfehlung: ab etwa 120 Studs nur `far = true`.
- Den Wechsel zwischen naher und ferner Fassung schaltet noch niemand um.

## 5. Selbstkritik: die drei schwächsten Stücke
1. **Wurzelbogen und Tunnel.** Die Bögen sind aus geraden Röhren mit Kugeln in den Knicken. Aus der Nähe sieht man das. Ein gebogenes Netz wäre schöner. Der Tunnel ist zudem eher ein Gerippe als ein geschlossener Gang.
2. **Stämme der Riesenbäume.** Die Verjüngung entsteht aus acht Zylindern. Unten sieht man zwei Stufen wie bei einem Teleskop. Rindenfalten verdecken nur einen Teil.
3. **Riesenblätter.** Sie bestehen aus runden Scheiben, damit man sicher darauf steht. Dadurch wirken sie wie Seerosen und nicht wie spitze Waldblätter.

Weitere bekannte Punkte: Die Luken in den Decks haben innen kein Geländer. Man fällt dort nur auf die Treppe. Die Bretter der Hängebrücken haben gewollte Spalten von etwa 0,35 Studs.

## 6. Tonmodell-Test (alles in einer Farbe)
Dorf und mittlere Bäume wurden wirklich einfarbig gerendert. Die übrigen Zeilen sind aus den farbigen Bildern abgeleitet.

| Stück | Umriss in einer Farbe |
|---|---|
| Canopy Village | Drei dicke Säulen unter einem breiten Wolkendach. Links ragt der Ausguck an einem schrägen Ast heraus. Klar erkennbar. |
| Riesenbaum | Flache Wolke auf breitem Fuß, dazu seitliche Wolken. Klar. |
| Bäume | Kugelbusch, Stapel, Gabel und Schirm sind sofort zu trennen. |
| Treehouse | Pilz mit gewelltem Dachrand und runder Tür. Klar. |
| Wurzelbogen | Hufeisen mit dicken Füßen. Lesbar, etwas technisch. |
| Wurzeltunnel | Buckliges Gerippe. Von außen unruhig. |
| Hängebrücke | Zwei Gabeln mit Bommeln, dazwischen ein flacher Bogen. Klar. |
| Hohler Stamm | Dickes Rohr mit Fenstern und Bommel. Klar. |
| Leuchthöhle | Pilzgruppen mit einem großen Pilz in der Mitte. Ohne Farbe fehlt der Zauber. |
| Büsche, Beeren, Steine | Niedrige Hügel. Untereinander schwer zu trennen, sie leben von der Farbe. |
| Farn, Ranke | Stern aus Blättern, Schnur mit Blättern. Klar. |
| Riesenblatt | Schwebende Kleeblattscheibe. Schwach. |
| Pilz, Stumpf, Baumstamm | Klar, das Gesicht bleibt als Relief sichtbar. |
| Pal-Nest, Schaukel, Hängematte | Klar, vor allem durch die Bommeln und die leeren Zwischenräume. |
