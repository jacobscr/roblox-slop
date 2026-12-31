# Testplan Server

Für einen Agenten mit Studio-MCP. Ergebnisse: `docs/testergebnisse.md`. Nur im Place **Speichertest** (PlaceId 87060657048024), nie während des Playtests speichern.
Fehlercodes und Antworten: `docs/TECHNIK.md`, Abschnitt 11. Jede Zeile einzeln als bestanden oder nicht bestanden protokollieren.

## 0. Vorbereitung

1. PlaceId prüfen, Sync ausführen, `tools/run_tests.luau` in Edit: 0 Fehler, auch `SignalDefaults.spec`.
2. `Workspace.World.pompom_meadow` und `pompom_dunes` müssen `Spawn` und die Zonen haben. Fehlt die Welt, in Edit dieses Gerüst anlegen und nach dem Test wieder löschen:

```lua
local made = Instance.new("Folder"); made.Name = "World"
assert(not workspace:FindFirstChild("World"), "World exists, do not overwrite")
local function part(name, size, position, parent)
	local p = Instance.new("Part"); p.Name = name; p.Size = size; p.Position = position; p.Anchored = true; p.Parent = parent
	return p
end
for siteId, data in {
	pompom_meadow = { x = 0, spots = { meadow_flowers = Vector3.new(-13, 6, 36), meadow_pond = Vector3.new(62, 6, -22) } },
	pompom_dunes = { x = 3000, spots = { dunes_oasis = Vector3.new(2994, 6, 8), dunes_rocks = Vector3.new(3076, 6, 18) } },
} do
	local site = Instance.new("Folder"); site.Name = siteId; site.Parent = made
	part("Floor", Vector3.new(300, 1, 300), Vector3.new(data.x, -0.5, 0), site)
	part("Spawn", Vector3.new(8, 1, 8), Vector3.new(data.x, 0.5, 78), site)
	for spotId, position in data.spots do
		local zone = part("Zone", Vector3.new(28, 16, 28), position, site)
		zone.CanCollide = false; zone.Transparency = 0.8
		zone:SetAttribute("SpotId", spotId); zone:SetAttribute("Radius", 14); zone:AddTag("CatchSpot")
	end
end
made.Parent = workspace
```

3. Playtest starten. Konsole: „ready“ für beide Ports und „started“ für 13 Dienste, keine Warnung mit `[StarPals]`.

**Client-Seite** (`execute_luau` im Client-Kontext). `Net` ist das Client-Modul des Ports-Autors; Pfad vorher prüfen:

```lua
local Net = require(game.Players.LocalPlayer.PlayerScripts.StarPals.Net)
local function call(name, ...) return Net.call(name, ...) end
```

`Settings.Set`, `Companion.Set`, `Guide.Reached` und `Guide.Skip` sind Events ohne Antwort: wie sie gesendet werden, steht im Client-Modul `Net`.
Danach das Profil mit `debug("get")` prüfen.

**Server-Seite** (`execute_luau` im Server-Kontext). `require` eines Dienstes kann dort eine zweite Kopie laden, deshalb nur die Debug-Funktion benutzen:

```lua
local p = game.Players:GetPlayers()[1]
local function debug(action, ...) return game.ServerStorage.StarPalsDebug:Invoke(action, p, ...) end
local function standAt(spotId)
	for _, zone in game.CollectionService:GetTagged("CatchSpot") do
		if zone:GetAttribute("SpotId") == spotId then p.Character:PivotTo(CFrame.new(zone.Position)) end
	end
end
```

| Debug-Aufruf | Wirkung |
|---|---|
| `debug("get")` | Kopie des Profils |
| `debug("set", key, value)` | einen obersten Schlüssel ersetzen, z. B. `"stardust", 5000` |
| `debug("gear", line, level)` | Werkzeugstufe setzen (Attribute folgen erst beim nächsten Kauf) |
| `debug("fill", n, alienId?)` | n einfache Aliens in den Rucksack |
| `debug("next", alienId, size?, shiny?, variant?)` | bestimmt, was das nächste Locken bringt |
| `debug("gift")` | nächstes Geschenk sofort bereit |
| `debug("reset")` | leeres Profil |

**Einen Fang perfekt spielen** (Client): Halten in jeder neugierigen Phase, dann warten, bis der Server es zeitlich erlaubt.

```lua
local function play(spotId)
	local b = call("Catch.Begin", spotId)
	if not b.ok then return b end
	local inputs = {}
	for _, s in b.plan.segments do
		if s.mood == "curious" then table.insert(inputs, s.start); table.insert(inputs, s.stop) end
	end
	task.wait(b.lureTime)
	for _ = 1, 40 do
		local f = call("Catch.Finish", b.token, inputs)
		if f.error ~= "early" then return f, b, inputs end
		task.wait(math.max(0.6, f.wait))
	end
end
```

Vor jedem Block: `debug("reset")`, Spieler auf Bubble Meadow, UI-Automatik (Auto-Fang) aus. Zwischen Aufrufen 0,6 s warten, sonst antwortet das Rate-Limit.

## 1. Start und Daten

| Nr. | Schritt | Erwartet |
|---|---|---|
| 1.1 | `call("Data.Request")` | `ok`, `profile.tutorial = 1`, `site = pompom_meadow`, `quests.list` hat 3 Einträge, `conditions.phaseLeft > 0` |
| 1.2 | Neu beitreten nach einem Fang | Alien, Stardust und Buch sind noch da |
| 1.3 | `Settings.Set("autoCatch", true)` mit 0 Fängen, dann `stats.catches = 25` (ganze `stats`-Tabelle setzen) und nochmal | erst `false`, dann `true` |
| 1.4 | `Settings.Set("hack", true)` | keine Änderung, kein Fehler |

## 2. Fangen

| Nr. | Schritt | Erwartet |
|---|---|---|
| 2.1 | An `meadow_flowers`: `play` mit frischem Profil | `rarity = common`, `lureTime = 1`, `quick = false`; `caught.z = normal`, `isNew`, `perfect`, `bonus` = 10 % von `value`, gerundet |
| 2.2 | Profil danach | `catches = 1`, ein Alien im Rucksack, Buch `n = 1`, Stardust = `bonus` |
| 2.3 | `Catch.Begin`, sofort `Catch.Finish` mit perfekten Zeiten | `early` mit `wait > 0`; nach dem Warten gelingt dasselbe Token |
| 2.4 | Dasselbe Token nach Erfolg nochmal | `expired`, Rucksack unverändert |
| 2.5 | `Catch.Begin` zweimal | zweites Mal `busy` mit demselben `token` |
| 2.6 | 200 Studs von der Zone entfernt `Catch.Begin` | `far` |
| 2.7 | `Catch.Begin("dunes_oasis")` auf der Wiese, auch nach Teleport per Client dorthin | `far` |
| 2.8 | `Catch.Begin("quatsch")`, `Catch.Finish("falsch", {})` | `invalid`, `expired` |
| 2.9 | `Catch.Finish(token, {3, 1})`, `{0/0}`, `{-1}` | `invalid`, Fang bleibt offen |
| 2.10 | `debug("fill", 15)`, `Catch.Begin` | `full` |
| 2.11 | Fang offen lassen, 70 s warten, neu beginnen | wieder `ok` |
| 2.12 | `Catch.Begin`, sofort `Finish(token, {})`, sofort wieder `Begin` (nicht erster Fang) | `fled`; zweite `lureTime` = normale Lockzeit + erste `lureTime` + rund 5 s; `flees` und `fleeStreak` unverändert |
| 2.13 | Buch setzen: jede Art der Stelle `{ n = 5, best = "normal" }`, `catches = 5`, dann `Begin` bis `quick = true` | bei `common` und `uncommon` immer `quick = true`, sonst nie |
| 2.14 | Mit `quick = true`: sofort `Catch.Quick(token)`, nochmal nach `lureTime` + 0,8 s | `early`, dann Erfolg mit `bonus = 0` |
| 2.15 | Mit `quick = false`: `Catch.Quick(token)` | `locked` |

## 3. Leckerli

Vorher `debug("set", "stats", { catches = 5, flees = 0, playtime = 0, sold = 0 })`, denn der erste Fang nutzt keines.

| Nr. | Schritt | Erwartet |
|---|---|---|
| 3.1 | `Treat.Use("star_candy")` ohne Vorrat | `none` |
| 3.2 | Stardust 100, `Treat.Buy("star_candy", 2)` | `count = 2`, Stardust 80 |
| 3.3 | `Treat.Buy("star_candy", 0)`, `(…, 1.5)`, `(…, -5)`, `(…, 1000)` | `invalid`, Stardust gleich |
| 3.4 | `Treat.Use("star_candy")`, `Catch.Begin` | Vorrat 1 |
| 3.5 | `Catch.Finish(token, {})` | `treatBack = star_candy`, Vorrat 2 |
| 3.6 | Zwei Fänge mit Erfolg | Vorrat 0, `activeTreat = nil` |
| 3.7 | Mit Leckerli `Begin`, dann Spieler verlässt; neu beitreten | Vorrat wie vor `Begin` |
| 3.8 | Mit Leckerli `Begin`, dann Figur zurücksetzen | Vorrat zurück, `Finish` antwortet `expired` |

## 4. Verkaufen, Werkzeuge

| Nr. | Schritt | Erwartet |
|---|---|---|
| 4.1 | `debug("fill", 3)`, ein `u` verkaufen | `sold = 1`, `amount = 8`, Stardust +8 |
| 4.2 | Dasselbe `u` nochmal | `none`, Stardust gleich |
| 4.3 | `Inv.Sell({u, u, u})` mit einem gültigen `u` | `sold = 1` |
| 4.4 | `Companion.Set(u)`, `Inv.SellAll()` | Begleiter bleibt, der Rest ist weg |
| 4.5 | `Inv.Sell({Begleiter})` | verkauft, `companion = nil`, Attribut `CompanionId` weg |
| 4.6 | `Inv.SellAll()` leer | `none` |
| 4.7 | Stardust 59, `Gear.Buy("beamer")` | `poor`, Stufe 0, Stardust 59 |
| 4.8 | Stardust 5000, `Gear.Buy("beamer")` zweimal in derselben Sekunde (ohne Pause) | erster `level = 1`, zweiter `rate`; Stardust 4940 |
| 4.9 | `debug("gear", "beamer", 5)`, kaufen | `maxed` |
| 4.10 | `Gear.Buy("sword")` | `invalid` |
| 4.11 | Stardust 750, `Gear.Buy("rocket")` | `level = 1`, `site = pompom_dunes`, Attribut `RocketLevel = 1` |

## 5. Reisen

| Nr. | Schritt | Erwartet |
|---|---|---|
| 5.1 | `Travel.Go("pompom_dunes")` mit Rakete 0 | `locked`, Figur bleibt |
| 5.2 | Rakete 1, nochmal | `ok`, Figur steht aufrecht am Spawn der Dünen, `profile.site` passt |
| 5.3 | Direkt zurückfliegen (unter 3 s) | `rate` |
| 5.4 | `Travel.Go` zum aktuellen Ort | `here` |
| 5.5 | Zwei `Travel.Go` gleichzeitig | eines `ok`, das andere `flying` oder `rate` |
| 5.6 | Fang mit Leckerli offen, abfliegen | Leckerli zurück, `Finish` antwortet `expired` |
| 5.7 | In den Dünen zurücksetzen, dann neu beitreten | beide Male Spawn in den Dünen |
| 5.8 | Während des Flugs den Spieler entfernen | kein Fehler in der Konsole |
| 5.9 | Auf einem `Seat` sitzend fliegen | Figur kommt an |

## 6. Himmel

Server: `workspace:SetAttribute("SP_DebugTimeOffset", n)`. Den Zustand über `World.Conditions` oder `Data.Request` lesen. `n` so wählen:
`n = Ziel - workspace:GetServerTimeNow() % 3600`, mit Ziel 60 (Tag, Bubble Rain), 660 (Nacht, Aurora), 300 (Tag, kein Wetter), 1850 (Tag, Aurora).

| Nr. | Schritt | Erwartet |
|---|---|---|
| 6.1 | Die vier Ziele nacheinander | jeweils nach höchstens 1 s neues `World.Conditions` mit passendem Inhalt |
| 6.2 | Bei Bubble Rain auf Pompom rund 40 Fänge per `play` | etwa jeder achte hat `wv = true`; ohne Wetter keiner |
| 6.3 | Attribut am Ende auf `nil` | normaler Stand |

## 7. Buch, Aufgaben, Geschenk

| Nr. | Schritt | Erwartet |
|---|---|---|
| 7.1 | `Index.Claim("spot:meadow_flowers")` unvollständig, `Index.Claim("spot:x")` | `locked`, `invalid` |
| 7.2 | Buch für alle sechs Arten der Stelle setzen, zweimal abholen | +300, dann `claimed` |
| 7.3 | Alle zehn Arten der Wiese setzen, `site:pompom_meadow` abholen | +1000, `luck = 0.05` |
| 7.4 | `quests` setzen auf `{ day = math.floor(os.time()/86400), list = { { id = "sell_20", progress = 19, claimed = false } } }`; `Quest.Claim` | `locked` |
| 7.5 | Ein Alien verkaufen, zweimal abholen | `progress = 20`, +120 (Rakete 0), dann `claimed` |
| 7.6 | `Quest.Claim("rare_3")`, wenn nicht dabei | `none` |
| 7.7 | `quests.day` auf gestern, 16 s warten | drei neue Aufgaben, Fortschritt 0 |
| 7.8 | `Gift.Claim()` zu früh, dann `debug("gift")` und zweimal abholen | `locked` mit `left`; +50 und 3 `speedy_snack`; dann `locked` mit `left` rund 600 |

## 8. Tutorial, Begleiter, Ansage

| Nr. | Schritt | Erwartet |
|---|---|---|
| 8.1 | Frisches Profil: `Guide.Reached(1)` am Spawn, dann in der Zone | bleibt 1, dann `Guide.Step(2)` |
| 8.2 | `Catch.Begin`, dann `Finish(token, {})` | Schritt 3, zurück auf 2 |
| 8.3 | Fangen, verkaufen, Beamer kaufen | 4, 5, 6 |
| 8.4 | Frisches Profil, `Guide.Skip()` | `tutorial = 6`, `Guide.Step(0)` |
| 8.5 | `Companion.Set("falsch")` | keine Änderung, `Data.Sync` kommt trotzdem |
| 8.6 | Zwei Spieler: einer setzt Begleiter | der andere liest die fünf Attribute |
| 8.7 | Legendärer Fang (Scanner 5 und Moon Cake, viele Fänge) | alle Clients bekommen `Announce.Catch` rund 1,2 s später |
| 8.8 | Zwei Spieler innerhalb und außerhalb von 40 Studs | nur mit Statistik prüfbar, daher Code lesen: `buddyNear` in `CatchService` |

## 9. Zum Schluss

- Konsole: keine Fehler, keine Warnung mit `[StarPals]`.
- 5 Minuten Dauerlauf mit `play`: Stardust, `catches` und Rucksack passen zu den gezählten Antworten.
- Testprofil mit `debug("reset")` leeren, Gerüst aus Abschnitt 0 löschen, `SP_DebugTimeOffset` entfernen.
