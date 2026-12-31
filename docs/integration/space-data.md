# Integration: Starsea (Zonen, Arten, Gezeiten, Schwärme)

Stand 31.12.2026. Neue Dateien, **noch nie gelaufen** (hier gibt es kein Luau). Bestehende Dateien wurden nicht angefasst.
Entwurf: `docs/weltraum/KONZEPT-WELTRAUM.md`. Reihenfolge: Abschnitt 1, Sync, Tests, dann 2 (Flug und Dienste), 3 (Welt), 4 (UI), 5 (Playtest).

| Neue Datei | Aufgabe |
|---|---|
| `shared/Config/SpaceAliens` | 20 Arten im Format von `Aliens`, dazu `tides` (Lieblingsgezeit) |
| `shared/Config/SpaceZones` | Zonen, Gezeiten, Schwärme, Tore, Station, Rennen, Komet, Wal und die reinen Funktionen dazu |
| `shared/Tests/Space.spec` | Tests. Der letzte Block ist rot, bis Abschnitt 1 eingebaut ist |
| `tools/space_pacing.py` | Tempo und Einkommen, liest die beiden Configs |

**Grundsatz:** Die Starsea ist ein Ort mit der ID `starsea`, aber **kein Landeplatz**. Sie steht nur in `Sites.byId`, `Sites.planets.byId` und `Sites.spots.byId`, nie in den Listen.
So bleiben Sternkarte, Sichtungen, Sternschauer und alle alten Tests unberührt. `require`-Kette ohne Kreis: `SpaceAliens` → `SpaceZones` → `Sites`.

## 1. Vertragsdateien

### 1.1 `Config/Aliens.luau`
Zu den `require`-Zeilen `local SpaceAliens = require(script.Parent.SpaceAliens)`. Direkt vor `local byId`:

```lua
for _, def in SpaceAliens.list do
	table.insert(list, def)
end
```

Der Kommentar oben heißt dann „All 62 species“. `Types.AlienDef` braucht keine Änderung.

### 1.2 `Config/Sites.luau`
Zu den `require`-Zeilen `local SpaceZones = require(script.Parent.SpaceZones)`. Vor dem letzten `return`:

```lua
-- The Starsea is a place, but not a landing site: only in byId, never in the lists.
byId[SpaceZones.siteId] = SpaceZones.site
planetById[SpaceZones.siteId] = SpaceZones.planet
lighting[SpaceZones.siteId] = { day = SpaceZones.lighting, night = SpaceZones.lighting }
for _, def in SpaceZones.spots.list do
	spotById[def.id] = def
end
local bookList: { Types.SiteDef } = table.clone(list)
table.insert(bookList, SpaceZones.site)
```

In die Rückgabe: `bookList = bookList,` (nur für das Buch).

### 1.3 `Config/Conditions.luau`
`local SpaceZones = require(script.Parent.SpaceZones)`, dann nach der Schleife, die `weatherById` füllt:

```lua
-- The tides of the Starsea have their own clock (SpaceZones.tideAt), so they are not in the list.
for _, def in SpaceZones.weather do
	weatherById[def.id] = def
end
```

### 1.4 `Config/Economy.luau`
In `spotRewards`:

```lua
	space_open = 150,
	space_orbit_pompom = 150,
	space_harbour = 150,
	space_nebula = 400,
	space_asteroids = 400,
	space_comet = 1000,
	space_orbit_glimmer = 1000,
	space_lost_moon = 500,
	space_aurora = 2000,
	space_deep = 2000,
```

In `siteRewards`: `starsea = 8000,`. Preise, `rocketMult` und `worldMult` bleiben.

### 1.5 `Config/WorldEvents.luau`
In `discoveryRewards`: `starsea = 1000,` (der Lost Moon).

### 1.6 `Config/Residents.luau`
`local SpaceZones = require(script.Parent.SpaceZones)`, direkt vor `local byId`:

```lua
for _, def in SpaceZones.residents do
	table.insert(list, def :: ResidentDef)
end
```

### 1.7 `Logic/Index.luau`
In `completedSites` `Sites.list` durch `Sites.bookList` ersetzen. Sonst gibt das volle Starsea-Buch kein Glück.

### 1.8 `Types.luau` und `Logic/Defaults.luau`
`Profile`, hinter `capsules`:

```lua
	space: {
		photos: { [string]: boolean }, -- photo spots taken
		holes: { [string]: boolean }, -- wormhole ends touched: "<id>:a" and "<id>:b"
		races: { [string]: { day: number, medal: number, best: number } }, -- medal of that UTC day 0..3, best time ever
	},
```

`Defaults.profile()`: `space = { photos = {}, holes = {}, races = {} },`. Alte Spielstände ergänzt `Defaults.fill`. Der Lost Moon benutzt das vorhandene `stamps`.
Das Feld `landed` gehört zum Flug und steht in dessen Anleitung.

### 1.9 `Config/Strings.luau`
```lua
	-- Starsea
	["tide.solar_wind.start"] = "Solar Wind! Every rocket flies faster!",
	["tide.solar_wind.end"] = "The Solar Wind calms down.",
	["tide.nebula_bloom.start"] = "Nebula Bloom! Shoals grow bigger!",
	["tide.nebula_bloom.end"] = "The clouds close their petals.",
	["tide.comet_pass.start"] = "The big comet is here! {luck} luck!",
	["tide.comet_pass.end"] = "Bye bye, comet!",
	["space.tideNow"] = "{name} {time}",
	["space.tideNext"] = "{name} in {time}",
	["space.locked"] = "You need the {rocket}",
	["space.edge"] = "That's far! A {rocket} can go there.",
	["space.edgeLast"] = "This is the end of the Starsea. Wow!",
	["space.shoal"] = "Shoal of {name}",
	["space.shoalUnknown"] = "A shoal of ???",
	["space.shoal.in"] = "{name} twice as often! {luck} luck",
	["space.home"] = "Fly home",
	["space.dock"] = "Dock",
	["space.sellBuoy"] = "Sell here",
	["space.book.tide"] = "Loves {tide}",
	["space.whale.near"] = "It's Luma, the Star Whale!",
	["space.whale.feed"] = "Give a treat",
	["space.whale.thanks"] = "Luma sings! {luck} luck for {count} catches",
	["space.whale.full"] = "Luma is full. Come back later!",
	["space.comet.dust"] = "+{amount} comet dust",
	["space.race.start"] = "{name}: fly through the rings!",
	["space.race.done"] = "{medal}! {time}",
	["space.race.gold"] = "Gold",
	["space.race.silver"] = "Silver",
	["space.race.bronze"] = "Bronze",
	["space.hole.first"] = "A wormhole! Find its other end.",
	["space.hole.open"] = "The wormhole is open!",
	["space.photo"] = "Take a photo",
	["space.photo.done"] = "Beautiful! +{amount} Stardust",
	["space.first.lure"] = "Tap to lure an alien!",
	["space.first.sparkles"] = "Follow the sparkles!",
	["space.first.sell"] = "Sell at the harbour!",
```

Zonennamen und zweite Zeile (`greeting`) stehen in `SpaceZones`, wie bei den Orten.

### 1.10 `Tests/Config.spec.luau`
- `t.eq(#Aliens.list, 42, ...)` wird 62. `t.eq(hardCount, 2, ...)` wird 3.
- Sonst nichts. Alle neuen Arten erfüllen die Regeln (Wert 0,8 bis 1,4, eindeutiges Aussehen, erlaubte Extras). Von Hand nachgerechnet, nicht gelaufen.
- `Flight.spec` vergleicht Tempo, Reichweite, Mitte und Tore mit `SpaceZones`. Ändert man eine Zahl, dann immer in beiden Dateien.

## 2. Server und Client

### 2.1 Wo ist der Spieler? (wichtigster Punkt)
Der Flugdienst lässt `profile.site` im All auf dem **letzten Landeplatz**. Das ist gut: Wer im All geht, startet dort wieder.
Viele Dienste vergleichen aber `profile.site` mit dem Ort. Im All brauchen sie den tatsächlichen Ort. In `WorldMap.luau`:

```lua
-- Where the player really is: the Starsea has no saved site of its own.
function WorldMap.placeOf(player: Player, profile: Types.Profile): string
	local root = WorldMap.root(player)
	if root and SpaceZones.toRelative(root.Position).Magnitude <= SpaceZones.radius + 400 then
		return SpaceZones.siteId
	end
	return profile.site
end
```

`profile.site` durch `WorldMap.placeOf(player, profile)` ersetzen in: `ShardService` (Sync, Collect, Capsule, Spawn), `ResidentService` (drei Abstandsprüfungen),
`InventoryService` (zwei), `GearService` (zwei), `ConditionService.getContext` (Zweig für Spieler). **Nicht** in `TravelService`, `SightingService`, `MeteorService`.
Beim Wechsel zwischen All und Ort muss `ShardService` neu senden: auf `FlightService.entered` hören und `sync(player)` rufen.

Client, `State.getSite()`: Ist die Figur in der Starsea (gleiche Rechnung), `"starsea"` zurückgeben. Ändert sich das, `State.changed:Fire("site")` und `invalidateOdds()`.
Danach laufen Licht, Buch-Reiter, Wetteruhr und Bedingungen von allein.

### 2.2 `ShardService`
- `siteOf` läuft über `Sites.list`. Dort `Sites.bookList` nehmen, sonst findet er `Workspace.World.starsea` nicht.
- Für Shards mit `site == "starsea"` gilt `SpaceZones.shards.reach` (60) statt `N.reach`, im Client `SpaceZones.shards.pickup` (16) statt `pickup`. Für Kapseln dasselbe.

### 2.3 `ConditionService`
`local SpaceZones = require(Shared.Config.SpaceZones)`. In `getState` vor dem `return`:

```lua
	local tide = SpaceZones.tideAt(now)
	if tide.active then
		weather[SpaceZones.siteId] = { id = tide.active, left = tide.left }
	end
	nextWeather[SpaceZones.siteId] = tide.nextIn
```

In `step` läuft die Schleife über `Sites.planets.list`. Davor eine Liste bauen, die zusätzlich `Sites.planets.byId.starsea` enthält, und über diese laufen.
Sonst kommt bei Gezeiten keine Meldung. `Conditions.weather.list` bleibt unverändert.

### 2.4 `WorldMap.isAtKiosk`
Im All sitzt man im Schiff. Für `siteId == "starsea"` gilt statt `Economy.kioskRange` der Wert `SpaceZones.station.dockRange` (60), bei Bojen `buoyRange` (60).
Auf der Station zu Fuß reichen 60 ebenfalls.

### 2.5 Neuer Dienst `Services/SpaceService` (Regeln für Glück und Chancen)
Die Haken von `CatchService` reichen. Kern:

```lua
local function shoalFor(player: Player): SpaceZones.Shoal?
	local position = FlightService.getPosition(player)
	local profile = ProfileOps.get(player)
	if position == nil or profile == nil then
		return nil
	end
	return SpaceZones.shoalNear(SpaceZones.toRelative(position), now(), profile.gear.rocket)
end

CatchService.addRule({
	luck = function(player: Player, spotId: string): number
		if SpaceZones.byId[spotId] == nil then
			return 0
		end
		return SpaceZones.spotLuck(spotId, shoalFor(player) ~= nil, isWhaleFriend(player), WorldEvents.hidden.luck)
	end,
	odds = function(player: Player, spotId: string, base: Types.OddsTable): Types.OddsTable?
		if SpaceZones.byId[spotId] == nil then
			return nil
		end
		local odds = SpaceZones.withTide(base, SpaceZones.tideAt(now()).active)
		local shoal = shoalFor(player)
		return if shoal and shoal.zone == spotId then SpaceZones.withShoal(odds, shoal.alien) else odds
	end,
})
```

- `now()` ist `Workspace:GetServerTimeNow()` plus der Test-Versatz `SP_DebugTimeOffset`, genau wie im `ConditionService`. Sonst passen Uhr und Chancen im Test nicht zusammen.
- Die Ziehung passiert bei `Catch.Begin`. Endet der Schwarm danach, zählt der Fang trotzdem.
- **Achtung doppelt:** `HiddenSpotService` gibt für `hidden = true` schon Glück. Dort Zonen aus `SpaceZones.byId` überspringen, sonst hat der Lost Moon +50 %.
- Lost Moon entdecken: Wird `FlightService.getZone(player)` zum ersten Mal `space_lost_moon`, dann `Sighting.discover(profile.stamps, "space_lost_moon")`, `Sighting.discoveryReward("starsea")` zahlen,
  `Hidden.Found` senden und `ResidentService.onSpotDiscovered(player, "starsea", "space_lost_moon")` rufen. Der Zähler `HiddenSpotService.countFound` läuft über `Sites.spots.list`,
  er braucht für `starsea` einen eigenen Zweig (0 oder 1), sonst zählt ein früher Fund nicht für Captain Wick.
- Der Client trägt dieselbe Regel mit `State.addRule` ein (Position des eigenen Schiffs) und ruft `State.refreshOdds()`, wenn sich Schwarm oder Gezeit ändert. Anzeige und Wurf sind dann gleich.

### 2.6 Neue Remotes (Client sendet nur Absicht)
| Name | Richtung | Prüfung auf dem Server |
|---|---|---|
| `Space.FeedWhale()` | C→S, Antwort | Abstand zu `toWorld(whaleAt(now))` höchstens `feedRange`, 20 Minuten Pause, ein Leckerli vorhanden. Zieht das aktive ab, sonst das billigste |
| `Space.Photo(id)` | C→S, Antwort | Abstand höchstens `photos.range`, noch nicht gemacht |
| `Space.Wormhole(id)` | C→S, Antwort | nah an einem Ende, Rakete reicht, beide Enden berührt. Dann `FlightService.warp` |
| `Space.State(info)` | S→C | Glück durch Luma, Medaillen |

**Rennen und Komet brauchen keinen Aufruf.** Der Server sieht die Schiffsposition selbst: Ringe in Reihenfolge (Abstand `ringRadius` + 30), Zeit vom ersten Ring bis wieder zum ersten.
Bei 240 Studs/s und 0,2 s Takt sind das 48 Studs je Schritt. Darum die **Strecke** zwischen zwei Positionen gegen den Ring prüfen, nicht nur den Punkt.
Kometenstaub: je Sekunde prüfen, ob das Schiff im Schweif ist, `dustPerSecond` sammeln, beim Ende auf einmal gutschreiben.

### 2.7 Tempo im Solar Wind
`FlightSim.limits(level, inSpace, speedMult)` kennt den Faktor schon. Der Client gibt `SpaceZones.tides.byId[active].speedMult` mit. Der Server erlaubt bis 1,2 immer.

## 3. Welt: `Workspace.World.starsea`
Alle Positionen in `SpaceZones` sind relativ, in der Welt immer `SpaceZones.toWorld(...)`.

| Tag | Attribute | Woher |
|---|---|---|
| `SpaceZone` | `ZoneId`, `Radius`, `MinRocket`, **`Inner`** (liest der Flugdienst) | `SpaceZones.list`, je Zone ein unsichtbarer Part in der Mitte. `space_open` bekommt keinen |
| `LandingGate` | `SiteId`, `MinRocket`, `Radius` | `SpaceZones.gates.list` |
| `LandingPad` | `SiteId = "starsea"`, `PadId = "station_1"` bis `"station_6"` | `DockPoint_1..6` der Station |
| `SpaceSpot` | **`SpotId`**, `Radius`, `MinRocket` | vorerst **nicht setzen**. Schwärme rechnet jeder selbst aus. Der Tag ist für feste Sonderstellen später |
| `Kiosk` | an der Station normal, an Bojen `KioskKind = "bot"` | `station.position`, `buoyPosition(zoneId)` |
| `ShardPoint` | `Kind`, `Count = 6`, `Spacing` 14 (trail) oder 12 (cluster), `Exact = true` | `shardFrames(zoneId)` |
| `CapsulePoint` | `District`, `CapsuleId` = Nummer in der Liste | `capsulePoints` |
| `Resident` | `ResidentId` | die vier aus `SpaceZones.residents`, auf dem Platz der Station |

- Zonen-, Tor- und Pad-Parts müssen für den Server immer da sein. Für Clients `ModelStreamingMode = Persistent`, sonst fehlen ferne Ziele auf dem Schirm.
- **Kein Tag `CatchSpot` im All.** `SpotController` und `WorldMap.zone` messen waagerecht mit 20 Studs Höhe, das passt nur am Boden.
- **Planetengröße passt noch nicht:** `world/space/Globes.luau` baut Kugeln mit 700 und 800 Studs Radius. `SpaceZones` und `Flight` rechnen mit 420. Entweder die fertigen Modelle
  mit `Model:ScaleTo(420 / 700)` und `ScaleTo(420 / 800)` verkleinern (einfach, empfohlen für den Graubau), oder der Kopf entscheidet sich für große Kugeln. Dann müssen Zonen, Tore, Rennen
  und Reichweiten neu gerechnet werden.
- Die Lichtsäule der Tore darf dann nur 160 Studs über den Boden reichen (`Beacons`, Option `height`), denn die Tore stehen 580 Studs von der Planetenmitte entfernt.
- Kulisse und Himmel der Landeplätze vom All aus ausblenden (Licht-Controller, Ordner `Backdrop`).

## 4. UI
| Teil | Was | Daten |
|---|---|---|
| **Zonenbanner** | 2,5 s oben in der Mitte: Name, Zeile darunter `greeting`, Farbe der Zone. Je Zone höchstens alle 60 s. Während eines Fangs warten | `FlightZone` (Spieler-Attribut), `SpaceZones.byId` |
| **Gezeitenuhr** | ersetzt im All die Tag/Nacht-Pille: Symbol, Name, Zeit. Tippen zeigt `blurb` und die Lieblinge | `tideAt(now)` |
| **Schwarm-Marke** | Symbol am Bildrand mit Entfernung, nur `lane <= Rakete + 1`. Unbekannte Art als Schatten | `shoalsAt(now)` |
| **Ziele** | kleine Marken für Heimat, Station, gesperrte Zonen (Schloss, Name der Rakete). Höchstens 4 zugleich | `gates`, `station`, `list` |
| **Fly home** | fester Knopf, 64 px, immer sichtbar im All | Flug-Controller |
| **Buch** | Reiter „Starsea“: `Book.luau` an vier Stellen `Sites.list` durch `Sites.bookList` ersetzen (`hasReward`, Reiterbreite, zwei Schleifen in `build`). Ein fünfter Reiter ist am Handy eng: kürzerer Text oder nur Symbol | `Sites.bookList` |
| Buch, Karte einer Art | Zeile „Loves Solar Wind“ | `SpaceAliens.tides[id]`, `Strings "space.book.tide"` |
| Verstecktes | Lost Moon zeigt „A secret spot“, bis der Stempel da ist. `HiddenSpotController.shouldMark` sollte das über `SpotDef.hidden` schon können, bitte prüfen | |
| Kiosk, Rakete | „New places“ statt „New place“: Ort und neue Zonen | `SpaceZones.list` mit `minRocket == tier` |
| Symbole | `Kit` braucht Bilder oder Zeichen für `solar_wind`, `nebula_bloom`, `comet_pass`, sonst erscheint „?“ | |

Beutel, Enthüllungskarte, Chancenfenster und Porträts lesen `Sites.byId[alien.site]`. Das klappt durch 1.2. Bitte einmal ansehen.
Die Variante heißt überall „Stardusted“, auch im Buch-Stern.

## 5. Testliste
**Automatisch:** `tools/run_tests.luau`. Erwartet: `Space.spec`, `Flight.spec`, `Config.spec` (nach 1.10), `Luck.spec`, `LivingWorld.spec`, `Townsfolk.spec` grün.
Zuerst ohne Abschnitt 1 laufen lassen: Dann darf in `Space.spec` nur „Starsea is part of Sites and Aliens“ rot sein.

**Von Hand im Playtest:**
1. Galerie der 20 Arten: jede bei 64 px erkennbar, Vastara groß und ruhig, nicht gruselig.
2. Startrakete: Orbit, Hafen und offenes All fangbar. In den Nebel fliegen: freundlicher Hinweis, `Catch.Begin` antwortet `far` oder `locked`, nie ein Fang.
3. Fang im Flug: Schiff bremst, Karte erscheint, Weiterfliegen klappt. Abbrechen gibt das Leckerli zurück.
4. Mit `SP_DebugTimeOffset` alle drei Gezeiten ansehen. Uhr, Meldung, Chancenfenster und Wurf passen zusammen.
5. Zwei Clients: gleicher Schwarm am gleichen Ort, gleiche Art. Drinnen steht +25 % im Chancenfenster, draußen nicht.
6. Vastara: nur in The Quiet Deep und nur im Comet Pass über 0 %. Mit `forceNext` einmal fangen.
7. Beutel voll im Nebel: an der Boje verkaufen, ohne auszusteigen. Werkzeuge kaufen geht nur an der Station.
8. Im All Spiel verlassen und neu beitreten: Start am letzten Landeplatz, Beutel und Leckerli vollständig.
9. Splitter bei voller Fahrt einsammeln (Anfragen-Grenze von `ShardService` beachten: 30 auf einmal, 5 je Sekunde).
10. Rennen: ein Ring ausgelassen zählt nicht als fertig. Zweite Medaille am selben Tag zahlt nur die Differenz.
11. Luma füttern ohne Leckerli, zu weit weg, zweimal hintereinander: jedes Mal freundliche Absage.
12. Lost Moon finden: eine Belohnung, Auftrag von Captain Wick wird fertig, Glück +25 % und nicht +50 %.
13. Handy-Ansicht 844 × 390: Banner, Uhr, Marken und drei Knöpfe überdecken sich nicht.
14. Leistung mit vier Schiffen an der Station messen.

## 6. Annahmen
- `ShardPoint` mit `Exact = true` schwebt im All richtig (so steht es in `ShardService`).
- `Random.new(seed)` liefert auf Server und Client dieselbe Folge. `Shards.pickCapsules` baut nur auf dem Server darauf, die Schwärme auf beiden Seiten. Test 5 prüft es.
- Auto-Fang und Schnellfang hängen nur an `spotId` und laufen im All mit.
- Der Flugdienst war beim Schreiben noch in Arbeit. Grundlage sind `FlightService`, `FlightSim` und `Config/Flight`, Stand heute Abend.
