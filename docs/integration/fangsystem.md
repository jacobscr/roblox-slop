# Fangsystem: Einbau und Test

Branch `claude/project-thread-zgphvd` mergen, `python tools/sync.py`. Kein Upload, keine neue Welt, kein neues Remote (`Catch.Finish` und `Catch.Quick` haben ein optionales Feld mehr, `Net.luau`).
Profile bleiben gültig. Erklärung: `docs/FANGSYSTEM.md`.

**Im Place von Hand:** Schilder oder ProximityPrompts mit dem Text „Chances“ in „Aliens“ ändern (im Code heißt der Knopf schon so). Texte mit Seltenheiten auf Schildern entfernen.

## Test im Spiel
1. **Fehlklick:** in der Wiese zehnmal schnell klicken: kein Wurf, der Hinweis unten zuckt. Halten: Kreis und Bogen, nach 0,3 s Gold, loslassen wirft. Q, Menü öffnen, Alt-Tab beim Halten: kein Wurf. Leertaste springt.
2. Kreis liegt auf dem Boden, auch am Hang, im Wasser und im hohen Gras sichtbar. Der Bogen kommt aus der Hand.
3. **Anlocken:** Rascheln kommt sichtbar näher, „Now!“ passt zum Rascheln, Tipp bringt es näher, falscher Tipp „Too early!“. Nur warten klappt auch.
4. **Leicht:** `tuftle` mit Lampe 0, nur festhalten: klappt immer.
5. **Schwer:** `forceNext` mit `noctulip` (Lampe 0), nur festhalten: zwei Schrecken, läuft davon, Meldung nennt die Shutter Lamp. Lampe 2 geben, dort neu werfen: dasselbe Tier („It is still here!“), mit gutem Loslassen fangen.
6. Lampe 2: einmal zu lange halten, Strahl geht von selbst aus („Shutter saved you!“) und kommt beim nächsten neugierigen Blick wieder.
7. Art mit Wesen `playful` (`glubbin`): schaut in der schüchternen Zeit kurz heraus, Anzeige sagt „Only peeking“.
8. **Handy-Ansicht:** Knopf wirft sofort, wird beim Rascheln golden „Now!“. Panel: Punkte für Schrecken überdecken das Wort nicht.
9. Kiosk, Zeile der Lampe: drei Zeilen passen in die Karte, Namen und „???“ statt Stufen, auch auf dem Handy.
10. Fenster „Aliens“, Fanggrund-Anzeige, Buch, Rucksack (nur noch zwei Sortierungen), Verkauf, Enthüllung, Ansage, Gast-Banner: nirgends Common bis Mythic, kein Symbol, keine Prozente.
11. Schnellfang, Auto-Fang, Fang im Weltraum, zweiter Spieler sieht den Fang.
12. Ausgabe ohne Fehler und Warnungen.

**Schon geprüft (ohne Studio):** alle 22 Einheitstests; `test_ground_service_lune` (Server mit Tipps, Flucht, zweiter Chance); `test_catch_client_lune` (ganze Fänge mit dem echten `CatchController` und `CatchView`).
**Nicht geprüft:** alles, was man sieht (`AimPresenter`, `AlienPresenter`, `CatchHud`, Kiosk, Fenster), und ob es sich gut anfühlt. Dafür sind die Zahlen in `Rarities` da.
