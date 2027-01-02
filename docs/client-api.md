# Client-API von Star Pals

Quelle: `src/client/`. Stand 31.12.2026. Verträge mit dem Server: `docs/TECHNIK.md`.
Alle Module liegen in `StarterPlayerScripts.StarPals`. Die UI liest Zustand und Signale und ruft nur die hier genannten Funktionen auf.

## 1. Aufbau und Start

```text
StarPals/
  Main (LocalScript)      Start in fester Reihenfolge, jeder Teil mit pcall
  Net                     kommt vom PC: Net.call, Net.on, Net.fire
  State                   Speicher des Clients
  Controllers/*           siehe unten
  Util/Request            Net.call ohne Fehler und ohne Hängen: immer { ok, error?, ... }
  Util/Spring, Motion, Fx, AlienModels
  UI/App                  HOOK: ModuleScript mit start(), wird als vorletztes gestartet (vor State)
```

Reihenfolge: Audio, Input, Spot, Travel, Lighting, AlienPresenter, Catch, RemoteCatch, Companion, Guide, UI/App, State.
Die UI startet, bevor das Profil da ist. Sie zeigt „Loading...“, bis `State.isReady()` wahr ist (`State.changed("profile")`).
Signale: `signal:Connect(fn)` liefert eine Verbindung mit `:Disconnect()`.

## 2. State

| Signal | Inhalt |
|---|---|
| `State.changed(key)` | Profil-Schlüssel nach `Data.Sync`, dazu `profile`, `conditions`, `site`, `spot`, `buddy`, `stats`, `odds` |
| `State.toast(toast)` | `{ kind = "info"/"success"/"error", key, values? }`. Text: `Strings.get(toast.key, toast.values)` |
| `State.announced(info)` | `{ player, userId, alien, rarity, z, sh, wv }` (legendär und mythisch, alle Spieler) |

| Funktion | Ergebnis |
|---|---|
| `isReady()`, `waitReady()` | Profil da? / wartet darauf |
| `getProfile()` | ganzes Profil oder `nil`. **Nur lesen** |
| `getStardust()`, `getGear()`, `getStats()` | Zahl / Stufen / `GearStats` |
| `getBackpackCount()`, `getBackpackCapacity()`, `isBackpackFull()` | |
| `isKnown(alienId)`, `isAutoCatchUnlocked()`, `getTutorialStep()` | |
| `getSetting(key)`, `setSetting(key, value)` | `tapToggle`, `autoCatch`, `leftHanded`, `music`, `sounds`, `calm`. Wirkt sofort und meldet es dem Server |
| `getLuckSources(siteId?)`, `getLuck(siteId?)` | Glück. Kumpel-Bonus ist hier eine Schätzung |
| `getOdds(spotId?)` | `OddsTable`, ohne Angabe für die aktuelle Fangstelle, sonst `nil` |
| `isNight()`, `getPhaseLeft()`, `getWeather(siteId?)` | `getWeather` liefert `id?, Restsekunden` |
| `getNextWeather(siteId?)`, `getGiftLeft()` | Sekunden bis zum nächsten Wetter / bis zum nächsten Geschenk |
| `getSite()`, `getSpot()`, `isBuddyNear()` | |
| `showToast(kind, key, values?)`, `showError(code?)` | löst `State.toast` aus |

`setSite`, `setSpot`, `setBuddyNear` gehören den Controllern. Käufe und Verkäufe ruft die UI selbst auf:
`Request.call("Gear.Buy", "beamer")`, danach `reply.ok` prüfen und sonst `State.showError(reply.error)`.

## 3. InputController

| Aktion | Maus/Tastatur | Gamepad | Touch |
|---|---|---|---|
| primary | Linksklick, Leertaste (nur im Fang) | R2 | UI: `pressPrimary(true/false)` |
| cancel | Q | B | UI: `pressCancel()` |
| interact | E | X | UI: `pressInteract()` |

- Signale: `primaryDown`, `primaryUp`, `cancel`, `interact` (ohne Inhalt), `kindChanged(kind)`.
- `kind()` ist `"touch"`, `"keyboard"` oder `"gamepad"`. `hintKey(action)` liefert den `KeyCode` für den Hinweis, bei Touch `nil`.
- `isPrimaryDown()` ist der Zustand **nach** „Antippen statt Halten“.
- `setMenuOpen(id, open)`: Pflicht für jedes offene Menü (auch Kiosk, Sternkarte, große Enthüllungskarte). Solange pausiert die Spieleingabe.
- `isMenuOpen()`: Ist irgendein Menü offen? Der Auto-Fang wartet so lange.
- `throwWay()`: `"now"` (Knopf), `"draw"` (Maus, R2: halten und loslassen), `"never"` (Leertaste). `dropped`: Menü oder anderes Fenster beendet den Druck.
- Intern für den CatchController: `setArmed`, `setCatchActive`, `setHoldPhase`, `setTapToggle`.
- `interact` und ProximityPrompts nutzen dieselben Tasten. Für Kiosk, Rakete, Buch und Quoten bitte `ProximityPrompt.Triggered` nehmen.
- Eingaben werden nur während eines Fangs geschluckt. Ohne laufenden Fang springt die Leertaste nur.

**Studio-Einstellung nötig:** `Workspace.PlayerScriptsUseInputActionSystem = Enabled`. Sonst springt die Figur auch während des Fangs mit der Leertaste.

## 4. CatchController

Phasen: `Idle → Throwing → Luring → Greeting → Beaming → Result | Fled → Idle`. Schnellfang meldet `Greeting` und sofort danach `Beaming`.

| Signal | Inhalt |
|---|---|
| `phaseChanged(phase, info)` | `info = { catchId, spotId?, rarity?, seconds?, quick, auto, call, again, temper?, gap, nerves, reason? }` |
| `drawn(event)` | Zielen vor dem Wurf: `"start"`, `"ready"`, `"throw"`, `"drop"`, `"short"` |
| `lured(event, stepsLeft, steps)` | `"rustle"`, `"quiet"`, `"hit"`, `"miss"` |
| `beamed(event, scaresLeft)` | `"clean"`, `"scare"`, `"shutter"` |
| `progressChanged(progress, mood, warning, secondsLeft)` | jedes Bild in `Beaming`; `progress` 0..1, `mood` `"curious"`/`"shy"` |
| `moodChanged(name)` | `"curious"`, `"warning"`, `"shy"`, `"peek"` (schaut heraus, ist aber noch schüchtern), nur bei Wechsel |
| `holdingChanged(on)` | Strahl an/aus, im selben Moment wie die Eingabe |
| `result(info)` | `{ catchId, spotId, caught, value, isNew, isRecord, perfect, bonus, quick, auto }` |

- `rarity` steht ab `Greeting` fest, die Art erst in `result`. `Result` beginnt sofort beim Erfolg, `result` folgt nach der Server-Antwort.
- `seconds` ist die geplante Dauer der Phase (Greeting: Zeit zum Drücken, Beaming: Geduld).
- `call = true`: Der Auto-Fang ruft den Spieler (episch und höher oder neue Art) und wartet 15 s.
- `reason` bei `Fled`: `fled`, `missed`, `error`. Bei `Idle`: `done`, `cancel`, `far`, `respawn`, `travel` oder ein Fehlercode.
- Funktionen: `lure()`, `cancel(reason?)`, `getPhase()`, `getInfo()`, `getProgress()`, `isHolding()`, `isAutoRunning()`.
- Drücken in `Result` (frühestens 0,35 s nach `result`) schließt die Karte. Nur wer weiter hält, zielt schon den nächsten Wurf.
- `isHiding()`: Sitzt das entlaufene Tier noch da, wohin der nächste Wurf geht? `isDrawing()` → zielt, bereit.
- Wer schon seit dem Locken drückt, startet den Strahl nach 0,35 s automatisch.
- „Zurück“ pausiert den Auto-Fang, bis der Spieler selbst lockt, die Fangstelle neu betritt oder die Einstellung ändert.
- Abbrechen sendet `Catch.Finish(token, {})`. Der Server wertet das als „missed“, das Leckerli kommt zurück.

Toasts kommen schon von hier: Fehlercodes, `catch.fled`, `catch.missed`, `catch.auto.call`. Die UI meldet selbst: Perfekt, neue Art, Freischaltungen.

## 5. Weitere Controller

| Modul | Signale | Funktionen |
|---|---|---|
| SpotController | `spotEntered(spotId)`, `spotLeft(spotId)` | `getCurrent()`, `getSpot(id)` → `{ id, zone, radius, source }?`, `getAnchor(id)` → `CFrame?` |
| TravelController | `travelStarted({ from, to })`, `travelEnded({ from, to, ok, error? })` | `go(siteId)` → `ok, error` (wartet), `setFadeHandlers(out, back)`, `isTravelling()`, `aimCamera(siteId)` |
| LightingController | `moodChanged({ site, night, weather?, aurora })` | `getMood()`. Einziges Skript, das Lighting ändert |
| GuideController | `stepChanged(step)`, `targetChanged(target?)` | `getStep()`, `isRunning()`, `getTarget()` → `{ kind = "spot"/"kiosk", id, position }?`, `skip()` |
| CompanionController | – | `getModel(player)` |
| AudioController | – | `play(cue, { volume?, speed? }?)`, `startLoop`, `setLoopSpeed`, `stopLoop`, `setVolume(0..1)`, `rarityCue(rarity)`, `setMusic(on)`, `hasMusic()`, `musicBus()`, `haptic("tick"/"warning"/"success")` |
| FlightSoundController | – | spielt den Flugton von selbst; `getLevels()` gibt je Schicht die Lautstärke für Tests. Dauertöne laufen über `AudioController.bus(name)` und `Util/SoundLoop` |
| SoundscapeController | – | spielt den Ort von selbst (`Config/Soundscape`); `setMotion(name, 0..1)` für eigene Bewegung wie Surfen; `setHush(0..1)` macht den Ort leiser; `getLevels()` → Ort, Lautstärken |
| MusicController | – | spielt selten Musik (`Config/Sounds.music`); `getState()` |
| HazardSoundController | – | hört auf `HazardController.changed`, spielt Sturm, Luftnot, Lava, Hülle; `getLevels()` |
| AlienPresenter | – | nur `start()` |
| RemoteCatchController | – | nur `start()`, wartet auf Server-Attribute (Abschnitt 7) |

Schritt 0 und 6 im Guide: Pfeil weg. Text ist `Strings.get(GuideController.getTextKey())`, denn er hängt auch vom Gerät und vom Rucksack ab.

`CatchInfo.suspense`: so viele Sekunden zittert das Schattenbild vor der Enthüllung (0 bis 1,1, je seltener, desto länger). Die Karte wartet darauf.

## 6. Was die UI-Schicht liefern muss

1. **Fangknopf (Touch):** `InputBegan` → `pressPrimary(true)`, `InputEnded` → `pressPrimary(false)`, auch wenn der Finger vom Knopf rutscht. Sichtbar bei `State.getSpot() ~= nil`. Seite nach `leftHanded`. Dazu „Zurück“ mit `pressCancel()`.
2. **Fang-Anzeige:** Vertrauensring aus `progressChanged`, Hinweis „Hold!/Let go!/Tap!“ aus `phaseChanged` und `moodChanged`. Zustand immer mit Symbol und Wort, nicht nur Farbe.
3. **Blende:** `TravelController.setFadeHandlers(fadeOut, fadeIn)`. Beide dürfen warten, höchstens 4 s. Startsequenz der Rakete in `fadeOut`.
4. **Toasts** aus `State.toast`, **Ansagen** aus `State.announced`.
5. **Enthüllungskarte** aus `CatchController.result`. Groß bei `isNew` oder ab legendär, sonst nur eine kleine Zeile. Die Karte darf die Eingabe nur sperren, wenn sie `setMenuOpen` nutzt.
6. **Menüs** melden sich mit `InputController.setMenuOpen` an und ab. Panel-Hintergrund `InputSink = All`.
7. **Tutorial:** Pip und Pfeil aus `GuideController`.
8. **Prompts:** `Star Map`, `Sell`, `Upgrade`, `Alien Book`, `Odds` über `ProximityPrompt.Triggered` öffnen (`UI/Prompts`). Gezeichnet werden alle Hinweise von `UI/PromptView`:
   Der Client stellt jeden `ProximityPrompt` auf `Custom`, sichtbare stehen untereinander über dem ersten. Neue Prompts brauchen nur `ActionText` und Tasten.

## 7. Erwartungen an Welt, Server und Config

**Workspace** (zu `docs/welt/README.md`):
- `Workspace.World.<siteId>` mit `Spawn`, `LandingPad`, `Landmark`, `Kiosk`, `Backdrop`, `Spots/<spotId>`.
- Jeder `Zone`-Part trägt den Tag **`CatchSpot`** und die Attribute `SpotId` und `Radius`. **Der Tag fehlt bisher im Bauplan.**
- `AlienAnchor` liegt neben `Zone`, seine Position ist der Boden. `Backdrop` trägt den Tag `SP_Backdrop`.
- Optional: ein `Attachment` namens `BeamerTip` am Beamer in der Hand. Sonst kommt der Strahl aus der rechten Hand.

**AlienBuilder:** `build(look, opts)` wie im Auftrag. Der Client setzt Pivot und Größe selbst (`PivotTo`, `ScaleTo`) und nutzt `animate` nicht,
weil sonst zwei Stellen dasselbe Modell bewegen. Augenteile bitte mit „Eye“, „Pupil“ oder „Glint“ im Namen: Am Schattenbild werden sie
ausgeblendet, weil der Presenter dort eigene Augen für die Stimmungen zeigt. Vorderseite ist −Z.

**Noch offene Hooks (alle freiwillig, ohne sie läuft es weiter):**

| Hook | Wo | Wirkung |
|---|---|---|
| Ton-IDs | `ASSET_IDS` in `AudioController` | ohne ID bleibt ein Ton stumm |
| Himmelsbilder | `Config/PaintIds.skies["<lighting>_<mood>"]` (schreibt `tools/upload_paints.py`), sonst `Sites.skies` | sonst Standardhimmel |
| Gemalter Nachthimmel | `paintedClockTime` im Preset | Uhrzeit, wenn ein gemalter Himmel da ist, weil Roblox ihn nachts abdunkelt |
| Licht bei Wetter | `Sites.lighting[key].event` (ein `LightingPreset`) | sonst wird die Wetterfarbe leicht eingemischt |
| Schattierung | `colorShiftTop`, `colorShiftBottom`, `latitude` im Preset | Werte stehen in den Bauplänen |
| Fänge anderer | Spieler-Attribute `CatchSpot`, `CatchRarity`, `CatchBeam` | einfache Kugel mit Strahl |

## 8. Reduzierte Bewegung und Leistung

`GuiService.ReducedMotionEnabled` wird bei jedem Fang gelesen: kein Überschwingen, kein Wackeln, halbe Partikelzahl, kurze Wege.
Je Fang läuft eine `PreRender`-Verbindung im Presenter und eine im CatchController, beide enden mit dem Fang.
Nach den eingestellten Mengen leben höchstens rund 45 Partikel gleichzeitig (gerechnet, nicht gemessen).

## 9. Vorschauen für Bilder (nur Studio)

`PlayerGui:SetAttribute("StarPalsPreview", name)` zeigt im Playtest einen Zustand der Oberfläche: `touch`, `ready`, `full`, `curious`, `warning`,
`shy`, `shyWait`, `line`, `lineSpecial`, `lineFull`, `new`, `legendary`, `mythic`, `sell`, `upgrade`, `odds`, `treats`, `toasts`, `catchToasts`,
`announce`, `travel`, `travelGlimmer`, `book`, `pack`, `map`, `tasks`, `settings`, `party`, `off`. Damit arbeitet `tools/shots.py`.

## 10. Symbole und Menüfenster („Klare Sicht“)

- **Aussehen** steht allein in `UI/Kit` (Farben, Schrift, Symbole, Knöpfe) und `UI/Parts` (Listen, Ränder, Strahlen). Kein LihFolk-UI mehr. Regeln: `docs/STIL.md`, Abschnitt Klare Sicht.
- **Symbole:** weiße Linien, alle in einem Bild (`tools/ui/icons.js` → `lines.png` und `Config/LineIcons`), Id in `PaintIds.lines.ui`, Farbe kommt vom Text. Bis zum Hochladen
  springen die gemalten Bilder ein. `Kit.glyph` für ein Symbol allein, `Kit.text` und `Kit.button` tauschen das erste Symbol einer **einzeiligen** Zeile. `Kit.picture` für große.
- **Neues Symbol:** Zeichnung am ENDE der Liste in `tools/ui/icons.js`, Name in `GLYPHS`, dann `python tools/upload_paints.py lines tools/ui/lines.png` (ersetzt die Id).
- **Knöpfe:** `Kit.button` mit Rolle `go, premium, neutral, danger, tab, here, done, locked`. Immer nur eine helle Fläche je Seite. Zeilen: `Kit.card`, Linien: `Kit.hairline`.
- **Fenster:** `Windows.create({ name, title, size })` → `header, corner, body, defaultSelection`. `Book`, `Backpack`, `StarMap`, `Tasks`, `SettingsMenu`, jeweils `open()` und `toggle()`.
- **`Celebrate.show({ glyph, title, text?, items? })`:** kurze Feier ohne Eingabe. **`VirtualGrid`** hält für lange Listen nur die sichtbaren Karten.
- **Schrift in der Welt:** `Util/WorldText` (Sprechblase, Zeichen über dem Kopf), Schilder nur über `world/Kit.sign`, Symbol dort mit Namen (`icon = "rocket"`).
- **Ansehen ohne Studio:** `lune run tools/ui/preview.luau ORDNER pc|phone|pad hud book ...`, dann `node tools/ui/shot.js ORDNER`. Namen wie in `App.luau`. In den Ordner gehören
  `fonts.css` (Josefin Sans, Source Sans 3, `--ic` mit `lines.png` als data-URI), `back.jpg` und je Art `<id>.png`; ohne sie läuft es mit Ersatz. Findet Fehler und schiefe Anordnung, ersetzt keinen Spieltest.
- Prüfen in Studio: `python tools/shots.py ORDNER iphone_14 menu`, `python tools/menu_input.py`.
