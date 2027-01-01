# Fanggründe: Einbau und Test am Gerät

Stand 01.01.2027. Grundlage: `docs/KONZEPT.md`, Abschnitt 14. Branch `claude/project-thread-zb7q5r`.
**Nachtrag 01.01.2027, abends:** Laut Kopf eingebaut und im Playtest gelaufen (Version 310, 39 Fanggründe, in allen gefangen, zwei Spieler 20 von 20).
Der aktuelle Stand und was noch nicht geprüft ist, steht in `docs/STAND.md`. Der Text unten ist die Anleitung von vor dem Einbau; Abschnitt 6 (offen) gilt weiter,
soweit `docs/STAND.md` nichts anderes sagt.

## 1. Was der Code schon kann
- Der Client schickt `Catch.Begin("ground", { x, z })`, also nur die Blickrichtung. Der Server sucht selbst den Fanggrund (Reichweite 30 Studs) und
  antwortet mit `spot` (Lebensraum), `ground`, `point`, `trace`, `fresh`. Kein Fanggrund: Fehler `noGround`.
- Die 6 alten Stellen bleiben, auch für das mythische Alien. Wer in einer alten Stelle steht, fängt dort, auch wenn sie in einem Fanggrund liegt.
- Alle Zahlen stehen in `src/shared/Config/Grounds.luau`, die Arten je Lebensraum bei der Art in `Config/Aliens.luau` (`habitats`).
- **Ohne Ordner mit dem Tag `CatchGround` ändert sich am Fangen nichts.** Der Code kann also vor den Flächen ins Place.

## 2. Flächen markieren
Je Fanggrund **ein Folder** irgendwo unter `Workspace.World.pompom_meadow`, am besten unter `Grounds`. Folder werden nicht gestreamt, der Client kennt sie sofort.

| Was | Wert |
|---|---|
| Tag | `CatchGround` |
| `GroundId` (Text) | eindeutig, zum Beispiel `wet_hollow` |
| `HabitatId` (Text) | `meadow`, `fields`, `forest`, `canopy`, `lake`, `brook`, `scree` oder `cave` |
| `Title` (Text) | Name für den Spieler, englisch |
| `Outline` (Text) | `x,z;x,z;…` in Weltkoordinaten, Vieleck, darf Buchten haben, darf sich nicht selbst kreuzen |
| `MinY`, `MaxY` (Zahl) | tiefster und höchster Punkt der Oberfläche |
| `Priority` (Zahl) | nur bei verschachtelten Flächen, sonst weglassen (0) |

Aus der Tabelle von `tools/grounds.py` (Datei `world/MeadowGrounds.luau`, gibt es noch nicht) wird beim Bauen je Zeile:

```lua
local CollectionService = game:GetService("CollectionService")
local folder = Instance.new("Folder")
folder.Name = "Grounds"
for _, one in Grounds do -- { id, title, habitat, outline = "x,z;x,z", low, high, priority? }
	local marker = Instance.new("Folder")
	marker.Name = one.id
	marker:SetAttribute("GroundId", one.id)
	marker:SetAttribute("HabitatId", one.habitat)
	marker:SetAttribute("Title", one.title)
	marker:SetAttribute("Outline", one.outline)
	marker:SetAttribute("MinY", one.low)
	marker:SetAttribute("MaxY", one.high)
	marker:SetAttribute("Priority", one.priority)
	CollectionService:AddTag(marker, "CatchGround")
	marker.Parent = folder
end
folder.Parent = site -- zuletzt, damit niemand halbe Ordner liest
```

Darauf kommt es an:
- **Wasser:** `MaxY` muss mindestens auf dem **Wasserspiegel** liegen, nicht auf dem Grund. `tools/grounds.py` misst bei `lake_west` und `lake_north` bisher den Seegrund
  (`land.h`). Sonst taucht das Tier am Seeboden auf. Das Gleiche bei Bach und Teich prüfen.
- **Höhlen:** Über `MaxY` müssen 3 Studs frei sein. Von dort geht der Strahl nach unten, sonst trifft er die Decke.
- **See und Buchten:** Der ganze See bekommt `Priority` 0, Reed Bay und Lily Bay 1. Bei gleicher Priorität gewinnt die kleinere Fläche.
- **Stege, Brücken, Landeplattform** aus dem Umriss aussparen. Der Code kennt sie nicht. Vom Steg aus ins Wasser zu locken geht trotzdem.
- **Sichtbarer Bewuchs** ist nicht Teil dieses Branches. Er muss aus derselben Tabelle entstehen, sonst passen Aussehen und Regel nicht zusammen.

## 3. Reihenfolge
1. Branch mergen. `list_roblox_studios`, PlaceId 87060657048024 prüfen.
2. `python tools/sync.py --test`. Alle Specs grün.
3. Noch **ohne** Flächen: `python tools/server_plan.py`. Muss so gut sein wie vorher. Das prüft die alten Stellen und ob das LihFolk-Net den neuen,
   freiwilligen zweiten Wert von `Catch.Begin` verträgt (er fehlt dort ganz).
4. Flächen bauen (Abschnitt 2).
5. `python tools/sync.py --run tools/check_grounds.luau`. Letzte Zeile muss `GROUNDS OK` sein. Jede Zeile `PROBLEM` beheben, `note` ansehen.
   Gemessen werden Zahl, Anteil am begehbaren Land, Wasser getrennt, Abstand von den Wegen, Lage auf Wegen, Gebäuden und Landefeldern, falsche Attribute.
   Der Anteil kann um ein bis zwei Punkte von `tools/grounds.py` abweichen (Raster 4 statt 2 Studs). Höhlen und Flächen unter einem Felsdach stehen mit 0 da.
6. Playtests (Abschnitt 4), dann von Hand (Abschnitt 5), dann erst `save_place`.

## 4. Playtests mit Skript
`tools/playtest/grounds.luau` ist neu und **noch nie gelaufen**. Fällt etwas durch, zuerst das Skript selbst verdächtigen.

```
python tools/server_plan.py grounds:begin1 grounds:begin2 grounds:begin3 grounds:catch1 grounds:catch2 grounds:catch3 grounds:catch4 grounds:rules grounds:traces grounds:fresh grounds:client
```

| Runde | Prüft |
|---|---|
| `begin1` bis `begin3` | G1 in jedem Fanggrund aus der Mitte locken, G2 vom Rand hinein. `SKIP` heißt: von Hand ansehen |
| `catch1` bis `catch4` | G3 in jedem Fanggrund ein ganzer Fang, die Art gehört zum Lebensraum |
| `rules` | G4 falsche Anfragen, kahler Boden fängt nichts, alte Stelle geht noch |
| `traces` | G5 Zahl und Lage der Spuren, G6 drei Fänge, dann ist die Spur weg |
| `fresh` | G7 drei Fänge „Fresh ground“, der vierte nicht |
| `client` | G8 Knopf, Chancen, ein ganzer Fang mit dem echten Client |

Braucht `begin` zu lange (Grenze 290 s je Lauf), die Liste in der Runde aufteilen wie bei `catch1` bis `catch4`.
Befehle für eigene Versuche: `debug("trace")` setzt eine Spur in den nächsten Fanggrund, `debug("grounds")` zeigt, was der Server gelesen hat.

## 5. Von Hand ansehen
Bei 844×390 (Finger), am PC und mit Gamepad:
- [ ] **Knopf** außerhalb grau mit Pfeil, Name und Entfernung. Der Pfeil zeigt wirklich dorthin, auch nach dem Drehen der Kamera. Nahe am Fanggrund wird er aktiv.
- [ ] **Leertaste** im Fanggrund springt und lockt nicht. Springen klemmt danach nicht. Gamepad: Springen und Locken getrennt.
- [ ] **Leckerli und Tier** landen in der Deckung, nie auf dem Weg, nicht in Felsen, Baum oder Decke, im Wasser an der Oberfläche.
- [ ] **Während des Fangs** die Kamera drehen: Das Tier bleibt an seinem Platz. Weggehen (ab 38 Studs) bricht ab.
- [ ] **Brücke, Steg und Boot:** vom Steg in den See, von der Brücke in den Bach. Im fliegenden Schiff geht nichts.
- [ ] **Höhle** unter Summit Ring und Titan Ferns: unten Höhlenarten, oben Waldarten.
- [ ] **Spuren** sind ohne Hinweis zu finden, aber nicht aufdringlich. Je Lebensraum ansehen, bei Tag und Nacht, nah und aus 100 Studs.
- [ ] **Anzeige beim Betreten** (etwa 7 s): Name, Lebensraum, Bilder oder „???“. Überlappt sie am Handy etwas? Nervt sie, wenn man an einem Rand entlangläuft?
- [ ] **Scanner:** Stufe 0 ohne Prozent, ab Stufe 1 Prozent, ab Stufe 2 Richtung zur nächsten Spur. An alten Stellen Prozent wie bisher.
- [ ] **Auto-Fang** läuft nur, wenn man im Fanggrund stehen bleibt, nicht im Vorbeigehen.
- [ ] **Buch:** je Lebensraum eine Seite. Ganze Seite gibt Stempel und Belohnung. Das Buch hat jetzt 14 Abschnitte: Öffnen und Scrollen am Handy messen.
- [ ] **Neuer Spieler:** Das Tutorial führt weiter zu den Springy Flowers. Lockt er schon vorher in einem Fanggrund, geht es trotzdem weiter.
- [ ] **Zwei Spieler:** Beide sehen dieselbe Spur, drei Fänge zählen zusammen.
- [ ] **Leistung** mit Bewuchs und Spuren neu messen.

## 6. Offen oder anders als im Konzept
- **Arten:** Es gibt nur 10 je Ort. Damit 8 Lebensräume je 4 oder mehr haben, leben Gewöhnliche und Ungewöhnliche in mehr als drei. Hohes Gras und Baumkronen
  haben dieselben Arten mit anderen Anteilen.
- **Nachbarn** füllen nur einen Teil ihrer Stufe, der Rest fällt eine Stufe tiefer. Fehlen die hohen Stufen ganz, fallen sie auf die nächste vorhandene:
  In Blossom Fields ist Selten deshalb 15 % statt 10 %.
- **Solmellow** gibt es in Fanggründen nur im High Scree an einer Spur, das mythische Alien nirgends.
- **Belohnungen** der Buchseiten (50, Geröll 100) sind Startwerte. `tools/pacing_sim.py` ist für Fanggründe nicht neu gerechnet.
- **Aufgaben der Bewohner**, die eine bestimmte alte Stelle verlangen, zählen Fänge im Fanggrund nicht.
- **Andere Spieler** sieht man im Fanggrund nicht fangen. `RemoteCatchController` zeigt das nur an festen Stellen.
- **Nur Bubble Meadow.** Andere Orte laufen wie bisher, Weltraum auch.

## 7. Chancen ohne Glück (aus `Luck.odds` gerechnet, in Prozent)
| Lebensraum | Gewöhnlich | Ungewöhnlich | Selten | Episch | Heimat von |
|---|---|---|---|---|---|
| Tall Grass | 76 | 24 | – | nachts 2 | Tuftle |
| Blossom Fields | 60 | 25 | 15 | – | Blumsy, Hummbo |
| Forest Floor | 84 | 16 | – | nachts 5 | Noctulip |
| Under the Treetops | 84 | 16 | – | nachts 2 | Blibbo |
| Lake and Reeds | 60 | 38 | – | 2 | Wadlo, Lillop |
| Brook and Falls | 70 | 15 | 15 | – | Glubbin |
| High Scree | 84 | 16 | – | – | Solmellow (legendär, nur an einer Spur) |
| Caves | 81 | 14 | – | 5 | Pearlo |
