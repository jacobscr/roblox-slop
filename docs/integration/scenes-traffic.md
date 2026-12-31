# Integration: Szenen, kleine Tiere und Verkehr

Stand 31.12.2026. **Eingebaut am 31.12.2026:** Tests grün, Szenen, Tram-Runde, Rakete und Nacht im Playtest geprüft (`docs/STAND.md`), Schritte 8 (Sterben, Abfliegen, Fangen), 9, 10, 12 und 13 noch offen. Gemessen: Szenen 0,48 ms, Tiere 0,02 ms, Verkehr 0,38 ms je Bild. Falter, Glühwürmchen und Fische sind in `Config/Critters` aus.

Ursprünglicher Text: Neue Dateien, noch nie in Roblox gelaufen. Bestehende Dateien wurden nicht angefasst.
Voraussetzung: `docs/integration/living-world.md` ist eingebaut, vor allem Abschnitt 5 (Töne) und der `ToyController`.
Reihenfolge: Abschnitt 1 einbauen, Sync, `tools/run_tests.luau`, Requisiten setzen (7), Playtest (9). Wo was steht: `docs/welt/pompom_meadow_leben.md`.

| Neue Datei | Aufgabe |
|---|---|
| `shared/Config/Scenes`, `Critters`, `Traffic` | Orte, Mengen, Zeiten, Texte |
| `shared/Logic/Choreo` | 14 Tänze als reine Funktionen der Zeit |
| `shared/Logic/Flutter`, `Route` | Flug kleiner Tiere, Wege, Fahrplan, Raketenzeiten |
| `shared/Tests/Scenes.spec` | Tests für alles oben |
| `client/Util/CastBody` | Alien-Körper aus `AlienModels` mit Vorrat und Requisiten zum Anziehen |
| `client/Controllers/SceneController`, `CritterController`, `TrafficController` | Darstellung |

## 1. `src/client/Main.client.luau`
Am Ende von `ORDER`, hinter den Einträgen aus `living-world.md`:

```lua
	"SceneController", -- small groups of aliens, reads State.isNight
	"CritterController",
	"TrafficController", -- asks ToyController, CatchController and TravelController
```

`TrafficController` lädt `ToyController`. Fehlt der, startet der Verkehr nicht (Warnung in der Konsole), der Rest läuft.

## 2. Was sich nicht ändert
- `Net`, `Types`, `State`, `Defaults` und der Server bleiben, wie sie sind. Es gibt keinen neuen Remote und keinen `TramService`.
- `Strings` bleibt. Die drei Texte der Tram stehen in `Config/Traffic` (`Hop on`, `Hop off`) und im Controller (`Bubble Tram`).
- `AudioController`: keine neuen Töne. Benutzt werden `world.hello`, `hop`, `pop`, `splash`, `bounce`, `item`, `bell`, `lift` aus `living-world.md` und `travel.land`, `travel.launch`.
- `UI/Prompts` reagiert nur auf eigene Namen. Der neue Prompt heißt `Tram` und wird von `UI/PromptView` gezeichnet.

## 3. Schnittstellen

```lua
SceneController.start()
SceneController.getCounts() -> (scenes, aliens)
SceneController.getCurrent() -> sceneId?            -- the player stands in this scene
SceneController.wearHat(kind, seconds?)             -- "bubble" | "flower" | "foam", only on this screen
CritterController.start()
CritterController.getCount() -> number
TrafficController.start()
TrafficController.isRiding() -> boolean
TrafficController.leave()                           -- get off, for example before a cutscene
TrafficController.getNextStop() -> { name, district, seconds, standing }?   -- for a sign in the interface
TrafficController.boarded : Signal<district>        -- of the next stop
TrafficController.left : Signal<>
```

**Empfohlen, nicht nötig:** `ToyController` weiß nichts von der Tram. Er lässt Spielzeug aus, solange `Humanoid.Sit` an ist, und das ist es während der Fahrt. Wer es doppelt sichern will, prüft dort zusätzlich ein Attribut. Bitte nicht `TrafficController` von `ToyController` aus laden, das wäre ein Kreis.

## 4. So funktioniert das Mitfahren

**Beim Spieler:**
1. Wo die Tram ist, rechnet jeder Client aus `Workspace:GetServerTimeNow()` und dem Fahrplan. Alle sehen dieselbe Tram, nichts wird gesendet.
2. Steht sie (langsamer als 3 Studs/s) und ist der Spieler näher als 13 Studs, erscheint „Hop on“. Nicht im Tutorial, nicht beim Fangen, nicht auf Spielzeug, nicht im Flug.
3. Die Tram hat vier Plätze. Der nächste freie wird genommen. Frei heißt: Dort sitzt auf diesem Bildschirm niemand.
4. Eine `LinearVelocity` am `RootAttachment` hält die Figur am Platz: Tempo der Tram plus eine Korrektur zum Sitz, mit begrenzter Kraft. Dazu `AlignOrientation` und `Humanoid.Sit`. Genauso macht es die Rutsche im `ToyController`.
5. Die Tram hat keine Kollision. Niemand wird geschoben, eingeklemmt oder überfahren.
6. Die Fahrt endet durch Springen, „Hop off“, Fangen, Tod, neue Figur, Abflug, oder wenn die Figur 0,8 Sekunden lang mehr als 14 Studs hinter dem Sitz hängt. Beide Kräfte werden dann gelöscht. Beim Aussteigen hüpft die Figur zur Seite.

**Bei anderen Spielern:** Ihre Figur kommt mit etwas Verspätung an. Damit sie nicht hinter der Tram schwebt, zeigt der Client diese Tram bis zu 0,45 Sekunden später, solange ein anderer mitfährt und man selbst nicht.
Grenze: Fahren zwei Spieler zusammen, sieht jeder den anderen etwa 2 bis 4 Studs weiter hinten.

**Was der Server glauben darf:** nichts. Er kennt die Tram nicht.
- Er sieht nur eine Figur, die sich bewegt. Die Bewegung gehört ohnehin dem Client, wie beim Laufen.
- Eine Behauptung „ich sitze in der Tram“ darf nie eine Prüfung lockern. Abstand zu Verkauf, Fangstelle, Splitter und Bewohnern wird geprüft wie immer.
- Für Fahrten, Runden und Halte darf es nie Stardust, Abzeichen oder Auftragsfortschritt geben. Soll das einmal kommen, muss der Server den Fahrplan selbst rechnen und die Orte der Figur prüfen.
- Die Tram fährt 18 Studs/s, Laufen sind 16. Gibt es später eine Tempoprüfung, muss sie mindestens so viel erlauben wie der Schnellweg.

## 5. Regeln im Code
- Kein Humanoid, keine Kollision, keine `CatchSpot`-Marken, keine Sichtungen. Szenenaliens sind nie fangbar.
- Szenen und Tiere hängen an je einem `PreRender`, der Verkehr an einem `PreSimulation`. Jeder bewegt alles mit einem `BulkMoveTo`.
- Bodenhöhe kommt aus Strahlen auf `World.<Ort>` und Terrain, nur gegen Teile mit `CanCollide`. Je Szene wird eine Stelle nur einmal gemessen.
- Alles hängt in `workspace.StarPalsClientFx` in den Ordnern `Scenes`, `Critters`, `Traffic`.

## 6. Zahlen in `Config/Scenes`: `move`
Vorne ist −z. `count` und `species` stehen in der Szene, `tempo` heißt je nach Tanz etwas anderes.

| `kind` | Was sie tun | Zahlen (Vorgabe) |
|---|---|---|
| `circle` | hüpfen im Kreis, jeder vierte Takt eine Drehung | `radius` 5, `tempo` 2 Studs/s, `height` 0,8 |
| `line` | Polonaise auf `points`, offen hin und zurück, mit `closed` rundherum | `tempo` 4 Studs/s, `gap` 3, `height` 0,5 |
| `race` | Runden auf einem Oval, die Führung wechselt | `radius` 12, `radiusZ`, `tempo` 8 Studs/s |
| `sit` | sitzen im Kreis oder Bogen | `radius` 4, `arc` 360 Grad, `tilt` Blick nach oben in Grad, `outward`, `height` 0,7 |
| `jump` | springen der Reihe nach | `points` oder `radius` 4, `tempo` 1,5 s je Sprung, `height` 5 |
| `hide` | Verstecken, Nummer 1 sucht | `points` oder `radius` 9, `tempo` 7 s je Runde, `height` 1,4 |
| `sleep` | Schlafhaufen, ab fünf liegt einer oben | `radius` 1,9 |
| `queue` | Schlange, der Tresen ist vorn | `gap` 2,6, `radius` 3,4 (Bogen zurück), `tempo` 6 s je Kunde |
| `splash` | springen aus dem Wasser, tauchen | `radius` 5, `tempo` 3,6 s, `height` 3,5 |
| `stage` | Band in einer Reihe mit Solo | `gap` 3, `height` 1,2 |
| `swim` | Blume im Wasser, alle springen zugleich | `radius` 7, `tempo` 6 s, `height` 2,6 |
| `ride` | Rutsche `points` hinunter, in einer Blase hinauf | `tempo` 20 Studs/s |
| `tag` | Fangen auf einer Acht | `radius` 9, `radiusZ`, `tempo` 6, `gap` 3 |
| `drift` | jeder schwebt in einer Blase | `radius` 6, `height` 6 |

`fixed = true`: Die Höhe gilt genau (Wasser, Rutsche). `meet`: `wave` winken, `room` Platz machen, `dance` mitspringen, `hat` Hut für 20 s, je Szene höchstens alle 90 s.
Zum Anziehen: `cone, flower, helmet, cap, drum, horn, brush, ring, lantern`, `""` = nichts. Neue Namen kommen in `CastBody` **und** oben in `Scenes.spec`.

## 7. Was die Welt braucht
Keine neuen Marken (Tags) und keine Attribute. Nötig ist nur:
- `workspace.World.pompom_meadow` und der `origin` in `Config/Sites`, der zur Mitte des neuen Geländes passt.
- **Alles, worauf man steht, hat `CanCollide = true`.** Sonst sinken Szenen durch Decken, Brücken und Kronenweg.
- **Büsche, Kronen und Dächer über Szenen und Wegen haben `CanCollide = false`** oder hängen mehr als 6 Studs hoch. Sonst stehen die Aliens obendrauf.
- Die Requisiten aus der Tabelle in `pompom_meadow_leben.md`. Ohne sie läuft alles, die Gruppen sitzen dann im Gras.
- Wird eine Rutsche, ein Weg oder der Landeplatz verschoben, müssen die Punkte in `Config/Scenes` und `Config/Traffic` mit.

## 8. Leistung
Gezählt mit einer Nachbildung der Roblox-Teile beim Ablaufen aller Wege, Tag und Nacht. **Die Zeiten sind geschätzt, nicht gemessen.**

| | höchstens gesehen | bei „calm“ oder unter 35 Bildern/s |
|---|---|---|
| Szenen | 60 Aliens, 3.000 Instanzen (1.480 Teile) | 24 Aliens |
| Tiere | 71 Tiere, 200 Instanzen, dazu 9 Spatzen | höchstens 40, je Zone die Hälfte |
| Verkehr | 990 Instanzen (480 Teile) | ohne die 3 Fahrzeuge mit `extra`, je Rakete 1 Gast |
| **zusammen** | **4.000 Instanzen** | rund 2.000 |
| bewegte Teile je Bild | 740, im Mittel 360 | weniger |
| Bodenstrahlen je Bild | 26, im Mittel weniger | |

- Ein Alien sind rund 45 Instanzen, weil fast jedes Teil ein eigenes `SpecialMesh` hat.
- Schätzung der Zeit: 0,6 ms im Mittel, 1,3 ms in der Spitze. Grundlage ist die Messung „40 bewegte Aliens = 1,4 ms“ mit rund 900 Teilen je Bild. Das Ziel ist unter 2 ms.
- **Achtung:** 4.000 Instanzen sind mehr als die Hälfte der 7.000, die für den ganzen Ort geplant sind. Dazu kommen gebaute Körper im Vorrat (höchstens 8 je Art und Größe), die nicht in der Welt hängen.
- Stellschrauben, nach Wirkung: `Scenes.numbers.maxCast` (40 statt 60 spart rund 900 Instanzen), `wakeRange` (90 statt 120), Zahl der Trams, `Traffic.numbers.moverRange`.

## 9. Tests und Playtest

`tools/run_tests.luau` muss `Scenes` grün zeigen. Danach in Studio im Playtest. `execute_luau` hat **eigene Kopien der Module**, deshalb lesen die Skripte nur Ordner und Attribute.
Attribute an den Ordnern: `Scenes`: `LiveScenes`, `LiveCast`. `Critters`: `LiveCritters`. `Traffic` (nur in Studio): `Riding` (Nummer der Tram oder 0), `Tram1`, `Tram2`, `Tram1Speed`, `Tram2Speed`, `RocketPhase`, `NextLanding`, `Guests`, `Movers`.

**A. Szenenaliens an einem Punkt zählen** (Client, erst hinlaufen oder teleportieren, dann 5 s warten):

```lua
local ORIGIN = Vector3.zero -- origin of the site from Config/Sites
local at, radius = ORIGIN + Vector3.new(-13, 0, 0), 70
local near, scenes = 0, {}
for _, model in workspace.StarPalsClientFx.Scenes:GetChildren() do
	if model:IsA("Model") and (model:GetBoundingBox().Position - at).Magnitude < radius then
		near += 1
		scenes[string.match(model.Name, "^Scene_(.+)_%d+$") or "?"] = true
	end
end
print("near", near, "live", workspace.StarPalsClientFx.Scenes:GetAttribute("LiveCast"))
for id in scenes do print(id) end
```

**B. Nacht erzwingen** (Server). `0` stellt zurück:

```lua
local CYCLE, NIGHT_AT = 900, 650
workspace:SetAttribute("SP_DebugTimeOffset", (NIGHT_AT - workspace:GetServerTimeNow() % CYCLE) % CYCLE)
```

**C. Rakete sofort landen lassen** (Client). Dreht nur die Uhr des Verkehrs vor, auch die Trams springen:

```lua
local traffic = workspace.StarPalsClientFx.Traffic
local offset = workspace:GetAttribute("SP_DebugTrafficOffset") or 0
workspace:SetAttribute("SP_DebugTrafficOffset", offset + traffic:GetAttribute("NextLanding") - 1)
for _ = 1, 24 do
	task.wait(0.5)
	print(traffic:GetAttribute("RocketPhase"), traffic:GetAttribute("Guests"))
end
```

Erwartet: `away`, `landing`, `parked`, danach 2 bis 5 Gäste, wenn der Spieler näher als 150 Studs steht.

**D. Eine Runde Tram fahren** (Client, dauert rund 2 Minuten; bei kürzerem Zeitlimit in Teilen aufrufen). Vorher an den Village Stop stellen und den Pip-Teil beendet haben (`debug("set", "tutorial", 6)`):

```lua
local traffic = workspace.StarPalsClientFx.Traffic
local root = game.Players.LocalPlayer.Character.HumanoidRootPart
local function carDistance()
	local best = math.huge
	for _, model in traffic:GetChildren() do
		if model.Name == "TramCar" then
			for _, part in model:GetChildren() do
				if part:IsA("BasePart") then best = math.min(best, (part.Position - root.Position).Magnitude) end
			end
		end
	end
	return best
end
-- Get on: 1 or 2 is the tram. It only works when a seat is closer than 19 studs.
local untilTime = os.clock() + 70
while traffic:GetAttribute("Riding") == 0 and os.clock() < untilTime do
	for number = 1, 2 do
		if (traffic:GetAttribute(`Tram{number}Speed`) or 99) < 1 then
			workspace:SetAttribute("SP_DebugTram", number)
			task.wait(0.6)
		end
	end
	task.wait(0.3)
end
assert(traffic:GetAttribute("Riding") > 0, "did not get on")
task.wait(2)
local worst, start = 0, os.clock()
while os.clock() - start < 112 do
	task.wait(0.25)
	assert(traffic:GetAttribute("Riding") > 0, `fell off after {os.clock() - start} s at {root.Position}`)
	worst = math.max(worst, carDistance())
end
print("one loop done, farthest from the car", worst) -- expected: below 5
workspace:SetAttribute("SP_DebugTram", 0) -- get off
task.wait(1)
assert(root:FindFirstChild("StarPalsTramRide") == nil and root:FindFirstChild("StarPalsTramTurn") == nil, "force is left over")
```

| # | Schritt | Erwartet |
|---|---|---|
| 1 | Start | keine `[StarPals]`-Warnung, die drei Ordner sind da |
| 2 | Einmal um den Candy Loop laufen | überall Gruppen, niemand schwebt oder steckt im Boden, `LiveCast` nie über 60 |
| 3 | In den Kreis bei der Musik gehen | sie winken, machen Platz, Blumenhut für 20 s, beim Springen hüpfen alle nach |
| 4 | Skript B | der Tagescast versinkt, der Nachtcast kommt, Schlafende haben die Augen zu und winken nicht |
| 5 | Alle vier Rutschszenen ansehen (`fields_tulip_slide`, `hill_cap_slide`, `falls_wet_slide`, `forest_canopy_conga`) | sie liegen auf der Bahn und nicht darin |
| 6 | Skript C | Landung mit Wölkchen, Gäste laufen ins Dorf, nicht durch den Kiosk, und steigen in die nächste Rakete |
| 7 | Skript D, dazu einmal mit der Taste einsteigen | sitzt im Wagen, kein Zittern, auch an den Rampen zum Wald |
| 8 | Während der Fahrt: springen, sterben, abfliegen, Fang starten | sofort frei, beide Kräfte weg, Lauftempo 16 |
| 9 | Zwei Spieler, einer fährt, einer schaut zu | der Fahrer sitzt im Wagen, höchstens 1 Stud daneben |
| 10 | Zwei Spieler auf demselben Platz | sie nehmen verschiedene Plätze |
| 11 | „calm“ einschalten | höchstens 24 Szenenaliens, kein Wippen, die Tram bleibt benutzbar |
| 12 | MicroProfiler, 5 Minuten am Pinwheel Stop | Zeit der drei Controller notieren, Ziel unter 2 ms zusammen |
| 13 | Zu einem anderen Ort fliegen und zurück | dort ist nichts, danach ist alles wieder da |

## 10. Was geprüft ist und was nicht
**Geprüft, aber nur mit einer selbst gebauten Nachbildung von Luau, nicht in Roblox:** `Scenes.spec` ist grün. Alle drei Controller liefen ohne Fehler über alle Wege, Tag und Nacht, mit den echten Aliens aus `AlienBuilder`. Die Tram fuhr mit Figur zwei Runden, alle Arten auszusteigen ließen keine Kraft zurück.

**Nicht geprüft:** echte Physik (Sitz, Kraft, Rampen, Zittern), Aussehen und Farben, Zeit je Bild, Handy, Ton, der Prompt im echten `PromptView`, Kollision der echten Bauteile, zwei echte Spieler.

**Bekannte Grenzen:**
- Aliens weichen einander und den Fahrzeugen nicht aus. Sie können sich kurz berühren.
- Die Tram hält nicht an, wenn jemand davor steht. Sie klingelt und fährt durch ihn hindurch.
- Die Bubble Tram hat keine feste Plattform: Wer nur draufspringt, fällt durch. Man muss „Hop on“ benutzen.
