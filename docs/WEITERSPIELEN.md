# Gründe zum Weiterspielen: Lichtzeichen

Stand 02.01.2027. **Jacob hat zugestimmt (Lichtzeichen zuerst).** Schritt 1 und die Regeln der Steine sind programmiert, ohne Studio geprüft: `docs/integration/lichtzeichen.md`. Fassung für Jacob mit Bild: https://claude.ai/artifact/MsSFuNaUpgnmGuXhU4wqdG
Anlass, Jacob (02.01.2027, 02:48): „überlegt jetzt Sachen, warum man das Spiel weiterspielen sollte. Also Fisch ist wirklich eine große Inspiration … Es soll halt nicht dann 1:1 bemerkbar sein“.

## Kern
Jede Art hat ein **Lichtzeichen**, gelernt beim ersten Fang. **Zeichensteine** (drei Zeichen je Stein, drei Steine je Ort) werden lesbar, wenn man die drei Arten kennt.
Stein 1 zeigt ein Versteck, Stein 2 schickt in andere Lebensräume, Stein 3 lässt das legendäre Tier des Orts einmal sicher auftauchen (fangen muss man es selbst).
Alle Steine eines Planeten führen zum mythischen Tier. Wissen öffnet die Welt, Geld kauft nur Ausrüstung und Zubehör.

## Regeln für alle, die daran bauen
- Seltenheit nie als Text. Unbekannte Art = „?“ plus Hinweis (Ort, Zeit), nie eine Stufe.
- Kein Preis für Orte. Kein Login-Bonus in Folge, nichts verfällt für immer, kein Glück gegen Robux, keine riesigen Glücks-Events.
- Ein Stein darf nur Arten verlangen, die an diesem Ort ohne bessere Ausrüstung eines späteren Orts fangbar sind. Ausnahme sind absichtliche Rückkehr-Steine.
- Steine an Wege und Aussichten, nicht in Höhlen (Höhlenwände sind gerade ein offenes Problem).
- Der Server prüft das Öffnen aus `profile.index`, der Client meldet nur „Stein berührt“.

## Was es schon gibt und erweitert wird
| Baustein | Heute | Dazu |
|---|---|---|
| Zeichen | `profile.index` weiß, was gefangen wurde | ein Zeichen je Art (Daten), Anzeige auf Karte und im Buch |
| Notizen | `Index.stars`: gefunden, groß, Färbung | zwei neue: zur Lieblingszeit, fehlerfrei (`IndexEntry` um freiwillige Felder erweitern) |
| Verstecke | `HiddenSpotService`, `profile.stamps` | Stein 1 weist den Weg |
| Treffen mit dem großen Tier | `SightingService` | persönliche Sichtung nach Stein 3 |
| Große Überfahrt | `SightingService`, Serveruhr wie `Conditions` | gemeinsames Hochhalten der Lampen |
| Expedition | `QuestService`, `Residents` | Wochenliste, Schritte über mehrere Orte |
| Kuppeln am Schiff | `CompanionService` | drei Plätze am Landefeld |

## Zahlen
`python3 tools/sign_pacing.py` (600 Läufe, ohne Nacht, Spuren, Lampenstufe), Bubble Meadow, Median gezielt / planlos:
Stein 1 (Tuftle, Blibbo, Wadlo) 8 / 14 Fänge, Stein 2 (Blumsy, Lillop, Hummbo) 16 / 52, Stein 3 (Glubbin, Noctulip, Pearlo) 48 / 122, alle zehn Arten 143 / 584.

## Reihenfolge
1 Zeichen und Notizen im Buch, 2 drei Steine auf der Wiese und Solmellow, 3 Test mit 5 bis 10 Spielern (8 von 10 öffnen Stein 1 in 10 Minuten), 4 Linsen und Zubehör, 5 Kuppeln und Überfahrt, 6 Expedition, 7 eigener Felsen im All.
