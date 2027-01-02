# Fangsystem (Fassung 2, 02.01.2027)

Jacobs Vorgabe: Grundsatz bleibt. Einfache Aliens bleiben einfach, andere müssen schwer sein, ein Fang darf misslingen, bessere Lampen müssen sich lohnen,
mit schlechten lockt man länger. Ein Linksklick allein darf nichts auslösen. Seltenheiten stehen nirgends, nur die Aliens, unbekannte als Fragezeichen.

## Ablauf
1. **Werfen.** Halten, dann loslassen (Maus und R2). Kreis und Bogen zeigen, wo das Leckerli landet, Gold heißt bereit (0,3 s). Kurzer Klick, Q, Menü oder Fensterwechsel: kein Wurf.
   Leertaste wirft nie. Der große Knopf am Handy wirft sofort. Mit „Antippen statt Halten“: ein Klick zielt, der zweite wirft.
2. **Anlocken** (`Logic/LureSim`). Das Alien kommt in Schritten durch die Deckung, mit jedem Rascheln einen. Ein Tipp kurz nach dem Rascheln („Now!“) bringt es einen Schritt weiter.
   Ein Tipp zur falschen Zeit lässt es das nächste Rascheln aussetzen. Nur warten klappt immer, dauert aber.
3. **Strahl** (`Logic/CatchSim`).
   - Neugierig: Halten füllt. Wer nicht leuchtet, verliert nach 0,5 s langsam Vertrauen.
   - Warnung „!“ (jedes Mal verschieden lang): Loslassen gibt +3 („Well timed!“).
   - Schüchtern: Weiterleuchten erschreckt, kostet Vertrauen und einen der Punkte auf der Anzeige. Sind alle weg oder ist die Zeit um, läuft es davon.
4. **Zweite Chance.** Was sich nicht leicht fangen lässt (ab `secondChance.fromOrder`), versteckt sich nach der Flucht 10 Minuten im selben Fanggrund. Der nächste Wurf dort bringt genau dieses Tier.
   So kann man erst eine bessere Lampe holen. Abbrechen kostet keinen Versuch, die Zeit beginnt nie neu.

## Lampen
Jede Stufe passt zu einer Gruppe (`Rarities.catch.need`). Je fehlender Stufe: 12 % langsamer, Warnung 10 % kürzer, ein Schritt mehr beim Locken.

| Stufe | Lampe | Neu kann sie (die alten Eigenheiten bleiben) |
|---|---|---|
| 1 | Hand Lamp | Vertrauen beginnt höher |
| 2 | Shutter Lamp | lässt einmal je Fang selbst rechtzeitig los |
| 3 | Ring Lamp | Vertrauen sinkt nicht, wenn man nicht leuchtet |
| 4 | Tri-Arm Lamp | jedes gute Loslassen macht den Strahl 10 % stärker, bis dreimal |
| 5 | Heliograph | zwei Schritte je Rascheln |

Der Scanner verkürzt den Abstand zwischen zwei Raschlern. Der Kiosk nennt die **Aliens**, für die eine Lampe gemacht ist, nie eine Stufe.

## Wesen (`Config/Tempers`)
calm, jumpy (kurze Phasen), dreamy (vergisst schnell), stubborn (wird mit der Zeit nervöser), playful (schaut kurz heraus, ohne es zu meinen: Loslassen!). Steht beim Auftauchen und im Buch.
Neue Art: dort eintragen, sonst ist sie calm. Gewöhnliche nicht erschweren.

## Ziele und Messung
Prüfung: `lune run tools/catch_balance.luau write`, dann `python3 tools/pacing_sim.py --runs 200`, dann die Tests. Die Spieler darin sind **angenommen**, niemand wurde gemessen.

Erfolg eines geübten Spielers je Lampe 0 bis 5 in Prozent:

| intern | 0 | 1 | 2 | 3 | 4 | 5 |
|---|---|---|---|---|---|---|
| common, uncommon | 100 | 100 | 100 | 100 | 100 | 100 |
| rare | 96 | 99 | 100 | 100 | 100 | 100 |
| epic | 3 | 37 | 95 | 98 | 100 | 99 |
| legendary | 0 | 0 | 25 | 80 | 96 | 98 |
| mythic | 0 | 0 | 0 | 6 | 63 | 97 |

- Nur festhalten: common und uncommon 100 %, epic mit Lampe 2 schon 0 %.
- Anlocken, nur warten: common 4,5 s (Lampe 0) bis 1,4 s (alles voll), legendary 18 s bis 3,5 s. Mit Tippen etwa ein Drittel schneller.
- Durchgang: erste Lampe 3:11, Pink Dunes rund 17 min, Crystal Hollow rund 1 h, Frost Lake rund 2 h, alles voll rund 13 h (noch mit den alten Raketenpreisen).
- Gewöhnliches bringt mit der ersten Lampe keinen Frust, deshalb zuerst `need`, `nerves` und `warning` drehen, nicht `fill`. Nie eine Zahl allein ändern.

## Aufbau
`Shared/Logic/LureSim`, `CatchSim`, `Stats.lampGap` (rein, fester Takt) → `CatchService` rechnet Tipps und Strahl nach und entscheidet → `CatchController` meldet `drawn`, `lured`, `beamed` →
`AimPresenter` (Zielkreis), `AlienPresenter` (Tier), `CatchView` (was es bedeutet) → `CatchHud`, `CatchButton`. Zahlen: `Config/Rarities`, `Gear`, `Tempers`, `Economy.catch/lure/lampGap/secondChance`.

## Seltenheiten
Intern bleiben sie (Chancen, Wert, Schwierigkeit, Farbe des Leuchtens, Klang, Strahlenkranz). **Kein Wort, kein Symbol, keine Prozentzahl im Spiel.** `Kit.rarityChip` und `Kit.rarityMark` gibt es nicht mehr.
Fenster „Aliens“, Fanggrund-Anzeige und Buch zeigen, wer hier lebt, unbekannte als „?“, dazu „Here now“ oder warum nicht.
