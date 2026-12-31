# Star Pals – Technischer Plan v1

Verbindlich für alle Arbeiter. Änderungen an Verträgen (Abschnitt 4 bis 6) nur durch den Kopf, hier eintragen.

## 1. Grundsätze
- Server entscheidet alles, was Wert hat (Ziehung, Währung, Inventar, Freischaltungen). Client zeigt nur an und meldet Eingaben.
- Daten statt Sonderfälle: Arten, Orte, Werkzeuge, Preise stehen in `Config`. Ein neuer Planet ist neue Daten plus neue Karte.
- Reine Logik (ohne Roblox-Dienste) liegt in `Shared/Logic` und hat Tests. Dienste bleiben dünn.
- `--!strict` in allen eigenen Modulen. Keine veralteten APIs (Liste: `docs/recherche/geraet-inventar.md`, 4h).
- Kein Code der LihFolk-Module und keine Pack-Dateien im Git (Lizenz). Im Git stehen nur unsere Adapter und die Asset-IDs.

## 2. Ordner im Repo und Abbild in Studio
| Repo | Studio |
|---|---|
| `src/shared/**` | `ReplicatedStorage.StarPals.Shared.**` |
| `src/server/**` | `ServerScriptService.StarPals.**` |
| `src/client/**` | `StarterPlayer.StarterPlayerScripts.StarPals.**` |
| `world/*.luau` | Bauskripte, in Edit ausführen, erzeugen `Workspace.World.<siteId>` |
| `tools/` | Sync-Skript, Simulation, Testläufer |
| (nicht im Git) LihFolk-Module | `ServerStorage.LihFolk.*`, `ReplicatedStorage.LihFolk.*` |

Dateiendung bestimmt die Klasse: `*.server.luau` Script, `*.client.luau` LocalScript, sonst ModuleScript. `init.luau` wird zum Ordner-Modul.
Der Sync (`tools/sync.luau`, läuft per `execute_luau` in Edit) holt die Dateien über einen lokalen HTTP-Server aus dem Repo-Ordner
(oder von GitHub Raw per Commit-SHA) und setzt `Source`. So wandert kein Code durch den Agenten-Text.

## 3. Module
```
Shared/
  Config/Rarities, Aliens, Sites, Gear, Treats, Conditions, Economy, Strings
  Logic/Luck        -- Gewichte + Glück -> Chancen (eine Tabelle für Ziehung und Anzeige)
  Logic/Roll        -- Ziehung von Art, Größe, Varianten aus Seed
  Logic/CatchSim    -- Minispiel als reine Simulation (Stimmungsplan aus Seed, Nachrechnen von Eingaben)
  Logic/Value       -- Verkaufswert
  Logic/Format      -- Zahlen, "1 in X", Zeiten
  Types             -- alle exportierten Typen
  Net               -- Namen und Prüfregeln aller Remotes (eine Stelle)
Server/
  Main.server       -- lädt Dienste in fester Reihenfolge
  Ports/DataPort    -- Adapter auf LihFolk PlayerData
  Ports/NetPort     -- Adapter auf LihFolk Net (Rate-Limit, Typprüfung)
  Services/CatchService, InventoryService, GearService, TravelService, ConditionService (Tag/Nacht, Wetter),
           IndexService, OnboardingService, AnnounceService, CompanionService, GiftService, QuestService
Client/
  Main.client
  Controllers/CatchController (Zustandsmaschine + Eingabe), SpotController, TravelController, LightingController (einziger, der Lighting ändert),
              AlienBuilder (baut Aliens aus `look`), CompanionController, AudioController, InputController
  UI/Hud, CatchHud, RevealCard, Backpack, Kiosk, Index, StarMap, Toasts, Settings, PipGuide
```

## 4. Datenverträge (Auszug aus `Shared/Types`)
```lua
export type RarityId = "common"|"uncommon"|"rare"|"epic"|"legendary"|"mythic"
export type SizeId = "tiny"|"normal"|"big"|"giant"
export type Look = {
  body: "blob"|"bean"|"drop"|"puff"|"star"|"jelly"|"shell"|"worm"|"shard",  -- shard nur für harte Aliens
  primary: Color3, secondary: Color3, accent: Color3,
  eyes: { count: number, size: number, style: "round"|"sleepy"|"sparkle"|"narrow" },
  extras: { string },      -- "antenna","ears","tail","wings","spots","glow","crown","horns","spikes","fin","leaf","scarf"
  scale: number,           -- Grundhöhe in Studs (1.5 bis 4)
  motion: "bounce"|"float"|"wobble"|"waddle"|"hover",
  cute: boolean,
}
export type AlienDef = { id: string, name: string, rarity: RarityId, site: string, spots: {string},
  valueFactor: number, night: boolean?, weatherOnly: boolean?, blurb: string, look: Look }
export type SpotDef = { id: string, site: string, name: string, pool: {string} }   -- pool = alien ids
export type SiteDef = { id: string, planet: string, name: string, rocketTier: number, origin: Vector3, lighting: string, weather: string }
export type CaughtAlien = { u: string, a: string, z: SizeId, sh: boolean?, wv: boolean?, t: number }  -- u = eindeutige ID
export type Profile = {
  version: number, stardust: number,
  gear: { beamer: number, scanner: number, pack: number, rocket: number },
  treats: { [string]: number }, activeTreat: string?,
  backpack: { CaughtAlien }, companion: string?,          -- companion = u
  index: { [string]: { n: number, best: SizeId, sh: boolean?, wv: boolean? } },
  claimed: { [string]: boolean },                           -- Buch-Belohnungen
  stats: { catches: number, flees: number, playtime: number, sold: number },
  tutorial: number, site: string,
  settings: { tapToggle: boolean, autoCatch: boolean, leftHanded: boolean },
}
```

## 5. Ports (stabile Schnittstelle, darunter LihFolk)
```lua
-- Server/Ports/DataPort
DataPort.get(player): Profile?            -- nil solange nicht geladen; nie mit Ersatzdaten weiterspielen
DataPort.waitFor(player, timeout: number): Profile?
DataPort.changed(player, key: string)      -- meldet Änderung, löst Replikation des Schlüssels an den Client aus
DataPort.onLoaded: Signal(player, profile) ; DataPort.onReleasing: Signal(player, profile)
-- Server/Ports/NetPort (Server) und Shared/Net (Namen)
NetPort.on(name, handler(player, ...) -> ...)     -- RemoteFunction-artig, mit Rate-Limit und Typprüfung aus Shared/Net
NetPort.fire(player, name, ...) ; NetPort.fireAll(name, ...)
-- Client: Net.call(name, ...) -> ... ; Net.on(name, handler)
```

## 6. Remotes (`Shared/Net`)
| Name | Richtung | Inhalt |
|---|---|---|
| `Catch.Begin(spotId)` | C→S, Antwort | `{ ok, token, lureTime, rarity, plan }` oder Fehler (`"full"`,`"far"`,`"busy"`) . `plan` = Stimmungsplan aus Seed |
| `Catch.Finish(token, inputs)` | C→S, Antwort | `inputs` = Liste der Zeitpunkte, an denen Halten an/aus ging. Server rechnet mit `CatchSim` nach, prüft Mindestdauer und Abstand. Antwort `{ caught: CaughtAlien?, value, isNew, fled }` |
| `Catch.Quick(spotId)` | C→S, Antwort | Schnellfang, wenn freigeschaltet |
| `Inv.Sell(uList)` / `Inv.SellAll()` | C→S, Antwort | neuer Kontostand |
| `Gear.Buy(line)` / `Treat.Buy(id, n)` / `Treat.Use(id?)` | C→S, Antwort | |
| `Travel.Go(siteId)` | C→S, Antwort | Server prüft Raketenstufe, streamt Ziel vor, versetzt |
| `Index.Claim(key)` | C→S, Antwort | |
| `Companion.Set(u?)` | C→S | |
| `Settings.Set(key, value)` | C→S | |
| `Data.Sync(key, value)` | S→C | Profil-Schlüssel nach Änderung |
| `World.Conditions(state)` | S→C | Tag/Nacht, Wetter je Planet, Restzeit |
| `Announce.Catch(info)` | S→alle | Legendär und Mythisch |
| `Guide.Step(n)` | S→C | Tutorial |

Der Client erfährt die Seltenheit beim Auftauchen (Farbe des Leuchtens macht Spannung), die Art erst nach dem Fang.

## 7. Welt
`Workspace.World.<siteId>` enthält `Spawn`, `LandingPad`, `Rocket` (ProximityPrompt „Star Map“), `Kiosk`, `IndexBoard`, `Landmark`,
`Spots/<spotId>` (unsichtbarer Zonen-Part mit Attribut `SpotId`, plus sichtbarer Ring, Schild und `AlienAnchor`), `Geometry`, `Backdrop`.
Orte liegen mindestens 2.000 Studs auseinander und unter 10.000 Studs vom Ursprung: `pompom_meadow` (0,0,0), `pompom_dunes` (3000,0,0),
`glimmer_hollow` (0,0,3000), `glimmer_lake` (3000,0,3000). StreamingEnabled bleibt an. Reisen: nur der Server versetzt, vorher `RequestStreamAroundAsync`.
Licht je Ort als Preset in `Config/Sites` (Startwerte aus dem Vault, siehe Inventar 4f), der Client blendet um.
Budgets Handy: je Ort höchstens 10.000 Instanzen, 8 bis 12 Lichter, 300.000 bis 600.000 sichtbare Dreiecke.

## 8. Qualitätstor für jede Lieferung
1. Vault-Suche und `get_best_practices` zum Thema vor dem Schreiben.
2. Tests der reinen Logik grün (in Studio über `tools/run_tests.luau`).
3. Playtest in Studio: Konsole ohne Fehler, die Funktion einmal komplett durchgespielt.
4. UI: Checkliste aus `docs/recherche/ui-regeln.md` Abschnitt 9, Screenshots bei 844×390 und 1920×1080.
5. Kritiker-Durchgang (eigener Agent oder `/lihfolk:audit`, bei Bildern `quality-score`, Ziel 8,5).
6. `save_place`, Commit, `docs/STAND.md` aktualisieren. Was nicht getestet wurde, steht dort.

## 9. Shared-API (Ist-Stand)
Quelle: `src/shared/`. Alle Configs sind tief eingefroren (`Freeze.deep`): vor dem Ändern `table.clone`. `byId[x]` ist bei unbekannter ID `nil`,
also Client-Eingaben immer prüfen. Chancen, Glück und Anteile sind Brüche (0.35 = 35 %), Zeiten Sekunden.

```lua
-- Config (jeweils require(Shared.Config.X))
Rarities    { list, byId }   RarityDef { id, order 1..6, name, baseWeight, luckShare, baseValue, color, colorDark, symbol,
                             catch = { curiousMin, curiousMax, shyMin, shyMax, fill, drain, patience } }
Aliens      { list, byId }   AlienDef (Abschnitt 4). look.eyes.size = Augendurchmesser / Körperhöhe (0.16 bis 0.32)
Sites       { list, byId, spots = { list, byId }, planets = { list, byId }, lighting, startSite, startSpot }
                             SiteDef + spots = { spotA, spotB };  SpotDef.pool wird aus AlienDef.spots abgeleitet
                             lighting[site.lighting] = { day = LightingPreset, night = LightingPreset }
                             LightingPreset { clockTime, ambient, outdoorAmbient, brightness, exposure, stars, aurora 0..1,
                               atmosphere { density, offset, color, decay, glare, haze }, bloom { intensity, size, threshold },
                               colorCorrection { brightness, contrast, saturation, tint } }
Gear        { list, byId }   GearLine { id, name, blurb, maxTier, tiers }.  ACHTUNG: tiers[level + 1], level beginnt bei 0
                             GearTier { tier, name, price, color, power?, grace?, drainMult?, luck?, lureSpeed?, capacity?, site? }
Treats      { list, byId }   TreatDef { id, name, blurb, price, luck, lureMult, color }: speedy_snack, star_candy, moon_cake
Conditions  { dayLength, nightLength, cycleLength, weatherInterval, weatherDuration, weather = { list, byId } }
                             Nacht = t % cycleLength >= dayLength.  weatherInterval = Start bis Start, Planeten abwechselnd
                             WeatherDef { id, planet, name, variantName, luck, startKey, endKey, color }: bubble_rain, aurora
Economy     { currencyName, startStardust, sizes = { list, byId }, shiny, weatherVariant { chance, valueMult },
              luck { cap, buddy, buddyRange, perCompletedSite },
              catch { startProgress, target, warning, throwTime, lureMin, lureMax, lureFloor, lureFirst, greetTime, resultTime,
                      perfectTolerance, perfectBonus, maxInputs, timeTolerance, fleeStreakForHelp, fleeStreakGrace },
              quickCatch { speciesCatches, rarities, time, resultTime }, autoCatch { totalCatches, rarities, speed, callWait },
              announceRarities, indexRewards { spots[spotId], sites[siteId] }, gift { interval, list },
              quests { perDay, list, byId }, rocketMult[rocket + 1], lookExtras, pacing }
Strings     .texts[key];  Strings.get(key, values?): string      -- Fehlercode x -> "error.x", Tutorial n -> "guide.n"

-- Logic (reine Funktionen)
Luck.sources(stats, weatherId?, buddyNear, completedSites): LuckSources
Luck.total(sources): number                                      -- gedeckelt; Ergebnis kommt in ctx.luck
Luck.odds(spotId, ctx): OddsTable   { spot, luck, tiers[rarityId], aliens[alienId], list = { { alien, rarity, chance } } }
Luck.isAvailable(alienDef, ctx): boolean ; Luck.tierWeight(rarityDef, luck): number
  ctx = { luck: number, night: boolean, weather: string? }       -- weather = aktives Wetter auf DIESEM Planeten; luck enthält es schon
Roll.catch(rng, spotId, ctx): (alienId, size, shiny, weatherVariant)
Roll.withOdds(rng, odds, ctx): (alienId, size, shiny, weatherVariant) ; Roll.alien(rng, odds) ; Roll.size(rng)
Roll.firstCatch(rng, spotId): (alienId, "normal", false, false)
Stats.of(gearLevels, activeTreat?): GearStats
  { power, grace, drainMult, scannerLuck, treatLuck, luck, lureSpeed, capacity, rocketTier }   -- Leckerli schon eingerechnet
Stats.level(gear, lineId): number ; Stats.tier(lineId, level): GearTier? ; Stats.nextTier(gear, lineId): GearTier?
Stats.withFleeStreak(stats, fleeStreak): GearStats               -- vor CatchSim.plan anwenden
CatchSim.plan(seed, rarityId, stats): Plan
  { seed, rarity, segments = { { mood = "curious"|"shy", start, stop } }, fill, drain, grace, patience, startProgress, target }
CatchSim.evaluate(plan, inputs): CatchResult { valid, success, fled, perfect, finishTime, progress }
CatchSim.minTime(plan): number ; CatchSim.lureTime(rng, stats, isFirstCatch): number
CatchSim.newState(plan): SimState ; CatchSim.step(plan, state, holding) ; CatchSim.result(state): CatchResult   -- Client live
CatchSim.moodAt(plan, time): (mood, warning, secondsLeft) ; CatchSim.DT = 1/60
Value.of(caught): number ; Value.total(list): number ; Value.perfectBonus(caught): number
Index.spotProgress(index, spotId): (found, total) ; Index.siteProgress(index, siteId): (found, total)
Index.isComplete(index, key): boolean ; Index.completedSites(claimed): number      -- key "spot:<id>" / "site:<id>"
Format.compact(n) "1.2K" ; Format.commas(n) "1,234" ; Format.oneIn(p) "1 in 250" ; Format.percent(p) "0.9%"
Format.luck(l) "+35%" ; Format.time(s) "01:15"

-- Net: { list, byName }  RemoteDef { name, kind = "function"|"event", direction = "C2S"|"S2C"|"S2All",
--   args = { { name, type, optional?, min?, max?, maxLength?, items? } }, rate = { calls, per }? }
-- Tests: tools/run_tests.luau in Studio ausführen -> { passed, failed, specsFailed }
```

**Ablauf eines Fangs (verbindlich für Server und Client)**
- Zeit 0 des Plans ist der **erste Druck** auf Halten, nicht das Auftauchen. `inputs` = aufsteigende Zeiten seit diesem Druck: an, aus, an, ...
  Das erste Element ist also normalerweise 0. Der letzte Zustand gilt bis zum Ende weiter.
- Client: je 1/60 s ein `step`; beim Umschalten `state.time` notieren (nicht die Uhrzeit), nach `state.done` `Catch.Finish` senden.
- Server: `evaluate(plan, inputs)` mit dem eigenen, gemerkten Plan. Erfolg nur, wenn seit `Catch.Begin` mindestens
  `lureTime + finishTime - Economy.catch.timeTolerance` vergangen ist. `valid = false` ist ein ungültiger Aufruf. Flucht braucht keine Zeitprüfung.
- `perfect`: sofort `Value.perfectBonus` als Stardust gutschreiben, nichts am Alien speichern.
- Schnellfang: Der Server würfelt die Art schon bei `Catch.Begin`. Vorschlag: Antwort zusätzlich mit `quick: boolean`. Ist es wahr, darf der
  Client den offenen Fang nach `lureTime` + 0,8 s mit `Catch.Quick(spotId)` statt `Catch.Finish` abschließen.
- Mythische Arten zählen nicht für „vollständig“. Das Glück für einen Landeplatz gilt ab dem Abholen der Belohnung (`claimed["site:<id>"]`).

## 10. Entscheidungen des Kopfes zu offenen Vertragspunkten (31.12.2026)
- `Catch.Begin` antwortet zusätzlich mit `quick: boolean`. `Catch.Quick(token)` schließt genau diesen offenen Fang ab (statt `spotId`).
- Neue Remotes: `Data.Request()` (C→S, Antwort: ganzes Profil + aktuelle Bedingungen, einmal beim Start), `Guide.Reached(step)` (C→S, Client meldet
  „am Ziel angekommen“, Server prüft Abstand), `Guide.Skip()` (C→S), `Gift.Claim()` (C→S, Antwort), `Quest.Claim(id)` (C→S, Antwort).
- `Profile` bekommt: `fleeStreak: number`, `gift = { nextAt: number, day: number, count: number }` (`nextAt` in Spielzeit-Sekunden),
  `quests = { day: number, list = { { id: string, progress: number, claimed: boolean } } }`.
- `Freeze`, `Logic/Index` und `Tests` gehören offiziell zu `Shared`.
- Erstes Upgrade nach 3 bis 4 Fängen (rund 3 Minuten) ist gewollt. Die „5 Minuten“ in KONZEPT 7 sind damit überholt.
- Aus den Bauplänen: Fallschaden aus. Kulissen fremder Orte blendet der Client aus. Nach der Landung Kamera leicht nach unten neigen.
  Gold ist für Benutzbares reserviert. „Giant ×3“ betrifft den Wert; die sichtbare Größe ist Tiny 0,7, Normal 1, Big 1,35, Giant 1,8.
