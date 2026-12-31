# Geräte-Inventar für das Weltraum-Fangspiel

Stand: 31.12.2026. Reine Bestandsaufnahme: in Studio wurde nichts geändert, gespeichert oder hochgeladen.

Kennzeichnung: **[geprüft]** = heute selbst gesehen oder ausgeführt. **[Notiz]** = aus Aufzeichnungen einer früheren Sitzung auf diesem PC. **[Vault]** = LihFolk-Vault. **[Roblox]** = Roblox-Doku oder Studio-Werkzeugtext von heute. **[offen]** = nicht geprüft.

## Das Wichtigste zuerst

1. **Der Place "Speichertest" ist offen und praktisch leer.** Lesen, Code ausführen und Screenshots gehen. [geprüft]
2. **Das Asset Pack ist Fantasy/Mittelalter, nicht Weltraum.** Es enthält keine Kreaturen, keine Pilze, keine Rakete, keine Stations-Bauteile, keine fremden Planeten am Himmel. Brauchbar sind vor allem Materialien, Sternenhimmel, Felsen, Edelsteine und Rohre. [geprüft]
3. **Pack-Modelle können voraussichtlich automatisch in den Place** (Hochladen über Open Cloud, dann Einfügen per MCP). Das ist noch nie getestet worden. Es fehlt ein freigegebener Upload-Ordner, den nur Jacob in Studio einstellen kann. Uploads sind dauerhaft.
4. **Niedliche Aliens müssen neu entstehen:** Studio-Generator (`generate_mesh`), Blender 4.3.1 (installiert) oder aus Studio-Teilen.
5. **Die 19 LihFolk-Systeme sind laut Hersteller geprüft, aber nie in Studio gelaufen.** Ein Fang-System ist nicht dabei; `EggHatch` und `Odds` sind die nächste Vorlage.
6. **Glück für Robux ist reguliert.** Kann man Glück, Tools mit Glück oder die Währung dafür mit Robux kaufen, gelten Quotenpflicht und Ländersperren (Abschnitt 4b).

---

## 1. Roblox Studio MCP

### Offene Studio-Instanzen [geprüft]

| Name | PlaceId | UniverseId | Zustand |
|---|---|---|---|
| **Speichertest** | 87060657048024 | 10798045282 | Edit, in der Cloud gespeichert |
| Laternenpass | 98190377912433 | 10798046109 | Edit, nur Baseplate, Spawn und ein Hilfsmodul |
| methtefs Ort | 16596246954 | 5710895942 | Edit, nicht angesehen |
| Place1 | keine | keine | Edit, **nicht in der Cloud gespeichert** |
| (leer) | keine | keine | Startseite, kein Place offen |

Jeder Aufruf braucht eine `studio_id`. Diese Kennungen ändern sich, wenn ein Place neu geöffnet wird. Darum immer zuerst `list_roblox_studios` aufrufen und über die PlaceId auswählen.

**Inhalt von Speichertest:** Baseplate, SpawnLocation, zwei Testteile (`SpeicherTest`, `SpeicherTest2`), Standard-Himmel, Atmosphere, Bloom, SunRays, DepthOfField. Keine Skripte. `StreamingEnabled` ist an. PlaceVersion 4, Besitzer ist ein Nutzer (keine Gruppe).

### Werkzeuge [geprüft: vorhanden; ausgeführt nur, wo angegeben]

| Bereich | Werkzeuge |
|---|---|
| Instanzen, Places | `list_roblox_studios` (ausgeführt), `get_studio_state` (ausgeführt), `list_place`, `open_place`, `close_place`, `save_place` |
| Code ausführen | `execute_luau` in Edit, Client oder Server, höchstens 900 s (in Edit ausgeführt, nur lesend) |
| Skripte | `multi_edit` (anlegen und ändern), `script_read`, `script_grep`, `script_search` |
| Szene ansehen | `search_game_tree`, `inspect_instance` |
| Bild und Video | `screen_capture` (ausgeführt), `video_capture` (nur im Playtest) |
| Playtest | `start_stop_play`, `character_navigation`, `user_mouse_input`, `user_keyboard_input` (auch Gamepad-Tasten), `get_console_output` |
| Assets | `search_asset` (Creator Store, eigenes Inventar), `insert_asset` (per Asset-ID), `upload_image`, `store_image` |
| Generatoren | `generate_mesh` (max. 20.000 Dreiecke, bis 8 benannte Teile), `generate_procedural_model`, `generate_scene`, `generate_material`, `generate_texture`, `segment_mesh`, `generate_animation` (R15), `generate_animation_from_video`, `generate_avatar`, `auto_setup_avatar` (auch nicht-menschliche Rigs), `wait_job_finished` |
| Online-Dienste | `open_cloud_invoke` (Open Cloud ohne API-Key, Datei-Upload), `http_get` (nur Roblox-Doku) |
| Rechte | `get_permissions` (ausgeführt), `request_permission_change` |
| Wissen | `get_best_practices`, `list_roblox_skills`, `get_roblox_skill` (alle ausgeführt) |
| Sonstiges | `subagent`, Plugin-Werkzeuge, `create_skill`, `edit_skill`, `submit_feedback` |

Eingebaute Roblox-Anleitungen, die hier helfen: `rbx-import-asset`, `rbx-device-simulator-lua` (UI auf Geräten testen), `rbx-configs-experimentation` (Quoten und Preise live ändern), `rbx-instrument-analytics`, `rbx-unit-test`, `rbx-debug`, `rbx-perf-profiling`, `rbx-network-simulator`, `rbx-server-authority`.

### Rechte für Speichertest [geprüft]

- **Erlaubt:** `asset:read`, `asset:write`, `asset-generation:read/write`, DataStore-Objekte lesen.
- **Nicht erlaubt:** DataStore-Objekte anlegen, ändern, löschen; `game-pass:write`; `developer-product:write`; `badge:write`; `universe:write`; `universe:publish`; `universe.place:write`.
- **HTTP aus Skripten:** aus. **Upload-Ordner:** keiner eingetragen.
- Rechteanfragen an Jacob sind eingeschaltet (`requests_enabled` ist wahr).
- [offen] Ob "Enable Studio Access to API Services" eingeschaltet ist. Das zeigt kein Werkzeug an; ohne diese Einstellung speichert ein Playtest keine Daten.

### Speichern auf das Roblox-Konto [Notiz, heute nicht wiederholt]

1. Der erste Speichervorgang eines neuen Place geht nur über den Studio-Dialog **Datei > Auf Roblox speichern** (nicht "Veröffentlichen"). Das MCP kann ihn nicht auslösen; er wurde über die Bildschirmsteuerung gemacht.
2. Im Dialog ist "Datenfreigabe" (KI-Training) voreingestellt an und wurde ausgeschaltet.
3. Danach genügt das MCP-Werkzeug `save_place`. Es legt eine neue Version an und veröffentlicht nicht.

Für Speichertest ist Schritt 1 erledigt. Während eines Playtests kann `save_place` nicht speichern [Roblox].

### Screenshots [geprüft]

`screen_capture` mit `capture_id`, `datamodel_type` (Edit oder Client), wahlweise `camera_position` und `look_at_position`. Der Test in Speichertest lieferte ein sauberes Bild mit rund 1450 x 800 Pixeln.

### Playtest per MCP

- Die Werkzeuge zum Starten, Laufen, Klicken und Tippen sind vorhanden. **Heute nicht ausgeführt**, weil der Auftrag nur Lesen erlaubt.
- [Notiz] Beim Laternenpass wurde ein Lauftest gemacht. `Humanoid:MoveTo` funktionierte. `WaitForChild("PlayerModule")` im Client hing 300 s; nicht verwenden.
- [offen] Mehrere Spieler gleichzeitig: dafür gibt es kein eigenes MCP-Werkzeug.
- [offen] Echte Touch-Eingaben: die Eingabewerkzeuge kennen nur Maus und Tasten. Für die Darstellung auf Handys gibt es den Device Simulator.

---

## 2. LihFolk-Plugin (Version 2.5.0)

**Pfade [geprüft]**
- Plugin: `D:\Claude\plugins\cache\lihfolk\lihfolk\2.5.0`
- Vault: `D:\Claude\plugins\cache\lihfolk\lihfolk\2.5.0\LihFolk Vault V2`

**Vault-Suche [geprüft]** (hier `python` verwenden, nicht `python3`):

```
python "<VAULT>/_tools/vault.py" "<Frage>"                      drei beste Notizen als Kurzfassung
python "<VAULT>/_tools/vault.py" --paths "<Frage>"              nur Titel und Pfade
python "<VAULT>/_tools/vault.py" --sections "<Titel>"           Überschriften einer Notiz
python "<VAULT>/_tools/vault.py" --read "<Titel>" "<Überschrift>"  ein Abschnitt
python "<VAULT>/_tools/vault.py" --api <Klasse.Mitglied>        aktuell, veraltet oder unbekannt
```

`--api` kennt nicht alles: `Random.NextNumber` meldet es als unbekannt, obwohl die Vault-Notizen es benutzen. Bei "unbekannt" in der Roblox-Doku nachsehen.

### Befehle

| Befehl | Zweck |
|---|---|
| `/lihfolk:assets` | Modell, Material, Himmel, Animation oder VFX im Pack finden, oder Pack-Ordner einrichten |
| `/lihfolk:audit` | Luau-Code prüfen, Ergebnis ist eine sortierte Fehlerliste |
| `/lihfolk:council` | Mehrere Agenten urteilen blind über eine Frage oder ein Ergebnis |
| `/lihfolk:learn` | Aus bisherigen Bewertungen Rezepte ableiten |
| `/lihfolk:new-system` | Fertiges System einbauen, verdrahten und bewerten |
| `/lihfolk:trend-game` | Schnelles Trend-Spiel planen und bauen |

### Skills

| Skill | Zweck |
|---|---|
| `lihfolk` | Einstieg und Wegweiser in den Vault |
| `lihfolk-assets` | Assets im Pack suchen und einbauen |
| `lihfolk-systems` | Die 19 fertigen Module |
| `lihfolk-ui` | Menü-Baukasten im Cartoon/Simulator-Stil |
| `lihfolk-figma` | Figma-Entwurf in Roblox-UI umsetzen |
| `lihfolk-tutorial` | Einstieg für neue Spieler, mit fertigem Modul |
| `lihfolk-worldbuilding` | Karten und Orte bauen, mit Hilfsmodul |
| `lihfolk-vfx` | Effekte, mit Modulen |
| `lihfolk-sfx` | Kampf- und UI-Sounds, mit Modul |
| `roblox-ui-builder` | Eigene UI für alle Geräte |
| `roblox-system-builder` | Eigene Spielsysteme von Anfang bis Ende |
| `roblox-trend-game` | Trend-Spiele planen und betreiben |
| `roblox-datastore-safety` | Sicheres Speichern |
| `roblox-secure-remotes` | Sichere Client-Server-Kommunikation |
| `roblox-anti-exploit-review` | Prüfung gegen Cheats |
| `roblox-monetization-compliance` | Käufe und Quotenregeln |
| `roblox-performance-audit` | Leistung messen und verbessern |
| `roblox-debugging` | Methodische Fehlersuche |
| `roblox-asset-import` | Modelle richtig importieren |
| `roblox-blender-modeling` | Modelle in Blender für Roblox |
| `quality-score` | Ergebnisse von 0 bis 10 bewerten, Ziel 8,5 |
| `council-method` | Methode hinter `/lihfolk:council` |

Dazu die Agenten `lihfolk-lookup` (günstige Vault-Suche), `council-member` und `council-chair`. Ein Hook prüft automatisch jede geschriebene `.lua`/`.luau`-Datei auf der Platte. Code, der direkt per MCP in Studio geschrieben wird, läuft nicht durch diesen Hook.

### Die 19 fertigen Module

Ordner: `skills\lihfolk-systems\src\`. **Laut Skill geprüft, aber nie in Studio ausgeführt.** Tests liegen in `skills\lihfolk-systems\tests`, Beispiele in `examples`.

| Datei | Kann |
|---|---|
| `Shared\Signal.luau` | Ereignisse zwischen Modulen |
| `Shared\Janitor.luau` | Aufräumen von Verbindungen und Instanzen |
| `Shared\RateLimit.luau` | Anfragen pro Spieler begrenzen |
| `Shared\Net.luau` | Einzige Stelle für Remotes: prüft Rate, Anzahl, Typ und Bereich jedes Arguments |
| `Shared\Odds.luau` | Gewichtete Ziehung, Prozent- und "1 in X"-Anzeige, Pity-Mathematik, Verteilungstest |
| `Shared\Feedback.luau` | Ergebnis-Codes als verständliche Meldungen im Client |
| `Server\PlayerData.luau` | Speichern mit Session-Lock (90 s, alle 30 s erneuert), Autosave, BindToClose, Migrationen, Kaufprotokoll. Lehnt fehlgeschlagene Ladevorgänge ab, statt mit leeren Daten zu spielen |
| `Server\Policy.luau` | Ländersperren für bezahlte Zufallsinhalte und Tausch; im Zweifel gesperrt |
| `Server\Currency.luau` | Währungen, Multiplikatoren, Markierung "mit Robux kaufbar" (`paid`) |
| `Server\Inventory.luau` | Stapelbare und einzigartige Gegenstände mit fester ID, Platzlimit, Ausrüsten, Tausch-Prüfung |
| `Server\Rewards.luau` | Belohnungen prüfen und vergeben |
| `Server\Receipts.luau` | Einziger `ProcessReceipt`-Handler, vergibt jeden Kauf nur einmal |
| `Server\Shop.luau` | Kauf mit Spielwährung, Game Passes, Produktangebote |
| `Server\EggHatch.luau` | Zufallssystem mit Seltenheiten, Glück mit Obergrenze, Pity, Live-Quoten und Sperre für eingeschränkte Spieler. Anzeige und Ziehung nutzen dieselbe Rechnung |
| `Server\Codes.luau` | Codes, je Spieler einmal, Ablaufdatum, Sperre bei Fehlversuchen |
| `Server\DailyRewards.luau` | Tagesbelohnungen mit Serie, Wechsel um 00:00 UTC |
| `Server\Quests.luau` | Questketten, Fortschritt nur durch Servercode |
| `Server\Rebirth.luau` | Rebirth mit steigenden Kosten und Bonus |
| `Server\Leaderboard.luau` | Gesamt- und Wochenranglisten |

Dazu `Config\LihFolkConfig.luau` (Preise, Quoten, Quests) und `Config\LihFolkSecrets.luau` (Codes, nur Server).

**Nicht enthalten:** Fang-Minispiel, Tools/Upgrades, Zonen, Sammelalbum, Spieler-Tausch, Wetter/Events. Rojo ist nicht im Pfad gefunden worden, also Module per MCP als ModuleScripts anlegen.

### Weitere nützliche Module

| Datei | Inhalt |
|---|---|
| `skills\lihfolk-ui\src\` (4 Dateien) | UI-Kit, siehe unten |
| `skills\lihfolk-vfx\src\LihFolkVFX_Abilities.luau` | `BeamLaser`, `Aura`, `Teleport`, `LevelUp`, `Shield`, `Heal`, `Buff`, `Telegraph`, `Projectile`, `CameraShake`. Läuft laut Skill ohne eigene Texturen. **In Studio ungetestet** |
| `skills\lihfolk-tutorial\src\LihFolkTutorial.luau` | Tutorial-Ablauf für Server und Client |
| `skills\lihfolk-worldbuilding\src\LihFolkWorld.luau` | Auf Boden setzen, Streuen, Freiflächen prüfen, Budgetbericht, Welt-Prüfung |
| `skills\lihfolk-sfx\src\LihFolkSFX.luau` | Sound-Modul, Schwerpunkt Kampf |

### UI-Kit [geprüft: Dateien vorhanden]

Ordner `skills\lihfolk-ui\src\`: `LihFolkUITheme` (Farben, Schriften, Größen), `LihFolkUIIcons` (Symbole; ausgeliefert ohne Bilder, mit gezeichnetem Ersatz), `LihFolkUIComponents` (Fenster, Buttons, Karten, Fortschrittsbalken, Belohnungskarten, Schalter, Eingabefeld), `LihFolkUIController` (Öffnen, Skalieren, Gamepad-Fokus, HUD-Knöpfe).

Fertige Beispiele: Shop, Codes, Rebirth, Einstellungen, Tagesbelohnung, Button-Übersicht. **Fehlt für dieses Spiel:** Inventar, Sammelalbum, Fang-Anzeige, Planetenkarte, Quoten-Ansicht.

Stil: dunkles Violett, dicke dunkle Konturen, bonbonfarbene Tasten, Schrift Fredoka One. Das passt gut zu niedlichem Weltraum.

---

## 3. Asset Pack

**Ort:** `D:\LihFolk\LihFolk Asset Pack` (`LIHFOLK_ASSETS` zeigt darauf) [geprüft]

### Aufbau

| Bereich | Menge | Format | Katalog |
|---|---|---|---|
| Modelle | 815 | `.glb` | `Models/Kits/CATALOG.csv` |
| Materialien | 204 in 17 Familien | 5 PNG je Material, Lava und Sci-Fi-Panels zusätzlich mit Leucht-Maske, 1024 px | `Materials/CATALOG.csv` |
| Himmel | 48 in 4 Familien | je 6 PNG mit 1024 px plus `lighting.json` mit passenden Lichtwerten | `Skies/CATALOG.csv` |
| Animationen | 9 (R15) | `.rbxmx` | `Animations/CATALOG.csv` |
| VFX | 3 Vorlagen, 47 PNG-Texturen, 6 Meshes | PNG, GLB, Luau im Plugin | `VFX/CATALOG.csv` |

`Dataset/` (547 MB) ist Lernmaterial und darf nicht ins Spiel.

Alle 815 Modelle sind je **ein einzelnes Mesh mit Vertexfarben, ohne Texturen und ohne Knochen** [geprüft]. Vorgesehen ist 1 Einheit = 1 Stud.

Modell-Kits: Emblems 130, Furniture 94, Modular 94, Nature 42, Props 224, Weapons 231. Größe 120 bis 2.480 Dreiecke.

**Lizenz:** Nutzung in eigenen Spielen erlaubt, auch kommerziell; auf Roblox nur als **private** Assets; keine Weitergabe der Dateien. Pack-Dateien deshalb nicht ins Git-Repository legen.

### Was zum Weltraum passt

**Himmel**

| Katalogpfad | Eignung |
|---|---|
| `Skies/night_stars_navy_000`, `_003`, `_006`, `_009` | Dunkelblauer Sternenhimmel: Station, Weltraum |
| `Skies/night_stars_indigo_001`, `_004`, `_007`, `_010` | Violett mit milchstraßenartigem Nebel: Kristallplanet |
| `Skies/night_stars_teal_002`, `_005`, `_008`, `_011` | Blaugrün: fremder Planet |
| `Skies/golden_hour_peach_*`, `golden_hour_amber_*` (je 4) | Warmer Tageshimmel für einen Wüstenplaneten |

Einen farbigen Weltraumnebel oder andere Planeten am Himmel gibt es nicht. Auf den angesehenen Nachtbildern ist ein Mond eingezeichnet, obwohl der Katalog keine Himmelskörper angibt. Planeten im Hintergrund muss man selbst bauen.

**Materialien** (jeweils Ordner unter `Materials/<Familie>/`)

| Zweck | Kennungen |
|---|---|
| Station, Landeplatz, Schiff | `scifi_panels_white_000/006/012`, `scifi_panels_navy_003/009`, `scifi_panels_gunmetal_001/007`, `scifi_panels_orange_004/010`, `scifi_panels_chrome_005`, `scifi_panels_military_002/008` |
| Metall | `metal_plates_steel_000/006`, `metal_plates_iron_001/007`, `metal_plates_painted_004/010`, `metal_plates_copper_002/008` |
| Eis, Kristall | `ice_violet_004/010`, `ice_aqua_001/007`, `ice_jade_005/011`, `ice_glacier_000/006`, `ice_frost_003/009`, `ice_deep_002/008` |
| Lava, Energie | `lava_arcane_004/010`, `lava_bluefire_002/008`, `lava_toxic_003/009`, `lava_magma_000/006`, `lava_ember_001/007`, `lava_gold_005/011` |
| Sand | `sand_pink_005/011`, `sand_red_002/008`, `sand_dune_004/010`, `sand_white_003/009`, `sand_desert_001/007` |
| Fels | `stone_wall_volcanic_004/010`, `stone_wall_canyon_002/008`, `stone_wall_slate_005/011` |
| Fremde Pflanzen | `grass_teal_003/009`, `leaves_teal_005/011` |
| Energiebecken | `water_caustics_cyan_000/006`, `water_caustics_aqua_001/007` |

Ein eigenes Kristall-Material gibt es nicht; violettes und jadegrünes Eis kommt am nächsten.

**Modelle**

| Zweck | Katalogpfad | Hinweis |
|---|---|---|
| Felsen | `Models/Kits/Nature/Boulder_*.glb` (14), `Rock_*.glb` (15) | Fast alle haben eine grüne Grasfläche oben, auf fremden Planeten störend. `Boulder_12` ist auf der Vorschau ganz grau |
| Edelsteine | `Models/Kits/Emblems/Gem_*.glb` (23) | Unter 1 Stud groß, blaugrün: Belohnung, Währung, vergrößert als Kristall |
| Münzen, Medaillen, Abzeichen | `Models/Kits/Emblems/Coin_*` (33), `Medal_*` (40), `Badge_*` (34) | Währung, Ränge, Sammelabzeichen |
| Technik | `Models/Kits/Props/PipeRun_*.glb` (32), `Valve_*.glb` (32) | Blaugrün mit Gold: Maschinen in der Station |
| Behälter | `Models/Kits/Props/Bottle_*.glb` (32) | Tränke, Köder |
| Fremde Bäume | `Models/Kits/Nature/PineTree_*.glb` (13) | Grüne Tannen, nur stark umgefärbt brauchbar |
| Kristallgruppe | `VFX/Meshes/crystal.glb`, `VFX/Meshes/ice_mound.glb` | Effekt-Meshes, als Kristall-Deko denkbar, nicht im Modellkatalog |

**Nicht vorhanden [geprüft]:** Kreaturen, Figuren, Pilze, fremdartige Pflanzen, Rakete, Landeplatz, Stationsmodule, Türen in Sci-Fi-Optik, Planeten.

**VFX:** Das Pack hat nur zwei Schwerthieb-Effekte und einen Eisball. Nützlich sind die Einzeltexturen `glow_soft`, `flash_hot`, `glint_star4`, `spark_streak`, `spark_square`, `strip_ground_ring`, `frost_ring`, `trail_soft` in `VFX/Textures/`. Fangstrahl, Aura, Teleport und Level-up liefert das Plugin-Modul `LihFolkVFX_Abilities`.

**Animationen:** `Idle`, `Walk`, `Run`, `Sprint`, `Jump` und vier Schwert-Clips, alle für Spielerfiguren (R15). Keine Fang-Animation und keine für Kreaturen.

**Aus dem Vault für Kreaturen:** Ordner `18 Rigs and Skeletons` mit Skeletten als FBX, GLB und BLEND, darunter Vierbeiner, Vogel, Spinne und Schlange. Laut Plugin nie in Studio testweise importiert.

### Wie kommen Pack-Modelle in den Place?

**Was `/lihfolk:assets` sagt:** GLB im Studio über Asset Manager oder 3D Importer importieren, 1 Stud pro Einheit, `MeshPart.Color` weiß lassen, verankern, per Raycast auf den Boden setzen. Hochladen sei Sache des Nutzers. Fertige `.rbxm`-Modelle enthält das Pack nicht.

**Was mit den heutigen Werkzeugen möglich sein sollte [Roblox, ungetestet]:**

1. Jacob gibt in Studio einen Upload-Ordner frei: **Startseite > Background agents > Permissions**. Das kann ich nicht selbst anfordern.
2. `open_cloud_invoke` lädt die GLB hoch (`POST /assets/v1/assets`, Typ Model). Das nötige Recht `asset:write` ist schon erlaubt.
3. Status abfragen, bis die Asset-ID und die Moderationsfreigabe da sind.
4. `insert_asset` fügt das Modell ein.
5. Ein Skript prüft Größe, Drehung und Farbe, verankert die Teile und stellt die Kollision ein.

Grenzen: höchstens 20 MB je Datei, bis 5 Dateien je Aufruf. **Hochgeladene Modelle und Bilder lassen sich über Open Cloud nicht löschen**, nur im Creator Dashboard verwalten. Roblox verlangt vorher die Zustimmung des Kontoinhabers. Himmel (6 Bilder) und Materialien (4 bis 5 Bilder) laufen als Bild-Uploads.

**[offen]** Ob die Vertexfarben diesen Weg überstehen. Das entscheidet, ob er taugt, und sollte zuerst mit einem Modell getestet werden.

**Ohne Upload eigener Dateien:** `generate_mesh`, `generate_procedural_model`, `generate_material`, Studio-Teile per Skript, Terrain. `asset-generation:write` ist erlaubt. [offen] Qualität, Kosten und Limits der Generatoren.

### Laternenpass: was wurde gemacht und warum? [Notiz und README]

- Alle Gegenstände wurden aus Studio-Teilen nachgebaut, in Maßen und Farben der Pack-Modelle. Teile mit Vorbild tragen das Attribut `LF_Asset` mit dem Katalogpfad.
- Grund: Der Place war nicht auf Roblox gespeichert. Ohne gespeicherten Place gab es keine Upload-Rechte, und dauerhafte Uploads brauchten Jacobs Zustimmung.
- Dieser Grund entfällt bei Speichertest teilweise: Der Place ist gespeichert und `asset:write` erlaubt. Es fehlen Upload-Ordner und Zustimmung.
- Das damalige Level ging verloren, weil es ungespeichert war. Erhalten sind nur die Bauskripte unter `laternenpass/`. **Lehre: nach jeder Etappe `save_place`.**

---

## 4. Vault-Wissen

"Faustregel" bedeutet Startwert zum Testen, kein Roblox-Grenzwert.

### a) Fisch und verwandte Spiele

*Case Study - Fisch; Teardown - Fish It; Case Study - Pet Simulator 99; Case Study - Grow a Garden*

- **Kreislauf von Fisch:** auswerfen, warten, kurzes Geschicklichkeitsspiel, Fang mit zufälliger Art, Größe und Mutation, verkaufen oder behalten, bessere Angel, neue Insel.
- **Fang-Minispiel:** Halten oder Klicken hält einen Balken auf einem beweglichen Ziel, bis die Anzeige voll ist. Können und Glück ergänzen sich.
- **Orte:** Jede Insel hat ein eigenes, endliches Sammelalbum. Wetter, Tageszeit und Saison ändern, was auftaucht, und bringen Spieler zurück.
- **Fish It war die einfachere Variante und erreichte höhere Spitzen** (rund 2,7 Mio. gleichzeitige Spieler laut Trackern): Angel schon ausgerüstet, zwei Bedienschritte, Pfeil zum Verkäufer, Orte dicht beieinander, wenig Fehlschläge.
- **Seltenheit als "1 in X"** ist selbst der Anreiz. Seltene Fänge serverweit ansagen.
- **Verkauf:** Fisch verkauft vor allem Bequemlichkeit ("überall verkaufen"), kaum Stärke.
- **Vermeiden:** neue Welt, die alten Fortschritt entwertet; Fang im Client auswürfeln; unbegrenztes AFK-Fangen; Glücks-Pass ohne Zahlenangabe; zu viele fast gleiche Varianten.
- **Technik:** Würfeln auf dem Server; der Client spielt das Minispiel, der Server prüft Dauer und Klickrate.

### b) Glück, Seltenheit und Roblox-Regeln

*RNG Drops and Luck Systems; Rarity Ladders and Drop Pacing Math; Drop Tables Rarity and Pity Systems; Paid Random Items and Odds Disclosure in Practice*

**Mathematik**
- Eine einzige Definition von Glück wählen und überall verwenden. Eine Tabelle für Ziehung und Anzeige.
- Bei 1 zu N liegt der Median bei 0,69 x N Versuchen, 10 % brauchen mehr als 2,3 x N. Nie auf den Mittelwert planen.
- Stufenabstand unten 3 bis 5, oben 5 bis 10.
- Glücksquellen addieren oder deckeln. Multipliziert ergaben fünf Quellen in einem Beispiel das 132-Fache.
- Pity-Zähler im Profil speichern.

**Roblox-Regeln** [Roblox: Richtlinienseite heute gelesen, Stand 18.12.2026]
- **Betroffen** ist jeder Zufallsinhalt, der direkt oder über gekaufte Währung mit Robux bezahlt wird. Dazu zählen Glücks-Boosts und Pity. Die Seite nennt ausdrücklich eine bezahlte "magische Angel", die die Quoten verbessert.
- **Vor dem Kauf** alle Ergebnisse mit Prozentwerten zeigen, Summe genau 100 %. Runden ist mit Hinweis erlaubt. Lange Listen gehören hinter einen beschrifteten Knopf ("Info" oder "Details"); ein bloßes (i) reicht nicht.
- **Glücks-Käufe** müssen ihre Wirkung in Zahlen nennen, und die angezeigten Quoten müssen sich anpassen, solange der Boost läuft.
- **Pro Spieler prüfen:** `PolicyService:GetPolicyInfoForPlayerAsync()`. Bei `ArePaidRandomItemsRestricted` sperren oder einen freien Weg bieten. Tausch bezahlter Gegenstände nur bei `IsPaidItemTradingAllowed`. Bei Fehlern gesperrt lassen.
- **Nicht betroffen:** Zufallsbelohnungen für Handlungen ohne Robux oder andere Spielwährung.
- Keine Zufallsbelohnung für Werbevideos.

**Folgerung (meine Einschätzung):** Am einfachsten bleibt es, wenn Fangwährung, Tools und Glück nur erspielbar sind und Robux nur Bequemlichkeit und Kosmetik kaufen. Quoten trotzdem überall zeigen; die Seite verlangt auch bei Spielwährung Vorsicht, und die LihFolk-Module sind darauf ausgelegt.

### c) Sicheres Speichern

*DataStore Fundamentals; Session Locking and Profile Libraries; Saving Correctly - Autosave and BindToClose; Engine Limits, Quotas and Defaults - Cheat Sheet*

- `UpdateAsync` mit Session-Lock im selben Datensatz. Nie speichern, wenn das Laden fehlgeschlagen ist.
- Autosave versetzt alle 60 bis 180 s, zusätzlich beim Verlassen. `BindToClose` speichert parallel und hat 30 s.
- Käufe: ein einziger `ProcessReceipt`, nach `PurchaseId` eindeutig, erst speichern, dann bestätigen.
- Grenzen (Vault, Stand Oktober 2026): Wert bis 4.194.304 Zeichen, Schlüssel bis 50 Zeichen, je Schlüssel 4 MB/min schreiben und 25 MB/min lesen, Speicher 500 MB plus 1 MB je Nutzer.
- Schlüssel sollen die UserId enthalten, damit Löschanfragen automatisch laufen [Roblox].
- `PlayerData.luau` deckt das ab, muss aber erst in Studio getestet werden.

### d) UI auf Handy, PC und Konsole

*Responsive UI for Phone Tablet Console and PC; Safe Areas and Insets; Gamepad and Console UX; HUD Design*

- Bedienbares in `ScreenInsets = CoreUISafeInsets`, nur Hintergründe in `None`.
- Tippflächen mindestens 44 px, Text mindestens 12 px, Abstand 8 px. Das UI-Kit nutzt 52 Einheiten und mindestens 15 für Text.
- Ein `UIScale` an der Wurzel, nie verschachtelt. Empfohlen: kleinster Wert aus Breite/1920 und Höhe/1080, begrenzt auf 0,5 bis 1,25. **Das UI-Kit rechnet anders; pro Oberfläche nur ein System verwenden.**
- Links unten (Stick) und rechts unten (Springen) freihalten, oben unter der Roblox-Leiste bleiben.
- Gamepad: beim Öffnen Fokus setzen, B schließt.
- Gerät über `UserInputService.PreferredInput` erkennen, nicht über `TouchEnabled`.
- Testgrößen: 1920x1080, 1366x768, 1024x600, 932x430, 844x390, 667x375.

### e) Die ersten Minuten

*Onboarding and FTUE - Tutorials That Keep Players; Launch Strategy - The First Two Weeks* (Faustregeln)

- Steuerung nach höchstens 10 s, erste sinnvolle Aktion nach 10 bis 20 s, **erste Belohnung unter 60 s**.
- Ein Verb, ein Ziel, ein Zeiger je Schritt. Zieltext höchstens 8 Wörter. Hilfe nach 6 bis 10 s Stillstand.
- Den ganzen Kreislauf mindestens dreimal in 5 Minuten. Tutorial unter 3 Minuten, überspringbar und fortsetzbar.
- Keine Pop-ups oder Kaufangebote am Anfang. Am Ende steht das nächste Ziel.
- Jeden Schritt mit `AnalyticsService:LogOnboardingFunnelStepEvent` messen.
- Nicht im Vault gefunden: feste Zielwerte für Tag-1-Rückkehr.

### f) Kleine getrennte Orte und Licht

*Level Design Principles; World Composition and Set Dressing; Stylized Lighting Recipes; Instanced Interiors* sowie `lihfolk-worldbuilding/references/budgets.md`

**Orte**
- Eine Landmarke je Ort, vom Landepunkt aus sichtbar, mindestens 1,5-mal so hoch wie alles andere und 3 bis 5 Grad im Blickfeld. Rechenbeispiel: 50 Studs Höhe auf 500 Studs Entfernung.
- Eine Hauptfarbe und ein Bodenmaterial je Ort, Farbanteile etwa 60/30/10.
- Ränder dicht, Spielfläche frei. Kanten mit Fels verdecken und dahinter unsichtbare Wände setzen.
- Hauptwege 20 bis 34 Studs breit. Zentraler Platz mit 40 bis 70 Studs Radius. Erste Station in unter 15 s erreichbar (Laufweg höchstens 240 Studs).
- Für die Flächengröße eines Landeortes auf einem Planeten nennt der Vault keinen Wert.

**Mehrere Orte in einem Place**
- Abstand mindestens `StreamingTargetRadius` (Standard 1024) plus Ortsgröße. Unter 10.000 Studs vom Ursprung bleiben, sonst zittert die Darstellung.
- Vor dem Versetzen `Player:RequestStreamAroundAsync` auf dem Server mit Zeitlimit aufrufen. Versetzen nur durch den Server.
- Orte nicht unter `FallenPartsDestroyHeight` bauen.
- Ob ein Place oder mehrere besser sind, beantwortet der Vault nicht mit einer Regel.

**Licht:** Ein Rezept namens "Weltraum" oder "fremder Planet" gibt es nicht. Passend sind diese:

| Rezept | Verwendung | Ambient | OutdoorAmbient | Brightness | Atmosphere: Dichte, Farbe, Haze | Bloom: Stärke, Schwelle |
|---|---|---|---|---|---|---|
| Crystal cave | Kristallplanet | 50,40,80 | 60,50,90 | 0,3 | 0,45 / 90,70,140 / 1 | 1 / 0,9 |
| Readable night | Station, Nachtseite | 60,70,110 | 80,95,140 | 0,6 | 0,3 / 60,75,120 / 0,5 | 0,8 / 0,95 |
| Bright cartoon | Freundlicher Startort | 110,110,125 | 150,150,160 | 2,5 | 0,25 / 200,225,255 / 0,5 | 0,5 / 1,2 |
| Lava and ember | Vulkan-Ort | 90,45,30 | 120,60,40 | 1,2 | 0,45 / 180,90,60 / 2 | 0,9 / 1 |
| Frost | Eis-Ort | 120,135,160 | 160,175,200 | 2,5 | 0,35 / 210,225,245 / 1 | 0,5 / 1,4 |
| Void | Seltene harte Aliens | 30,20,45 | 40,25,60 | 0,2 | 0,5 / 40,20,60 / 3 | 1,2 / 0,9 |

- Nacht über Farbe zeigen, nicht über Dunkelheit. Leuchtflächen höchstens etwa ein Sechstel.
- Licht je Ort als Datentabelle, nur ein Skript darf Lighting ändern.
- `Lighting.Technology` ist veraltet; neu sind `LightingStyle` und `PrioritizeLightingQuality`.
- Handys mit niedriger Grafik zeigen keine Schatten. Farbe und Form müssen allein tragen.

### g) Budgets für Handys

*Art Budgets - Triangles Draw Calls Memory; Mesh Optimization for Mobile; Wildlife and Ambient Creature AI* (Faustregeln, außer wo "fest")

| Was | Wert |
|---|---|
| Sichtbare Dreiecke | 300.000 bis 600.000 |
| Je Mesh | höchstens 20.000 (fest) |
| Kleine Deko / große Deko / Hauptstück | 100–800 / 800–3.000 / 5.000–10.000 |
| Kreatur | 2.000–4.000, ein Material |
| Instanzen je Ort | 3.000–10.000 |
| Lokale Lichter im Bild | 8–12, davon 2–3 mit Schatten |
| Lebende Partikel | 300 (schwach) bis 1.000 (mittel) |
| Texturen | 512 px, Kleines 256 px |
| Bildrate | konstante 30 ist besser als schwankende 60 |

- Gleiche Meshes klonen, nicht neu importieren. Einzigartige Meshes kosten mehr als Dreiecke.
- Aliens: kein `Humanoid` je Tier, sondern `AnimationController` und CFrame. Nur spielwichtige Tiere auf dem Server, Deko-Tiere im Client.

### h) API-Änderungen, die KI oft falsch macht

*API Renames and Deprecations 2025-2026; Engine and API Changes 2025-2026* plus Best Practices aus Studio (Stand 15.12.2026)

| Alt | Neu |
|---|---|
| `GetProductInfo`, `LoadCharacter`, `AwardBadge`, `IsInGroup`, `ApplyDescription` | gleicher Name mit `Async` (alte Namen laufen noch) |
| `ContextActionService`, `InputBegan` für Spielaktionen | Input Action System: `InputContext`, `InputAction`, `InputBinding` |
| `TouchEnabled`, `LastInputType` | `UserInputService.PreferredInput` |
| `Sound`, `SoundGroup` | `AudioPlayer`, `AudioEmitter`, `AudioListener`, `Wire` |
| `Lighting.Technology` | `LightingStyle`, `PrioritizeLightingQuality` |
| `TeleportPartyAsync`, `Teleport` im Client, `ReserveServerAsync` | `TeleportAsync` auf dem Server mit `TeleportOptions.ReservedServerId` |
| Alter `Chat`-Dienst | `TextChatService` |
| `PromptPremiumPurchase`, `MembershipType` | `PromptRobloxSubscriptionPurchase`, `HasRobloxSubscription` |
| `Enum.Font` | `FontFace` |
| `Motor6D`-Annahmen bei Figuren | `AnimationConstraint` |
| `MaterialService:SetBaseMaterialOverride` für einzelne Gebiete | `Terrain:SetMaterialSlot` |
| Runden oder Tutorial ab `PlayerAdded` starten | `Player.Presence` abwarten (Werbung vor dem Spielstart) |
| `RenderFidelity` als Optimierung | Dreiecke schon im Modell sparen |
| `GetRankInGroup` | `GroupService:GetRolesInGroupAsync` |

Für das Input Action System muss `Workspace.PlayerScriptsUseInputActionSystem` von Hand auf Enabled gestellt werden; Skripte können das nicht. Vor dem Bau jedes Systems `get_best_practices` mit passendem Suchwort aufrufen.

---

## 5. Werkzeuge auf dem PC [geprüft]

- Blender 4.3.1 unter `C:\Program Files\Blender Foundation\Blender 4.3\blender.exe` (nicht im Pfad).
- Python 3.12.6. Rojo nicht gefunden. GitHub CLI vorhanden, aber nicht angemeldet; Git erreicht das Repository trotzdem.
- Freier Platz: C: 28 GB, D: 134 GB. Große Dateien gehören auf D:.

## 6. Nicht geprüft

- Playtest, Spielersteuerung und Klicks per MCP in Speichertest.
- Upload und Einfügen eines Pack-Modells, besonders ob die Vertexfarben erhalten bleiben.
- Alle LihFolk-Module in Studio (Systeme, UI, VFX, Tutorial).
- Qualität, Limits und Kosten der Roblox-Generatoren.
- Einstellung "Enable Studio Access to API Services".
- Öffnen des Place auf einem anderen Rechner.
- Ob die Vault-Angaben zu fremden Spielen noch stimmen (Stand Oktober 2026, teils aus Fan-Quellen).

## 7. Was Jacob entscheiden oder tun muss

1. **Upload-Ordner freigeben** (Studio-Startseite > Background agents > Permissions) und dem dauerhaften Hochladen von Pack-Dateien als private Assets zustimmen. Ohne das bleibt es bei Studio-Teilen und Generatoren.
2. **"Enable Studio Access to API Services"** in Speichertest einschalten, bevor das Speichern getestet wird.
3. **Input Action System** einschalten, sobald die Steuerung gebaut wird.
