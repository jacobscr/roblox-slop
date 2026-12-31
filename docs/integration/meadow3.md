# Integration: Bubble Meadow, Gelände Fassung 3

Für den PC-Agenten. Bauplan: `docs/welt/pompom_meadow_fassung3.md`. **Nichts davon lief in Studio.** Weder Luau-Syntax noch Typen sind mit einem echten Luau geprüft, nur mit dem Auge und einem Python-Leser für die Datendatei.
Alle Koordinaten sind lokale Studs, Norden = −z. Nach jeder Änderung an Plan oder Formeln: `python3 tools/relief3_check.py` (mit `--map` als Text, mit `--at X Z` für die Bodenhöhe eines Punkts). Es muss mit „0 failures“ enden.

| Neue Datei | Zweck |
|---|---|
| `world/Relief3.luau` | Formeln: `heightAt`, Wegbetten, Bachlinien, schwebender Fels, Nachschnitzen von Höhlen |
| `world/Meadow3Plan.luau` | nur Daten, ersetzt `MeadowPlan` als Quelle für den Bau |
| `tools/relief3_check.py` | rechnet dieselben Formeln nach und prüft die Regeln |

`MeadowPlan.luau` **bleibt liegen**: `Meadow3Plan` holt `COLORS` und `TERRAIN.slots` daraus, die Baukästen in `world/meadow3` holen ihre Farben daraus.

## 0. Vorher
1. `list_roblox_studios`, PlaceId 87060657048024 prüfen. `save_place`, Versionsnummer notieren. Das ist der Rückweg.
2. Eigener Commit vor dem Umbau.
3. Kein Playtest offen. Nur ein Agent schreibt in Studio.

## 1. `world/Kit.luau`, zwei kleine Änderungen
**a)** In `Kit.TerrainSpec` hinter `caves`:
```lua
	height: ((x: number, z: number) -> (number, number))?, -- own formula instead of `shapes`: ground, distance outside the border
```
**b)** Erste Zeile in `Kit.heightAt`:
```lua
	if spec.height then
		return spec.height(x, z)
	end
```
Die anderen Orte haben kein `height`, für sie ändert sich nichts. `Meadow3Plan.TERRAIN` bringt `height`, ein leeres `shapes`, `caves`, `half` 360 und `top` 108 schon mit.

## 2. `tools/build_world.py`
**a)** In `PARTS` für `pompom_meadow` zusätzlich `"Relief3"` und `"Meadow3Plan"`.
**b)** Ordner mitnehmen. `sync.luau` legt fehlende Ordner selbst an:
```python
        for district in sorted((ROOT / "world" / "meadow3").iterdir() if site == "pompom_meadow" else ()):
            base = ["ServerStorage", "StarPalsWorld", "meadow3", district.name]
            files.append({"path": base, "class": "ModuleScript", "source": read(district / "init.luau")})
            for part in sorted(district.glob("*.luau")):
                if part.name != "init.luau":
                    files.append({"path": [*base, part.stem], "class": "ModuleScript", "source": read(part)})
```
**c)** Die Syntaxprüfung geht nur über direkte Kinder und stolpert über den Ordner. Ersetzen durch:
```lua
for _, module in game.ServerStorage.StarPalsWorld:GetDescendants() do
	if not module:IsA("ModuleScript") then continue end
	-- rest as before
end
```
**d)** Zuerst nur die Syntaxprüfung laufen lassen. Dort zeigen sich Fehler in den nie ausgeführten Dateien.

## 3. `world/pompom_meadow.luau`
| Stelle | Neu |
|---|---|
| `local Plan = require(... MeadowPlan)` | `Meadow3Plan`, dazu `local Relief3 = require(script.Parent.Relief3)` |
| nach `Kit.begin(...)` | `context.ceiling = Plan.CEILING` (190). Mit 120 beginnen Strahlen in den Kronen und im Berg |
| `Kit.borderWalls(context, border, BORDER, -50, 130)` | `..., Plan.WALLS.low, Plan.WALLS.high)` |
| `Big.farSea(...)` in `buildBackdrop` | Zeile streichen. `FAR_SEA` und `FAR_COAST` gibt es nicht mehr |
| `buildPadAndRocket` | bleibt, solange `RocketPort` fehlt. Danach streichen, sonst stehen zwei Rampen da |
| `buildTree` | bleibt, bis `Village.dreamTree` steht |
| ganz am Ende von `Site.build`, vor `Kit.stats` | `Relief3.stampSolids(context.origin, Plan.SOLIDS, Plan.TERRAIN.slots)` |

`stampSolids` **muss** als Letztes laufen. Sonst stellt `Kit.ground` Pflanzen auf die Inseln statt darunter. Ziele von Hüpfpilzen auf Inseln haben darum feste Höhen in den Daten und fragen den Boden nicht.
Wer Pflanzen **auf** den Inseln will, streut sie danach in einem eigenen kleinen Schritt.

`StarterPlayer.CharacterMaxSlopeAngle` auf **50** setzen (Standard 89). Sonst läuft man jede Klippe hoch, und das ganze Relief verliert seinen Sinn. Gilt für alle Orte, also dort einmal die Wege nachlaufen.

## 4. `MeadowOutskirts.luau` ersetzen
Empfehlung: Datei als `MeadowOutskirts3.luau` neu anlegen und die alte erst löschen, wenn alles steht. Was wohin geht:

| In der alten Datei | Neu |
|---|---|
| `TWIRLY` (−138, 233) | Slot `GrandPinwheel` (−60, 50, 256) |
| `LIGHTHOUSE` (222, −25) | Slot `SpireLighthouse` (245, −25, −6). `Lake.Lighthouse.build` erwartet `at` auf dem **Wasser**, also y −26 |
| `STUMP` (−62, −240) | Slot `HollowStump` (−64, 44, −264). Kein eigenes Modell, `Big.stump` bleibt. In der Mitte muss der Lift BL-04 frei sein |
| `BIG_CAP` (−206, −42) | Slot `KingMushroom` (−220, 96, −18) |
| PodHouseE (88, 28), Höhe 0 | Boden jetzt 5,7. PodHouseW 1,4 und Puff Nook 4,9 wie gehabt |
| fester Wasserfall (205, −7.6, −172.5) | `Plan.WATER.falls`, siehe unten |
| fester Bach und Seerechteck in `buildWater` | `Plan.WATER.streams` und `Plan.WATER.lake` |
| `BasinStone_…` | streichen, dort ist jetzt das untere Becken |
| feste Punkte der `PearlBridge` und `ribbon(...)` | Schleife über `Plan.BRIDGES`. Kronenbrücken kommen mit `Forest.canopyVillage` |
| `FOREST_TREES[index]` je Deck | Es sind jetzt 7 Decks, die Liste hat 4 Farben: `FOREST_TREES[(index - 1) % 4 + 1]`. Mit Canopy Village fällt die Schleife ganz weg |
| `SlideTop_…`, `SlideRamp_…` | streichen. Die Rutschen beginnen an Decks oder Wegen, siehe Abschnitt 6 |
| `Big.zip(... "ZB-01" ...)` | Schleife über `Plan.ZIPS`: `Big.zip(context, parent, zip.id, zip.start, zip.points)` |
| Gleitblumen DG-01 (215, 14, 215), DG-02 (−214, 53.4, −48) | DG-01 (222, 38, 252), DG-02 (−204, 96, −34). Boden vor Ort prüfen |
| Farben der Bots, 3 Stück | Es gibt 4 Bots. Vierte Farbe ergänzen, sonst ist `accent` nil: `C.pearl` |
| `context.ceiling = 8` für die Grotte | `-10`. Danach zurück auf `Plan.CEILING`, **nicht** 120 |
| Ring mit 17 Studs um den Mushroom Ring | Platz hat nur Radius 17 plus Klippe. Radius 14,5 nehmen, oder `FairyRing` aus dem Hill-Baukasten |
| `height < 27` für den Wald | `height < 46`. Sonst bleiben die Hügel kahl |
| Pilze um (−200, −20), Abstand 38 bis 92 | Mitte (−220, −18). `normal.Y > 0.93` lässt sie nur auf den Wegen zu, darum Abstand zum Weg prüfen |
| `SpinSign` (−12, 0.3, 162) | (−12, 169) mit Höhe vom Boden |
| `buildRows` um `TWIRLY` | `Fields.Terraces.wall` und `Fields.flowerRow` an den Terrassenkanten. Nicht `Terraces.build`, das bringt ein eigenes Gelände mit |

**Brücken:** `arch` und `rope` mit `Big.bridge`. Die Punkte vorher mit `Big.curve(points, 6)` glätten. `stone` ist `RainbowArch`, die kommt aus `SOLIDS` und braucht keine Teile. `stilt` mit `Lake.Boardwalk.path`.
`to = "part"` heißt: Das Ende liegt auf einem Wahrzeichen (Terrasse des Leuchtturms), nicht auf Boden.

**Wasser:**
- Bäche: `Big.stream(context, parent, Relief3.streamLine(Plan.RELIEF, stream.bed, 1.5, 6), stream.width, C.water)`.
- See: `Big.lake` mit den Feldern aus `Plan.WATER.lake`, dazu `color` und `deepColor`. Das Rechteck ist größer als der Krater, das Ufer verdeckt den Rand.
- Becken in `Plan.WATER.pools`: flache Platten, `y` ist die Oberseite. Auch sie verschwinden im Ufer.
- Fälle: `lip` = Kante, `foot` = Wasserfläche unten, dazwischen fällt es schräg um 5 bis 9 Studs. `Falls.fall` oder `Big.waterfall` nehmen, was besser aussieht.
- Wasserteile: `CanCollide` und `CanQuery` aus. Man läuft auf dem Seeboden.

## 5. Wahrzeichen in die Slots
Aufruf überall: `build(parent, CFrame.new(origin + v3(slot.x, slot.y, slot.z)) * CFrame.Angles(0, math.rad(slot.yaw), 0), opts)`.

| Slot | Bauer | Achtung |
|---|---|---|
| GreatDreamTree | `Village.dreamTree` | Nest auf 104: Höhe am echten Modell messen, dann `NEST`, BL-03, ZB-01 und Crown-Fangstelle zusammen anpassen |
| RocketPort | `Village.rocketPort` | 97 × 61. Ersetzt die alte Rampe. Pads siehe `Plan.LANDING_PADS`. Die fürs Landen brauchen 24 Studs Breite, 30 Abstand und das Tag `LandingPad` (`docs/integration/flight.md`) |
| MarketStreet, BubbleClockTower | `Village.marketStreet`, `Village.clockTower` | Kiosk (36, 50) und Buch (61, 47) müssen frei bleiben |
| GrandPinwheel | `Fields.builders.windmill` | `pond = false`, die Kuppe ist zu klein für den Teich |
| TulipMaze | `Fields.builders.sunkenMaze` | `heightAt` übergeben. Eingänge mit MazeWay, Mole Run und SL-03 vergleichen |
| SpireLighthouse | `Lake.Lighthouse.build` | `at` = Wasser, y −26 |
| StiltVillage, Boardwalk | `Lake.Boardwalk.build`, `.path` | Punkte aus `Plan.BRIDGES` |
| CanopyVillage | `Forest.canopyVillage` | `heightAt` übergeben. Braucht Radius 73, der Slot sagt 60. Nach außen ragt nur Laub. Stämme bei (−40, −168), (−76, −116), (−4, −120) |
| PompomTitan | `Forest.giantTree` mit `height = 104, trunk = 17` | am Hang `sink` erhöhen |
| KingMushroom | `Hill.builders.king` mit **`deck = 234`** | Tür zeigt mit yaw 36 zum Ende des Spiralwegs. 234 dreht das Rutschendeck nach Osten, `SlideStart` liegt dann bei (−167.5, 135, −18). Dort beginnt SL-01 |
| SporeIsles, BubbleIsle_* | `Hill.builders.island`, `Falls.island` | alle Einträge in `SOLIDS` mit `parts = true`. `SporeIsles` mit **`bob = 0`**, sonst fällt man herunter |
| ThreeStepFalls | `Falls.tripleFalls` | Fassade breiter als die Schlucht, die Seiten verschwinden im Fels. Die zwei Holzwege weglassen, FallsClimb ersetzt sie |

`Village.activate(root)` nur einmal am Ende.
Begehbare Teile der Baukästen tragen das Tag `SP_Ground`, sind aber **nicht** in `context.rayParams`. Wer darauf streuen will, ruft `Kit.markGround(context, part)` auf. Danach trifft `Kit.ground` dort das Deck und nicht mehr den Boden darunter. Also erst den Boden bepflanzen, dann markieren.

## 6. Spielzeuge
- **BL-03 (Crown Nest) hebt 103 Studs. Erlaubt sind heute 90.** In `ToyService.luau` (Regel `BubbleLift`, `Height`, `max`) **und** in `ToyController.luau` (`numberOf(toy, "Height", 6, 90, 24)`) auf 120 setzen. Sonst endet der Lift 13 Studs unter dem Nest.
- `on` an `LAUNCHES`, `LIFTS` sagt, worauf Start und Ziel stehen: `solid`, `deck`, `part`, `tree`, `cave`, `water`. Fehlt es, ist es Boden. Spielzeuge mit `on` erst bauen, wenn das Darunter steht.
- SL-01 beginnt am King Mushroom, SL-03 am Deck der Sunflower Towers (y 41). SL-02 und SL-04 beginnen an kurzen Rampen neben Rainbow Arch und Windmühle. Diese zwei Rampen sind nicht geplant, vor Ort setzen.
- Alle Rutschen sind steiler als die alten (37 bis 53°). Prüfen, ob `MaxSpeed` 42 noch angenehm ist und ob man in den Kurven bleibt.

## 7. Was lebt, zieht um
### 7.1 Szenen (`src/shared/Config/Scenes.luau`)
`WATER` von −6 auf **−26**. Alle 58 Szenen haben neue Plätze. „Boden“ = Höhe wird gesucht, „fest“ = Höhe genau so eintragen, dort liegt etwas darüber oder darunter.
Der SceneController sucht den Boden nur von 5 über bis 14 unter der geplanten Höhe. **Die y-Werte darum mit übernehmen.**

| Szene | x, y, z | Höhe |
|---|---|---|
| `village_band` | (-13, 0, 0) | Boden |
| `village_juice` | (44, 0, 78) | Boden |
| `village_picnic` | (56, 0, 23) | Boden |
| `village_clock` | (-17, 0.1, -50) | Boden |
| `village_tag` | (-46, 0, 74) | Boden |
| `village_wreaths` | (-24, 1.7, 108) | Boden |
| `fields_maze` | (110, -0.6, 208) | Boden |
| `fields_maze_parade` | (110, -0.6, 208) | Boden |
| `fields_painters` | (182, 29, 226) | Boden |
| `fields_picnic` | (60, 35.2, 254) | Boden |
| `fields_snails` | (-186, 6.5, 66) | Boden |
| `fields_kite_run` | (-200, 42.5, 262) | Boden |
| `fields_harp` | (-226, 40, 258) | Boden |
| `fields_drumhop` | (200, 9.5, 144) | Boden |
| `fields_tulip_slide` | (178, 41, 218) | fest |
| `fields_kites` | (134, 33.8, 276) | Boden |
| `fields_southwest` | (-172, 45.6, 272) | Boden |
| `fields_bells` | (-146, 25, 206) | Boden |
| `fields_cloud_bench` | (-20, 44.9, 278) | Boden |
| `fields_hopscotch` | (-60, 26, 205) | Boden |
| `fields_east_games` | (268, 0.9, 146) | Boden |
| `fields_southeast_parade` | (262, 20, 236) | Boden |
| `fields_foam_bath` | (-206, 7.9, 66) | Boden |
| `fields_pinwheel_shop` | (-90, 13.8, 192) | Boden |
| `lake_race` | (178, -26, 42) | fest |
| `lake_ballet` | (214, -26, -56) | fest |
| `lake_tea` | (158, -25.7, -8) | fest |
| `lake_sandcastle` | (232, -25, 21) | Boden |
| `lake_beach_dance` | (132, 0, -108) | Boden |
| `lake_lighthouse` | (245, 14, -6) | fest |
| `lake_divers` | (215, -26, 30) | fest |
| `lake_sandbank` | (254, -25, 20) | Boden |
| `lake_reed_band` | (166, 4.9, 140) | Boden |
| `forest_canopy_conga` | (-40, 45, -168) | fest |
| `forest_campfire` | (-40, 42.8, -274) | Boden |
| `forest_hide` | (-60, 15.3, -160) | Boden |
| `forest_moss_nap` | (-254, 34, -246) | Boden |
| `forest_rainbow` | (40, 16.2, -168) | Boden |
| `forest_log` | (60, 38, -278) | Boden |
| `forest_yarn` | (24, 17, -152) | Boden |
| `forest_hammock` | (-232, 6.7, -114) | Boden |
| `forest_gate_hide` | (-50, 15.9, -140) | Boden |
| `forest_swing` | (-160, 39.8, -262) | Boden |
| `hill_trampolines` | (-162, 7.8, 46) | Boden |
| `hill_drums` | (-170, 6.4, 58) | Boden |
| `hill_cap_slide` | (-168, 135, -18) | fest |
| `hill_top` | (-203, 96, -5) | Boden |
| `hill_mushroom_hide` | (-196, 4.4, -112) | Boden |
| `hill_bubble_blowers` | (-210, 90, -124) | fest |
| `hill_west_step` | (-174, 53, -76) | Boden |
| `hill_cloud_watch` | (-284, 7.8, -76) | Boden |
| `falls_bath` | (205, -26, -133) | fest |
| `falls_wet_slide` | (167, 63.5, -188) | fest |
| `falls_shells` | (122, 4.1, -160) | Boden |
| `falls_choir` | (205, -24, -214) | fest |
| `falls_cliff_party` | (238, 95.3, -262) | Boden |
| `falls_cliff_bubbles` | (150, 92, -270) | Boden |
| `falls_lookout` | (262, 95, -262) | Boden |

Szenen mit mehreren eigenen Punkten (Rennen, Rutschen, Paraden) um denselben Vektor verschieben, dann einzeln ansehen. Rutsch-Szenen nehmen die Punkte der Rutsche aus `Plan.SLIDES`.
`fields_maze` und `fields_maze_parade` teilen sich die Mulde: Start der Parade auf den äußeren Ring legen.

### 7.2 Verkehr (`src/shared/Config/Traffic.luau`)
`WATER` auf **−26**. `tram.points` und `tram.stops` durch `Plan.TRAM.points` und `Plan.TRAM.stops` ersetzen (Werte kopieren, `Config` darf nicht auf `world` zugreifen).
Der Controller sucht den Boden von 6 über bis 12 unter dem Punkt, die Höhen gehören also dazu. Die Bahn steigt bis 28°. Kippt sie schön mit, oder steckt sie im Hang?

| Fahrzeug | Neuer Weg (Punkte aus `Plan.ROADS`, hin und zurück) |
|---|---|
| `delivery_bot`, `village_balloon`, Gäste der Raketen | bleiben, aber Marktstraße (34, 94) und Rocket Port umgehen. `berth` auf Pad_2 (−70, 0, 51) |
| `fields_cart` | `CrestEast` |
| `fields_mail` | `CrestWest` |
| `west_cart` | `WestTrail` |
| `fields_balloon` | gleiche Punkte, y auf 95 bis 105 |
| `lake_boat` | (170, −20), (174, 8), (190, 20), (190, 0), (190, −24), (204, −60), (206, −100), (198, −62), (182, −44), alle auf `WATER`. Bleibt innerhalb des Stegs. Gegen Felsnadeln und Leuchtturmsteg prüfen |
| `forest_cart` | `ForestLane` |
| `tree_porter` | `NorthGate` |
| `hill_porter` | `MushroomFoot`, dann die ersten 12 Punkte von `MushroomSpiral` |
| `hill_balloon` | Kreis mit Radius 95 um (−220, −18), y 120 bis 130 |
| `falls_balloon` | gleiche Punkte, y auf 135 bis 145 |
| `falls_porter` | `FallsClimb` |

### 7.3 Kleintiere (`src/shared/Config/Critters.luau`)
`WATER` auf **−26**. See-Zonen müssen in den Krater (Ellipse um (206, −12), 76 × 92). Zu verschieben: Fisch (178, 74) → (212, 46), Fisch (262, 10) → (238, 46), Blasen (262, −70) → (240, −64). `falls`-Zonen (205, −164), (252, −122) → (205, −133), (206, −108). Fisch (142, −10) hat den Steg über sich, das ist gut.
Alle übrigen Zonen: `--at` fragen und y eintragen.

### 7.4 Wilde Aliens (`WILD` in `MeadowLife.luau`)
| Zone | x, y, z | | Zone | x, y, z |
|---|---|---|---|---|
| VillageLawn | −30, 0, 10 | | Forest | −130, 15, −190 |
| VillageTag | 44, 0, 28 | | HillTerrace | −152, 8, −44 |
| BehindKiosk | 72, 0, 66 | | Cliff | 240, 95.1, −262 |
| PondShore | 66, 0, −48 | | Beach | 132, 0, −108 |
| FieldWest | −190, 43.6, 262 | | FlowerSide | −44, 0, 78 |
| FieldMiddle | 10, 11.9, 189 | | HillTop | −203, 96, −5 |
| FieldEast | 230, 13.6, 150 | | OnBigCap (Rutschendeck, Radius 4) | −172, 135, −18 |
| LakeShoreWest | 112, 0, 40 | | InNest | 16, 104, −66 |
| LakeIsland | 230, −25, 18 | | InGrotto (Radius 14) | 205, −24, −204 |
| OnDeckLow | −40, 45, −168 | | InStump (Radius 6) | −64, 44, −264 |
| OnDeckMiddle | −4, 70, −120 | | OnStump | −64, 66, −264 |
| OnDeckHigh | −76, 95, −116 | | | |

Schwimmer auf `Plan.WATER_TOP`: SwimWest (158, −10) Radius 22, SwimEast (246, −62) 14, SwimNorth (200, −80) 18, SwimSouth (212, 46) 14, SwimBay (238, 48) 12, SwimFalls (205, −133) 14.

### 7.5 Übrige Listen
- **Regel:** x und z dürfen bleiben, wenn die Stelle noch zum Text passt. Einträge **mit** y müssen alle neu.
- `SHARDS`: Zwei Häufchen liegen jetzt unter Wasser. (140, −30) → (112, 40), (178, 38) → (230, 20). (262, 40) → (254, 20). (−110, −255) steht im Titan → (−140, −250). (270, −262) ist am Plateau, passt.
- `SHARDS` mit y: Decks und Nest wie in 7.4, Leuchtturm → Terrasse (238, 14, −14), Grotte → (205, −24, −214), Big Cap → Gipfel (−203, 96, −5), Gang (120, 0, −190) → (140, −10, −222).
- Dazu ein Splitter an jedem der 19 Orte in `Plan.HIDEOUTS`. `on` sagt, ob darüber etwas liegt.
- Kapseln: (−204, 34, −54) → Spore Cave (−236, 16, −22), (146, −1, −222) → (112, 0.5, −230), (236, −34) → Blue Grotto (244, −49, −26), (282, −104) → (230, −25, 12), (262, 54) → Pearl Isle (176, 46, 14), (284, −240) → (262, 95, −262).
- Bewohner: `dot` bleibt. `sprinkles` (−78, 13.9, 188), `captain_gill` (226, −25, 16), `snorri` (−36, 29.5, −226), `professor_cap` (−203, 96, −26), `echo` (190, −24, −204). Danach die Texte lesen: Stimmt noch, was sie über ihren Ort sagen?
- Sichtungen: (150, −60) und (250, −70) sind im Wasser → (130, −104), (236, 18). (140, −140) liegt auf dem FallsClimb → (112, −162).
- Schnellwege `SP-A` auf `CrestWest`, `SP-B` auf `CrestEast`, `SP-C` auf `ForestLane`.
- `Plan.SMALL`: kommt aus dem neuen Plan, nichts zu tun.
- `MeadowBustle`: `FISH` wie die Schwimmer in den Krater. Die Zeilen `FallsBubbles_01` und `_02` nach (192, −126) und (218, −126). `SKY` unter y 150 um 30 anheben, sonst sitzen Wolken auf dem Pilz. Die Reaktionsdinge an Klippen fallen weg (`normal.Y < 0.82`), also danach `liveliness.py` messen.
- `MeadowTown.ROUTES`: `dusty` bleibt bis auf (−50, −38), dort steht jetzt nahe der Uhrturm. Die anderen Runden neu aus Wegpunkten:

| Bewohner | Wege |
|---|---|
| `dash` | die ganze Runde wie die Bahn |
| `taffy` | Runde, dann WestBridge, WestGate, Dorf |
| `wick` | LoopEast Nord, FallsClimb hoch und zurück |
| `zephy` | CrestEast und zurück über die Runde |
| `crumbs` | PinwheelArm, CrestWest, TerraceWay |
| `mimsy` | WestTrail, LoopWest, WestBridge, Dorf |
| `bongo` | WestBridge, MushroomFoot, die erste Hälfte von MushroomSpiral |
| `finnegan` | EastGate, PearlBridge, Terrasse, zurück |

Schreibweise dort ist `(x, z, y)`. Auf Brücken y angeben, sonst sucht der Boden von oben.

## 8. Reihenfolge und Abnahme je Schritt
| # | Bauen | Weiter erst, wenn |
|---|---|---|
| 1 | Kit, `build_world.py`, Syntaxprüfung | alle Module laden |
| 2 | nur Terrain, Grenze, Spawn (Rest auskommentiert) | Bild von oben gleicht `docs/bilder/relief3-hoehen.png`. Norden und Süden nicht vertauscht |
| 3 | Höhlen von innen ansehen | keine Löcher in Decken, beide Ausgänge offen |
| 4 | Wege, dann Brücken | Ablaufskript (Abschnitt 9) ohne `stuck` |
| 5 | Wasser | nichts schwebt, nichts läuft bergauf, Grotte hinter Fall_3 versteckt |
| 6 | Fangstellen, Kiosk, Bots | an allen sechs einmal gefangen und verkauft |
| 7 | Wahrzeichen | je Stück ein Bild vom Spawn und vom Hauptweg |
| 8 | Spielzeuge | jedes einmal benutzt, Ziel getroffen |
| 9 | Schauplätze, Pflanzen, Szenen, Verkehr | `liveliness.py` |
| 10 | `stampSolids` | Inseln begehbar, nichts darunter verschüttet |

Bild an Jacob nach Schritt 2 und 5. Nach jedem Schritt `save_place`, nie im Playtest. Nie veröffentlichen.

**Schritt 2 mit Zahlen prüfen** (Edit, nur Terrain): Strahl von oben an diesen Punkten, höchstens 2 Studs Abweichung.
(0, 78) → 0 | (−220, −18) → 96 | (−60, 256) → 50 | (205, −133) → −28,5 | (150, 0) → −28,5 | (232, −266) → 95,7 | (−106, −262) → 42,7 | (182, 226) → 29 | (−174, −76) → 53.

**`stampSolids` zuerst an einer Insel testen:** eine Liste nur mit `PearlIsle` übergeben. Meldet `ReadVoxelChannels` einen Fehler bei `SolidMaterialIndex`, dann `ReadVoxels`/`WriteVoxels` mit `Enum.Material` nehmen oder die Inseln aus Teilen bauen.

## 9. Playtest: alle Wege ablaufen
In `tools/playtest/walk.luau`:

**a)** `require(folder.MeadowPlan)` → `require(folder.Meadow3Plan)`.

**b)** Im Lauf nach der inneren `while`-Schleife die Höhe prüfen. Sonst merkt niemand, wenn eine Figur von der Brücke fällt und unten weiterläuft:
```lua
			local goal = points[index]
			if typeof(goal) == "Vector3" and math.abs(root.Position.Y - 3 - goal.Y) > 5 then
				table.insert(stuck, string.format("height at %d,%d: %d instead of %d", goal.X, goal.Z, root.Position.Y - 3, goal.Y))
			end
```
**c)** Die alten `walk(...)`-Aufrufe (Wege, `BasinStones`, `Grotto`, `PearlBridge`, `Crowns`, `R_…`) ersetzen:
```lua
for _, path in Plan.VILLAGE_PATHS do
	walk("Village_" .. path.name, path.points, false, 12)
end
local function there(name, points)
	walk(name, points)
	local back = {}
	for index = #points, 1, -1 do
		table.insert(back, points[index])
	end
	walk(name .. "_back", back)
end
for _, list in { Plan.ROADS, Plan.BRIDGES, Plan.UNDER_PATHS } do
	for _, way in list do
		there(way.name, way.points)
	end
end
local round = table.clone(Plan.TRAM.points)
table.insert(round, round[1])
walk("Round", round)
```
Hin **und** zurück, weil eine Stufe nur in einer Richtung stört. `Vector3`-Punkte brauchen keinen Bodenstrahl, darum klappen Brücken und Höhlen.
Das sind mit den Grenzproben rund 110 Figuren. Wenn der Server ruckelt, die drei Listen einzeln laufen lassen.

**d)** Grenzproben. Je ein Lauf nach außen, `high` = 110:
```lua
local V = Vector2.new
for index, probe in {
	{ 0, -285, 0, -400 }, { 90, -282, 90, -400 }, { 205, -286, 205, -400 }, { 284, -240, 400, -300 }, { 290, -165, 400, -165 },
	{ 290, -20, 400, -20 }, { 290, 60, 400, 60 }, { 284, 170, 400, 170 }, { 270, 270, 400, 400 }, { 150, 286, 150, 400 },
	{ 0, 282, 0, 400 }, { -150, 288, -150, 400 }, { -270, 270, -400, 400 }, { -288, 150, -400, 150 }, { -284, 20, -400, 20 },
	{ -288, -120, -400, -120 }, { -270, -262, -400, -400 },
} do
	walk("Edge" .. index, { V(probe[1], probe[2]), V(probe[3], probe[4]) }, true, 110)
end
walk("Edge_Outflow", { Vector3.new(274, -28, 18), Vector3.new(400, -28, 18) }, true)
```
**Erwartet:** Jede Grenzfigur endet innerhalb der Grenze, keine meldet `gone`. Am Abfluss stoppt die unsichtbare Wand bei x rund 304, vor dem Wolkenmeer.
**Erwartet auf Wegen:** `stuck` leer, `jumps` 0, Zeit höchstens 15 % über `expected`. Auf Steigungen ist die echte Strecke länger. `Round` rund 77 s.

**e)** Festsitzen: 40 Figuren auf zufällige Punkte im Krater, in der Schlucht und in den Höhlen setzen und zum Spawn schicken (`PathfindingService`, `AgentCanJump = true`, Steigung wie in Abschnitt 3). Jeder Punkt ohne Weg ist eine Falle. Das Skript rechnet 0 Fallen, kennt aber keine Teile.

**f)** Von Hand: Höhlen mit der Kamera (stößt sie an die Decke?), alle Sprünge der drei Inselketten, SL-01 ganz, auf dem Handy Gipfel und Quelle.

`tools/liveliness.py` und `tools/playtest/liveliness.luau` ebenfalls auf `Meadow3Plan` umstellen, den Strahl bei 190 beginnen lassen und auf 260 verlängern. Heute beginnt er bei 120 und reicht nur bis −80. Punkte im Berg und unter Kronen gehen sonst verloren.

## 10. Leistung und Streaming
- Messen nach Schritt 2, 4, 7, 9: Bauzeit, `Kit.stats`, Bilder je Sekunde am Gipfel (−203, 96, −5), an der Quelle (226, 96, −276) und am Spawn, PC und Handy. **Bis jetzt ist nichts gemessen.**
- Terrain 1.555.200 Zellen statt 1.166.400.
- Zu viele Teile durch Wege am Hang: Für `MushroomSpiral`, `RimNorth`, `RimSouth` und `FallsClimb` den Weg ins Terrain malen statt `Kit.paths`.
- Wahrzeichen: `ModelStreamingMode = Persistent` nur für grobe Fernfassungen (`far = true`), nicht für die ganzen Modelle.
- Vor Seilrutsche, Lift nach oben und Verkauf mit Teleport: `player:RequestStreamAroundAsync(ziel)`.
- Höhlen brauchen eigenes Licht und eigene Klangzonen (`Kit.ambientZones`). Beides fehlt im Plan.

## 11. Offen, bitte beim Bau entscheiden
1. Kiosk, Buch und Marktstraße stehen eng. Einmal im Grauzustand ansehen.
2. Drei Bäume der Fassung 2 und die Laternen am Dorfrand stehen auf verändertem Boden. `GROUPS` und `LAMPS` prüfen.
3. Rainbow Arch gibt es doppelt: als Terrain in `SOLIDS` und als Slot. Ist `Falls.arch` schöner, im Plan `parts = true` setzen.
4. Rückweg, falls das Relief nicht gefällt: `Plan` wieder auf `MeadowPlan` stellen, die Änderung in Kit stört nicht.
