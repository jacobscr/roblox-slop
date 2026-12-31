# Integration: Welt-Ereignisse (Sichtungen, Sternschnuppen, versteckte Stellen)

Stand 31.12.2026. Neue Dateien, **noch nie gelaufen** (hier gibt es kein Luau). Bestehende Dateien wurden nicht angefasst. Dieses Blatt enthält alles, was darin zu ändern ist.
Reihenfolge: Abschnitt 1 komplett einbauen, Sync, Tests, dann Zonen setzen (Abschnitt 2), dann Playtest (Abschnitt 5). Abschnitt 4 (UI) kann später kommen, bis dahin erscheinen einfache Toasts.

| Neue Datei | Aufgabe |
|---|---|
| `shared/Config/WorldEvents` | alle Zahlen |
| `shared/Logic/Sighting` | reine Regeln: Auswahl, `boost`, Uhren, Stempel |
| `shared/Tests/WorldEvents.spec` | Tests. Der letzte Block ist rot, bis 1.2, 1.3 und 1.4 eingebaut sind |
| `server/Services/SightingService`, `MeteorService`, `HiddenSpotService` | Ablauf auf dem Server |
| `client/Controllers/SightingController`, `MeteorController`, `HiddenSpotController` | Darstellung, Werte für die UI |

**Kein einziger neuer Remote geht vom Client zum Server.** Auslösen, Abstand, Zeit und Belohnung bestimmt nur der Server.

## 1. Änderungen an bestehenden Dateien

### 1.1 `src/shared/Net.luau`
In `list` hinter `World.Conditions` einfügen. S2C-Remotes haben kein `rate`:

```lua
	{
		name = "Sighting.State",
		kind = "event",
		direction = "S2C",
		-- { site, spot, district, alien, rarity, position, radius, endsAt, revealed, used, fresh, ended = false }
		-- or { site, ended = true }
		args = { { name = "state", type = "table" } },
	},
	{
		name = "Meteor.State",
		kind = "event",
		direction = "S2C",
		-- { id, site, district, center, startsAt, endsAt, glow, touch, impacts = { { at, position, shards } }, taken = { index } }
		-- or { site, ended = true } on arrival when nothing is falling
		args = { { name = "shower", type = "table" } },
	},
	{
		name = "Meteor.Collected",
		kind = "event",
		direction = "S2C",
		args = { { name = "info", type = "table" } }, -- { id, index, amount }; only without a ShardService
	},
	{
		name = "Hidden.Found",
		kind = "event",
		direction = "S2C",
		args = { { name = "info", type = "table" } }, -- { spot, amount, found, total }
	},
```

`endsAt`, `startsAt` und `at` sind Zeiten von `Workspace:GetServerTimeNow()`.

### 1.2 `src/shared/Types.luau`
In `SpotDef` (`hidden` ist neu):

```lua
export type SpotDef = { id: string, site: string, name: string, pool: { string }, hidden: boolean? }
```

In `Profile`, hinter `quests`:

```lua
	stamps: { [string]: boolean }, -- hidden catch spots this player has found, by spot id
```

In `LuckSources`, hinter `index`:

```lua
	hidden: number?, -- hidden catch spot
```

### 1.3 `src/shared/Logic/Defaults.luau` und `Logic/Luck.luau`
`Defaults.profile()`, hinter `quests = ...`:

```lua
		stamps = {},
```

Mehr braucht das Speichern nicht: `DataPort` liest die Schlüssel aus `Defaults.profile()`, alte Spielstände ergänzt `Defaults.fill`.

`Luck.sources` bekommt einen fünften, freiwilligen Wert:

```lua
function Luck.sources(
	stats: Types.GearStats,
	weatherId: string?,
	buddyNear: boolean,
	completedSites: number,
	spotLuck: number?
): Types.LuckSources
```

in der zurückgegebenen Tabelle hinter `index = ...`:

```lua
		hidden = spotLuck or 0,
```

und in `Luck.total` hinter `+ (sources.index or 0)`:

```lua
		+ (sources.hidden or 0)
```

### 1.4 `src/shared/Config/Sites.luau`
Oben zu den `require`-Zeilen:

```lua
local WorldEvents = require(script.Parent.WorldEvents)
```

Direkt **hinter** der Schleife, die `spotById` aus `spotList` füllt:

```lua
-- One reserved spot per site for sightings (Services/SightingService). Only in byId, never in the lists,
-- so signs, the alien book and the guide do not know it. Mythics stay at their own spot.
for _, site in list do
	local id = site.id .. WorldEvents.sighting.spotSuffix
	local pool: { string } = {}
	for _, alien in Aliens.list do
		if alien.site == site.id and alien.rarity ~= "mythic" then
			table.insert(pool, alien.id)
		end
	end
	spotById[id] = { id = id, site = site.id, name = "Sighting", pool = pool }
end
```

Damit kennen `CatchService`, `WorldMap`, `SpotController`, `State`, `Roll` und `UI/Odds` die Stelle ohne weitere Änderung.
Versteckte Stellen in `spotList` bekommen `hidden = true`. Das Attribut an der Zone allein reicht dem Server, aber der Client kennt es erst, wenn die Stelle gestreamt ist.

### 1.5 `src/shared/Config/Strings.luau`

```lua
	-- World events
	["luck.hidden"] = "Hidden spot",
	["sighting.start"] = "A {rarity} alien is here! Follow the light!",
	["sighting.title"] = "{rarity} alien spotted!",
	["sighting.place"] = "{district}, {distance} studs",
	["sighting.time"] = "{time} left",
	["sighting.unknown"] = "???",
	["meteor.soon"] = "Look up! A star shower is coming!",
	["meteor.place"] = "Star shower: {district} in {time}",
	["meteor.now"] = "Stars are falling: {district}!",
	["hidden.found"] = "Secret spot found! +{amount} Stardust",
	["hidden.title"] = "You found {name}!",
	["hidden.count"] = "{found} / {total} secret spots",
	["hidden.unknown"] = "A secret spot",
```

### 1.6 `src/server/Services/CatchService.luau`
Hinter `local forced ... = {}` einfügen:

```lua
-- Rules of other services for single spots (sightings, hidden spots). None of these functions may yield.
export type SpotRule = {
	allow: ((player: Player, spotId: string) -> string?)?, -- an error code refuses the lure
	luck: ((player: Player, spotId: string) -> number)?, -- added to the luck as source "hidden"
	odds: ((player: Player, spotId: string, base: Types.OddsTable) -> Types.OddsTable?)?, -- nil = unchanged
	-- last word on what was drawn; not asked for the very first catch of a player
	settle: ((
		player: Player,
		spotId: string,
		alien: string,
		size: Types.SizeId,
		shiny: boolean,
		variant: boolean
	) -> (string, Types.SizeId, boolean, boolean))?,
}
local rules: { SpotRule } = {}

function CatchService.addRule(rule: SpotRule)
	table.insert(rules, rule)
end
```

In `begin`, direkt **hinter** dem Block mit `error = "far"`:

```lua
	local spotLuck = 0
	for _, rule in rules do
		local refused = if rule.allow then rule.allow(player, spotId) else nil
		if refused then
			return { ok = false, error = refused }
		end
		spotLuck += if rule.luck then rule.luck(player, spotId) else 0
	end
```

Den Aufruf von `Luck.sources` um `spotLuck` ergänzen:

```lua
		Luck.sources(stats, conditions.weather, buddyNear(player), Index.completedSites(profile.claimed), spotLuck)
```

Den `else`-Zweig `alienId, size, shiny, variant = Roll.catch(rng, spotId, ctx)` ersetzen (der `forced`-Block bleibt **dahinter**):

```lua
	else
		local odds = Luck.odds(spotId, ctx)
		for _, rule in rules do
			odds = if rule.odds then rule.odds(player, spotId, odds) or odds else odds
		end
		alienId, size, shiny, variant = Roll.withOdds(rng, odds, ctx)
		for _, rule in rules do
			if rule.settle then
				alienId, size, shiny, variant = rule.settle(player, spotId, alienId, size, shiny, variant)
			end
		end
	end
```

### 1.7 `src/server/Main.server.luau`
In `SERVICES` hinter `"GiftService"` (und hinter `"ShardService"` und `"ResidentService"`, falls es sie gibt), vor `"DebugService"`:

```lua
	"SightingService", -- MeteorService asks it who is on a site
	"MeteorService",
	"HiddenSpotService",
```

`MeteorService` verbindet sich selbst mit `ShardService.spawnCluster`, `HiddenSpotService` selbst mit `ResidentService.setDiscoveredCount` und `onSpotDiscovered`. Das darf nicht zusätzlich in anderen Dateien verdrahtet werden, sonst zählt es doppelt.

### 1.8 `src/server/Services/DebugService.luau` (nur Studio, für den Playtest)

```lua
local MeteorService = require(script.Parent.MeteorService)
local SightingService = require(script.Parent.SightingService)
```

in `actions`:

```lua
	-- sighting, alienId?: starts one at the player's site now
	sighting = function(_player: Player, profile: any, alienId: any): any
		return SightingService.force(profile.site, alienId)
	end,
	-- meteor: a shower at the player's site, first impact after the normal warning
	meteor = function(_player: Player, profile: any): any
		return MeteorService.force(profile.site)
	end,
```

### 1.9 `src/client/State.luau`
Hinter der Funktion `invalidateOdds` einfügen:

```lua
-- Client side of CatchService.addRule: the display has to use the same rules as the draw.
export type SpotRule = {
	luck: ((spotId: string) -> number)?,
	odds: ((spotId: string, base: Types.OddsTable) -> Types.OddsTable?)?,
}
local rules: { SpotRule } = {}

function State.addRule(rule: SpotRule)
	table.insert(rules, rule)
	invalidateOdds()
end

-- For controllers whose rule changed its mind (sighting started, caught, over).
function State.refreshOdds()
	invalidateOdds()
end

local function spotLuck(forSpot: string?): number
	local sum = 0
	if forSpot then
		for _, rule in rules do
			sum += if rule.luck then rule.luck(forSpot) else 0
		end
	end
	return sum
end
```

`getLuckSources` und `getLuck` ersetzen:

```lua
function State.getLuckSources(siteId: string?, forSpot: string?): Types.LuckSources
	local weather = State.getWeather(siteId)
	local completed = if profile then Index.completedSites(profile.claimed) else 0
	return Luck.sources(State.getStats(), weather, buddyNear, completed, spotLuck(forSpot))
end

function State.getLuck(siteId: string?, forSpot: string?): number
	return Luck.total(State.getLuckSources(siteId, forSpot))
end
```

In `getOdds` `luck = State.getLuck(spot.site),` durch `luck = State.getLuck(spot.site, id),` ersetzen und direkt hinter dem Aufruf von `Luck.odds(...)`:

```lua
	for _, rule in rules do
		odds = if rule.odds then rule.odds(id, odds) or odds else odds
	end
```

### 1.10 `src/client/Main.client.luau`
Am Ende von `ORDER`, hinter `"GuideController"`:

```lua
	"SightingController", -- listens to CatchController
	"MeteorController",
	"HiddenSpotController",
```

### 1.11 `src/client/UI/Odds.luau`
- `SOURCES` um `"hidden"` ergänzen.
- `drawLuck(site: string)` wird `drawLuck(site: string, spot: string)`. Darin beide Male `State.getLuckSources(site, spot)`, der Aufruf heißt `drawLuck(spot.site, spot.id)`.

### 1.12 `src/client/Controllers/GuideController.luau`
Der Pfeil darf keine unentdeckte Stelle verraten:

```lua
local HiddenSpotController = require(script.Parent.HiddenSpotController)
```

und in `spotTarget` `if anchor then` durch `if anchor and HiddenSpotController.shouldMark(spotId) then` ersetzen.

### 1.13 Freiwillig: Hinweis eines Bewohners
`SightingService.getActive(siteId)` liefert `{ site, district, alien, rarity, position, endsAt }` oder `nil`. Signale: `started(info)`, `ended(siteId)`.

## 2. Was der Weltbau setzt

Alle Teile liegen unter `Workspace.World.<siteId>`, sind `Anchored`, unsichtbar und haben `CanCollide`, `CanTouch` und `CanQuery` aus.

| Tag | Teil | Attribute | Regeln |
|---|---|---|---|
| `SightingZone` | BasePart über freiem Boden | `District` (Anzeigename) | Die Stelle entsteht unter der **Mitte**. Rundum 16 Studs frei und fast eben, kein Wasser, mindestens 40 Studs zu jeder anderen Fangzone. Unterkante höchstens 40 Studs über dem Boden, nichts Festes zwischen Oberkante und Boden. Empfehlung: 8 bis 12 je Ort, mindestens eine je Viertel |
| `MeteorZone` | großer Quader, zum Beispiel 80 × 30 × 80 | `District` | Einschläge nur **innerhalb** des Quaders: Oberkante unter den Baumkronen und Dächern, Unterkante unter dem tiefsten Boden. Empfehlung: eine je Viertel |
| `CatchSpot` (wie bisher) | `Zone` | dazu `Hidden = true` | Stelle auch in `Config/Sites`, dort `hidden = true`. Mitte 6 Studs über dem Boden. Der Fund zählt im `Radius` und bis 10 Studs Höhenunterschied, also nicht vom Dach der Grotte aus |
| `HiddenMark` | einzelnes Part, Beam, Licht, Emitter, Decal, Gui oder Prompt, **kein Model** | `SpotId` | unsichtbar, bis der Spieler die Stelle gefunden hat |

- Versteckte Stellen bekommen **keinen** `Beacon`, sonst zeigt der `AmbientController` die Lichtsäule. Dafür ist `HiddenMark` da.
- `District` fehlt: Es geht, die UI bekommt dann `""`.
- Fehlen alle Zonen, meldet jeder Dienst das einmal je Ort und lässt das Ereignis aus.
- Der Server legt je Sichtung das Model `<siteId>_sighting` mit `Zone` und `AlienAnchor` an. `Zone` trägt `SpotId`, `Radius`, `Temporary = true`, `Rarity`, `ExpiresAt`. Nichts davon speichern oder vorbauen.

## 3. Regeln und Zahlen

**Sichtung.** Die erste nach 60 bis 120 s, danach 150 bis 240 s Pause. Die Uhr läuft nur, solange jemand mit beendetem Tutorial am Ort ist. Dauer 90 s. Stufe: Selten 65, Episch 27, Legendär 8 (Gewichte, nur Stufen mit gerade verfügbarer Art). Mythische kommen nie.
- `Sighting.boost(odds, alien)`: Das sichtbare Alien bekommt 90 % (Selten), 70 % (Episch) oder 50 % (Legendär). Alle anderen teilen sich den Rest im Verhältnis der normalen Tabelle, also mit dem Glück des Spielers. Dieselbe Funktion nutzen Server und Anzeige.
- Je Spieler gibt es **einen** erhöhten Fang je Sichtung. Er wird beim ersten Locken gewürfelt und bleibt nach Flucht oder „Back“ gleich. Sonst könnte man bis Legendär neu würfeln. Ein Leckerli, das erst danach aktiviert wird, ändert ihn nicht.
- Nach dem ersten erfolgreichen Fang geht das Alien für diesen Spieler weg, die Stelle hat für ihn normale Chancen. Der allererste Fang eines Kontos ist immer gewöhnlich und verbraucht nichts.
- Nach Ablauf darf niemand mehr locken (`expired`). Ein offener Fang darf noch höchstens 60 s zu Ende gespielt werden, so lange bleibt die Zone.
- Gemerkt wird je Benutzer-ID, neu Beitreten setzt nichts zurück.

**Sternschnuppen.** Alle 900 s je Ort, die vier Orte je 225 s versetzt, nach der globalen Serveruhr. Ansage 20 s vorher, 12 Einschläge in 25 s, je 3 bis 5 Splitter.
- Signal: `MeteorService.onImpact(siteId: string, position: Vector3, shardCount: number)`, einmal je Einschlag, im Moment des Aufschlags (bis 0,25 s später), `position` auf dem Boden. Kommt nicht, wenn niemand am Ort ist.
- `ShardService.spawnCluster(siteId, position, shardCount)` wird automatisch verbunden. Nach dessen Zahlen (4 je Splitter) sind das im Schnitt rund 190 Stardust × `rocketMult`, wenn jemand alles einsammelt.
- Ohne `ShardService`: Wer dem Leuchten bis auf 7 Studs nahe kommt, erhält Splitter × 2 × `rocketMult`, je Einschlag einmal.

**Versteckte Stellen.** +25 % Glück als eigene Quelle, unter der Obergrenze von +300 %. Fund: 150, 400, 1.000 oder 2.000 Stardust je nach Ort, einmal je Stelle, Stempel in `profile.stamps[spotId]`. Signal: `HiddenSpotService.discovered(player, spotId)`.

## 4. Was die UI-Schicht liefern muss

Vorher zeigen die Controller einfache Toasts. Wer ein eigenes Banner baut, ruft beim Start einmal `attachBanner()` des Controllers auf, dann entfällt dessen Toast.

| Element | Quelle | Inhalt |
|---|---|---|
| **Banner Sichtung** | `SightingController.changed(view?)`, `getActive()`. Zwei- bis viermal je Sekunde `getSecondsLeft()` und `getDistance()` | Titel `sighting.title`, Farbe, Symbol und Wort der Stufe, Viertel, Entfernung, Restzeit (`Format.time`). Name nur bei `view.revealed` oder bekannter Art, sonst `sighting.unknown`. Weg bei `nil` oder `view.used` |
| **Kompasspfeil** | `SightingController.getTarget()`, sonst `MeteorController.getTarget()` → `{ kind, position, color }?` | Pfeil am Bildschirmrand, unter 25 Studs ausblenden. Nur wenn `GuideController.isRunning()` falsch ist |
| **Warnung Sternschnuppen** | `MeteorController.changed(view?)`, `getView()` → `{ phase, secondsLeft, district, position }` | `warning`: `meteor.place` mit Countdown. `falling`: `meteor.now` |
| **Fund-Fanfare** | `HiddenSpotController.discovered({ spot, name, amount, found, total })` | `hidden.title`, `hidden.found`, `hidden.count` |
| **Schilder, Buch, Karte** | `HiddenSpotController.shouldMark(spotId)`, neu zeichnen bei `State.changed("stamps")` | Bei `false` nur `hidden.unknown`, kein Ort |

Während des Tutorials (`State.getTutorialStep() < 6`) kein Banner und kein Pfeil. Optional: `MeteorController.impact(position)` und `collected(amount, position)`.

Töne: Es werden vorhandene Cues benutzt (`rarity.*`, `catch.notice`, `catch.land`, `catch.curious`, `catch.new`, `ui.coins`). Eigene Klänge sind Feinschliff.

## 5. Playtest

Vorbereitung: 1.1 bis 1.12 eingebaut, `tools/run_tests.luau` grün, in `pompom_meadow` mindestens zwei `SightingZone`, eine `MeteorZone` und eine versteckte Fangzone. `debug(...)` und `call(...)` wie in `docs/test-plan-server.md`. Tutorial vorher fertig: `debug("set", "tutorial", 6)`.

| # | Schritt | Erwartet |
|---|---|---|
| 1 | Start | „started“ für alle drei Dienste, keine `[StarPals]`-Warnung |
| 2 | `debug("sighting", "hummbo")` | `true`. Lichtsäule von überall sichtbar, Toast und Ton. Model `pompom_meadow_sighting` mit den Attributen aus Abschnitt 2 |
| 3 | Hinlaufen | dunkles Alien mit blauer Kontur, dreht sich um, hüpft. Ring liegt auf dem Boden. Fangknopf erscheint |
| 4 | „Chances“ öffnen | Hummbo 90 %, Summe 100 % |
| 5 | Fangen | Alien verschwindet, solange die eigene Fang-Anzeige läuft. Nach Erfolg: weg, halbe Lichtsäule, Chancen wieder normal |
| 6 | Neue Sichtung, 80 s warten, dann locken und nach Ablauf fertig fangen | Der Fang gelingt. Danach ist das Model weg, spätestens 60 s nach Ablauf |
| 7 | 20-mal `debug("sighting", "solmellow")`, je ein Fang | etwa die Hälfte Solmellow |
| 8 | Ohne Debug 2 Minuten warten | erste Sichtung kommt von selbst |
| 9 | `debug("meteor")` | Ansage, nach 20 s 12 Einschläge in 25 s, Splitter vom `ShardService` an jedem, keiner schwebt oder liegt auf einem Baum |
| 10 | Während des Schauers wegfliegen und zurück | keine Reste am anderen Ort. War man allein, ist der Schauer nach der Rückkehr beendet. Ist ein zweiter Spieler geblieben, läuft er weiter |
| 11 | Versteckte Stelle betreten | einmal Fanfare, +150, `debug("get").stamps` gesetzt, `HiddenMark` sichtbar, „Hidden spot +25%“ bei den Chancen |
| 12 | Verlassen, zurück, neu beitreten, wieder betreten | keine zweite Belohnung |
| 13 | Reduzierte Bewegung an | keine Flugspuren, Alien hüpft nicht, weniger Partikel |

**Missbrauch**

| # | Versuch | Erwartet |
|---|---|---|
| A1 | `call("Catch.Begin", "pompom_meadow_sighting")` ohne Sichtung oder von weit weg | `far` |
| A2 | dasselbe an der Stelle, nach Ablauf, während ein anderer noch fängt | `expired` |
| A3 | an der Sichtung fünfmal locken und mit `Catch.Finish(token, {})` abbrechen | immer dieselbe Seltenheit |
| A4 | nach dem Fang neu beitreten und wieder hingehen | `used` bleibt, normale Chancen |
| A5 | `call("Catch.Begin", "glimmer_lake_sighting")` von Bubble Meadow aus | `far` |
| A6 | `call("Index.Claim", "spot:pompom_meadow_sighting")` | `invalid` |
| A7 | Client setzt `Hidden`, `Radius` oder `ExpiresAt` an seiner Kopie der Zone | Server unverändert, keine Belohnung |
| A8 | auf dem Dach über einer Grotte stehen (mehr als 10 Studs) | kein Fund |
| A9 | alle Zonen löschen | je Ort und Dienst höchstens eine Warnung, Spiel läuft weiter |

Nicht abgedeckt: Wer seine Figur per Exploit teleportiert, erreicht Sichtungen und versteckte Stellen ebenso wie heute jede Fangstelle. Dagegen hülfe nur eine allgemeine Bewegungsprüfung.

## 6. Beim Vergrößern beachten (nicht Teil dieser Dateien)
Bei 600 × 600 Studs sind bestehende Grenzen zu knapp: `SITE_RADIUS = 260` im `AmbientController`, `ARRIVE_RADIUS = 250` im `TravelController`. `ON_SITE_RANGE = 400` im `TravelService` ist kleiner als der Weg in eine Ecke (bis 424 vom Zentrum, vom `Spawn` aus mehr).
