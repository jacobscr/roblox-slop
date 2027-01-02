# Roboter statt frei laufender Tiere

Stand 01.01.2027. Grundlage: `docs/KONZEPT.md`, Abschnitt 12, „Leben ohne frei laufende Fangtiere“.
Geprüft ohne Studio: Syntax, Specs und ein Probelauf der Controller mit nachgebauten Diensten. **Im Spiel noch nicht gelaufen.**

## Schalter: `shared/Config/Life`
| Schalter | aus bedeutet |
|---|---|
| `wildAliens = false` | `WildlifeController` startet nicht, `MeadowLife` und `MeadowStir` bauen keine `WildZone` |
| `alienScenes = false` | `SceneController` startet nicht (in jeder Szene sind Tiere) |

Der Code bleibt. Nach dem Umschalten: Sync und Ort neu bauen. Tiere gibt es weiter beim Fangen, als Begleiter, im Buch und als Sichtung (`SightingZone`, ein einzelnes Tier).
Bahn, Boote, Ballons und Karren fahren ohne Tiere. Aus dem Besucherschiff steigt je Landung ein Roboter.

## Aussehen: `shared/Config/Robots`
`Robots.look(kind, paint, wear, size?)`: Bauart, Nummer der Lackierung, Abnutzung 0 bis 1, Anteil der üblichen Höhe.
8 Bauarten, je 3 Lackierungen. Gefärbt wird nur das Netz `paint`, `wear` mischt Graubraun dazu, `light` färbt die Linse.

## Vertrag der Modelle
- Netze im Lager: `bot_<kind>_<piece>` mit `metal`, `paint`, `metal_head`, `glow_head` und `leg_l` + `leg_r` oder `wheel` oder nichts (Ketten).
  Gemeinsamer Ursprung zwischen den Füßen über `PivotOffset`, Front −Z.
- Punkte: `world/anchors/robots.json`, `anchors` mit `head_axis`, `hip_l`, `hip_r`, `axle`, `hand`, `top`, dazu `spray` (Gärtner) und `torch` (Mechaniker).
- `world/pompom_meadow.luau`, Funktion `robots`, macht daraus `StarPals.Assets.Bots.<kind>` mit `Height` (= Höhe von `top`), `HeadAxis`, `HipL`, `HipR`, `Axle`, `Hand`, `Top`, `Tool`.
  Fehlt eine Bauart, steht eine Warnung in der Konsole.
- `client/Util/BotModel`: `build`, `step`, `pose`, `draw`, `setTool`. Dasselbe Modell steht im Gesprächsfenster (`UI/Portrait.showRobot`). Fehlt die Bauart, kommt das alte `Assets.Bot`, sonst kein Körper (Auftrag und Hinweis gehen trotzdem).
- Gang: Der Fuß am Boden steht still, solange der Körper darüber geht. Räder drehen nach dem gefahrenen Weg. Am Hang kippen Rad und Ketten, Beine gleichen aus.

## Wer arbeitet wo (Bubble Meadow, 16 Roboter)
Die Ids stehen in Spielständen und bleiben. Nur die Namen sind neu.

| Name (Id) | Bauart | Aufgabe | Ort oder Weg |
|---|---|---|---|
| Trellis (`sprinkles`) | gardener | gießt die Versuchsbeete | vor `trial_beds` (28, 67) |
| Tally (`dot`) | trader | führt den Stand | Markt, Stand mit Holztheke (47, 108) |
| Sluice (`captain_gill`) | warden | misst den Wasserstand | Seeufer (227, 14) |
| Pallet (`snorri`) | carrier | sucht eine verlorene Kiste | Hängebrücke im Großen Wald (−36, −226) |
| Vernier (`professor_cap`) | surveyor | vermisst den Hügel | Pilzberg, neben dem Fernrohr (−240, −30) |
| Sonar (`echo`) | warden | wacht an der Fangstelle | Blasengrotte (190, −204) |
| Dash (`dash`) | courier | Post für alle Viertel | ganze Runde gegen die Bahn, an allen 7 Halten vorbei, rund 270 s |
| Tare (`taffy`) | carrier | Fracht | Landefeld, PadBridge, Eingang des Markts, rund 85 s |
| Spanner (`dusty`) | mechanic | wartet Bahn und Winde | Werkstatt, West Bank Stop, Drachenwinde, nachts am Ladeplatz der Werkstatt |
| Datum (`zephy`) | surveyor | misst den Kamm | TerraceWay, CrestEast mit Aussichten, LoopWest, rund 165 s |
| Beacon (`wick`) | marshal | lotst Besucher | Rampe, Deck und Tafel am Landefeld, rund 55 s |
| 5 × PipBot | wie bisher | Verkauf | Kiosk und 4 Verkaufsstellen |

Dazu kommt zeitweise ein Besucher: Landefeld, Markt, Kiosk und zurück.

**Höchstens 4 im Blick:** gerechnet über alle Wege, 1 Stunde, 90 Studs weit, 90° breit, ohne Verdeckung: in 99,6 % der Fälle eingehalten, sonst 5, ganz selten 6.

**Raumstation:** Vector (`captain_wick`, marshal), Ledger (`marsha`, trader), Bolt (`bolt`, mechanic), Parallax (`nana_nebula`, surveyor).
Sie stehen nur in `Config/SpaceZones`. **Offen:** In `world/starsea.luau` fehlen die Teile mit dem Tag `Resident`, darum sieht man sie nicht. Crystal Hollow, Pink Dunes und Frost Lake haben noch niemanden.

## Pink Dunes: acht Roboter, jede Bauart einmal
Wege sucht und legt `tools/dunes4/life.py` auf dem echten Boden (Stufen, Wände, Dinge im Weg), am liebsten auf den Wegen. Nach jedem Umbau neu laufen lassen.

| Name (Id) | Bauart | Aufgabe | Weg |
|---|---|---|---|
| Margin (`margin`) | trader | führt den Handelsposten | Stand, Brunnen, Blick auf den Landeplatz |
| Siphon (`siphon`) | gardener | Brunnen und Oase | Brunnen, Westufer |
| Grommet (`grommet`) | mechanic | Segel, Seile, Staubfilter | unterer Drachenposten, Staubfilter |
| Gimbal (`gimbal`) | surveyor | misst den Wind | Windmast, Dünenkamm |
| Payload (`payload`) | carrier | Bretter | Bretterbude, Dünenweg hinunter |
| Caliper (`caliper`) | warden | Pegel | Canyonboden |
| Hopper (`hopper`) | courier | Salz | Salzpfannen, Steg |
| Flange (`flange`) | marshal | Bergung | Kran, Tür des Rumpfs, Salzstraße |

## Messen
`tools/liveliness.py`: Ein Punkt ist gut mit 8 bewegten Dingen aus 3 Arten in 70 Studs (Kleintiere, Partikel, Natur, Verkehr, Roboter) und einer Reaktion in 30 Studs.
Die Art steht am gezählten Teil im Attribut `Counts` (`fauna`, `nature`, `traffic`).
