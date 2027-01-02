# Integration: Lebendige Welt (wilde Aliens, Splitter, Kapseln, Bewohner, Spielzeug, Kleinigkeiten)

> **Nachtrag 31.12.2026 (eingebaut, Etappe 4.2a).** Es gilt der Code. Abweichungen von diesem Entwurf:
> - `Wildlife.maxActive` 28, `maxActiveLow` 12. `WildZone.Count` bis 8, neues Attribut `Act` = roam, herd, tag, swim, sit, float, path, dazu `Path` und `Speed`.
> - Neue Marken: `SP_Move` (Attribute `Motion` spin, swing, bob, flag, orbit, dazu `Axis`, `Speed`, `Amount`, `Seconds`), `SwarmZone` (`Kind`, `Count`, `Radius`), `TownRoute` (`Walker`, `Points`, `Acts`).
> - Mess-Marken für `tools/liveliness.py`: `SP_Living`, `SP_Moving`, `SP_Reacts`.
> - Zahlen der Wirtschaft stehen in `Config/Shards`, `Config/Quests` und `Economy.worldMult`. Die 480 s, `rocketMult`, 156 Stardust und +120 unten sind überholt.

Stand 31.12.2026. Neue Dateien, **noch nie gelaufen** (hier gibt es kein Luau). Bestehende Dateien wurden nicht angefasst.
Reihenfolge: Abschnitte 1 bis 5 einbauen, Sync, `tools/run_tests.luau`, Teile setzen (8), Playtest (10). Die UI (7) kann später kommen, bis dahin
laufen Aufträge über die Sprechblase und Meldungen über Toasts.
Passt zu `docs/integration/world-events.md`: Meteoriten und versteckte Stellen verbinden sich dort selbst mit `ShardService` und `ResidentService`. **Hier nichts zusätzlich verdrahten**, sonst zählt es doppelt.

| Neue Datei | Aufgabe |
|---|---|
| `shared/Config/Wildlife`, `Shards`, `Residents` | Zahlen, Texte und Aussehen |
| `shared/Logic/ResidentQuests` | reine Regeln der Aufträge |
| `shared/Tests/LivingWorld.spec` | Tests. Der letzte Block ist rot, bis 1 bis 3 eingebaut sind |
| `server/Services/ShardService`, `ResidentService`, `ToyService` | prüfen und bezahlen |
| `client/Controllers/WildlifeController`, `ShardController`, `ResidentController`, `ToyController`, `ReactiveController` | Darstellung und Bewegung |

## 1. `src/shared/Net.luau`
C→S, hinter `Quest.Claim`:

```lua
	{
		name = "Shard.Collect", -- answers got and missed = { { id, left } }, amount, stardust
		kind = "function",
		direction = "C2S",
		args = { { name = "ids", type = "table", items = "number", maxLength = 12 } }, -- = Shards.numbers.maxBatch
		rate = { calls = 14, per = 2 },
	},
	{
		name = "Capsule.Collect",
		kind = "function",
		direction = "C2S",
		args = { { name = "slot", type = "integer", min = 1, max = 31 } },
		rate = { calls = 4, per = 2 },
	},
	{
		name = "Resident.Accept",
		kind = "function",
		direction = "C2S",
		args = { { name = "residentId", type = "string", maxLength = MAX_ID_LENGTH } },
		rate = { calls = 4, per = 2 },
	},
	{
		name = "Resident.Claim",
		kind = "function",
		direction = "C2S",
		args = { { name = "residentId", type = "string", maxLength = MAX_ID_LENGTH } },
		rate = { calls = 4, per = 2 },
	},
	{
		name = "Resident.PickUp",
		kind = "function",
		direction = "C2S",
		args = { { name = "questId", type = "string", maxLength = MAX_ID_LENGTH } },
		rate = { calls = 4, per = 2 },
	},
```

S→C, hinter `World.Conditions`:

```lua
	{
		name = "Shard.Sync", -- everything on the player's site; replaces what the client knew
		kind = "event",
		direction = "S2C",
		args = {
			{ name = "siteId", type = "string" },
			{ name = "shards", type = "table" }, -- { { id, position, kind, left?, life? } }
			{ name = "capsules", type = "table" }, -- { { slot, position } }, only those not found today
		},
	},
	{
		name = "Shard.Spawn", -- a cluster that vanishes again
		kind = "event",
		direction = "S2C",
		args = { { name = "siteId", type = "string" }, { name = "shards", type = "table" } },
	},
```

## 2. `src/shared/Types.luau` und `src/shared/Logic/Defaults.luau`
`Types.luau`, vor `export type Profile`:

```lua
-- Quest of one resident; rules in Logic/ResidentQuests. day = UTC day of accepting, later of the claim.
export type ResidentState = { day: number, progress: number, claimed: boolean }
```

in `Profile`, hinter `quests`:

```lua
	residents: { [string]: ResidentState }, -- by resident id; missing = never accepted
	capsules: { day: number, sites: { [string]: number } }, -- golden capsules found on that UTC day, as bits
```

`Defaults.profile()`, hinter `quests = ...`:

```lua
		residents = {},
		capsules = { day = 0, sites = {} },
```

Mehr braucht das Speichern nicht: `DataPort` liest die Schlüssel aus `Defaults.profile()`, alte Spielstände ergänzt `Defaults.fill`. Keine neue Version nötig.

## 3. `src/shared/Config/Strings.luau`
Texte der Bewohner stehen bei ihren Daten (`Config/Residents`). Dazu:

```lua
	-- Living world
	["world.capsule"] = "Golden capsule {found}/{total}! {count}x {name}",
	["resident.talk"] = "Talk",
	["resident.ready"] = "You did it! Come here, I have something for you!",
	["resident.progress"] = "{text}: {progress} / {goal}",
	["resident.reward"] = "Thank you! +{amount} Stardust and {count}x {treat}",
	["resident.found"] = "Found it! Bring it back to {name}.",
	["resident.accept"] = "I'll help!",
	["resident.later"] = "Maybe later",
	["resident.handIn"] = "Here you go!",
	["hud.capsules"] = "{found} / {total} capsules today",
```

## 4. Starten
`src/server/Main.server.luau`, in `SERVICES` hinter `"GiftService"` und **vor** `SightingService`/`DebugService`:

```lua
	"ShardService",
	"ResidentService", -- listens to CatchService and ShardService
	"ToyService",
```

`src/client/Main.client.luau`, am Ende von `ORDER`:

```lua
	"ToyController", -- asks CatchController and TravelController
	"ShardController",
	"ResidentController",
	"WildlifeController",
	"ReactiveController", -- listens to LightingController
```

`CatchService` braucht **keine** Änderung: `ResidentService` hört auf das vorhandene Signal `CatchService.caught`.

## 5. `src/client/Controllers/AudioController.luau`
In `CUES`:

```lua
	["world.shard"] = cue(0.4, 0.02, 4), -- pitch rises along a trail
	["world.capsule"] = cue(0.8, 0),
	["world.bounce"] = cue(0.6, 0.05, 2),
	["world.lift"] = cue(0.5, 0.04),
	["world.pop"] = cue(0.7, 0.1, 2),
	["world.launch"] = cue(0.6, 0.04),
	["world.slide"] = cue(0.5, 0.04),
	["world.speed"] = cue(0.35, 0.06),
	["world.bell"] = cue(0.5, 0, 4), -- no random pitch, bells have notes
	["world.splash"] = cue(0.6, 0.12, 2),
	["world.rustle"] = cue(0.5, 0.15, 2),
	["world.lantern"] = cue(0.3, 0.1, 2),
	["world.hello"] = cue(0.7, 0.1, 2), -- a wild alien notices the player
	["world.hop"] = cue(0.6, 0.12, 2),
	["world.talk"] = cue(0.5, 0.06, 2),
	["world.quest"] = cue(0.8, 0.02),
	["world.questDone"] = cue(0.8, 0),
	["world.item"] = cue(0.6, 0.04),
```

In `ASSET_IDS` als Platzhalter nur Klänge, die das Spiel schon benutzt. **Nicht angehört**, bitte im Playtest prüfen, vor allem `world.shard` und `world.bell`:

```lua
	["world.shard"] = "rbxassetid://15675062723",
	["world.capsule"] = "rbxassetid://15675016548",
	["world.bounce"] = "rbxassetid://15675055424",
	["world.lift"] = "rbxassetid://15675012262",
	["world.pop"] = "rbxassetid://9114176192",
	["world.launch"] = "rbxassetid://15675028888",
	["world.slide"] = "rbxassetid://15675028888",
	["world.speed"] = "rbxassetid://15675012262",
	["world.bell"] = "rbxassetid://17208204604",
	["world.splash"] = "rbxassetid://9114176192",
	["world.rustle"] = "rbxassetid://9114518077",
	["world.lantern"] = "rbxassetid://15675059323",
	["world.hello"] = "rbxassetid://9116394876",
	["world.hop"] = "rbxassetid://15675055424",
	["world.talk"] = "rbxassetid://9116394876",
	["world.quest"] = "rbxassetid://15675037413",
	["world.questDone"] = "rbxassetid://15675043410",
	["world.item"] = "rbxassetid://9112752910",
```

## 6. Optional
**Pip-Aufgabe „Sammle Splitter“.** `Economy.quests`: `{ id = "shards_40", kind = "shards", goal = 40, reward = 120, minRocket = 0, textKey = "quest.shards" }`, Text `["quest.shards"] = "Collect {goal} star shards"`,
in `QuestService` oben `local ShardService = require(script.Parent.ShardService)` und in `init()`:

```lua
	ShardService.collected:Connect(function(player: Player, count: number, _amount: number)
		progress(player, { shards = count })
	end)
```

**`DebugService`** (nur Studio), oben `local ShardService = require(script.Parent.ShardService)`, in `actions`:

```lua
	-- cluster, count?: star shards in front of the player
	cluster = function(player: Player, profile: any, count: any): any
		local character = player.Character
		if character == nil then
			return 0
		end
		local place = character:GetPivot() * Vector3.new(0, 0, -14)
		return ShardService.spawnCluster(profile.site, place, count or 8)
	end,
```

**Kalender im Test:** `Workspace:SetAttribute("SP_DebugDayOffset", 1)` auf dem **Server** schiebt den Tag weiter (Kapseln, tägliche Aufträge). Wirkt nur in Studio, Kapseln nach höchstens 5 s.

## 7. Schnittstellen für die UI und andere Dienste

| Element | Quelle |
|---|---|
| **Dialogfenster** | `ResidentController.setDialogueHandler(function(info) ... end)`. `info = { id, name, text, hint, view, short, progress, goal, stardust, treat?, treatCount }`, `view` = `"offer"`, `"active"`, `"ready"`, `"done"`. Knöpfe: `accept(id)`, `claim(id)` (warten, antworten `true`/`false`, Fehler-Toast kommt schon). Beim Schließen **immer** `endDialogue()`, sonst grüßt kein Bewohner mehr |
| **Auftragsliste** | `ResidentController.trackerChanged(list)` und `getTracked()` → `{ { id, name, text, progress, goal, ready } }`. `ready`: Häkchen und „zurück zu {name}“ |
| **Auftrag fertig** | `ResidentController.questFinished(id, stardust, treat?)`. Toast und Dank kommen schon |
| **Splitter-Zähler** | `ShardController.collected({ amount, count, stardust })`. Zeigt das HUD den Gewinn selbst: `ShardController.setPopupEnabled(false)`, sonst steht „★ +6“ über dem Kopf |
| **Kapsel-Fanfare** | `ShardController.capsuleFound({ treat, count, amount, found, total })`. Bei `found == total` groß feiern |
| **Spielzeug** | `ToyController.used(kind)`, `isRiding()` |

`stardust` im Dialog ist der Grundwert. Anzeigen: `ResidentQuests.reward(quest, State.getGear().rocket)`.

Muster für ein Fenster (`Dialogue.luau`, Aussehen frei):

```lua
ResidentController.setDialogueHandler(function(info: ResidentController.Dialogue)
	show(info) -- fills the window
	Menus.opened("resident", close, function() -- confirm = main button
		close()
		if info.view == "offer" then
			ResidentController.accept(info.id)
		elseif info.view == "ready" then
			ResidentController.claim(info.id)
		end
	end)
end)
-- close(): hide the window, Menus.closed("resident"), ResidentController.endDialogue()
```

**Server:**

```lua
ShardService    spawnCluster(siteId, position, count, kind?, life?): number   -- "meteor" (4 Stardust, max. 24), 90 s, setzt sich selbst auf den Boden
                Signale collected(player, count, amount), capsuleFound(player, siteId, foundToday)
ResidentService onSpotDiscovered(player, siteId, spotId) ; setDiscoveredCount((profile, siteId) -> number)
                Signale accepted(player, residentId), finished(player, residentId, amount)
```

Jeder Spieler darf jeden Splitter einer Traube einmal nehmen. Je Ort höchstens 120 gleichzeitig.

## 8. Was der Weltbau setzt

Alles unter `Workspace.World.<siteId>`, `Anchored`. **Reine Marker** (Zonen, Punkte) unsichtbar, `CanCollide`, `CanTouch`, `CanQuery` aus.
Modelle mit den Tags `React`, `QuestItem` oder Spielzeug-Tags: `ModelStreamingMode = Atomic`, sonst kann der Client ein halbes Modell messen. **Vorderseite −Z.**
Mengen je Viertel für Bubble Meadow (6 Viertel).

| Tag | Teil | Attribute | Je Viertel | Je Ort |
|---|---|---|---|---|
| `WildZone` | Part, Mitte auf Bodenhöhe (±10) | `Radius` (24, 6 bis 80), `Count` (3, höchstens 6), `SpotId` **oder** `Species = "tuftle, blibbo"` | 2 bis 3 | 14 |
| `ShardPoint` | Part oder Attachment, höchstens 6 über dem Boden | `Kind`: `single` (Standard), `trail`, `cluster`. Optional `Count`, `Spacing`, `Exact = true` | 7 single, 1 bis 2 trail, 1 cluster | 40 / 8 / 6 |
| `CapsulePoint` | Part, 1,2 über dem Boden | `CapsuleId` (1, 2, 3 ..., eindeutig), `District` (Text) | 3 | 18 |
| `Resident` | Part, **Unterkante auf dem Boden** | `ResidentId` | 1 | 6 |
| `QuestItem` | Part oder Model, sichtbar, `CanCollide` aus | `QuestId`, `Place` (1 bis n) | – | 3 (Kissen) |
| `BouncePad` | Part oder Model mit `PrimaryPart` = Fläche | `Power` 40 bis 130 | 1 bis 2 | 9 |
| `BubbleLift` | wie oben | `Height` 6 bis 90, `Speed` 6 bis 24 | 0 bis 1 | 3 |
| `Slide` | Part oder Model, fest, Gefälle mindestens 10° | `MaxSpeed` 20 bis 60 | 0 bis 1 | 3 |
| `SpeedPath` | flacher Part auf dem Weg | `Boost` 1,1 bis 2 | 1 | 6 |
| `LaunchFlower` | wie `BouncePad`, darin Attachment `LaunchTarget` | `Arc` 4 bis 40 | 0 bis 1 | 4 |
| `React` | Part oder Model | `Kind`, siehe unten | 25 bis 40 | 200 |

Regeln dazu:
- **`WildZone`:** Teichbewohner ans Ufer, nicht ins Wasser: Sie laufen auf festem Boden. Zonen mit `SpotId = "meadow_flowers"` bekommen nachts Noctulip als Besucher. 10 Studs um jeden `AlienAnchor` bleiben frei.
- **`ShardPoint`:** `trail` läuft ab dem Teil nach **vorn**. Der Server senkt jeden Splitter auf 2,2 über den Boden. Unter Dächern und Kronen das Teil unter die Decke setzen. `Exact = true` für Splitter in der Luft, zum Beispiel über einem Hüpfpilz.
- **`CapsulePoint`:** jeden Tag 5 von 18, möglichst aus verschiedenen Vierteln, auf allen Servern gleich.
- **`Resident`:** `sprinkles` Blumenfelder, `captain_gill` am Ufer mit Wasser rund 5 Studs vor ihm, `snorri` am großen Baum, `twirly` Dorfmitte, `professor_cap` Pilzhügel mit Blick, `echo` Grotte. 4 Studs rundum frei. Modell, Hinweis und Zusammenstoß baut der Client.
- **`QuestItem`:** `QuestId = "snorri_pillow"`, drei Kissen mit `Place` 1, 2, 3 im Wald, `CastShadow` aus. Nur Parts werden ausgeblendet, also keine Emitter, Lichter oder Decals darin.
- **Spielzeug:** Tag **und** Attribute sitzen am selben Teil oder Model. Runde Flächen als aufrechter Zylinder. Alle Teile des Models federn mit, darum nichts Fremdes hineinlegen.
- **`Power` in Höhe:** 60 → 9, 80 → 16, 100 → 25, 120 → 37 Studs (bei Schwerkraft 196).
- **`BubbleLift`:** Die Vorderseite zeigt zur Plattform. Oben gibt es einen kleinen Schubs von rund 5 Studs nach vorn. `Height` = Höhe der Plattform.
- **`LaunchTarget`:** auf dem Boden des Ziels, höchstens 220 Studs entfernt, die Flugbahn frei, dort **kein** weiteres Spielzeug.

Seit Pink Dunes (`tools/dunes4/toys.luau`, geprüft mit `tools/dunes4/rides.py`):
- **Mitfahrendes Teil:** ein Model `zip_harness` (Seilbahn) oder `ride_board` (`Slide`) im Spielzeug läuft als Kopie mit, das Original ist solange weg und ohne Zusammenstoß.
- **`ZipLine` mit `Hang` (Vector3)** = Platz des Models vom Root aus gesehen, `Seated = true` = Sitz statt Gurt, Attachment `RideExit` = Ausstieg bei einer Rundfahrt. Alle Teile `GateWall` öffnen sich für den, der fährt.
- **`BubbleLift` mit `Updraft = true`** = warme Luft statt Blase; den Staub bringt das Model selbst mit, Attachment `LiftExit` = Landeplatz.
- **Surfbahn** = `Slide` aus dünnen unsichtbaren Platten 0,3 über dem Sand genau in der Falllinie.

| `React`-`Kind` | Bau | Je Ort |
|---|---|---|
| `flower` | Model, Pivot unten, Gesicht nach −Z | 40 |
| `grass` | Part oder Model, Pivot unten | 90 |
| `lily` | flaches Part oder Model, darf fest sein | 12 |
| `bubble` | einzelne Kugel, 1 bis 3 Studs, Mitte 2 bis 5 über dem Boden | 20 |
| `bell` | Model oder Part, **Pivot am Aufhängepunkt**, `Note` = Halbtöne −12 bis 12 (Tonleiter: 0, 2, 4, 7, 9, 12) | 8 |
| `lantern` | Part, oder Model mit Teilen, deren Name mit `Glow` beginnt. Optional `Glow` (Color3) | 30 |

Nie zusammen mit `SP_Sway` oder `SP_Glow`, sonst bewegen oder färben zwei Skripte dasselbe Teil.

## 9. Zahlen

**Wirtschaft** (× `rocketMult`): single 2, trail und cluster 1 je Splitter, nach 480 s wieder da. Eine volle Runde sind 80 + 40 + 36 = 156 Stardust in 8 Minuten, also höchstens rund 20 je Minute. Kapseln zusammen
100 Stardust und 7 Leckerlis am Tag. Bewohner zusammen 470 am Tag, dazu einmalig 250.

**Leistung (gerechnet, nicht gemessen):**

| Teil | Obergrenze |
|---|---|
| Wilde Aliens | 12, bei schwachem Gerät oder reduzierter Bewegung 6. Unter 35 Studs jedes Bild, bis 80 jedes 2., weiter jedes 4., hinter der Kamera jedes 6. Ab 55 Studs ohne Glanzpunkte, Wangen, Mund. Höchstens rund 75 Bodenstrahlen/s |
| Splitter | 40 sichtbar (80 Teile), Umkreis 110 |
| Bewohner | gebaut unter 130 Studs, volle Rate unter 60, eine Sprechblase |
| Kleinigkeiten | 36 wach (18 bei reduzierter Bewegung), Umkreis 55, Ruhendes wird nicht bewegt, 4 Laternenlichter |
| Partikel | im Normalfall unter 25 lebend, kurz bis rund 60 |
| Dauerläufer | 4 × `PreRender`, 1 × `PreSimulation`, je Controller ein `BulkMoveTo` |

Alles reagiert auf `ReducedMotionEnabled`. Zustände sind nie nur Farbe: `!`, `...`, `✓` über den Bewohnern, Splitter als Stern, Kapsel als Kugel mit Band.

## 10. Playtest
Vorbereitung: 1 bis 5 eingebaut, Tests grün, je Tag mindestens ein Teil. `call(...)` und `debug(...)` wie in `docs/test-plan-server.md`. `debug("set", "tutorial", 6)`.

| # | Schritt | Erwartet |
|---|---|---|
| 1 | Start | alle drei Dienste „started“, keine `[StarPals]`-Warnung (fehlende Bewohnerplätze werden gemeldet) |
| 2 | Bei einer `WildZone` stehen | binnen 3 s wachsen Aliens außerhalb des Blicks aus dem Boden, höchstens 12. Sie laufen auf dem Boden, nicht durch Bäume |
| 3 | Langsam nähern, dann auf unter 5 Studs | sehen her, winken oder folgen. Zu nah: hüpfen weg und schauen zurück |
| 4 | `SP_DebugTimeOffset` auf Nacht | weniger Tagtiere, ein Noctulip, Laternen gehen nacheinander an |
| 5 | Durch eine Spur laufen | jeder Splitter fliegt sofort her, Ton steigt, „★ +5“. Stardust steigt um genau diese Zahl |
| 6 | Zurücklaufen | nichts da, nach 480 s wieder |
| 7 | `debug("cluster", 8)` | 8 größere Sterne, zusammen +32, nach 90 s weg |
| 8 | Kapsel finden | Toast „1/5“, Leckerli im Profil, nach Neubeitritt weiter weg. `SP_DebugDayOffset = 1`: fünf neue |
| 9 | Zu Sprinkles gehen | dreht den Kopf, Sprechblase, `!`. „Talk“: Auftrag angenommen, Zeichen `...` |
| 10 | dreimal `debug("next", "blumsy")` und fangen | Fortschritt 1, 2, 3, Zeichen `✓`. „Talk“: +120, 1 Star Candy, Dank |
| 11 | Snorris Auftrag | genau ein Kissen sichtbar, verschwindet beim Berühren, dann abgeben |
| 12 | Hüpfpilz im Stand, im Laufen, aus dem Fall, 20-mal | immer gleiche Höhe, federt, kein seitliches Schleudern |
| 13 | Blasenlift hoch, einmal unterwegs springen | sanft hinauf, oben nach vorn abgesetzt. Sprung lässt die Blase platzen |
| 14 | Rutsche ganz hinunter, einmal abspringen | sitzt, bleibt aufrecht, unten steht die Figur von selbst auf |
| 15 | Blume mit Ziel, 10-mal | landet jedes Mal höchstens 3 Studs neben dem Ziel |
| 16 | Schnellweg betreten, verlassen | schneller, nach rund 2 s wieder `WalkSpeed` 16 |
| 17 | Während Lift und Flug: sterben, abfliegen | keine Kraft bleibt an der neuen Figur (`StarPalsRide` fehlt), Tempo 16 |
| 18 | Gras, Glocke, Blase, Seerose, Blume | Antwort im selben Moment, danach alles wieder am alten Platz |
| 19 | Zwei Spieler an derselben Spur | beide bekommen alles |
| 20 | Reduzierte Bewegung | kein Drehen, Wippen und Überschwingen, alles bleibt benutzbar |
| 21 | MicroProfiler im Blumenfeld, 5 Minuten | Zeit je Bild der fünf Controller zusammen notieren, Ziel unter 1 ms am PC |

**Missbrauch** (vom Client). IDs von Splittern sind ganze Zahlen ab 1:

| # | Versuch | Erwartet |
|---|---|---|
| A1 | `call("Shard.Collect", { id })` weiter als 22 Studs weg | `far`, kein Stardust |
| A2 | dieselbe ID zweimal, auch in einer Liste `{ 5, 5 }` | einmal bezahlt, die zweite in `missed` |
| A3 | `{}`, 13 IDs, `{ "x" }`, `{ 0/0 }` | `invalid` |
| A4 | 60 Splitter in 2 s (Trauben per Debug) | höchstens 30 sofort und 5 je Sekunde, dann `rate` |
| A5 | `call("Capsule.Collect", 1)` von weit weg, danach nah, danach nochmal | `far`, ok, `claimed` |
| A6 | `call("Capsule.Collect", 9)` | `none` |
| A7 | `call("Resident.Claim", "sprinkles")` ohne Auftrag, dann direkt nach dem Annehmen | `none`, dann `locked` |
| A8 | `Resident.Claim` fertig, aber weit weg, danach nah und noch einmal | `far`, ok, `claimed` |
| A9 | `Resident.Accept` am selben Tag nach dem Abgeben | `claimed` |
| A10 | `call("Resident.PickUp", "snorri_pillow")` ohne Auftrag, von weit weg, am falschen Kissen | `none`, `far`, `far` |
| A11 | Client verschiebt seine Kopie von `Resident` oder Kissen | Server unverändert, `far` |
| A12 | alles während eines Flugs | `flying` |

## 11. Bekannte Grenzen
- Splitter-Zeiten liegen nur im Speicher: Neu beitreten setzt sie zurück. Bei 156 Stardust je voller Runde und rund 4 Minuten Laufzeit lohnt das nicht.
- Wer seine Figur per Exploit teleportiert, erreicht Splitter schneller, bleibt aber an Eimer und Nachwachszeit gebunden.
- Spielzeug wird vom Server nicht geprüft, es zahlt nichts aus.
- Während eines Fangs (auch Auto-Fang) startet kein Spielzeug.
- Ein Fang an einer Sichtung zählt für „Fang N Blumsy“, aber nicht für „an Bubble Pond“.
- Neue Orte: Block in `Config/Residents` und Teile setzen, kein Code. `Wildlife.nightGuests` ist für alle vier Orte gefüllt.
