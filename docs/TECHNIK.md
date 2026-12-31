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
