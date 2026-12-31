# Mushroom Hill: Modelle

Stand 31.12.2026. Code: `world/meadow3/hill/`. Alles ist aus Teilen und CSG gebaut, ohne fremde Meshes, Bilder oder Texte.

**Nicht in Studio geprüft.** Der Code lief in einem nachgebauten Mini-Luau mit nachgebauten Teilen und CSG.
Von dort stammen die Teilezahlen und Kontrollbilder. Nicht geprüft sind: echtes CSG, Kollision, Licht, Glas, Strict-Typen, Leistung und Spielzeug im Spiel.

## So benutzt man es
```lua
local Hill = require(world.meadow3.hill)
Hill.builders.king(parent, CFrame.new(x, y, z), { seed = 1 })
Hill.preview(workspace) -- Galerie mit Namen und Teilezahl, nur für Bilder
```
- Aufruf: `(parent, at, options)`. `at` ist ein Welt-Frame am Boden, vorn ist -Z. Zurück kommt ein verankertes Model, Pivot unten in der Mitte.
- Inseln und Trittsporen haben den Pivot oben auf der Lauffläche. Regale haben ihn am Fels, auf Höhe der Lauffläche.
- Zwischen zwei Punkten: `shelfStair(parent, from, to, seed, options)`, `sporeChain(parent, from, to, seed)`, `bridge(parent, from, to, options)`, `fence(parent, points, options)`.
- Gleicher `seed`, gleiches Ergebnis.
- **Einbau:** `tools/build_world.py` lädt bisher nur flache Dateien. Der Ordner `meadow3/hill` muss als ModuleScript mit Kindern ankommen, `Kit` und `MeadowPlan` zwei Ebenen darüber.
- Laufflächen tragen `SP_Ground`. Wer mit `Kit.ground` darauf streuen will, ruft zusätzlich `Kit.markGround(context, part)` auf.

## Wahrzeichen: King Mushroom (`king`), 441 Teile
**Idee:** Ein riesiger Pilz mit Glockenhut und Kissenrand, in dem man nach oben läuft. Die Halskrause ist der Balkon, ein Ast trägt den Start der Rutsche.

| Maß | Wert |
|---|---|
| Höhe | 72 bis zur Hutkuppe, 80 mit Krone |
| Breite | Hut 69, Stiel 22, Fuß 34, mit Rutschendeck bis 54 neben der Mitte |
| Rampe innen | 2,25 Runden, 21 Grad in der Mitte, 33 Grad an der Innenkante, y 39 oben |
| Tür | 7 breit, 8,6 hoch |

- **Optionen:** `seed`, `tone` (Hutfarbe), `deck` (Richtung des Rutschendecks in Grad, 0 = vorn, 90 = -X, Standard 75), `lights`, `bounce`.
- **Ansatzpunkte:** `SlideStart` (golden, vorn zeigt nach außen), `DoorSpot`, `BalconySpot`, `BrimSpot`, `Lookout`, `TelescopeSpot`, `Deck`, `HatBounce`.
- **Standort:** genau auf dem Gipfel. Ebene Fläche mit Radius 25 vorsehen, Tür zum Ende des Spiralwegs, `deck` zum Dorf.
- **Weg nach oben:** Tür, Rampe, Balkon, Brücke, Deck, Hüpfkappe, Hut, Fernrohr. Die Hüpfkappe ist ein `LaunchFlower` wie in `Big`.
- **Kollision:** Der hohle Stiel ist ein CSG-Teil nur fürs Auge. Laufen und Anstoßen regeln 30 unsichtbare Blöcke, darum ist keine `PreciseConvexDecomposition` nötig.
- **Wenn CSG scheitert:** 508 Teile, dann über dem Budget von 450. Die Blöcke werden zur sichtbaren Wand, die Fenster bleiben Zierde.
- **Kritiker:** Wirkt der Hut weich oder wie eine Untertasse? Ist der Ast ein Teil des Pilzes? Ist es innen hell genug?

## Mittlere Schauplätze

### Cap Stair (`shelfStair`, `shelf`)
**Idee:** Baumpilze wachsen als Stufen aus der Klippe. Goldene Ränder zeigen, wo man hüpft.
- **Regal:** Radius 3,2 / 4,5 / 6,5 / 9 (`S`, `M`, `L`, `XL`), 6 bis 9 Teile, `bare` 4 bis 6.
- **Treppe:** 45 hoch = 110 Teile, 60 hoch = 91, 90 hoch = 131. **120 hoch = 179, also über dem Budget:** ab etwa 100 Höhe zwei Treppen mit einem Sims dazwischen bauen.
- **Optionen:** `wall` (Richtung in den Fels, bei steilen Treppen immer angeben), `width`, `bounceEvery`, `tones`.
- **Ansatzpunkte:** `Shelf_01` und folgende, `StairTop`. Hüpfer: Teil `Pad` mit Tag `BouncePad`, `Power` 66, `Bounce`.
- **Standort:** an einer Klippe mit je 30 Studs Platz links und rechts der Linie, als Abkürzung zum Spiralweg.
- **Kritiker:** Stecken die Regale im Fels? Frei schwebend sehen sie wie Untertassen aus.

### Spore Crystal Cave (`cave`), 152 Teile
**Idee:** Ein stiller Leuchtraum im Berg. Vom Tor aus sieht man zuerst den großen Kristall, den Thron erst beim Weitergehen.

| Baustein | Maß | Teile | Ansatzpunkt |
|---|---|---|---|
| `crystals`, 5 Formen: Spire, Fan, Crown, Twins, Geode | 4 bis 8 hoch | 8, 9, 11, 8, 11 | |
| `sporeLamp` | 7 hoch | 6 | |
| `crystalArch` | 22 x 20, Öffnung 13 x 13 | 38 | `CaveDoor` |
| `stalagmites`, mit `hanging` als Stalaktiten | bis 9 | 16 bei fünf Zähnen | |
| `poolRim` | 22 x 16 | 22 | |
| `spotDisc` | flach, Ø 14 | 10 | `SpotDisc` |
| `throneNook` | 15 x 14 | 31 | `CapsuleSpot` |

- **Optionen:** `radius` (Standard 26), `ceiling` (Standard 24, muss zur Terrain-Decke passen), `arch`, `lights`, `seed`.
- **Standort:** im Berg, Tor (-Z) zum Spiralweg. Der Boden muss eben sein. Ring, Schild und Lichtsäule setzt `Kit.spot`.
- **Kritiker:** Leuchten die Kristalle von innen? Hängen die Stalaktiten wirklich an der Decke?

### Floating Spore Islands (`island`, `spore`, `sporeChain`)
**Idee:** Kleine Gärten schweben um den Gipfel. Von unten sieht man Wurzeln, Kristalle und leuchtende Tropfen.
- **Größen:** S 16 (50 Teile), M 26 (68), L 40 (103). Fels 13, 20 oder 29 tief. Eine Trittspore hat 4 Teile.
- **Optionen:** `size`, `tone`, `mooring` (Richtung des Anlegers), `bob`, `seed`.
- **Ansatzpunkte:** `LiftTop`, `MooringRing`, `Top`.
- **Achtung:** Das Attribut `Bob` steht am Model. Der Client nimmt Spieler nicht mit, wenn er eine Lauffläche bewegt. Begehbare Inseln darum mit `bob = 0` bauen oder nur die Unterseite bewegen.
- **Standort:** 30 bis 60 Studs vom Hang entfernt, auf verschiedenen Höhen. Nicht vor die Front des King Mushroom.
- **Kritiker:** Blick von unten. Ist der Fels rund, oder sieht man gestapelte Scheiben?

## Pilze (`mushroom`)
**Idee:** Jede Art hat einen eigenen Umriss, nicht nur eine andere Farbe. Der Stiel ist unten dick, der Hut hat einen runden Rand und helle Lamellen.

| Art | Höhe S / M / L | Teile | Besonderes |
|---|---|---|---|
| `classic` | 3 / 6 / 11 | 8 bis 9 | Punkte in fester Anordnung |
| `bell` | 4 / 8 / 15 | 9 bis 10 | geknickte Spitze |
| `table` | 2 / 3 / 4,5 | 9 | flacher Sitz oben |
| `puffball` | 2 / 4 / 7 | 9 bis 10 | Attribut `Puff`, Punkt `PuffPoint` |
| `cluster` | 2 / 3,5 / 6 | 10 | fünf kleine Pilze |
| `lantern` | 4 / 7 / 12 | 9 | Neon-Birne, `Sway` |
| `umbrella` | 25 / 32 / 40 | 32 | begehbarer Hut, Rippen, `CapTop` |
| `stair` | 6 / 7,5 / 9 | 9 | drei Stufen |
| `inkcap` | 4 / 8 / 14 | 9 bis 10 | tropfender Rand |
| `trumpet` | 3 / 5 / 9 | 8 bis 9 | offener Trichter |
| `veil` | 5 / 9 / 15 | 10 | langer Glasrock |
| `streetLamp` | 8 / 10 / 12 | 9 | Weglampe |
| `fencePost` | 2,4 / 3 / 3,6 | 5 | dazu `fence` mit Seil |

- **Optionen:** `size` oder `height`, `tone` (sieben Farbfamilien) oder `variant`, `seed`, `lean`, `solid`, `light`.
- **Fernversion:** `far = true` hat 2 oder 3 Teile. Für alles nehmen, was man nur aus der Ferne sieht.
- **Standort:** Große unten am Berg, kleine oben, dann wirkt der Berg höher. Gruppen aus einem großen und zwei bis vier kleinen.
- **Kritiker:** Erkennt man jede Art im Schwarzbild?

### Häuser (`house`)
**Idee:** Drei Häuser mit Gesicht, Tür und Fenster schauen nach vorn. Man kann nicht hinein.
- `button` (40 Teile, 20 x 17), `nightcap` (37, 16 x 28), `twins` (50, 27 x 19).
- **Optionen:** `design`, `tone`, `seed`, `light`. **Ansatzpunkte:** `DoorSpot`, `SmokePoint` (nur `button` und `twins`, `nightcap` hat keinen Schornstein).
- **Standort:** kleines Dorf auf der ersten Terrasse, Türen zum Weg.

## Requisiten
| Baustein | Idee | Teile |
|---|---|---|
| `sporePuff` | Pusteblume aus Sporen, `Sway` | 8 |
| `snailShell` | leeres Schneckenhaus als Felsbrocken | 13 |
| `mossRock` | Stein mit Moosmütze | 5 |
| `signpost` | Pfeile ohne Text, `Plate_01` für ein Bild | 9 |
| `bridge` | kleine Buckelbrücke | 14 |
| `bench` | Aussichtsbank mit zwei echten Sitzen | 9 |
| `picnic` | Pilztisch mit drei Hockern | 14 |

**Rutsche** (`slideStraight` 7, `slideBank` 33, `slideTunnel` 16, `slidePool` 35, `slideRun` verbindet sie):
- Rutschteile geben auch den Frame am unteren Ende zurück. Dort beginnt das nächste Teil.
- Tag `Slide`, `MaxSpeed` 42, runde Geländer. Punkte: `SlideIn`, `SlideOut`, `PoolExit`.
- Der Boden der Kurve neigt sich nur um 6 Grad, weil der Controller der steilsten Linie folgt. Der hohe Außenrand macht den Eindruck einer Steilkurve.
- Das Becken liegt 1,5 unter dem Ende der Rutsche. Stützen fehlen: hohe Strecken auf `umbrella`-Pilze legen.

## Bodendecker (`cover`, `scatter`)
Acht Arten mit 1 bis 3 Teilen: `tuft`, `clover`, `moss`, `curl`, `sprouts`, `buttons`, `pebbles`, `glowdrop`.
```lua
Hill.builders.scatter(parent, { center = Vector3.new(0, 0, 0), size = Vector2.new(60, 40) }, 6, seed, function(x, z)
	return height, normal -- nil = hier nichts hinstellen (Weg, Wasser, Haus)
end)
```
- Dichte = Dinge je 20 x 20 Studs. 6 erfüllt die Regel aus dem Konzept. 60 x 40 Studs ergeben 36 Dinge und 90 Teile.
- Lehnt der Rückruf viele Stellen ab, wird es weniger. Die Funktion gibt die echte Zahl zurück.
- Alles liegt in Ordnern von 40 x 40 Studs, damit ferne Stücke zusammen wegfallen können.

## Bewegung
`Spin`, `Sway` (Grad) und `Bob` (Studs), dazu `...Seconds` und Tag `SP_Moving`. Benutzt werden `Sway` und `Bob`.
**Noch bewegt sich nichts**, es fehlt der Controller. Bis dahin zählt das Messskript diese Dinge zu Unrecht als bewegt.
Lamellen und Fenster tragen `SP_Glow` und leuchten nachts. Ein Hüpfregal trägt `BouncePad`.

## Farben
`Plan.COLORS`, die Kit-Farben (Gold nur für Dinge, die der Spieler benutzt) und vier Akzente: `GLOW` (Sporenlicht), `CRYSTAL` (Violett), `WINE` (dunkles Beere), `BUTTER` (warmes Fenster).

## Selbstkritik: die drei schwächsten Stücke
1. **Regalpilze ohne Fels.** Sie wirken einzeln wie Untertassen. Nur der Fels dahinter rettet sie, und wie gut er passt, zeigt erst das echte Gelände.
2. **Unterseite der Inseln.** Vier Eier ergeben noch sichtbare Stufen statt eines runden Felsens. Ein CSG-Stück mit weichen Kanten wäre besser.
3. **Ast am King Mushroom.** Fünf Zylinder mit Kugeln, man sieht die Gelenke. Er erinnert von der Seite an ein Rohr.

Auch schwach: `streetLamp` und `lantern` ähneln sich von weitem, der `sporePuff` ist blass.

## Tonmodell-Test (alles in einer Farbe)
Am Kontrollbild angesehen: King Mushroom, Pilze, Häuser und Treppe. Der Rest ist aus den Farbbildern geschätzt.

| Stück | Umriss | Urteil |
|---|---|---|
| King Mushroom | Glocke, Kissenrand, Krause, dicker Fuß, Arm mit Teller | klar, durch den Arm unverwechselbar |
| Cap Stair | Zickzack aus Tellern | als Weg klar, als Pilz erst mit Farbe |
| Höhlentor | Hufeisen mit Strahlenkranz | klar (geschätzt) |
| Kristalle | Turm, Hand, Blüte, Kreuz, Schale | Fan und Crown sind klein kaum zu trennen (geschätzt) |
| Inseln | Rübe mit Garten | klar, Stufen sichtbar (geschätzt) |
| `classic`, `bell`, `trumpet`, `veil`, `cluster` | Schirm, Zipfelmütze, Kelch, Rock, Gruppe | klar |
| `puffball`, `inkcap`, `table` | Kugel, Fingerhut, Hocker | klar |
| `lantern`, `streetLamp` | Hut auf dünnem Stiel | zu ähnlich |
| Häuser | rund, Zipfelmütze, Paar | klar, Türen lesbar |
| Requisiten | Schneckenhaus, Wegweiser und Bank | klar, `mossRock` nur ein Hügel (geschätzt) |
| Rutsche | Rinne mit Raupe und Becken | klar (geschätzt) |
