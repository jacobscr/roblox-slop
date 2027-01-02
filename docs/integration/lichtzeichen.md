# Lichtzeichen, Notizen und Zeichensteine

Jacob hat am 02.01.2027 „Ja, Lichtzeichen zuerst“ gewählt. Idee und Regeln: `docs/WEITERSPIELEN.md`. Seit Version 458 mit Steinen im Spiel. Branch `claude/project-thread-bhekwq`.

## Was es tut
- **Zeichen:** `Config/LightSigns.codes`, eins je Art (62), auch gedreht und gespiegelt verschieden. Übersicht: `/mnt/project-files/star-pals/lichtzeichen.png`. Gezeichnet von `UI/SignView`: im Buch (unbekannt = dunkel) und auf der großen Karte bei einer neuen Art.
- **Fünf Notizen je Art:** gefangen, groß, Färbung, Lieblingszeit (`mo`), fehlerfrei (`pf`). Lieblingszeiten in `LightSigns.moments`. Alte Speicherstände behalten ihre Sterne, die zwei neuen sind leer.
- **Zeichensteine** (`SignStoneService`): Der Server misst 14 Studs und prüft das Buch. Stein 1 und 2 markieren ein Versteck auf Karte und im Buch (Belohnung gibt es weiter erst beim Hingehen). Stein 3 ruft Solmellow: Der nächste Wurf im Geröll bringt es sicher, bis es einmal gefangen ist.

## Was der Weltbau setzt
Drei Parts mit Tag `SignStone` und Attribut `StoneId`. Die Vorderseite (−Z) zeigt die Zeichen: hoch = untereinander, breit = nebeneinander. Der Part kann die unsichtbare Schriftfläche knapp vor einem modellierten Stein sein.

| StoneId | Arten | Platz |
|---|---|---|
| `meadow_1` | Tuftle, Blibbo, Wadlo | am Weg, vom Start aus zu sehen |
| `meadow_2` | Blumsy, Lillop, Hummbo | zwischen Feldern und See |
| `meadow_3` | Glubbin, Noctulip, Pearlo | am Aufstieg zum Geröll |

Nicht in Höhlen, nicht auf dem Weg. **Steht seit Version 458:** `python tools/sign_stones.py` setzt den Stein `sign_stone` mit unsichtbarer Schriftfläche (1,75 × 5,25) vor drei Schalen. Plätze (x, z, Drehung): `meadow_1` 27, 17, 150 an der Gabelung zum See neben der Lampe; `meadow_2` 157, 137, 98 in der Gabel zwischen Feldern und Seestraße; `meadow_3` 201, 169, 12 am Aufstieg zum Drill Scree.

## Einbau
1. Mergen, `sync.py`, `sync.py --test` (`LightSigns.spec`).
2. Fürs Erste drei graue Parts 3 × 7 × 1 setzen und spielen: Stein mit und ohne die Arten, Meldung, Versteck auf der Karte, Solmellow im Geröll, Flucht und neuer Wurf, neu beitreten.
3. Ansehen: Buch bei 844×390 (eine Zeile mehr rechts, läuft sie über?), fünf Sterne auf der Karte, Zeichen in der Ecke des Bildes, Karte bei neuer Art.
