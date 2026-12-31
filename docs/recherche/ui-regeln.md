# UI-Regeln für das Alien-Sammelspiel (Stand 31.12.2026)

Verbindliche Vorgabe für alle Screens auf Handy, Tablet, PC und Konsole.

**Herkunft jeder Regel**

- **[D]** offizielle Roblox-Doku, gelesen (Quellcode der Creator Docs auf GitHub)
- **[E]** externe Quelle, gelesen (DevForum, W3C, NN/g usw.)
- **[P]** Projektfestlegung: unsere Empfehlung, *kein* Roblox-Standard. Am Gerät testen und bei Bedarf ändern.
- **[U]** nicht verifiziert, siehe Abschnitt 10

---

## 1. Layout und Skalierung

### Grundregeln

| Thema | Regel |
|---|---|
| Position | Scale plus passender `AnchorPoint`. Beispiel Währung oben rechts: Position X-Scale 1, Y-Scale 0, Anker (1, 0). [D] |
| Größe | Scale verhindert Überlauf, wird auf 4K-TVs aber riesig (75 % Breite ist dort zu viel). Große Container daher immer mit `UISizeConstraint` deckeln. [D] |
| Offset | Für Abstände, Ecken, Rahmen, Buttongrößen. Immer zusammen mit der Skalierung unten, nie nackt. [P] |
| Seitenverhältnis | `UIAspectRatioConstraint` auf Icons, Karten und Bildern. Standardwert 1 ist quadratisch. [D] |
| Vorrang | `UIAspectRatioConstraint` und `UISizeConstraint` **überschreiben** ein Layout wie `UIListLayout`. Nicht gegeneinander arbeiten lassen. [D] |
| Textcontainer | `AutomaticSize` verwenden. `Size` ist dann die **Mindestgröße**; gewachsen wird vom `AnchorPoint` aus. [D] |
| ScrollingFrame | Hat dafür `AutomaticCanvasSize` (ändert `CanvasSize`, nicht `Size`). [D] |
| Listen | `UIListLayout` mit `Padding` (nur *zwischen* Elementen), `SortOrder` = LayoutOrder, `Wraps` für Umbruch. Rand *um* den Inhalt macht `UIPadding`. [D] |
| Flex | `HorizontalFlex`, `VerticalFlex`, `ItemLineAlignment`; einzelne Elemente über `UIFlexItem.FlexMode`. Nur bei echtem Bedarf, kostet etwas Leistung. [D] |
| Raster | Gleich große Karten: `UIGridLayout`, nicht Flex. [D] |

### UIScale

- `UIScale.Scale` multipliziert die `AbsoluteSize` des Elternobjekts samt Kindern, `UIStroke` und `UICorner`. [D]
- Ein bildschirmfüllender Frame mit UIScale 0,7 füllt nur noch 70 % des Bildschirms. Deshalb **ein UIScale pro verankertem Modul oder Panel**, nicht auf dem Vollbild-Frame. [P]
- Für Button-Animationen ein *eigenes* UIScale auf dem Button verwenden, nie das Layout-UIScale tweenen. [P]

### Gerätekategorien statt Pixelraten

Roblox rät davon ab, die Bildschirmgröße aus Pixeln zu erraten. Verwenden: `GuiService.ViewportDisplaySize` [D]

- `Small`: die meisten Handys, Tablets, Handhelds
- `Medium`: die meisten Laptops und Monitore
- `Large`: die meisten TVs

Achtung: Handy und Tablet sind beide `Small`; eine offizielle Unterscheidung haben wir nicht gefunden.

Alternative ohne Code: Style Queries im Style Editor, z. B. `@ViewportDisplaySizeSmall` oder `@PreferredInputTouch`, um Textgrößen und Maße umzuschalten. [D]

### Referenzauflösung und Formel [P]

Eine offizielle Referenzauflösung haben wir in den gelesenen Quellen nicht gefunden. Ein einzelnes 1920×1080-Design, linear verkleinert, ist auf dem Handy unbrauchbar: Das Beispielgerät der Roblox-Doku hat 851×392 px Vollfläche, davon bleiben unter der Topbar höchstens 334 px Höhe [D, aus dem `GetInsetArea`-Beispiel errechnet]. Das wäre Faktor 0,36; 20er-Text würde zu 7 px.

Darum **zwei Layouts**, gemessen an der *sicheren Fläche* (`ScreenGui.AbsoluteSize` bei `CoreUISafeInsets`):

| Klasse | Referenz (sichere Fläche) | Faktor |
|---|---|---|
| Small | 730 × 334 | min(B/730, H/334), begrenzt auf 0,92 bis 1,5 |
| Medium | 1920 × 1020 | min(B/1920, H/1020), begrenzt auf 0,7 bis 1,25 |
| Large | 1920 × 1020 | min(B/1920, H/1020), begrenzt auf 1,0 bis 2,0, größere Texttokens |

```lua
local GuiService = game:GetService("GuiService")

local REF = {
	[Enum.DisplaySize.Small]  = { size = Vector2.new(730, 334),   min = 0.92, max = 1.5 },
	[Enum.DisplaySize.Medium] = { size = Vector2.new(1920, 1020), min = 0.7,  max = 1.25 },
	[Enum.DisplaySize.Large]  = { size = Vector2.new(1920, 1020), min = 1.0,  max = 2.0 },
}

-- screenGui: ScreenInsets = CoreUISafeInsets; uiScales: je ein UIScale pro Modul
local function bindScale(screenGui: ScreenGui, uiScales: { UIScale })
	local function update()
		local ref = REF[GuiService.ViewportDisplaySize] or REF[Enum.DisplaySize.Medium]
		local s = screenGui.AbsoluteSize
		local factor = math.clamp(math.min(s.X / ref.size.X, s.Y / ref.size.Y), ref.min, ref.max)
		for _, uiScale in uiScales do
			uiScale.Scale = factor
		end
	end
	screenGui:GetPropertyChangedSignal("AbsoluteSize"):Connect(update)
	GuiService:GetPropertyChangedSignal("ViewportDisplaySize"):Connect(update)
	update()
end
```

(Der Code ist nicht in Studio ausgeführt worden.)

Die Untergrenze kann dazu führen, dass etwas auf sehr kleinen Fenstern nicht passt. Deshalb Panels zusätzlich auf maximal 100 % der sicheren Fläche begrenzen und den Inhalt scrollen lassen.

### Abstände [P]

Raster in Referenzpixeln: 4 / 8 / 12 / 16 / 24. Kartenabstand 8, Panel-Innenrand 12 (Small) bzw. 24 (Medium/Large).

**Handy-Panels:** praktisch bildschirmfüllend (ca. 96 % der sicheren Fläche). **PC:** zentriert, höchstens 70 % der Breite.

---

## 2. Sichere Zonen

### ScreenGui.ScreenInsets [D]

| Wert | Wirkung | Bei uns für |
|---|---|---|
| `CoreUISafeInsets` (Standard) | Frei von Notch **und** Roblox-Topbar | Alles Interaktive und Wichtige |
| `DeviceSafeInsets` | Frei von Notch, Topbar-Knöpfe können überdecken | Selten, z. B. Randdekor |
| `TopbarSafeInsets` | Nur der freie Streifen *in* der Topbar, Größe ändert sich dynamisch | Höchstens kleine Statusanzeige |
| `None` | Ganzer Bildschirm, Notch kann verdecken | Nur Hintergründe, Vignetten, Abdunklung |

- Ein Modal braucht deshalb **zwei ScreenGuis**: Abdunklung mit `None`, Panel mit `CoreUISafeInsets` und höherem `DisplayOrder`. [P]
- `IgnoreGuiInset` ist die ältere Schreibweise: `true` stellt `CoreUISafeInsets` auf `DeviceSafeInsets`. Neu immer `ScreenInsets` setzen. [D/P]
- `SafeAreaCompatibility`: Die automatische Vollbild-Erweiterung soll man bei neuen Arbeiten meiden und `ScreenInsets` nutzen. [D]
- `ClipToDeviceSafeArea` ist standardmäßig `true` und schneidet Inhalte am Rand der sicheren Fläche ab. [D]

### Aktuelle Insets-APIs [D]

- `GuiService.TopbarInset`: Rect der freien Topbar-Fläche. Dynamisch, also auf `GetPropertyChangedSignal` hören.
- `GuiService:GetInsetArea(Enum.ScreenInsets.X)`: Rect **relativ zur CoreUISafeInsets-Fläche**. Doku-Beispiel für `None`: -59, -58, 792, 334, also 59 px links und 58 px oben. Diese Werte nie fest einbauen.
- `GuiService:GetGuiInset()`: existiert weiter und ist nicht als veraltet markiert, gilt aber nur für ScreenGuis mit `IgnoreGuiInset = false`.

### Was Roblox selbst belegt

- Topbar: Menü, Chat, Rangliste. [D]
- Spielerliste, Health, Backpack, Chat, Emotes, SelfView, Captures (rechter Rand), AvatarSwitcher: per `StarterGui:SetCoreGuiEnabled(Enum.CoreGuiType.X, false)` abschaltbar. [D]
- **Bei uns:** `Health` und `Backpack` aus (kein Kampf, eigenes Inventar). Die Spielerliste sitzt sonst über unserer Währung: abschalten oder Platz lassen. Chat anlassen. [P]

### Daumenstick und Springen

- Standardsteuerung belegt Teile der Ecken **unten links und unten rechts**. Dort keine wichtigen Infos und keine eigenen Knöpfe. [D]
- Springknopf laut DevForum-Tutorial: **70×70 px**, wenn die kürzere Bildschirmseite ≤ 500 px ist, sonst **120×120 px**. Nur im Emulator geprüft, interner Wert, kann sich ändern. [E]
- Eigene Aktionsknöpfe („Fangen") **relativ zum Springknopf** setzen: `PlayerGui.TouchGui.TouchControlFrame.JumpButton`, 75 bis 80 % seiner Größe, ca. 20 px Abstand. Auf Änderungen von `AbsoluteSize` und `AbsolutePosition` hören. [D]
- Während Fang-Minispiel und Vollbildmenüs lassen sich die Touch-Kontrollen mit `GuiService.TouchControlsEnabled = false` ausblenden. Danach zwingend zurücksetzen, auch bei Abbruch. [D/P]

### Freizuhaltende HUD-Zonen (Small, Querformat) [P]

| Zone | Regel |
|---|---|
| Unten links, 35 % Breite × 50 % Höhe | Leer |
| Unten rechts, 25 % Breite × 45 % Höhe | Nur Springen plus 1 bis 2 Aktionsknöpfe |
| Mitte, 40 % Breite × 50 % Höhe | Leer außer Fang-Minispiel und kurzer Belohnung |
| Topbar-Streifen | Nichts Eigenes |

---

## 3. Touch, Eingabe, Gamepad

### Touchziele

- WCAG 2.2: Minimum 24×24 CSS-Pixel; kleinere Ziele nur, wenn sich 24-px-Kreise um die Ziele nicht überschneiden. Erweiterte Stufe **44×44**, empfohlen für wichtige Bedienelemente. [E]
- Eine Roblox-Mindestgröße haben wir in den gelesenen Docs nicht gefunden.
- **Bei uns:** jedes Touchziel mindestens **48×48 Referenzpixel in Small** (bei Faktor 0,92 bleiben 44). Hauptaktionen 64+. Abstand mindestens 8. Ist das Icon kleiner, wird die unsichtbare Klickfläche größer gemacht. In Medium mindestens 64 Referenzpixel (bei 0,7 bleiben 44), weil Touch-Laptops existieren. [P]
- Schließen-Knopf oben rechts im Panel ist das am häufigsten zu kleine Element: 48 Minimum. [P]

### Daumenzonen

- Die meisten Mobilspieler nutzen zwei Daumen. Häufige Knöpfe nah an die unteren Ecken, über bzw. neben die Standardsteuerung. [D]
- Ein Knopf 40 % unter der Oberkante ist am Handy erreichbar, am Tablet kaum. Also relativ zum Springknopf positionieren, nicht nach Bildschirmprozent. [D]
- Selten Gebrauchtes (Einstellungen, Codes) darf nach oben. [P]

### Ausrichtung

- Standard ist `LandscapeSensor`, also immer Querformat. Einstellbar über `StarterGui.ScreenOrientation`, zur Laufzeit `PlayerGui.ScreenOrientation`; aktueller Zustand in `PlayerGui.CurrentScreenOrientation`. [D]
- **Bei uns:** Querformat (`LandscapeSensor`) für Version 1. Hochformat bräuchte ein eigenes Layout. [P]

### Eingabeart erkennen

- **`UserInputService.PreferredInput`** (Werte `Touch`, `Gamepad`, `KeyboardAndMouse`), seit 14.10.2025 vollständig freigegeben. Einmal lesen **und** Änderungen beobachten. [D/E]
- `TouchEnabled` ist **keine** Handy-Prüfung: auch auf Touch-Laptops `true`. `GetLastInputType()` springt hin und her und lässt UI flackern. [D]
- Trennen: **Layoutgröße** folgt `ViewportDisplaySize`, **Tastenhinweise und Touchknöpfe** folgen `PreferredInput`. [P]

### Input Action System (IAS) oder ContextActionService

- `ContextActionService:BindAction` ist für Neues **nicht mehr empfohlen und zur Abkündigung vorgesehen**. Neu nur IAS. [D]
- Aufbau: Ordner `Inputs` in `ReplicatedStorage` → `InputContext` → `InputAction` → je ein `InputBinding` für Tastatur/Maus, Gamepad und Touch. [D]
- Touchknopf anbinden über `InputBinding.UIButton`; Tasten über `InputBinding.KeyCode`. [D]
- Kontexte `PlayContext` (Spiel) und `NavContext` (Menü) per `InputContext.Enabled` umschalten. `Priority` und `Sink` verhindern, dass Menütasten im Spiel ankommen; das Doku-Beispiel nutzt Priority 2000, um vor den Standardskripten dran zu sein. [D]
- Für die Standardsteuerung empfiehlt die Doku im Beispiel `Workspace.PlayerScriptsUseInputActionSystem = Enabled`. [D]
- Hinweise anzeigen: `InputAction.PreferredBinding` plus `UserInputService:GetImageForKeyCode()` bzw. `GetStringForKeyCode()`. `InputActionLabel` macht das ohne Code, ist aber in der Doku noch als **Beta** markiert: nicht produktiv einplanen. [D/P]

### Klicks

- Buttons über `GuiButton.Activated` verdrahten. [P]
- `GuiObject.Interactable = false` sperrt den Button technisch (Zustand `NonInteractable`), zusätzlich ausgrauen. [D/P]
- `GuiObject.InputSink` steuert, ob Eingaben zur 3D-Welt durchfallen: Buttons haben `Activate`, alles andere `None`. Panel-Hintergründe daher auf `All` stellen, sonst fängt man durch das Menü hindurch Aliens. [D/P]

### Gamepad und Konsole

- Belegung nach Konvention: **A** bestätigen, **B** abbrechen/zurück, linker Stick laufen, rechter Stick Kamera, L2/R2 Hauptaktion, L1/R1/X/Y Nebenaktionen wie Inventar. [D]
- Jede Funktion muss per Gamepad erreichbar und jedes Element per Steuerkreuz fokussierbar sein. [D]
- Beim Öffnen: `GuiService:Select(panel)` wählt das Element mit der kleinsten `SelectionOrder`. Alternativ `GuiService.SelectedObject` direkt setzen. Beim Schließen den vorherigen Fokus wiederherstellen. [D/P]
- Fokus im Panel einsperren: `SelectionGroup = true` und `SelectionBehaviorUp/Down/Left/Right = Enum.SelectionBehavior.Stop` (Standard ist `Escape`). [D]
- `AddSelectionParent`, `AddSelectionTuple` und `RemoveSelectionGroup` sind veraltet. [D]
- Dekoratives: `Selectable = false`. Sonderwege über `NextSelectionUp/Down/Left/Right`. [D]
- Eigener Fokusrahmen: `GuiObject.SelectionImageObject` oder global `PlayerGui.SelectionImageObject`. Deutlich sichtbar, 3 bis 4 px. [D/P]
- `GuiService:IsTenFootInterface()` ist durch `ViewportDisplaySize` abgelöst. [D]
- Testen mit Device Emulator und Controller Emulator in Studio. [D]

---

## 4. Text

- `FontFace` setzen; `Font` wird automatisch synchron gehalten. Höchstens zwei Schriften: eine runde, fette für Titel und Zahlen, eine ruhige für Fließtext. Keine dünnen oder stark verzierten Schriften. [D/P]
- `TextSize` ist die Zeilenhöhe in Offset-Pixeln, nicht Punkt. [D]
- **Harte Untergrenze:** `UITextSizeConstraint.MinTextSize` nie unter **9**. Das ist nur das absolute Limit, kein Zielwert. [D]

**Texttokens in Referenzpixeln, vor Skalierung [P]**

| Rolle | Small | Medium | Large (TV) |
|---|---|---|---|
| Kleinster Hinweis | 14 | 18 | 24 |
| Fließtext, Knopf | 16 bis 18 | 20 bis 22 | 28 |
| Zahlen, Währung | 20 | 26 | 34 |
| Titel | 24 | 34 | 44 |

Nach Skalierung nie unter 12 echte Pixel.

### TextScaled meiden

- Roblox empfiehlt `AutomaticSize` **statt** `TextScaled`. [D]
- `TextScaled` ignoriert `TextSize`, schaltet `TextWrapped` ein und kann unlesbar klein werden; außerdem ignoriert es die Textgrößen-Einstellung des Spielers. [D]
- Nie zusammen mit `AutomaticSize` auf demselben Label. [D]
- Ausnahme: `BillboardGui`. In `ScreenGui` nur mit `UITextSizeConstraint`. [D]
- Zu lange Namen: `TextTruncate = AtEnd`. [D]

### Lesbarkeit

- Text über der 3D-Welt immer mit dunklem `UIStroke` oder halbtransparenter Fläche. [P]
- Kontur: `UIStroke.StrokeSizingMode = ScaledSize` macht `Thickness` relativ zur Schriftgröße, `FixedSize` misst in Pixeln. Die Doku ist uneinheitlich, ob dafür noch eine Beta aktiv sein muss: vor Nutzung in Studio prüfen. [D]
- `UIStroke.Thickness` auf Text **nicht tweenen** (rendert jedes Mal neue Glyphen, ruckelt und flackert). [D]
- `RichText` nur für Betonungen. Lokalisierung **entfernt die Tags**; sie müssen in den Übersetzungen neu gesetzt werden. [D]

### Lokalisierung

- Quellsprache im Creator Dashboard festlegen (nur eine möglich), dann Zielsprachen, automatische Texterfassung und „Use Translated Content" aktivieren. [D]
- Bis erfasste Texte erscheinen, können Tage vergehen. In Studio mit den Localization Tools 1 bis 2 Minuten. [D]
- `AutoLocalize = false` für Spielernamen und Eigennamen. [D]
- Text nie in Bilder einbacken; er wird nicht automatisch erfasst. [D]
- 40 % Platzreserve pro Textfeld einplanen und mit Deutsch testen. [P]
- Zahlen kürzen (12,3 Tsd. bzw. 12.3K) mit genau einer gemeinsamen Funktion. [P]

---

## 5. Bewegung und Rückmeldung

- Nur `TweenService:Create()`. `TweenPosition`, `TweenSize` und `TweenSizeAndPosition` sind **veraltet**. [D]
- Allgemein 100 bis 500 ms; Einfaches ca. 100 ms, Modal 200 bis 300 ms, große Wege höchstens 400 ms. Ausblenden etwas kürzer als Einblenden. Rein mit Ease-Out, nicht linear. [E, NN/g]

**Unsere Zeiten [P]**

| Ereignis | Dauer | Kurve |
|---|---|---|
| Drücken (Scale 1 → 0,94) | 0,08 s | Quad Out |
| Loslassen (→ 1) | 0,12 s | Back Out |
| Hover, Gamepad-Fokus (→ 1,04) | 0,10 s | Quad Out |
| Panel öffnen (0,9 → 1 plus Einblenden) | 0,22 s | Back Out |
| Panel schließen | 0,15 s | Quad In |
| Toast rein / Standzeit / raus | 0,2 / 2,5 / 0,15 s | Quad |
| Währung hochzählen | 0,4 s | Quad Out |
| Fang-Enthüllung normal / selten | 0,6 / höchstens 2,0 s | überspringbar |

- Eine Eingabe darf nie auf das Ende einer Animation warten. [P]
- Laufenden Tween abbrechen, bevor ein neuer auf dieselbe Eigenschaft startet. [P]
- Nie mehr als eine dauerhaft wackelnde Sache pro Screen. Zu viel Buntes und Bewegtes überfordert. [D/P]

### Reduzierte Bewegung

`GuiService.ReducedMotionEnabled` existiert und ist nutzbar. Bei `true`: Tween-Zeit 0 oder nur Einblenden ohne Ortswechsel. Zusätzlich Kamerawackeln, Konfetti und Dauerschleifen aus. [D/P]

### Ton und Haptik

- Jede Aktion bekommt sichtbare **und** hörbare Rückmeldung. Nichts nur per Ton mitteilen. [D]
- UI-Klänge global abspielen (`Sound` in `SoundService`), über eigene `SoundGroup`; getrennte Regler für Musik und Effekte. [D/P]
- Klickton kurz und leise, mit leicht zufälliger Tonhöhe. Ein eigener Klang je Seltenheitsstufe ab „Selten". [P]
- Vibration: `HapticEffect` mit `Type = Enum.HapticEffectType.UIClick`, `:Play()`. Nur bei Fang und Kauf, abschaltbar. [D/P]

---

## 6. Konventionen von Sammel- und Simulatorspielen

Belegt sind Roblox' eigene Designhinweise [D] und einzelne Fisch-Fakten [E]. Ein genaues Fisch-HUD-Layout haben wir **nicht** in einer Quelle gefunden; die Anordnung unten ist unser Vorschlag.

### HUD-Anordnung [P]

- **Oben rechts:** Währung (Icon + Zahl), direkt daneben „+" zum Shop
- **Linker Rand, vertikal mittig:** höchstens 4 Seitenknöpfe, Icon mit Wort darunter: Inventar, Alien-Index, Reisen, Shop. Weitere hinter einen Menüknopf
- **Oben mittig:** aktueller Planet und Ort, klein; nur bei Ortswechsel groß
- **Unten mittig:** Fangwerkzeug bzw. Fang-Minispiel
- **Unten rechts:** kontextabhängiger Knopf „Fangen", nur am Fangort sichtbar
- **Rechts, unter der Währung:** Toasts, höchstens 3 gleichzeitig, ältester fliegt raus; gleiche zusammenfassen („×5")

Roblox empfiehlt ausdrücklich, auf kleinen Screens Unwichtiges in ein Menü zu klappen und Knöpfe nur im passenden Moment zu zeigen, z. B. per ProximityPrompt. [D]

### Inventar [P]

- Raster quadratischer Karten: Small 5 bis 6 Spalten, Medium 6 bis 8
- Karte: Bild groß, Name, Seltenheit (Farbe **und** Symbol), Anzahl, Marke „Neu"
- Sortieren nach Seltenheit, Wert, Neu; Filter nach Planet; Suche ab ca. 50 Einträgen
- Handy: Tippen öffnet Details. PC: Hover zeigt Kurzinfo, nie *nur* Hover
- Verkaufen immer mit Schutz: Favoriten sperren, bei Seltenem nachfragen

### Seltenheiten (Vorschlag) [P]

| Stufe | Farbe | Zusatzsignal |
|---|---|---|
| Gewöhnlich | Grau #B8C0CC | 1 Punkt |
| Ungewöhnlich | Grün #4CD07D | 2 Punkte |
| Selten | Blau #3FA2FF | Raute |
| Episch | Violett #A66BFF | Stern |
| Legendär | Gold #FFB82E | Krone |
| Mythisch | Pink #FF4F9A | Komet, bewegter Verlauf |

Farbe nur in *einer* Datentabelle definieren und überall daraus lesen. Farben noch nicht mit einem Farbsehtest geprüft.

### Alien-Index (Sammelbuch)

- Fisch gruppiert sein Bestiary nach Orten (laut Fan-Guide 34 Ortslisten plus „All", 1.471 Einträge), und Fortschritt in Prozent schaltet Belohnungen frei. [E]
- **Bei uns:** Reiter je Planet, darin Abschnitte je Landeort, Fortschritt „7/12" plus Balken, Belohnungen bei 25/50/75/100 %. Nicht gefangene Aliens als Silhouette mit Fundort-Hinweis, nicht als leeres Feld. [P]

### Shop

- Wertvollstes Paket größer und mit mehr Freiraum hervorheben. [D]
- Preis rot, wenn zu teuer, dazu Hinweis „Es fehlen 250". [D/P]
- Weltraum-Währung und Robux klar unterschiedlich darstellen. Keine Shop-Popups in den ersten Minuten. [P]

### Erkennbare Standards [D]

X schließt (immer oben rechts), Grau heißt nicht verfügbar, Schloss heißt noch nicht freigeschaltet. Gleiche Bedeutung überall gleich aussehen lassen. Alles in einem Style Guide festhalten.

### Typische Amateurfehler [P]

1. Verzerrte Bilder ohne `UIAspectRatioConstraint`
2. Jede Fläche andere Eckenradien, Konturen, Schriften
3. `TextScaled` überall, dadurch zehn verschiedene Schriftgrößen in einem Panel
4. Knallfarben auf allem, kein Hauptknopf erkennbar (Regel: **ein** Hauptknopf pro Screen)
5. Roblox-Standardrahmen (`BorderSizePixel`) nicht entfernt
6. Text klebt am Rand, kein `UIPadding`
7. Zehn Seitenknöpfe mit roten Punkten
8. Nur am PC getestet, Knöpfe unter Daumenstick oder Notch
9. Leere Zustände ohne Text („Noch keine Aliens. Flieg zum Kristallsee!")
10. Mehrere Panels gleichzeitig offen; besser ein zentraler Panel-Manager

---

## 7. Leistung

- **`CanvasGroup`**: braucht zusätzlichen Texturspeicher; über dem Limit wird es **leer** gerendert. Feste Größe verwenden, nicht dessen `Size` tweenen. Funktioniert als flache Gruppe nur bei `ZIndexBehavior.Sibling` und beschneidet immer. Einsatz: Panel als Ganzes ein- und ausblenden, nie pro Inventarkarte. [D/P]
- **`ScreenGui.Enabled = false`** für geschlossene Panels: kein Rendern, keine Eingaben, keine Aktualisierung. [D]
- **`ResetOnSpawn = false`** für alle unsere ScreenGuis. Wirkt nur, wenn das ScreenGui **direkt** in `StarterGui` liegt; in einem Ordner wird es trotzdem zurückgesetzt. [D]
- **Ort:** ScreenGuis in `StarterGui` (wird nach `PlayerGui` geklont) oder per Code direkt in `PlayerGui`. [D/P]
- **Nur Client:** On-Screen-UI wird auf dem Client gehalten und geändert. Der Server schickt Daten, prüft jeden Kauf und Verkauf und fasst nie `PlayerGui` an. [D/P]
- **ScrollingFrame virtualisieren** ab ca. 60 Karten, für den Index immer: nur sichtbare Zeilen plus 2 Reserve als Pool erzeugen und wiederverwenden. Sichtbereich aus `CanvasPosition` und `AbsoluteWindowSize`, Gesamthöhe über `CanvasSize`; Karten dabei selbst positionieren, ohne `UIGridLayout`. Eine eingebaute Virtualisierung haben wir nicht gefunden. Schwelle ist geschätzt. [P]
- Panels erst beim ersten Öffnen aufbauen, Aufbau über mehrere Frames verteilen. [D]
- `ContentProvider:PreloadAsync()` nur für Ladebild und wichtige Menü-Icons. Kleine Icons in Sprite-Sheets (`ImageRectOffset`, `ImageRectSize`). [D]
- Alien-Bilder im Raster als fertige Bilder, 3D-Vorschau nur einmal im Detailfenster. [P]
- UI bei Datenänderung aktualisieren, nicht in jedem Frame. [P]

---

## 8. Barrierefreiheit

- **Textgröße:** `GuiService.PreferredTextSize` (`Medium`, `Large`, `Larger`, `Largest`) vergrößert Text automatisch, außer bei `TextScaled` oder am `UITextSizeConstraint`-Limit. Alle Panels bei `Largest` testen. [D]
- **Transparenz:** `BackgroundTransparency = Standardwert * GuiService.PreferredTransparency`, auf Änderung hören. [D]
- **Kontrast:** Roblox fordert „ausreichend" ohne Zahl. Bei uns 4,5:1 für Text, 3:1 für große Titel und Icons, angelehnt an WCAG. [D/P, Zahlen siehe 10]
- **Farbe nie allein:** über 5 % der Menschen sind farbenblind. Seltenheit immer Farbe + Symbol + Wort. Screenshot in Graustufen muss verständlich bleiben. [D]
- **Ton nie allein**, eigene Lautstärkeregler. [D]
- Keine schnellen Blitze bei seltenen Fängen. [P]

---

## 9. Checkliste pro Screen

- [ ] 1. `ScreenInsets` = `CoreUISafeInsets` (Hintergründe: eigenes ScreenGui mit `None`)
- [ ] 2. `ResetOnSpawn = false`, ScreenGui direkt in `StarterGui` oder `PlayerGui`
- [ ] 3. `DisplayOrder` nach fester Liste (HUD < Panel < Toast < Modal)
- [ ] 4. Skaliert nach `ViewportDisplaySize`, UIScale pro Modul, nicht am Vollbild-Frame
- [ ] 5. Passt in 730×334 (Handy), geprüft am kleinsten Emulator-Gerät, Tablet, 1080p und 4K
- [ ] 6. Große Container mit `UISizeConstraint`, Bilder mit `UIAspectRatioConstraint`
- [ ] 7. Ecken unten links und unten rechts frei, nichts unter Notch oder Topbar
- [ ] 8. Touchziele ≥ 44 echte Pixel, Abstand ≥ 8
- [ ] 9. Aktionsknopf relativ zum Springknopf, nur im passenden Moment sichtbar
- [ ] 10. Reagiert live auf Wechsel von `PreferredInput` (Hinweise, Touchknöpfe)
- [ ] 11. Eingaben über Input Action System, kein neues `BindAction`
- [ ] 12. Gamepad: Fokus beim Öffnen gesetzt, bleibt im Panel, B schließt, Fokus danach zurück
- [ ] 13. Komplett ohne Maus **und** komplett ohne Touch bedienbar
- [ ] 14. Kein Text unter 12 echten Pixeln, kein `TextScaled` in ScreenGuis
- [ ] 15. Text mit `AutomaticSize`, hält 40 % längere Übersetzung und `Largest` aus
- [ ] 16. Text über der Welt hat Kontur oder Hintergrund
- [ ] 17. Seltenheit und Status auch in Graustufen erkennbar
- [ ] 18. Jeder Knopf: Normal, Hover/Fokus, Gedrückt, Gesperrt, plus Ton
- [ ] 19. Tweens ≤ 0,3 s über `TweenService`, `ReducedMotionEnabled` beachtet
- [ ] 20. Panel-Hintergrund mit `InputSink = All`
- [ ] 21. Genau ein Hauptknopf, X oben rechts, Farben und Abstände aus der Token-Tabelle
- [ ] 22. Zustände Leer, Laden, Fehler, Zu teuer gestaltet
- [ ] 23. Listen über 60 Einträge virtualisiert, `CanvasGroup` nur einmal pro Panel
- [ ] 24. Geschlossen heißt `Enabled = false`, Verbindungen aufgeräumt
- [ ] 25. Server prüft jede Aktion, UI zeigt nur an

---

## 10. Nicht verifiziert oder offen

- **Position des Springknopfs, Größe und Fläche des Daumensticks:** keine verlässliche Zahl gefunden. Unsere Zonen in Abschnitt 2 sind geschätzt; in Studio messen.
- **70/120 px Springknopf:** nur ein DevForum-Beitrag, Emulator.
- **Roblox-Mindestgröße für Touchziele und offizielle Referenzauflösung:** in den gelesenen Quellen nicht gefunden.
- **Apple 44 pt / Android 48 dp:** oft genannt, hier nicht aus Originalquellen belegt.
- **WCAG-Kontrastwerte 4,5:1 und 3:1:** bekannter Standard, Seite aber nicht gelesen.
- **Fisch-HUD (Layout, Seltenheitsfarben, Silhouetten im Bestiary):** nicht belegt, am besten im Spiel anschauen. Zahlen zum Bestiary stammen von einer Fanseite.
- **UIStroke-Erweiterungen** (`StrokeSizingMode`, `BorderOffset`, `BorderStrokePosition`): eine Doku-Seite nennt noch eine Beta, eine andere nicht.
- **`BorderSizePixel`, `GuiButton.Activated` als bevorzugtes Ereignis:** gängige Praxis; `BorderSizePixel` wurde nicht eigens nachgelesen.
- **DevForum:** mehrere Skalierungs-Threads waren wegen Wartung nicht abrufbar. Neuerungen von 2026, die noch nicht in den Docs stehen, können fehlen.
- Die Bilder der Doku (reservierte Zonen, Daumenzonen) konnten nicht angesehen werden, nur der Text.

---

## Quellen

Die Creator Docs wurden als Quelltext gelesen: `https://github.com/Roblox/creator-docs`, Ordner `content/en-us`. Die entsprechenden Seiten:

- https://create.roblox.com/docs/ui/position-and-size
- https://create.roblox.com/docs/ui/size-modifiers
- https://create.roblox.com/docs/ui/list-flex-layouts
- https://create.roblox.com/docs/ui/on-screen-containers
- https://create.roblox.com/docs/ui/scrolling-frames
- https://create.roblox.com/docs/ui/appearance-modifiers
- https://create.roblox.com/docs/ui/animation
- https://create.roblox.com/docs/ui/rich-text
- https://create.roblox.com/docs/ui/styling/editor
- https://create.roblox.com/docs/projects/cross-platform
- https://create.roblox.com/docs/production/publishing/adaptive-design
- https://create.roblox.com/docs/production/publishing/accessibility
- https://create.roblox.com/docs/production/game-design/ui-ux-design
- https://create.roblox.com/docs/production/localization
- https://create.roblox.com/docs/production/localization/automatic-translations
- https://create.roblox.com/docs/input
- https://create.roblox.com/docs/input/input-action-system
- https://create.roblox.com/docs/input/mobile
- https://create.roblox.com/docs/input/gamepad
- https://create.roblox.com/docs/sound
- https://create.roblox.com/docs/performance-optimization/improve
- https://create.roblox.com/docs/tutorials/curriculums/user-interface-design/implement-designs-in-studio
- API-Referenz: `GuiService`, `ScreenGui`, `GuiObject`, `GuiBase2d`, `TextLabel`, `UIStroke`, `UIScale`, `CanvasGroup`, `ScrollingFrame`, `StyleQuery`, `ContextActionService`, Enums `ScreenInsets`, `StrokeSizingMode`

Weitere:

- PreferredInput, volle Freigabe: https://devforum.roblox.com/t/full-release-introducing-preferredinput-and-improved-touch-capabilities/3750890
- Springknopf-Größen: https://devforum.roblox.com/t/tutorial-how-to-tell-if-a-player-is-on-tablet-or-phone/4654699
- WCAG 2.2 Zielgröße: https://www.w3.org/WAI/WCAG22/Understanding/target-size-minimum.html
- Animationsdauer (NN/g): https://nngroup.com/articles/animation-duration
- Fisch-Bestiary (Fanseite): https://rblxguide.com/games/fisch/updates/bestiary-guide
