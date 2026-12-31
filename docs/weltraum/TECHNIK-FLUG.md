# Technik: Fliegen, Landen und der Weg durch die Wolken

Stand 31.12.2026. Der Code ist geschrieben, aber **noch nie gelaufen** (in der Cloud gibt es kein Luau).
Einbau und Tests: `docs/integration/flight.md`. Das Weltraum-Spiel selbst: `docs/weltraum/KONZEPT-WELTRAUM.md`.

| Datei | Aufgabe |
|---|---|
| `shared/Config/Flight` | alle Zahlen |
| `shared/Logic/FlightSim` | Flugmodell, Grenzen, Wolken, Auto-Land, Prüfregeln. Reine Funktionen für Client und Server |
| `shared/Tests/Flight.spec` | Tests dazu |
| `server/Services/FlightService` | Raketen, Übergänge, Landungen, Rechte, Rettung |
| `client/Controllers/FlightController` | eigenes Schiff: Eingabe, Physik, Zustände |
| `client/Controllers/FlightCameraController` | Kamera |
| `client/Controllers/EntryFxController` | Glühen, Wolken, Wolkendecke |
| `client/Controllers/RemoteRocketController` | Flammen, Spur, Beine, Wölkchen aller Raketen |
| `client/UI/FlightHud` | Anzeige, Knöpfe, Schilder |

## 1. Grundsätze
1. **Fliegen ist nichts wert, Ankommen schon.** Der Client fliegt. Der Server entscheidet über Zugang, Landung, Fang und Besuche.
2. **Niemand strandet.** Jeder Zustand hat eine Zeitgrenze. Jede Grenze endet bei `Flight.Home`, und das endet notfalls zu Fuß am Spawn.
3. **Nie eine leere Welt zeigen.** Wolken öffnen sich erst, wenn etwas dahinter ist.
4. **Kein Schaden.** Kein Absturz, kein Strömungsabriss, kein Treibstoff.

## 2. Flugmodell
- Das Schiff fliegt dahin, wo die Nase zeigt. Loslassen heißt sanft anhalten. Ohne Höhensteuerung stellt sich die Nase selbst gerade.
- Anstoßen: Verliert das Schiff in einem Bild mehr als 45 % des Tempos, schwebt es sanft zurück. Mehr passiert nicht.
- Boost hält 3 s und lädt in 6 s. Leer braucht er ein Viertel, bevor er wieder anspringt.

| Rakete | Tempo All | mit Boost | Tempo am Ort | Drehen je s | Reichweite |
|---|---|---|---|---|---|
| 0 | 90 | 135 | 55 | 1,35 rad | 1.700 |
| 1 | 130 | 202 | 60 | 1,5 | 2.300 |
| 2 | 180 | 288 | 65 | 1,65 | 6.200 |
| 3 | 240 | 408 | 70 | 1,8 | 7.300 |

**Physik:** Am Teil `Hull` hängen eine `LinearVelocity` und eine `AlignOrientation`. Der Server baut beide, der Pilot setzt in `PreSimulation` nur Zielwerte.
Das sind die heutigen Bausteine statt der alten BodyMover ([Mover Constraints](https://create.roblox.com/docs/physics/mover-constraints), [LinearVelocity](https://create.roblox.com/docs/reference/engine/classes/LinearVelocity)).
Die Rakete gehört dem Piloten (`SetNetworkOwner`), darum reagiert sie sofort ([Network Ownership](https://create.roblox.com/docs/physics/network-ownership)).
Die Figur hängt an einem `Weld`, nicht an einem `WeldConstraint`, weil sie jedem Sprung des Schiffs folgen muss ([WeldConstraint](https://create.roblox.com/docs/reference/engine/classes/WeldConstraint)).
Fällt der Client aus, schwebt das Schiff auf der Stelle.

## 3. Steuerung
| | Tastatur und Maus | Gamepad | Touch |
|---|---|---|---|
| Fliegen | W | A oder linker Stick | Daumen auflegen |
| Lenken | A, D, Pfeile. Mit W auch die Maus | linker Stick | Daumen ziehen |
| Bremsen | S oder loslassen | L2 oder loslassen | loslassen oder Knopf Brake |
| Boost | Shift links | R1 | Knopf Boost (92) |
| Hauptknopf: Catch, Land oder Auto-Land | F | X | großer Knopf (100) |
| Zweiter Knopf: Home im All, Space am Ort | H | L1 | Knopf (72) |

Hoch ist hoch: Daumen nach oben heißt Nase nach oben. Der Fang selbst benutzt die gewohnten Fang-Tasten.

**Touch:** Der Lenk-Daumen darf irgendwo in der unteren Ecke landen (45 % breit, 65 % hoch). Der Ring erscheint unter ihm. Linkshänder bekommen alles gespiegelt.
Alles liegt in `ScreenInsets.CoreUISafeInsets`. Der normale Stick und der Sprungknopf sind im Flug aus (`GuiService.TouchControlsEnabled`, [GuiService](https://create.roblox.com/docs/reference/engine/classes/GuiService)).

**Input Action System.** Genau diese Objekte gibt es ([IAS](https://create.roblox.com/docs/input/input-action-system), [InputAction](https://create.roblox.com/docs/reference/engine/classes/InputAction), [InputBinding](https://create.roblox.com/docs/reference/engine/classes/InputBinding)):

`InputContext StarPalsFlight` in `ReplicatedStorage.Inputs`, `Priority` 1900, `Sink` an. Fang (2000) und Menüs (2500) liegen darüber. An nur im Flug und ohne offenes Menü.

| InputAction | Typ | InputBindings |
|---|---|---|
| `SteerKeys` | Direction2D | `Letters`: Left A, Right D. `Arrows`: vier Pfeile |
| `SteerStick` | Direction2D | `Thumbstick1` |
| `Hold_go` | Bool | `W`, `ButtonA` |
| `Hold_boost` | Bool | `LeftShift`, `ButtonR1` |
| `Hold_brake` | Bool | `S`, `ButtonL2` |
| `Main` | Bool | `F`, `ButtonX` |
| `Second` | Bool | `H`, `ButtonL1` |

Die Touch-Knöpfe sind **keine** `InputBinding`. Sie rufen `setHeld`, `setTouchSteer` und `press` am `FlightController`, so wie der Fangknopf heute `InputController.pressPrimary` ruft.
Die Mausrichtung liest `UserInputService:GetMouseLocation()`.

## 4. Kamera
- `CameraType.Scriptable`, ein Schritt direkt nach der normalen Kamera. `Focus` folgt jedes Bild dem Schiff ([Kamera](https://create.roblox.com/docs/workspace/camera)).
- Verfolgung mit weichem Drehen und kleinem Vorausblick. Die Kamera kippt nie zur Seite. Berge schieben sie nach vorn.
- Boost weitet das Bild von 70 auf 80 Grad.
- Landen: Blick von oben. Fangen: ruhig von schräg hinten.
- `Settings.calm` oder die Systemeinstellung: steifer, kein weites Bild, kein Wackeln, keine Streifen, nur weiches Weiß.

## 5. Zustände
```
OnFoot > Boarding > Ascent > SiteFlight (an der Station SpaceFlight) > EntryToSpace > SpaceFlight <> Catching
SpaceFlight > EntryToSite oder Autopilot > Descent > SiteFlight > Landing > Landed > OnFoot
```

| Zustand | Was passiert | Ende | Wenn es klemmt |
|---|---|---|---|
| OnFoot | nichts läuft | Taste F am Pad | |
| Boarding | `Flight.Board`, auf das Modell warten | Modell da | 12 s, dann `Home` und `Leave` |
| Ascent | 42 Studs hoch. Mit dem Knopf „Space“ bis über die Wolken | Höhe erreicht, Bremsen bricht „Space“ ab | 7 s (mit „Space“ 14 s), dann freier Flug |
| SiteFlight | freier Flug am Ort | über 820 Studs, oder langsam über einem Pad | |
| EntryToSpace | Wolken zu, `Flight.Exit` | Ankunft | Nein vom Server: Wolken auf, weiterfliegen |
| SpaceFlight | freier Flug im All | Tor, Pad, Fang, Home | |
| Catching | Schiff steht fest | Fang vorbei | |
| EntryToSite | Wolken zu, `Flight.Enter` | Ankunft | Tor fragt erst nach 4 s wieder |
| Autopilot | wie Entry, mit `Flight.Autopilot` oder `Flight.Home` | Ankunft | `Home`, bis zu vier Versuche |
| Descent | sinkt mit 85, Lenken geht schon | unter der Wolkendecke | nach 20 s `Home` |
| Landing | Auto-Land | Pad erreicht, ein neuer Druck auf Boost bricht ab | 28 s oder drei Absagen, dann `Home` |
| Landed | Schiff verankert | nach 0,9 s `Flight.Leave` | |

Der Server kennt nur vier Zustände: `site`, `space`, `busy`, `landed`.

## 6. Der nahtlose Übergang
Die Orte und das All liegen weit auseinander. Der Spieler merkt davon nichts, weil der Sprung hinter geschlossenen Wolken passiert.

**Schon vorher:** Ist ein Schiff näher als 1.300 Studs an einem Tor, setzt der Server einen zweiten Streaming-Mittelpunkt auf den Ort. So lädt der Ort, während der Spieler noch anfliegt.

| Zeit nach dem Tor | Client | Server |
|---|---|---|
| 0,00 s | Glühen beginnt, `Flight.Enter` geht raus, Schiff gleitet weiter | prüft Tor, Rakete, Abstand. Status `busy`. Offener Fang endet |
| 0,00 bis 0,45 s | Glühen, Streifen, leichtes Wackeln | `RequestStreamAroundAsync` in eigenem Thread |
| 0,45 bis 0,75 s | Wolken schließen sich. Ab hier ist nichts mehr zu sehen | |
| ab 0,95 s | Schiff steht | versetzt das Schiff auf Ort + (0, 900, 0), sobald das Laden fertig ist, spätestens nach 3 s. Die Zeit zählt ab Ankunft des Aufrufs |
| Antwort da | wartet, bis das Schiff wirklich dort ist, setzt Ort, Licht und Wolkendecke | Status `site` |
| Ort ist da | Wolken öffnen sich in 0,55 s, Schiff sinkt | |

Im besten Fall dauert es also rund 1,5 s plus Netzlaufzeit. Beim Start ins All läuft dasselbe rückwärts, das Schiff erscheint 260 Studs vor dem Tor.

**„Ort ist da“** heißt: mindestens ein Pad ist geladen und fünf Strahlen nach unten treffen Boden.

**Wenn der Ort noch fehlt:**
1. Bis 5 s bleiben die Wolken zu.
2. Dann öffnen sie sich, aber die **Wolkendecke darunter** (620 Studs über dem Ort) bleibt dicht. Das Schiff schwebt darüber. Der Spieler sieht Himmel und Wolken, nie ein Loch.
3. Ist der Ort da, wird die Decke durchsichtig und das Schiff sinkt weiter.
4. Nach 20 s bringt `Flight.Home` das Schiff auf ein Pad des letzten Orts.

**Warum zwei Sicherungen beim Laden?** `RequestStreamAroundAsync` gibt keine Garantie ([Streaming](https://create.roblox.com/docs/workspace/streaming)). Im Forum gibt es Berichte, dass es nie zurückkommt ([Bericht](https://devforum.roblox.com/t/requeststreamaroundasync-yields-forever-engine-bug-max-limit/2775445))
und dass seine Reichweite klein ist ([Bericht](https://devforum.roblox.com/t/range-for-requeststreamaroundasync-is-too-small/4587042)).
Darum läuft es mit eigener Zeitgrenze, und `AddReplicationFocus` hält den Ort zusätzlich fest ([Ankündigung](https://devforum.roblox.com/t/new-instance-streaming-feature-multiple-replication-foci/3848736)). Der Mittelpunkt liegt auf dem Boden, weil das Schiff mit 900 Studs Höhe weiter weg ist als der übliche Radius.

**Alte Pakete:** Nach dem Sprung können noch Positionen vom alten Ort ankommen. Der Server ignoriert Fehler 2,5 s lang. Kommt der Sprung im Test trotzdem nicht sauber an, ist Plan B: `SetNetworkOwner(nil)`, versetzen, ein Bild warten, zurückgeben.

## 7. Grenzen, Heimweg, Orientierung
- **Am Ort:** ab 400 Studs neben der Mitte bremst eine weiche Kuppel, bei 520 ist Schluss. Entlang der Kuppel gleitet man frei.
- **Im All:** Rand bei 4.500, Planeten sind weich abgeschirmt. Die Reichweite der Rakete ist genauso eine weiche Wand mit freundlichem Hinweis.
- **Gesperrte Zonen** darf man sehen und durchfliegen, aber dort nichts fangen. Gesperrte Tore antworten mit dem Namen der fehlenden Rakete.
- **Home** ist im All immer sichtbar. Schilder am Bildrand zeigen Tore und Pads mit Entfernung.
- **Sternkarte:** Im Schiff ist sie der Autopilot zu Orten, auf denen man schon gelandet ist. Zu Fuß bleibt sie die Schnellreise.

## 8. Was der Server prüft
| Aufruf | Prüfung |
|---|---|
| alle | Profil geladen, nicht schon `busy`, Pause zwischen Übergängen, Argumente nach `Shared/Net` |
| `Flight.Board` | zu Fuß, kein Fang offen, höchstens 24 Studs vom Pad |
| `Flight.Enter` | im All, Ort frei für diese Rakete, Schiff nah am Tor (Radius + 160) |
| `Flight.Exit` | am Ort, über der Wolkendecke |
| `Flight.Land` | Pad gehört zum aktuellen Ort, höchstens 70 Studs daneben und 110 darüber, nicht besetzt |
| `Flight.Autopilot` | Rakete reicht, Ort schon besucht |
| `Flight.Home` | nur im Schiff |
| `Catch.Begin` im All | der Server rechnet die Zone aus seiner eigenen Position, Rakete reicht, Schiff ist langsam |

**Bewegung, alle 0,2 s:** Ein Eimer füllt sich mit erlaubtem Weg (Höchsttempo mal 1,35, höchstens 3 s). Jede Bewegung leert ihn. Ein Ruckler im Netz geht durch, ein Sprung nicht.
So empfiehlt es Roblox für Fahrzeuge: über Zeit mitteln und Sprünge des Servers ausnehmen ([Sicherheit](https://create.roblox.com/docs/scripting/security/network-ownership)).
Unmögliche Orte und NaN setzen das Schiff auf die letzte gute Stelle zurück. Vier Korrekturen in 30 s bringen es nach Hause. Gekickt wird niemand.

**Ehrlich:** Ein Cheater kann etwas schneller fliegen und durch Wände. Das bringt nichts. Wert entsteht nur beim Fang, und den prüft `CatchService` wie immer.
Die neue [Server Authority](https://create.roblox.com/docs/projects/server-authority) würde das ganz schließen. Sie ist noch Beta und ändert die ganze Steuerung, darum nicht in v1.

## 9. Sonderfälle
| Fall | Ergebnis |
|---|---|
| Verbindung weg | Rakete verschwindet. `profile.site` ist der letzte Landeort, dort geht es weiter |
| Tod oder Respawn | Flug endet, Rakete weg, Spawn am gespeicherten Ort |
| Aus der Welt gefallen | `rescue`: zu Fuß an den Spawn |
| Von der Station gefallen | ab 260 Studs dasselbe |
| Pad besetzt | Server nennt ein freies. Sind alle voll, landet man trotzdem, Raketen stoßen sich nicht |
| Leere Rakete | bleibt 40 s stehen und macht sofort Platz, wenn jemand landet |
| Menü offen | Eingabe aus, Schiff bremst und schwebt |
| Fenster verliert den Fokus | alle Tasten gelten als losgelassen |

## 10. Mitspieler
Ein Sitz je Rakete in v1. Raketen berühren weder einander noch Figuren.
Fremde Schiffe bewegt die Engine selbst. Sie glättet Teile, die einem anderen Client gehören. `RemoteRocketController` malt nur Flammen, Spur und Wölkchen dazu.
**Eine eigene Glättung gibt es nicht.** Erst im Test mit zwei Clients messen, ob sie nötig ist. Wenn ja: sichtbare Kopie weich nachziehen und das Original ausblenden.

## 11. Leistung
- Zu Fuß läuft kein Bild-Code, nur ein Server-Takt von 0,2 s. Listen von Toren und Zonen fragt der Client viermal je Sekunde.
- Eine Rakete ist ein festes Teil plus masselose Teile. Flammen nur für die 8 nächsten Schiffe bis 700 Studs.
- Übergang: 31 Teile, einmal gebaut und wiederverwendet. Wolkendecke: 35 Teile, nur am Ort.
- Die Farbe des Übergangs hängt an der Kamera, also nur beim eigenen Spieler ([Post-Processing](https://create.roblox.com/docs/environment/post-processing-effects)). `Lighting` bleibt beim `LightingController`.
- Ziel: unter 1 ms je Bild am Handy. **Nicht gemessen.**

## 12. Fangen aus dem Schiff
`CatchService` bekommt nur eine Frage dazu: „Ist der Spieler hier?“ Fliegt er, antwortet `FlightService.isAtSpot`. Sonst gilt die alte Regel. Wurf, Minispiel, Belohnung bleiben unverändert.
Im Client sagt `FlightController` dem `SpotController`, in welcher Zone das Schiff steht und wo das Alien erscheint (16 Studs vor der Nase). Der Knopf „Catch“ bremst und wirft dann den Köder.
Treibt das Schiff mehr als 60 Studs weg, endet der Fang und das Leckerli kommt zurück.

## 13. Offene Risiken
1. **Nichts davon lief in Roblox.** Der Sprung mit fremder Network Ownership ist der wackligste Punkt. Zuerst testen.
2. **Zittern weit weg vom Ursprung.** Das All reicht bis Höhe 11.500. Zahlen haben dort Schritte von etwa 0,001 Studs. Im Forum wird Zittern schon ab 1.000 bis 3.900 Studs gemeldet, meist ganz nah an der Kamera ([Bericht](https://devforum.roblox.com/t/floating-point-reaching-very-early-under-10k-studs/2879723)). Unsere Kamera ist 27 Studs weg. Am Handy ansehen. Hilft es nicht, muss das All tiefer liegen.
3. **Streaming am Handy** kann länger als 5 s brauchen. Dann schwebt man sichtbar über den Wolken.
4. **Eigene Bremse gegen echte Wand:** Der sanfte Rückstoß ist geraten und braucht Feinschliff.
5. `TouchControlsEnabled` gilt für alle Touch-Steuerung. Geht beim Aussteigen etwas schief, fehlt der Stick. `release()` stellt ihn auf jedem Weg wieder an, bitte prüfen.
6. **Planetengröße:** Die Modelle haben 700 und 800 Studs Radius, die Rechnung 420. Siehe `space-data.md`, Abschnitt 3.
7. Die Maus lenkt nur bei gehaltenem W. Ob Kinder das verstehen, zeigt erst der Test.
