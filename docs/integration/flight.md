# Integration: Fliegen und Landen

Stand 31.12.2026. Neue Dateien, **noch nie gelaufen**. Bestehende Dateien wurden nicht angefasst, alle Änderungen stehen hier.
Entwurf und Gründe: `docs/weltraum/TECHNIK-FLUG.md`. Für das volle All zuerst `space-data.md`, Abschnitt 1. Der Graubau-Test (Abschnitt 5) braucht davon nur 1.1 bis 1.3.

## 1. Vertragsdateien

### 1.1 `Shared/Net.luau`
Vor `Data.Sync`:

```lua
	{
		name = "Flight.Board",
		kind = "function",
		direction = "C2S",
		args = { { name = "padId", type = "string", maxLength = MAX_ID_LENGTH } },
		rate = { calls = 3, per = 3 },
	},
	{ name = "Flight.Leave", kind = "function", direction = "C2S", args = {}, rate = { calls = 4, per = 2 } },
	{
		name = "Flight.Enter",
		kind = "function",
		direction = "C2S",
		args = { { name = "siteId", type = "string", maxLength = MAX_ID_LENGTH } },
		rate = { calls = 3, per = 3 },
	},
	{ name = "Flight.Exit", kind = "function", direction = "C2S", args = {}, rate = { calls = 3, per = 3 } },
	{
		name = "Flight.Land",
		kind = "function",
		direction = "C2S",
		args = { { name = "padId", type = "string", maxLength = MAX_ID_LENGTH } },
		rate = { calls = 6, per = 3 },
	},
	{
		name = "Flight.Autopilot",
		kind = "function",
		direction = "C2S",
		args = { { name = "siteId", type = "string", maxLength = MAX_ID_LENGTH } },
		rate = { calls = 3, per = 3 },
	},
	{ name = "Flight.Home", kind = "function", direction = "C2S", args = {}, rate = { calls = 5, per = 5 } },
	{
		name = "Flight.State", -- the server moved or ended the flight
		kind = "event",
		direction = "S2C",
		args = { { name = "info", type = "table" } }, -- { reason = "corrected" | "warped" | "ended", position?, look? }
	},
```

### 1.2 `Shared/Types.luau` und `Logic/Defaults.luau`
In `Profile`: `landed: { [string]: boolean }, -- sites where the player has landed by rocket or star map`
In `Defaults.profile()`: `landed = { [Sites.startSite] = true },`

Alte Spielstände ergänzt `Defaults.fill`. Den gespeicherten Ort trägt `FlightService` beim Laden selbst ein.
**Achtung:** Wer vor dem Update an mehreren Orten war, muss sie einmal neu anfliegen. Wer das nicht will, setzt beim Laden jeden Ort, von dem ein Alien im Buch steht.

### 1.3 `Config/Strings.luau`
```lua
	-- Flight
	["flight.board"] = "Fly",
	["flight.board.object"] = "Your rocket",
	["flight.boost"] = "Boost",
	["flight.brake"] = "Brake",
	["flight.catch"] = "Catch",
	["flight.land"] = "Land",
	["flight.autoLand"] = "Auto-Land",
	["flight.home"] = "Home",
	["flight.space"] = "Space",
	["flight.pad"] = "Landing pad",
	["flight.speed"] = "{speed} speed",
	["flight.height"] = "{height} up",
	["flight.distance"] = "{distance} m",
	["flight.first"] = "First landing!",
	["flight.zoneLocked"] = "Your rocket needs an upgrade to catch here.",
	["flight.needRocket"] = "You need a better rocket for {name}!",
	["flight.noCatch"] = "No aliens right here. Fly a little farther!",
	["flight.waitClouds"] = "Waiting for the clouds to part...",
	["flight.edge.site"] = "That's the edge. Fly up to reach space!",
	["flight.edge.range"] = "That's as far as this rocket goes!",
	["flight.edge.space"] = "This is the end of the Starsea. Wow!",
	["error.unvisited"] = "Land there yourself first!",
	["error.padBusy"] = "That pad is taken. Looking for another!",
```

### 1.4 `Main.server.luau` und `Main.client.luau`
Server, in `SERVICES` vor `"DebugService"`:
```lua
	"FlightService", -- after TravelService and CatchService, it hooks into both
```
Client, in `ORDER` hinter `"RemoteCatchController"`:
```lua
	"EntryFxController",
	"FlightController", -- listens to CatchController
	"FlightCameraController", -- listens to FlightController
	"RemoteRocketController",
```
`UI/App.luau`: `local FlightHud = require(script.Parent.FlightHud)` und in `PARTS` hinter `CatchButton`:
```lua
	{ name = "FlightHud", start = FlightHud.start },
```

## 2. Server: kleinste Änderung an zwei Diensten

### 2.1 `CatchService.luau`
Hinter `CatchService.addRule`:
```lua
-- Ships are not at a ground spot. true or false decides, nil = the normal rule.
local placeCheck: ((player: Player, spotId: string) -> boolean?)? = nil

function CatchService.setPlaceCheck(check: (player: Player, spotId: string) -> boolean?)
	placeCheck = check
end
```
In `begin` die Zeile `if profile.site ~= spot.site or not WorldMap.isAtSpot(player, spotId) then` ersetzen:
```lua
	local placed = if placeCheck then placeCheck(player, spotId) else nil
	if placed == nil then
		placed = profile.site == spot.site and WorldMap.isAtSpot(player, spotId)
	end
	if not placed then
```

### 2.2 `TravelService.luau`
`isFlying` ersetzen:
```lua
local rocketMode: ((player: Player) -> string?)? = nil

-- FlightService tells in which mode a rocket is; nil = on foot.
function TravelService.setRocketCheck(check: (player: Player) -> string?)
	rocketMode = check
end

-- Busy for everything on the ground. In space the player may catch and collect.
function TravelService.isFlying(player: Player): boolean
	local mode = if rocketMode then rocketMode(player) else nil
	return flights[player] ~= nil or (mode ~= nil and mode ~= "space")
end
```
In `go`:
```lua
	if flights[player] or (rocketMode and rocketMode(player)) then -- was: if flights[player] then
		return { ok = false, error = "flying" }
	end
```
Direkt nach der Prüfung auf `locked`. **Erst einschalten, wenn die Raketen für alle fliegen**, sonst kommt niemand mehr weiter:
```lua
	if not profile.landed[siteId] then
		return { ok = false, error = "unvisited" }
	end
```
Die Prüfung auf `here` ersetzen, damit die Sternkarte auch von der Station nach Hause führt:
```lua
	local root = WorldMap.root(player)
	if profile.site == siteId and root and (root.Position - Sites.byId[siteId].origin).Magnitude <= ON_SITE_RANGE then
		return { ok = false, error = "here" }
	end
```
Vor `TravelService.init`:
```lua
-- Yields. On foot at the spawn of the saved site; the last way out of a flight.
function TravelService.placeAtSpawn(player: Player)
	local character = player.Character
	local spawnPart = savedSpawn(player)
	if character == nil or spawnPart == nil then
		return
	end
	streamAround(player, spawnPart.Position)
	if player.Character == character and spawnPart:IsDescendantOf(Workspace) then
		place(character, spawnPart)
		task.spawn(settle, player, character)
	end
end
```
Fehlt einer der drei Haken, bricht `FlightService.init` mit klarer Meldung ab. Der Rest des Spiels läuft weiter.

## 3. Client

### 3.1 `State.luau`
```lua
local inSpace = false

function State.isInSpace(): boolean
	return inSpace
end

-- Only FlightController calls this. Light, book and weather follow the "site" signal.
function State.setInSpace(on: boolean)
	if inSpace == on then
		return
	end
	inSpace = on
	State.changed:Fire("site")
	invalidateOdds()
end
```
Erste Zeile von `State.getSite()`:
```lua
	if inSpace and Sites.byId.starsea then
		return "starsea"
	end
```
Erste Zeile von `State.setSite()`: `State.setInSpace(false)` (die Funktion muss darüber stehen).
Damit entfällt die Positionsrechnung aus `space-data.md`, Abschnitt 2.1, im Client. Bitte nur **eine** der beiden Lösungen einbauen. Der Server-Teil dort bleibt nötig.
Der `LightingController` braucht keine Änderung, sobald `Sites.byId.starsea` und `Sites.lighting.starsea` da sind.

### 3.2 `SpotController.luau`
```lua
-- In a rocket FlightController knows the place. id nil = no spot here.
export type Override = { id: string?, anchor: () -> CFrame? }
local override: Override? = nil
```
Hinter `poll` (und als erste Zeilen **in** `poll`: `if override then setCurrent(override.id) return end`):
```lua
function SpotController.setOverride(value: Override?)
	override = value
	poll()
end
```
Erste Zeilen von `getAnchor`:
```lua
	local flying = override
	if flying and flying.id == spotId then
		return flying.anchor()
	end
```

### 3.3 `RemoteCatchController.luau`
Im All steht das Alien eines Freundes vor **seinem** Schiff. Nach den Zeilen für `character` und `root`:
```lua
		local spot = Sites.spots.byId[ghost.spot]
		if spot and spot.site == "starsea" and root and root:IsA("BasePart") then
			anchor = root.CFrame * CFrame.new(0, -3, -22)
		end
```

### 3.4 `UI/StarMap.luau`
`FlightController` laden, dann in `fly`:
```lua
	if FlightController.isActive() then
		task.spawn(FlightController.autopilot, site.id)
	else
		task.spawn(TravelController.go, site.id)
	end
```
In der Schleife über `rows`, zusammen mit der Prüfung `unvisited` auf dem Server einschalten:
```lua
		local visited = profile.landed[site.id] == true
		if open and not here and not visited then
			row.note.Text = Strings.get("error.unvisited")
		end
		row.button.setEnabled(open and visited and not here) -- replaces the old line
```

### 3.5 Solar Wind
Der künftige Weltraum-Controller ruft bei jedem Gezeitenwechsel `FlightController.setSpeedMult(1.2)` oder `(1)`.

## 4. Was die Welt braucht
| Tag | auf | Attribute |
|---|---|---|
| `LandingPad` | Part oder Model, oben flach, darüber 45 Studs frei | `SiteId`, `PadId` (am Ort eindeutig) |
| `LandingGate` | Part, Model oder Attachment in der Ringmitte | `SiteId`, `MinRocket`, `Radius` (sonst 60) |
| `SpaceZone` | unsichtbarer Part in der Mitte | `ZoneId` (= Spot-ID), `Radius`, `MinRocket`, `Inner` |
| `SpaceSpot` | feste Sonderstelle, geht vor | `SpotId`, `Radius`, `MinRocket` |

- Alle vier als Model mit `ModelStreamingMode = Persistent`. Ein Part allein kann das nicht, also in ein Model legen.
- Mindestens 3 Pads je Ort, 24 Studs breit, 30 Studs Abstand. Das alte Model `World.<ort>.LandingPad` ist **nicht** getaggt und trägt eine feste Rakete. Neue Pads daneben bauen oder diese Rakete entfernen.
- Das Attribut `Surface` und die Taste „Fly“ setzt der Server selbst.
- Kein Pad unter 45 Studs neben dem Terminal der Sternkarte, sonst liegen zwei Tasten übereinander.
- Raketen (seit 02.01.2027): `python tools/rocket_stock.py` baut aus den hochgeladenen Modellen und `world/ships/<schiff>.json` vier Schiffe: `ServerStorage.StarPalsRockets.Ship_0..3`
  (Hopper, Scout, Ranger, Ring Cruiser) und dieselben ohne Flammen in `ReplicatedStorage.StarPals.Assets.Ships` für das Schiff im Stand, das jeder Client nach seiner eigenen Stufe zeigt.
  Hülle 6 x 5 x 12, Sitz und Boden (3,4 unter der Mitte) bei allen gleich. Flammen mit `Booster` brennen nur beim Boost, Welds mit `TurnSpeed` (Wohnrad, Schüssel) dreht der Client.
  Die Kiste im Stand liegt in der Kollisionsgruppe der Raketen, sonst setzt ein landendes Schiff auf ihr auf.
Fehlt ein Modell, baut der Server eine graue Ersatzrakete und warnt einmal.

## 5. Reihenfolge beim Einbau
1. Neue Dateien in den Sync. `tools/run_tests.luau`: `Flight.spec` muss grün sein.
2. Abschnitt 1.1 bis 1.4, 2.1, 2.2 (ohne `unvisited`), 3.1 und 3.2.
3. **Grauer Test:** `flight_grey` unten im Edit-Modus. Es baut zwei Pads und ein Tor. Noch keine Raketen, noch keine Zonen.
4. Playtest: von Hand einsteigen, eine Runde fliegen, landen. Gefühl zuerst, Zahlen in `Config/Flight`.
5. Playtest-Skripte aus Abschnitt 6.
6. Zwei Clients: Schiff des Freundes ansehen, auch beim Verschwinden am Tor.
7. Echte Raketen, Pads, Tore, Zonen (`space-data.md`, Abschnitt 3). Graubau löschen.
8. Fangen im All, 3.3 und 3.4.
9. Handy: Emulator 844 × 390 und ein echtes Gerät. Streaming-Zeit, Zittern im All und Bildrate messen.
10. Ganz zum Schluss `unvisited` auf Server und Karte zusammen einschalten.

```lua
-- flight_grey: edit mode, only in the place Speichertest. AT = free, flat ground in the meadow.
local CollectionService = game:GetService("CollectionService")
assert(game.PlaceId == 87060657048024, "wrong place")
local AT = { Vector3.new(120, 0, 120), Vector3.new(160, 0, 120) }
local old = workspace:FindFirstChild("FlightGrey")
if old then old:Destroy() end
local root = Instance.new("Folder")
root.Name = "FlightGrey"
root.Parent = workspace
local function piece(name, size, position, tag, attributes)
	local model = Instance.new("Model")
	model.Name = name
	local part = Instance.new("Part")
	part.Name = "Part"
	part.Size, part.Position, part.Anchored, part.Parent = size, position, true, model
	model.PrimaryPart = part
	model.ModelStreamingMode = Enum.ModelStreamingMode.Persistent
	for key, value in attributes do model:SetAttribute(key, value) end
	CollectionService:AddTag(model, tag)
	model.Parent = root
	return part
end
for index, place in AT do
	local hit = workspace:Raycast(place + Vector3.new(0, 500, 0), Vector3.new(0, -1000, 0))
	local ground = if hit then hit.Position else place
	piece("Pad" .. index, Vector3.new(24, 1, 24), ground + Vector3.new(0, 0.5, 0), "LandingPad",
		{ SiteId = "pompom_meadow", PadId = "grey_" .. index })
end
local gate = piece("Gate", Vector3.new(20, 20, 20), Vector3.new(-180, 7080, 145), "LandingGate",
	{ SiteId = "pompom_meadow", MinRocket = 0, Radius = 60 })
gate.CanCollide, gate.Transparency = false, 0.5
```

## 6. Playtest-Skripte
Im Client mit `execute_luau`, davor `tools/playtest/lib.luau`. Sie steuern den echten `FlightController` über `DevClient`. Vorher `debug("set", "tutorial", 6)`.

### 6.1 Kopf für alle
```lua
local CollectionService = game:GetService("CollectionService")
local dev = RS:WaitForChild("DevClient", 10)
local F = "Controllers/FlightController"
local function flight(name, ...) return dev:Invoke("call", F, name, ...) end
local function waitState(wanted, seconds)
	local limit = os.clock() + seconds
	while flight("getState") ~= wanted and os.clock() < limit do task.wait() end
	return flight("getState") == wanted
end
local function pad(id)
	for _, item in CollectionService:GetTagged("LandingPad") do
		if item:GetAttribute("PadId") == id then return item end
	end
end
local function getIn(id)
	debug("place", pad(id):GetPivot().Position + Vector3.new(8, 5, 0))
	task.wait(1)
	flight("board", id)
	return waitState("SiteFlight", 10)
end
local function hull() return workspace.StarPalsFlights["Rocket_" .. me.UserId].Hull end
```

### 6.2 Flug, Übergang, Landung
```lua
check("F1 board", getIn("grey_1"), { state = flight("getState") })
local from = hull().Position
flight("setTouchSteer", Vector2.new(0.3, 0)) task.wait(3)
flight("setTouchSteer", nil) task.wait(2)
check("F2 flies", (hull().Position - from).Magnitude > 60, { moved = (hull().Position - from).Magnitude })
check("F3 stops", flight("getSpeed") < 1, { speed = flight("getSpeed") })

flight("press", "space")
check("F4 space", waitState("SpaceFlight", 25), { state = flight("getState"), y = hull().Position.Y })
check("F5 far up", hull().Position.Y > 6000)

-- Entry: straight to the gate; the real controller notices it. Slow steps, so the server believes it.
local gate = CollectionService:GetTagged("LandingGate")[1]:GetPivot().Position
local limit, started, longest = os.clock() + 20, nil, 0
while flight("getState") == "SpaceFlight" and os.clock() < limit do
	local way = gate - hull().Position
	local side = hull().CFrame:VectorToObjectSpace(way.Unit)
	flight("setTouchSteer", Vector2.new(math.clamp(side.X * 3, -1, 1), math.clamp(side.Y * 3, -1, 1)))
	task.wait()
end
flight("setTouchSteer", nil)
started = os.clock()
check("F6 entry", flight("getState") == "EntryToSite", { state = flight("getState") })
check("F7 descent", waitState("Descent", 12), { seconds = os.clock() - started })
local offset = hull().Position -- the meadow is at 0, 0, 0
check("F8 above the site", offset.Y > 600 and Vector2.new(offset.X, offset.Z).Magnitude < 60, { y = offset.Y })
check("F9 streamed in", workspace:Raycast(Vector3.new(0, 560, 0), Vector3.new(0, -700, 0)) ~= nil and pad("grey_1") ~= nil)
check("F10 below the clouds", waitState("SiteFlight", 25))

flight("press", "autoLand")
check("F11 landed", waitState("OnFoot", 45), { state = flight("getState") })
check("F12 saved", debug("get").landed.pompom_meadow == true)
check("F13 controls back", game:GetService("GuiService").TouchControlsEnabled and workspace.CurrentCamera.CameraType == Enum.CameraType.Custom)
```

### 6.3 Falsche Anfragen
Die Aufrufe gehen direkt an den Server. Der echte Client weiß davon nichts, darum am Ende neu starten.
```lua
debug("gear", "rocket", 0)
check("X1 no ship", call("Flight.Land", "grey_1").error == "invalid")
debug("place", Vector3.new(0, 40, 0)) task.wait(1)
check("X2 board far", call("Flight.Board", "grey_1").error == "far")
check("X3 bad type", call("Flight.Board", 12).error == "invalid")
check("X4 board", getIn("grey_1"))
check("X5 enter from a site", call("Flight.Enter", "pompom_meadow").error == "flying")
check("X6 exit too low", call("Flight.Exit").error == "far")
check("X7 locked", call("Flight.Autopilot", "glimmer_lake").error == "locked")
check("X8 catch from the ship", call("Catch.Begin", "meadow_flowers").error == "flying")

-- Teleport: the ship belongs to this client, so it can try.
local before = hull().Position
task.wait(3) -- grace is over
hull().CFrame += Vector3.new(0, 0, 2500)
task.wait(1.5)
check("X9 put back", (hull().Position - before).Magnitude < 200, { away = (hull().Position - before).Magnitude })

flight("press", "space")
check("X10 space", waitState("SpaceFlight", 25))
check("X11 far from the gate", call("Flight.Enter", "pompom_meadow").error == "far", { note = "fly 400 studs away first" })
-- Needs a second gate with SiteId glimmer_lake next to the first one:
-- check("X12 wrong tier", call("Flight.Enter", "glimmer_lake").error == "locked")
flight("press", "home")
check("X13 home", waitState("OnFoot", 40))
```
`X11`: Ein Schiff startet 260 Studs vor dem Tor. Erlaubt sind 220. Steht es noch näher, erst wegfliegen.

### 6.4 Von Hand
1. Mitten im Übergang: Figur zurücksetzen, Spiel verlassen, Netz drosseln (Studio, Incoming Replication Lag). Danach steht man immer an einem Ort.
2. Ein Menü im Flug öffnen und schließen. Schiff hält, danach geht alles wieder.
3. Zwei Spieler landen gleichzeitig auf demselben Pad.
4. `calm` an: kein Wackeln, kein Glühen, kein weites Bild.
5. Linkshänder und kleines Handy: kein Knopf verdeckt einen anderen.
6. Beim Fang im All: Boost, Bremse und Schild sind weg, der Fangknopf sitzt genau an der Stelle von „Catch“.

## 7. Annahmen
**Bestehende Module (gelesen, nicht gelaufen):**
- `ProfileOps.changed(player, "landed")` schickt den Schlüssel über `Data.Sync`, wie bei `stamps`.
- `CatchController.lure()` startet einen Fang, sobald `SpotController.getCurrent()` eine Zone nennt.
- `Kit.button().hit` ist der drückbare Teil und meldet `InputBegan`.
- `Prompts` lässt unbekannte Tasten in Ruhe, und `PromptView` zeichnet sie trotzdem.
- `Sites.byId` und `Sites.spots.byId` kennen `starsea` und seine Zonen erst nach `space-data.md`, Abschnitt 1. Ohne das kann man im All fliegen, aber nichts fangen.

**Andere Agenten:**
- Raketen: Nase ist -Z, `Hull` ist der einzige feste Teil, `SeatPoint` ist die Oberkante des Sitzes. Teile mit `Thrust` sind Flammen, nur ihre Länge ändert sich.
- Tempo, Reichweite, Mitte und Planeten stehen in `Flight` **und** `SpaceZones`. `Flight.spec` vergleicht sie.
- Die Pads der Station haben `SiteId = "starsea"`.
- Planeten mit Radius 420. Die Modelle sind größer, siehe `space-data.md`, Abschnitt 3.

**Nicht gebaut:** Gezeitenuhr, Schwarm-Marken, Rennen und Wurmlöcher (`FlightService.warp` ist bereit). Dafür ist der `SpaceService` aus `space-data.md` gedacht.
