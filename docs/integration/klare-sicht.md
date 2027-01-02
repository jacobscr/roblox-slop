# Einbau „Klare Sicht“ (Menüs, Anzeigen, Schilder)

Stand 02.01.2027. Ohne Studio geprüft: alle Seiten laufen in `tools/ui/preview.luau` (PC, Handy, Controller) ohne Fehler, Einheitstests grün. **Kein Spieltest, kein Studio.**

1. `sync.py` (neu: `UI/Parts`, `UI/DayArc`, `Util/WorldText`, `Config/LineIcons`).
2. `python tools/upload_paints.py lines tools/ui/lines.png`: **ein** neues Bild, privat. Id mit Zähler in `docs/assets.md`, dann noch einmal `sync.py`. Vorher stehen noch die alten gemalten Symbole da.
3. Schilder neu bauen: `world/Kit.luau` und `world/Field.luau` haben sich geändert (Schrift, Symbole, Zeichen über den Fangstellen, „ALIENS“ statt „ODDS %“). Alle Stellen und Schilder neu setzen. Das Gelände bleibt.
4. Spieltest und Bilder: `tools/shots.py` (PC und `iphone_14`), `tools/menu_input.py` (Pfad der Karten im Buch heißt jetzt `Foot/Species/Alien`), dazu einmal Fangen von Anfang bis Ende.

Besonders ansehen, hier nicht prüfbar:
- Lesbarkeit der Schrift oben rechts vor hellen Wolken, im Schnee und im Sandsturm. Zu schwach: Schatten in `Hud.startEdges` oder Umriss in `Kit.text` stärker.
- Breite der Wörter auf den Schildern mit Josefin Sans (`Kit.sign` verkleinert, wenn es nicht passt) und die Höhe der Buchstaben in der Mitte der Bretter.
- Echte 3D-Tiere im Buch und in der Tasche (in der Vorschau nur Bilder), Anzeigen im Flug (`FlightHud`, `SpaceHud`), Gespräche mit Bewohnern, Controller-Auswahl.
- Lichtzeichen (`SignView`) stehen im Buch unten rechts am Tier und auf der Karte einer neuen Art. Die fünf Notizen sind fünf Zeilen mit Haken; am Handy nur die offenen.
