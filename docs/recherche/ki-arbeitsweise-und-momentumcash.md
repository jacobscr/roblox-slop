# KI-Arbeitsweise für Roblox und @momentumcash

Stand: 31.12.2026. Kennzeichnung der Aussagen:

- **[gelesen]**: stand so in einer Quelle, die ich geöffnet habe (Nummer = Quelle am Ende). Webseiten kamen über ein Abruf-Tool, das sie zusammenfasst. Die Dateien aus dem GitHub-Repo habe ich im Original gelesen.
- **[abgeleitet]**: meine Schlussfolgerung aus Gelesenem.
- **[Fachwissen]**: allgemeines Roblox-Wissen, in dieser Recherche nicht nachgeprüft. Vor Gebrauch in der Engine-Doku gegenprüfen.

---

## Teil A: @momentumcash

### Was erreichbar war

| Quelle | Ergebnis |
|---|---|
| TikTok-Profil | gesperrt (robots-Regeln), nichts gelesen |
| Einzelnes Video | gesperrt, nichts gelesen |
| TikTok-Themenseite zu Claude-Maps | gesperrt, nichts gelesen |
| Suchtreffer auf TikTok | **ein einziger Videotitel**: „Roblox AI Prompts: Unlimited Prompt Ideas for Claude & Roblox“ [1] |
| GitHub-Konto `momentumcash` | **voll lesbar**: kostenloses UI-Kit mit Claude-Code-Skill [2] |
| YouTube, Instagram, X, Discord, Website | keine Treffer, die ich dem Creator zuordnen kann |

**Kein einziges Video wurde gesehen, gehört oder als Transkript gelesen.** Die Sperre habe ich nicht über einen Browser umgangen.

**Wer ist das?** Name, Werdegang, Einnahmen und Reichweite sind unbekannt. Das GitHub-Konto trägt denselben Namen, nennt „@momentumcash“ als Autor und behandelt dasselbe Thema. Dass es dieselbe Person ist, ist sehr wahrscheinlich, aber nicht bewiesen [abgeleitet]. Das Video stammt laut Zeitstempel in seiner ID etwa vom 21.11.2026 [abgeleitet].

### Tipps aus dem Repo [gelesen, 2]

Das sind Tipps aus dem Repo, **nicht aus den Videos**.

**KI-Arbeitsweise**
1. Studio per MCP mit Claude Code verbinden (Assistant > … > Manage MCP Servers > Quick connect).
2. Den Stil als Skill mit festen Werten ablegen (Farben, Schriften, Abstände, Bewegung, Prüfliste), statt ihn jedes Mal neu zu beschreiben.
3. UI aus getesteten Bausteinen bauen lassen, nicht Frame für Frame von Hand.
4. Vom ähnlichsten fertigen Beispiel ausgehen und dessen Proportionen behalten.
5. UI einmal im Edit-Modus in StarterGui bauen, nicht bei jedem Spawn neu.
6. Vor „fertig“: Fenster kurz sichtbar schalten, Screenshot machen, mit dem Referenzbild vergleichen, alten Zustand wiederherstellen.
7. Bewegung im Playtest prüfen, Konsole lesen, Play stoppen, keine Testobjekte zurücklassen.

**UI-Gestaltung (lauter Simulator-Stil)**
1. Feste Farbbedeutung: Grün = Spielgeld/Bestätigen, Lila = Robux, Rot = Shop/gesperrt/löschen, Blau = Hauptnavigation, Gelb/Orange = Premium, Grau = erledigt.
2. Wichtigkeit über Größe zeigen, nicht über einen neuen Stil.
3. Textkontur in einer dunklen Tönung des Hintergrunds statt in reinem Schwarz.
4. Fenster halbtransparent mit Unschärfe dahinter, damit die Welt sichtbar bleibt.
5. Icons leicht gekippt und überstehend; perfekte Ausrichtung wirkt steril.
6. Kurze, federnde Rückmeldung: Druck auf 0,92 in 0,05 s, Öffnen in 0,32 s, Schließen in 0,16 s, dazu Ton.
7. Nur ein Menü gleichzeitig offen. Preise abkürzen ($1.2K).
8. Pixelmaße für 1050×620 plus **ein UIScale** pro Fenster (0,52 bis 1,18).
9. Listen auf etwa 50 Karten begrenzen; CanvasGroups kosten Leistung.

**Themen aus dem Auftrag ohne Fund:** Spielidee, Core Loop, Retention, Thumbnails/Icons, Launch, Werbung und häufige Fehler beim Verdienen. Zur Monetarisierung gibt es nur UI-Vorlagen (Shop, Season Pass, Starter-Paket, Daily Rewards, Rebirth), keine Strategie und keine Zahlen.

### Kit für unser Spiel nutzen?

- Lizenz MIT, Copyright momentumcash und TemporaryLooker22 [gelesen, 2]. Der Lizenztext muss bei Kopien dabeibleiben.
- Das Design wurde laut Skill aus einem veröffentlichten Simulator „extrahiert“; welcher und mit welchem Recht, steht nicht da. Die Herkunft der 1.022 Icons habe ich in den gelesenen Dateien nicht gefunden. Die Icon-Datei nennt nur „Check-UI“ als Namen. **Vor Übernahme der Icons klären.**
- Einige Texturen (Studs, Sonnenstrahlen, Shop-Kopf) sind private Uploads des Vorbild-Creators und laden laut Kit nicht in jedem Spiel [gelesen, 2]. Dann eigene Bilder einsetzen.
- Eine Textsuche nach auffälligen Aufrufen (HttpService, loadstring, require per ID u. a.) in `src` und `examples` ergab keine Treffer. Das ist keine vollständige Codeprüfung, und ich habe das Kit nicht ausgeführt.
- Bei Skalierung 0,52 werden 12-px-Texte rund 6 px groß; das Kit warnt selbst davor [gelesen, 2]. Handy-Lesbarkeit eigens testen.
- Empfehlung [abgeleitet]: **Methode übernehmen** (Tokens, Bausteine, Prüfliste), die Optik an unsere niedlichen Aliens anpassen. 1:1 sieht es aus wie viele andere Simulatoren.

### So kommen wir an die Videoinhalte

Der Projektinhaber schickt Untertitel, Notizen oder Screenshots der 5 bis 10 wichtigsten Videos. Daraus lässt sich eine echte Tippliste machen.

---

## Teil B: Arbeiten mit KI-Agenten

### 1. Offizieller Studio-MCP-Server [gelesen, 3]

Er ist in Studio eingebaut und läuft lokal. Jeder Aufruf braucht eine `studio_id`.

| Zweck | Werkzeuge |
|---|---|
| Instanz und Place | `list_roblox_studios`, `list_place`, `open_place`, `save_place`, `close_place` |
| Skripte | `script_read`, `script_search` (max. 10 Treffer), `script_grep` (max. 50), `multi_edit` |
| Spielbaum | `search_game_tree`, `inspect_instance`, `subagent` (explore / playtest) |
| Ausführen | `execute_luau` in Edit, Server oder Client |
| Testen | `get_studio_state`, `start_stop_play`, `get_console_output`, `screen_capture` (auch Video im Playtest) |
| Eingaben | `character_navigation`, `user_keyboard_input`, `user_mouse_input` |
| Assets | `search_asset`, `insert_asset`, `generate_mesh`, `generate_material`, `generate_procedural_model`, `wait_job_finished`, `generate_avatar`, `generate_animation` (max. 10 s), `upload_image`, `store_image` |
| Wissen | `http_get` (erlaubte Roblox-Doku), `skill` |
| Rückmeldung | `submit_feedback` (kann ohne Rückfrage an Roblox senden, wird aber gemeldet) |

**Wichtige Grenzen**
- `save_place` speichert, **veröffentlicht aber nie**. Ein Place muss vorher einmal von Hand gespeichert worden sein.
- `list_place` geht nur von der Startseite. Nach dem Schließen kann sich die Instanz-ID ändern.
- Der Client darf jeden Place lesen und ändern, den das Konto öffnen kann. Darum vor jedem Schreiben die Place-ID prüfen, hier die der Testwelt.
- `generate_avatar` erzeugt R15-Figuren. Für nicht menschliche Aliens passen eher Mesh oder prozedurales Modell [abgeleitet].

**Praxisfallen aus einem Community-Skill [gelesen, 4; nicht offiziell]**
- Änderungen im Edit-Modus kommen in einem laufenden Playtest nicht an.
- `execute_luau` blockiert Studio. Große Arbeit in Blöcke von etwa 1.000 Objekten teilen, dazwischen `task.wait()`.
- „Unknown error“ kann teilweise ausgeführt sein: erst Zustand lesen, dann wiederholen.
- Skriptquellen über 200.000 Zeichen werden abgelehnt.
- `require` eines laufenden Dienstes über `execute_luau` kann eine frische, nicht gestartete Kopie liefern.
- Bei minimiertem oder verdecktem Studio sind Screenshots unzuverlässig.
- `Undo` stellt zerstörte Objekte nicht zurück; vorher sichern.
- Eingefügte Modelle auf Skripte prüfen.
- Bei Script Sync oder Rojo gehört der Code den Dateien; MCP-Änderungen werden überschrieben.
- Zusammenspiel mehrerer Clients muss man in Studio unter „Server & Clients“ testen; dafür gibt es laut Quelle kein MCP-Werkzeug.

**Offizieller Aufbau mit Coding-Agent [gelesen, 5]:** Dateien plus Script Sync (Beta) plus Git für Code, MCP für Spielbaum und Playtest. Zuerst mit einem kleinen Testskript die ganze Kette prüfen.

**Empfohlener Ablauf [abgeleitet aus 3 bis 5]**
1. `list_roblox_studios`, Place-ID prüfen, `get_studio_state`.
2. Bestand lesen, bevor etwas geschrieben wird.
3. Kleine Änderung im Edit-Modus, danach zurücklesen.
4. Playtest starten, warten bis Server und Client da sind.
5. Ablauf mit Eingabewerkzeugen spielen, PASS/FAIL ausgeben, Konsole lesen.
6. Screenshots aus Spielersicht.
7. Play stoppen, Stopp bestätigen, Testreste löschen, speichern.

### 2. Typische KI-Fehler und Gegenmittel

Belegt ist: Roblox nennt für die eigene interne Codebasis **fehlenden Kontext, nicht fehlende Fähigkeit** als Hauptproblem. Geholfen haben Regeln mit Begründung, abgelehnte Vorschläge als Gegenbeispiele und feste Tests. Die Annahmequote bei PR-Vorschlägen stieg von rund 30 % auf über 60 % [gelesen, 6]. Das betrifft Roblox-Ingenieure, nicht Spiele von Creators.

Die Tabelle ist **[Fachwissen]**. Passende offizielle Seiten habe ich gefunden, aber nicht geöffnet [7 bis 10].

| Fehler | Regel | Prüfung |
|---|---|---|
| `wait`, `spawn`, `delay` | `task.wait`, `task.spawn`, `task.delay` | `script_grep` |
| `BodyVelocity`, `BodyGyro`, `BodyPosition` | `LinearVelocity`, `AlignOrientation`, `AlignPosition` | `script_grep` |
| `SetPrimaryPartCFrame`, `Instance.new(x, parent)` | `PivotTo`; Parent zuletzt setzen | `script_grep` |
| Client bestimmt Preis, Beute oder Position | Client sendet nur Absicht; Server prüft Typ, Besitz, Abstand, Tempo | absichtlich falsche Aufrufe senden |
| Datenverlust | `UpdateAsync`, `pcall` mit Wiederholung, Sitzungssperre, Speichern beim Verlassen und in `BindToClose`; nach Ladefehler nie Standardwerte speichern | Laden, ändern, neu beitreten, Fehler simulieren |
| Kauf doppelt oder verloren | `ProcessReceipt` nur serverseitig und wiederholungssicher | Test mit doppelter Kauf-ID |
| UI nur in Pixeln | Scale oder Pixel **mit UIScale**, dazu Anchor, Seitenverhältnis, Safe Area | Handy, Tablet, PC |
| Lose Teile | statische Teile `Anchored = true` | Zählskript im Edit-Modus |
| Erfundene API-Namen | vor Gebrauch in der Engine-Referenz nachschlagen (`http_get`) | Playtest ohne rote Meldungen |
| LocalScript am falschen Ort, `ServerStorage` vom Client | Ablageort im Auftrag vorgeben | Client-Konsole |
| Verbindungen sammeln sich an | jede Verbindung hat einen Aufräumweg | zehnmal öffnen und schließen |

Ein scheinbarer Widerspruch: Das Kit von momentumcash verlangt Pixelmaße. Das funktioniert nur, weil ein UIScale das ganze Fenster anpasst.

**Vorschlag für die Regeldatei (`CLAUDE.md`)**: höchstens eine Seite, jede Regel mit kurzem Grund: `--!strict`, verbotene APIs, Ablageorte, Server entscheidet, Namensschema, Remote-Liste, Testweg, „Unbekannte API nachschlagen, nie raten“. Jeder wiederholte Fehler wird eine neue Regel [abgeleitet aus 6].

### 3. Unteragenten führen

Dieser Abschnitt ist überwiegend **[abgeleitet]**. Offizielle Claude-Code-Seiten dazu habe ich gefunden, aber nicht geöffnet [11, 12].

**Zuschnitt**
- Ein Auftrag = ein System oder ein Kartenbereich, mit einem Ergebnis, das in einem Playtest prüfbar ist.
- Jeder Agent besitzt eigene Ordner. Gemeinsames (Remotes, Konfiguration, Spielerdaten) ändert nur der Leiter.
- **Nur ein Agent spielt oder schreibt gleichzeitig in derselben Studio-Instanz.** Edit-Änderungen erreichen einen laufenden Test nicht, und ein fremder Stopp zerstört ihn. Recherche und Codeentwurf können parallel laufen.
- Erst einen Durchstich bauen (landen, ein Alien fangen, speichern), dann Planet 2 nach demselben Vertrag.

**Schnittstellen vorher festlegen**
- Modulname, Funktionen mit Luau-Typen, Remotes mit Richtung und Nutzlast, Attribute und Tags, Datenschema mit Version.
- Beispiel: `CatchService.tryCatch(player: Player, spotId: string): CatchResult`.
- Planeten und Fangorte als Daten, nicht als Sondercode. So wird Planet 3 nur ein neuer Eintrag.

**Abnahme**
- Tests vor dem Bau schreiben: „Spieler steht 100 Studs entfernt → Server lehnt ab“.
- Nachweis verlangen: Konsolenausgabe, PASS/FAIL, Screenshots, Liste des Ungetesteten.
- Ein zweiter Agent ohne Bauverlauf prüft gegen die Kriterien.
- Screenshots belegen Aussehen, nicht Funktion. Dafür Zustand auslesen.

**Gegen den „AI slop“-Look**
- **Palette:** pro Planet 3 Haupt- und 1 Akzentfarbe; der Akzent zeigt nur Wichtiges wie Fangorte.
- **Maßstab:** immer eine Spielerfigur ins Testbild; Türen, Wege und Stufen daran messen.
- **Komposition:** ein Wahrzeichen, das man vom Landeplatz sieht; Weg, Ziel und Ruheflächen klar trennen.
- **Verteilung:** Gruppen in groß/mittel/klein statt gleichmäßig verstreuter Deko.
- **Material:** wenige Materialien; Neon nur als Akzent.
- **Licht:** Atmosphäre, Himmel und Farbkorrektur pro Planet festlegen, bevor Details entstehen.
- **Reihenfolge:** grobe Formen → Rundgang → Licht → Details → Rundgang.
- **Bilder:** feste Kameras (Landung, Weg, Fangort, Übersicht) vorher/nachher gleich verwenden.
- **Begrenzter Planet:** Rand mit Klippen, Nebel oder Wasser begründen statt mit sichtbarer Wand; Krümmung nur im Himmel oder Anflug andeuten. So wirkt der Ort nicht wie ein Miniplanet.

### 4. Vorlage für Arbeitsagenten

```text
ROLE: You build ONE part of a Roblox game: <system or map area>.
GOAL: <one sentence: what the player can do or see when this works>
PLACE: Studio place ID <id>. Confirm it before any write. Never publish.

READ FIRST: <rules file>, <contract file>, <reference screenshots>
YOU OWN: <folders/instances>. Do not change anything else.
If you need a change elsewhere, stop that part and report it.

CONTRACT (do not rename):
- Module/functions with Luau types: <...>
- Remotes, direction, payload: <...>
- Attributes, tags, data keys: <...>

RULES
- Use --!strict and the task library. No deprecated APIs.
- Look up any API you are not sure about in the Roblox docs. Never guess.
- Server decides rewards, prices, ownership and distance. Client sends intent.
- Anchor static parts. Put tunable numbers in the config module.
- UI must work on phone, tablet and desktop, inside safe areas.
- Inspect inserted assets for scripts before using them.
- MAP ONLY: palette <4 colors>, landmark <...>, player = scale reference,
  neon only as accent, natural borders instead of visible walls.

WORK ORDER
1. Inspect what exists. List your plan in at most 8 lines.
2. Build the smallest working version, then read it back.
3. Playtest, read the console, fix, repeat.
4. Polish only after all acceptance tests pass.

ACCEPTANCE TESTS
- <action> -> <expected result>
- <invalid or cheating action> -> <server rejects it>
- <leave and rejoin / open and close 10 times> -> <expected state>

DEFINITION OF DONE
- All tests ran in a real playtest; no new errors or warnings in the console.
- Screenshots from player view, plus phone view for UI.
- Play stopped, test objects removed, place saved.
REPORT (max 200 words): changed paths, PASS/FAIL per test with evidence,
what you did NOT test, open problems. Never claim an untested result.
```

### 5. Offizielle Regeln, die beim Veröffentlichen zählen

- Creators haften für generierte Inhalte im Spiel; die Community Standards gelten unverändert [gelesen, 13].
- **Angabepflicht im Fragebogen zur Altersfreigabe** gibt es für KI-*Interaktionen* mit Spielern (Text, Stimme, Bilder, 3D-Generierung, Avatarbewegung) [gelesen, 14].
- Spieler müssen zu Beginn und während der Sitzung sehen, dass sie mit KI sprechen [gelesen, 14].
- Dauer-Chatbots oder KI mit Gedächtnis über Sitzungen hinweg brauchen die Einstufung „Restricted“; unter 18 ist das Spiel dann nicht zugänglich [gelesen, 14].
- Von einem LLM erzeugte Dialoge müssen durch `TextService:FilterStringAsync()` [gelesen, 13]; bei Drittanbietern muss Text laut [14] über TextChatService laufen.
- Eine Pflicht, **beim Bauen** benutzte KI (Code, Modelle, UI) zu kennzeichnen, habe ich auf den gelesenen offiziellen Seiten **nicht gefunden**. Der Forumsbeitrag „Mandatory AI generated content disclosure“ vom 27.12.2026 ist nur ein **Nutzerwunsch**, ohne Roblox-Antwort auf der gelesenen Seite [15].
- Nicht geöffnet: Nutzungsbedingungen und die Ankündigung zu geistigem Eigentum bei generativer KI [16, 17]. Vor dem Veröffentlichen lesen.

Für uns [abgeleitet]: Feste Texte und fest gebaute Aliens lösen die Angabe zu KI-Interaktionen nicht aus. KI-Gespräche mit Aliens würden es tun; für Version 1 weglassen.

---

## Lücken

- Keine Videoinhalte von @momentumcash.
- Die Roblox-Ankündigung zur Playtest-Automatisierung leitete auf eine Wartungsseite um und blieb ungelesen [18].
- Nichts wurde in Studio ausprobiert. Die verfügbare Werkzeugliste vor Beginn live prüfen, Namen können sich ändern.

## Quellen

Gelesen:
- [2] https://github.com/momentumcash/momentums-stud-ui-v1 (README, SKILL, Lizenz, Prüfliste, Layouts; Icon-Datei teilweise)
- [3] https://create.roblox.com/docs/studio/mcp
- [4] https://github.com/TabooHarmony/roblox-brain/blob/main/skills/tools/roblox-studio-mcp/SKILL.md (Community)
- [5] https://create.roblox.com/docs/ai/coding-harness
- [6] https://about.roblox.com/fr/newsroom/2026/01/doubled-ai-code-acceptance-teaching-models-think-like-roblox-engineers
- [13] https://create.roblox.com/docs/ai/accelerated-workflows
- [14] https://create.roblox.com/docs/generative-AI
- [15] https://devforum.roblox.com/t/mandatory-ai-generated-content-disclosure/5050312 (nur Seite 1)

Nur als Suchtreffer gesehen, nicht geöffnet:
- [1] https://www.tiktok.com/@momentumcash/video/7710531212598725919 (gesperrt, nur Titel)
- [7] https://create.roblox.com/docs/scripting/scheduler
- [8] https://create.roblox.com/docs/reference/engine/classes/BodyVelocity
- [9] https://create.roblox.com/docs/cloud-services/data-stores/best-practices
- [10] https://create.roblox.com/docs/cloud-services/data-stores/player-data-purchasing
- [11] https://code.claude.com/docs/en/best-practices
- [12] https://claude.com/resources/articles/subagents-in-claude-code
- [16] https://en.help.roblox.com/hc/en-us/articles/115004647846-Roblox-Terms-of-Use
- [17] https://devforum.roblox.com/t/protecting-intellectual-property-when-using-generative-ai/2881851
- [18] https://devforum.roblox.com/t/assistant-updates-studio-built-in-mcp-server-and-playtest-automation/4474643 (Wartungsseite)

---

## Nachtrag: @momentumcash direkt ausgewertet (31.12.2026)

Über den Browser auf Jacobs PC ließen sich die Profilseite und die automatischen Untertitel von 35 Videos lesen
(Zeitraum 19.10. bis 25.12.2026). Gesehen wurde kein Video, nur der gesprochene Text als Untertitel. Alles in eigenen Worten.
Der Kanal heißt „patrick“, Beschreibung „Prompt Wizard“, rund 24.000 Follower. Fast jedes Video ist ein einzelner
Auftrag an den Claude-Agenten.

### Arbeitsweise mit KI
1. **Workflows statt Wunder-Prompts.** Feste Schritt-für-Schritt-Abläufe für Modelle, VFX und Skripte. Jeder Fehler führt zu einer Verbesserung des Ablaufs, damit er nicht wieder passiert.
2. **Workflow einmal „trainieren“.** Gute Repos und Profi-Techniken suchen, zu einem eigenen Ablauf verbinden, an einem Projekt mit einer Referenz testen und nach jedem schwachen Ergebnis nachschärfen.
3. **Prompt vor dem Ausführen optimieren lassen**, auch wenn er schon ausführlich ist.
4. **Kritiker-Agenten** setzen den Qualitätsmaßstab und prüfen jedes Ergebnis.
5. **Zweite Meinung** von einem anderen KI-Werkzeug für Code und Gestaltung, Bildgeneratoren für Referenzbilder.
6. **Erst lernen lassen:** die 20 besten Videos zu Roblox-Entwicklung, Spieldesign, Bindung, Spielschleifen, UI, Monetarisierung und Spielspaß auswerten und auf das eigene Spiel anwenden (1,6 Mio. Aufrufe, das meistgesehene Video).
7. **Von den Großen lernen:** Entwickler der 20 größten Spiele des Genres recherchieren, ihre Ratschläge als Checkliste.

### Spielgefühl und Design
8. **Die drei häufigsten Aktionen** des Spiels aufzeichnen und Animation, Timing, Ton und Effekt so lange verbessern, bis sie sich belohnend anfühlen (Vorbild Nintendo, Mario Kart: übertriebene Animation und Sound für kleine Momente).
9. **Sichtbare Bedienbarkeit (Affordances):** Interaktive Dinge so gestalten, dass man ohne Erklärung erkennt, was man benutzen kann.
10. **Tutorial als NPC**, der mitläuft, auf das Verhalten reagiert und beim Spielen erklärt. Kurz, damit Kinder nicht lesen müssen.
11. **Farbe lenkt den Blick** (Vorbild Pixar): in Karte, UI und Effekten gezielt einsetzen.
12. **Lebendige Karte:** Umgebungsanimation, Geräusche, Partikel und kleine Details, die auf Spieler reagieren, ohne die Leistung zu drücken.
13. **Musik für Stimmung** (Vorbild GTA): festlegen, wo und wann welches Stück läuft.
14. **Zwei Freunde simulieren:** Haben sie zusammen Spaß oder spielen sie nur nebeneinander? Mechaniken für Zusammenarbeit, Wettstreit und lustige Momente einbauen.
15. **Spielzeit-Belohnung:** ein exklusiver Gegenstand nach 10 Minuten, mit sichtbarem Countdown. Hält Spieler länger.

### Karte und Modelle
16. **Karten-Ablauf:** Interview zu Thema und Stimmung, Moodboard, Konzeptbild je Gebiet, Grundriss von oben, spielbarer Graubau, Asset-Liste, dann modellieren, texturieren, beleuchten. Am Ende prüft ein Kritiker gegen die ursprüngliche Idee.
17. **3D-Modelle:** Referenzbild (vorn, Seite, oben, schräg), zuerst ein „Tonmodell“ ohne Farbe, Kritiker vergleichen die Silhouette in jeder Ansicht, erst danach Textur, Material, Licht.
18. **Animation:** echtes Filmmaterial der Bewegung studieren, Schlüsselbilder und Timing herausarbeiten, dann in Blender bauen. Inverse Kinematik und Nachschwingen (Sekundärbewegung) für natürliche Figuren.

### Leistung
19. **Bremsende Modelle finden:** Kollisionen vereinfachen, unnötige Schatten aus, ferne Objekte gröber, nie getrennt bewegte Teile zusammenfassen, vorher und nachher messen.
20. **Object Pooling** für kurzlebige Objekte wie Partikel und Effekte.

### Vermarktung
21. **Thumbnail:** ein gutes Thumbnail eines beliebten Spiels im Genre als Vorlage nehmen, Aufbau und Licht behalten, Figuren und Objekte durch die eigenen ersetzen. (Für uns nur als Aufbau-Vorlage, kein fremdes Bild kopieren.)

Nicht gefunden: Aussagen zu Einnahmen, Werbung oder Startstrategie. Ein Video ließ sich nicht lesen.
