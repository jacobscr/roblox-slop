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

## 11. Server-API (Ist-Stand)
Quelle: `src/server/`. Geschrieben ohne Luau-Laufzeit, also **noch nie gelaufen**. Prüfablauf: `docs/test-plan-server.md`.

**Start.** `Main.server` lädt `Ports.DataPort` und `Ports.NetPort` und ruft dort `init()` und `start()` auf, falls es sie gibt (ohne Argumente). Danach `init()` aller Dienste,
dann `start()` aller Dienste, `DataService` zuletzt. Fehler eines Dienstes werden gemeldet, die übrigen laufen weiter (außer sie brauchen ihn).
Zusätzliche Module in `Services/`: `ProfileOps` (einziger Nutzer von DataPort), `WorldMap` (Orte und Abstände), `DebugService` (nur in Studio).
Neu in Shared: `Signal`, `Logic/Defaults` (`Defaults.profile()` = frisches Profil, `Defaults.fill(profile)` ergänzt fehlende Schlüssel).

### 11.1 Was der Server von den Ports erwartet
- `DataPort.get(player)` liefert die **lebende, veränderbare** Tabelle, immer dieselbe je Sitzung. `DataPort.changed(player, key)` **darf nicht warten (yield)** und liest den
  Wert selbst aus dem Profil; der Wert kann `nil` sein (`companion`, `activeTreat`). Vorlage für neue Profile: `Defaults.profile()`.
- `DataPort.onLoaded` und `onReleasing` haben `:Connect(fn(player, profile))`. `onReleasing` feuert **vor** dem letzten Speichern, die Verbindungen müssen synchron
  durchlaufen sein (kein `task.defer`), sonst fehlt das zurückgegebene Leckerli im Spielstand.
- `NetPort.on(name, handler)`: bei `kind = "function"` ist der Rückgabewert die Antwort, bei `kind = "event"` wird er ignoriert. Abgelehnte Aufrufe beantwortet NetPort selbst mit
  `{ ok = false, error = "rate" }` oder `{ ok = false, error = "invalid" }`. Handler dürfen warten (nur `Data.Request` und `Travel.Go` tun das).

### 11.2 Antworten
Jede Antwort ist `{ ok = true, ... }` oder `{ ok = false, error = code }`; Text dazu: `Strings "error.<code>"`. Überall möglich: `invalid`, `loading`, `rate`.
`stardust` ist immer der neue Kontostand. Beträge sind ganze Zahlen.

| Remote | Antwort bei Erfolg | Eigene Fehler |
|---|---|---|
| `Catch.Begin(spotId)` | `token, lureTime, rarity, plan, quick: boolean, isNew: boolean, treat: string?` | `flying`, `busy` (+ `token` des offenen Fangs), `far`, `full` |
| `Catch.Finish(token, inputs)` | Erfolg: `caught, value, isNew, isRecord, fled = false, perfect, bonus, stardust`. Flucht: `fled = true, value = 0, isNew = false, treatBack: string?` | `expired`, `early` (+ `wait` in Sekunden, Fang bleibt offen) |
| `Catch.Quick(token)` | wie Finish-Erfolg, `perfect = false, bonus = 0` | `expired`, `locked`, `early` (+ `wait`) |
| `Inv.Sell(uList)` | `sold` (Anzahl), `amount, stardust` | `none` |
| `Inv.SellAll()` | wie `Inv.Sell`, ohne den Begleiter | `none` |
| `Gear.Buy(line)` | `line, level, stardust, site: string?` (nur Rakete: der Ort, dem sie neu standhält) | `maxed`, `poor` |
| `Treat.Buy(id, n)` | `id, count` (neuer Vorrat), `stardust` | `poor` |
| `Treat.Use(id?)` | `id: string?` | `none` |
| `Travel.Go(siteId)` | `site`, erst nach der Landung (bis rund 7 s) | `ship` (hält dort nicht stand), `here`, `flying`, `closed` (Ort fehlt im Workspace) |
| `Index.Claim(key)` | `key, amount, luck, stardust` | `locked` (nicht vollständig), `claimed` |
| `Quest.Claim(id)` | `id, amount, stardust` | `none` (heute nicht dabei), `locked`, `claimed` |
| `Gift.Claim()` | `amount, treat: string?, count, left, stardust` | `locked` (+ `left` in Sekunden) |
| `Data.Request()` | `profile: Profile, conditions: ConditionsState` | wartet bis 20 s auf das Laden |

Ohne Antwort (Events): `Companion.Set(u?)` und `Settings.Set(key, value)` melden den gültigen Wert immer über `Data.Sync` zurück, auch nach Ablehnung.

Seit Etappe 3a: `Settings` kennt zusätzlich `music`, `sounds` und `calm` (Standard an, an, aus). Die Bedingungen für den Client enthalten
`nextWeather` je Planet. `Logic/Index.stars(entry)` liefert die drei Sterne des Buchs (gefangen, groß, Shiny oder Wettervariante).
`settings.autoCatch` geht erst ab 25 Fängen an. `Guide.Reached(step)` wirkt nur bei Schritt 1 und nur in einer Fangzone. `Guide.Skip()` setzt `tutorial = 6`.

Server an Client: `World.Conditions(ConditionsState)` beim Beitritt und bei jedem Wechsel (der Client zählt `phaseLeft` und `left` selbst herunter);
`Announce.Catch({ player = Anzeigename, userId, alien, rarity, z, sh, wv })` 1,2 s nach dem Fang; `Guide.Step(n)` nach jedem Schritt und nach `Data.Request`, `0` = ausblenden.
**Chatzeile:** `TextChannel:DisplaySystemMessage` geht laut Doku nur im LocalScript. Der Client schreibt sie beim Empfang von `Announce.Catch`.

### 11.3 Regeln, die über die Abschnitte 4 bis 10 hinausgehen
- **Abbrechen („Back“):** `Catch.Finish(token, {})`. Zählt nicht für `flees` und `fleeStreak`. Danach dauert das nächste Locken länger, falls das alte noch nicht vorbei wäre
  (bis Lockzeit + 5 s). Sonst könnte man Gewöhnliche wegwerfen, bis Legendär kommt. `lureTime` in der Antwort enthält das schon.
- Ein offener Fang endet auch bei Abflug, Tod, Verlassen und nach Ablauf (Lockzeit + 15 s + Geduld + 15 s). Das Leckerli kommt immer zurück. `Catch.Finish` antwortet dann `expired`.
- Der erste Fang verbraucht kein Leckerli. Ist das letzte Leckerli verbraucht, wird `activeTreat` nach dem Fang `nil`.
- Quest- und Geschenk-Stardust × `rocketMult`, wie in der Simulation. Geschenke sammeln sich nicht an. `gift.day` = Tag der letzten Abholung, `gift.count` = Anzahl insgesamt.
- Tag, Nacht und Wetter hängen an der globalen Serveruhr, also auf allen Servern gleich. Tagesaufgaben wechseln um 00:00 UTC, nicht Abgeholtes verfällt.
- Tutorial 6 = fertig. Flieht das Alien in Schritt 3, geht es zurück zu 2. Jeder Werkzeugkauf zählt für Schritt 5.
- `stats.playtime` läuft jede Sekunde, wird aber nur etwa jede Minute gesendet. Der Client zählt dazwischen selbst.

### 11.4 Spieler-Attribute (Server schreibt, alle Clients lesen)
`BeamerLevel`, `ScannerLevel`, `PackLevel`, `RocketLevel` (Zahl). `CompanionAlien` (Arten-ID), `CompanionSize`, `CompanionShiny`, `CompanionVariant`, `CompanionId`.
`CompanionId` wird als Letztes gesetzt: auf `GetAttributeChangedSignal("CompanionId")` hören. `nil` = kein Begleiter.

### 11.5 Workspace
- `Workspace.World.<siteId>.Spawn`: **BasePart** (auch SpawnLocation), Vorderseite −Z. Der Server setzt Figuren 3,5 Studs über die Oberkante, ±3 Studs versetzt. Fehlt er: `closed`.
- Fangzone: Part mit Tag **`CatchSpot`** und Attribut `SpotId`, optional `Radius`. Der Tag darf auch am Model sitzen, dann heißt das Part darin `Zone`. Ohne Tag sucht der Server
  `World.<siteId>.Spots.<spotId>.Zone`. Erlaubt: waagerecht `Radius` + 6, senkrecht ±20 Studs zur Mitte der Zone.
- Nur für Tests in Studio: `Workspace`-Attribut `SP_DebugTimeOffset` (Sekunden) verschiebt die Uhr; `ServerStorage.StarPalsDebug` ist eine BindableFunction.

### 11.6 Öffentliche Funktionen und Signale
```lua
ProfileOps      get(player) ; waitFor(player, timeout) ; changed(player, key) ; addStardust(player, profile, n) ; trySpend(player, profile, n): boolean
                addTreat(player, profile, id, n) ; ready(player, profile) ; releasing(player, profile)      -- die letzten beiden sind Signale
WorldMap        siteFolder(siteId) ; spawnPart(siteId) ; zone(spotId) ; root(player) ; isAtSpot(player, spotId): boolean
ConditionService getState(): ConditionsState ; getContext(player | siteId): { night, weather? }
                Signale nightChanged(night), weatherStarted(weatherId, planetId), weatherEnded(weatherId, planetId)
TravelService   isFlying(player) ; isShipReady(profile, siteId) ; Signale departing(player, siteId), arrived(player, siteId)
InventoryService capacity(profile) ; isFull(profile) ; find(profile, u) ; add(player, profile, caught) ; Signale sold(player, count, amount), companionLost(player)
GearService     Signale bought(player, line, level), siteUnlocked(player, siteId)
CatchService    isBusy(player) ; Signale begun(player, spotId), caught(player, CaughtInfo), lost(player, "fled"|"missed"|"expired"|"cancelled")
IndexService    Signal claimed(player, key)          DataService    Signal requested(player)
```

## 12. Weitere Entscheidungen des Kopfes (31.12.2026, abends)
- **Kiosk-Nähe:** `Inv.Sell`, `Inv.SellAll`, `Gear.Buy` und `Treat.Buy` gehen nur innerhalb von 25 Studs um einen `Kiosk` des eigenen Landeplatzes
  (Fehlercode `far`). `Treat.Use`, Buch und Einstellungen gehen überall. So hat der Kiosk einen Sinn, der Weg ist höchstens 8 Sekunden.
- **Aufgaben** verfallen um 00:00 UTC, auch wenn sie fertig, aber nicht abgeholt sind. Das UI zeigt die Restzeit.
- **Licht:** Die Tabellen in `docs/welt/<site>.md` gelten. Beim Bau jedes Landeplatzes wird `Config/Sites` daran angepasst und per Screenshot nachgestellt.
- **Welt-Tags:** Jede Fangzone trägt den Tag `CatchSpot` mit Attributen `SpotId` und `Radius`. Jeder `Backdrop`-Ordner trägt `SP_Backdrop`.
  `Spawn` ist ein BasePart. Jeder `Kiosk` trägt den Tag `Kiosk`.
- **AlienBuilder:** Vorderseite ist −Z. Augen-Teile heißen mit „Eye“, „Pupil“ oder „Glint“ im Namen. Der Client bewegt die Modelle selbst
  (`Util/Motion`), `AlienBuilder.animate` wird nur für Galerie und Buch-Vorschau genutzt.
- **Studio-Einstellung:** `Workspace.PlayerScriptsUseInputActionSystem = Enabled`.
- **Ton:** Alle Klang-IDs sind noch leer. Klänge werden in der Feinschliff-Etappe gewählt (nur Roblox-eigene oder lizenzfreie Quellen).
- Client-Schnittstellen stehen in `docs/client-api.md`, Server in Abschnitt 11, Testplan in `docs/test-plan-server.md`.

## 13. Zahlen des Minispiels (31.12.2026, nachgeschärft)
Regel: Durchgehendes Halten ist nie die beste Strategie. Bis Selten klappt es immer, ab Episch muss man loslassen.
Die Werte stehen in `Config/Gear` (Beamer), `Config/Rarities` (Art) und `Config/Economy` (`perfectBonus`) und sind **gemeinsam** ausgerechnet. Nie einen
allein ändern. Danach `tools/pacing_sim.py` und die Tests laufen lassen (`CatchSim.spec` prüft die ganze Tabelle mit je 300 Plänen).

| Beamer | 0 | 1 | 2 | 3 | 4 | 5 |
|---|---|---|---|---|---|---|
| `power` (füllt schneller) | 1,0 | 1,1 | 1,2 | 1,35 | 1,55 | 1,8 |
| `grace` (verzeiht spätes Loslassen, s) | 0,40 | 0,44 | 0,48 | 0,52 | 0,56 | 0,60 |
| `drainMult` (Verlust danach) | 1,0 | 1,18 | 1,36 | 1,67 | 1,82 | 2,21 |

Ein stärkerer Strahl erschreckt also mehr, wenn man gar nicht loslässt. Wer reagiert, spürt davon nichts, weil `grace` mitwächst. Der Kiosk zeigt
darum `grace` an („Forgives“), nicht den Verlust. Legendär: `shy` 1,2 bis 1,35 s (vorher 1,1 bis 1,4), `drain` 22,8 (vorher 40).

**Nie loslassen, Erfolg** (6.000 Pläne je Feld, Python-Nachbau, gerundet):

| Seltenheit | 0 | 1 | 2 | 3 | 4 | 5 |
|---|---|---|---|---|---|---|
| Gewöhnlich, Ungewöhnlich, Selten | 100 % | 100 % | 100 % | 100 % | 100 % | 100 % |
| Episch | 64 % | 71 % | 82 % | 90 % | 100 % | 100 % |
| Legendär | 0 % | 0 % | 0 % | 0 % | 50 % | 92 % |
| Mythisch | 0 % | 0 % | 0 % | 0 % | 0 % | 0 % |

**Sekunden bis zum Fang, wenn es klappt** (nie loslassen / Reaktion 0,35 s):

| Seltenheit | 0 | 1 | 2 | 3 | 4 | 5 |
|---|---|---|---|---|---|---|
| Episch | 19,7 / 8,7 | 18,6 / 7,6 | 17,3 / 6,9 | 15,3 / 6,3 | 9,5 / 5,0 | 6,6 / 4,0 |
| Legendär | – / 12,4 | – / 11,2 | – / 10,0 | – / 8,9 | 20,9 / 7,4 | 17,2 / 6,3 |
| Mythisch | – / 16,7 | – / 15,0 | – / 13,6 | – / 11,9 | – / 10,1 | – / 8,6 |

- Langsamer Spieler (0,8 s Reaktion): mindestens 98 % in jedem Feld, auch mythisch.
- **Nicht ganz erreicht:** „Loslassen ist doppelt so schnell“ gilt bei Episch nur bis Beamer 3. Danach ist es rund 1,9- und 1,7-fach, weil dieselben
  Beamer-Werte bei Episch 100 % und bei Legendär nur 50 und 90 % ergeben sollen.
- Bis Selten ist Halten etwa gleich schnell wie Loslassen. Dort lohnt Loslassen nur wegen des Perfekt-Bonus (jetzt 15 %).
- Hilfe nach zwei Fluchten in Folge: `fleeStreakGrace` jetzt +0,1 s statt +0,2 s. Mit 0,2 hätte Durchhalten bei Legendär schon mit Beamer 0 zu 84 %
  geklappt. Mit 0,1 sind es 4, 9, 23, 44 % bei Beamer 0 bis 3, bei Episch 100 %. Gilt immer nur für den nächsten Fang.

## 14. Neue Welt (Stand 01.01.2027)
- **Modelle:** Blender (`tools/model/*.py`) → `tools/upload_models.py` → `world/model_ids.json` → `ServerStorage.StarPalsModels` → `world/Place.luau`. Ein Modell besteht aus
  einem Mesh je Werkstoff (Endung `wood`, `metal`, `glow`, ...). Kollision sind unsichtbare Kästen aus `world/anchors/*.json`, nie das Mesh selbst.
- **Fernfassung:** Endung `_far`. `Place.model` stellt sie in den Ordner `Far`, `DistanceController` schaltet zwischen nah und fern um (Marken `SP_Near`, `SP_Far`).
- **Orte der Viertel:** `world/places/*.json` → `python tools/places.py` → `world/MeadowPlaces.luau` → `world/MeadowWilds.luau` (Wald, Fälle, Hügel, Brücken). Dorf: `MeadowVillage`.
- **Nur auf dem Client:** Gras um die Kamera (`GroundCoverController`), ferne Kleinpflanzen aus (`DistanceController`), Tiere mit Knochen (`Util/Beasts`, `BeastMotion`),
  Roboter (`Util/BotModel`, Vorlagen in `StarPals.Assets.Bots`, siehe `docs/integration/robots.md`), Fahrzeuge und Splitter (`Util/Stock`, Vorlagen in `StarPals.Assets.Moving`).
- **Laufwinkel** der Figuren: 50 Grad. Holz bekommt eine eigene Maserung als Textur.

## 15. Tests im Playtest (Stand 01.01.2027)
- `tools/server_plan.py` (Regeln, Ereignisse, Leben, Spielgeräte, Bahn), `tools/flight_test.py ORDNER flight_f flight_x space_c space_d space_e space_r` (Flug und Weltraum, filmt mit),
  `tools/walk.py wilds|highland` (Wege), `tools/liveliness.py` (Lebendigkeit, Bildrate), `tools/two_players.py` (zwei Spieler, startet sie selbst über `StudioTestService`).
- **Handy:** Gerät im Device Simulator einstellen, Grafikstufe 3, dann `flight_test.py ORDNER space_p`. Prüft je Bildschirm: Knöpfe mindestens 40 Pixel, nichts außerhalb, kein Knopf
  unter einem anderen, Schrift mindestens 9 Pixel, Bildrate. Danach Studio zurückstellen.
- **Bahn:** Die Strecke in `Config/Traffic` entsteht aus `Plan.TRAM` mit `tools/tram_way.luau`. `pompom_meadow.luau` räumt nach dem Bewuchs Felsen von der Strecke (`clearTram`).
- **Fangen im Weltraum:** Die Kamera steht neben dem Schiff (`Flight.catching.catchBack`, `catchSide`, `catchFov`), das Tier ist um `grow` größer und hell umrandet.

## 16. Große Fanggründe (01.01.2027, ohne Studio geprüft, Einbau in `docs/integration/fanggruende.md`)
- **Eine Fangstelle mit Fläche:** Die 8 Lebensräume stehen als `SpotDef` mit `kind = "ground"` in `Sites.spots.byId`, damit `Luck.odds`, Regeln und Buch weiterlaufen. In
  `Sites.spots.list` stehen sie nicht. `Sites.pages[siteId]` hat die Seiten des Buchs, Lebensräume zuerst. Pools kommen aus `AlienDef.habitats` (Anteil 0 bis 1), `onlyAt = "trace"` heißt nur an einer Spur.
- **Tag `CatchGround`** auf einem Folder je Fanggrund: `GroundId`, `HabitatId`, `Title`, `Outline`, `MinY`, `MaxY`, `Priority?`. Gelesen nur von `Shared/GroundScan`,
  gerechnet nur in `Logic/GroundMap`, auf Server und Client gleich.
- **`Catch.Begin(spotId, look?)`:** Für Fanggründe `("ground", { x, z })`. Der Lebensraum beim Namen wird abgelehnt (`invalid`). Antwort zusätzlich `spot, ground?, point?, trace?, fresh`.
  Neuer Fehler `noGround`. **`Trace.State({ site, list })`** S→C bei jeder Änderung und beim Beitritt.
- **`shape` in der Antwort von `Catch.Begin`:** Kennung der Art, nur für den schwarzen Umriss, der aus der Deckung schaut (`AlienPresenter`). Was es wirklich ist, sagt erst `Catch.Finish`. Wer das Netzwerk mitliest, kennt die Art also vorher, ändern kann er daran nichts.
- **Werkzeug in der Hand:** `HeldGearController` zeigt jedem Client die Lampe aller Spieler, der Server schreibt nur `BeamerLevel`. Modelle liegen in `StarPals.Assets.Held` (`tools/held.py stock`), Griffe und Haltungen in `Config/Held`, geschrieben von `tools/held.py config` aus `world/held/*.json`, nie von Hand. Fehlt ein Modell, zeigt er die nächstniedrigere Stufe. Stand 01.01.2027: im Laufen noch nicht geprüft.
- **`CatchService.addRule`** kennt zusätzlich `source` (`hidden`, `trace`, `fresh`: unter welchem Namen das Glück angezeigt wird) und `lure` (Faktor auf die Wartezeit). `luck`, `allow` und `lure` bekommen am Ende
  `place` (`GroundPlace?`). `begun` liefert `place` als drittes Argument, `CaughtInfo` als Feld.
- **Dienst `GroundService`:** Spuren und Frischer Grund. **Client:** `GroundController` (Ziel, Pfeil, Glück), `TraceController` (Partikel), `UI/GroundPanel`.
- **Prüfen:** `tools/check_grounds.luau` (misst, was im Place steht), `tools/playtest/grounds.luau` (Runden über `server_plan.py`), `tools/test_ground_service_lune.luau` (echte Dienste ohne Studio).

## 17. Gefahren (02.01.2027, ohne Studio geprüft, Einbau in `docs/integration/gefahren.md`)
- `HazardService` misst fünfmal je Sekunde Wasser, Lava, Wetter und Dach um jede Figur, `Logic/HazardRules` rechnet. Schaden macht nur der Server. Anzeige über Spieler-Attribute `Hazard*`, kein Remote.
- `Hazards.stormAt(siteId, now)` ist eine reine Funktion der Serveruhr. `ConditionService.now()` liefert diese Uhr samt Testversatz.
- Neue Ausrüstungslinie `suit` (`gear.suit` darf fehlen, dann 0), Attribut `SuitLevel`, Wert `GearStats.shield`.
- Tags für die Welt: `HazardLava`, `HazardClimate`, `HazardShelter`. Test ohne Studio: `tools/test_hazard_service_lune.luau`.

### 17.1 Schiff und Ort (02.01.2027, ohne Studio geprüft)
- Eine Stelle entscheidet: `Logic/ShipFit`. `check(gear, siteId)` für Karte und Kiosk, `missing(rocket, siteId)` und `strain(...)` für den Flug. Ob ein Ort gebaut ist, sagt davon getrennt `Logic/SiteAccess`.
- `Flight.Enter` prüft keine Raketenstufe mehr, das Attribut `MinRocket` am Tor ist ohne Wirkung (an `SpaceZone` und `SpaceSpot` gilt es weiter). `Travel.Go` und `Flight.Autopilot` antworten `ship`, wenn das Schiff nicht passt.
- `FlightService` führt je Flug `base`: der Ort, an dem das Schiff zuletzt stand oder dem es standhält. Jeder Ausweg (`Flight.Home`, Rettung, Tod, Verlassen des Spiels) führt dorthin, auch im Speicherstand.
- Spieler-Attribut `ShipStrain` (0 bis 1, in Zwanzigsteln, nur unvorbereitet über einem Ort). Bei 1 schickt der Server `Flight.State` mit `reason = "strained"`, der Client ruft `Flight.Home`; kommt 4 s nichts, rettet der Server.
- Test ohne Studio: `tools/test_ship_service_lune.luau` (echter `FlightService` und `TravelService`).
