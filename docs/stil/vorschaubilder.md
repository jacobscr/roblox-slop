# Vorschaubilder der Orte (Sternkarte und Flugvorhang)

Stand 02.01.2027. Ein Bild je Ort, 1024 × 576, in `docs/bilder/orte/<ort>.jpg`. **Nur nachgestellt geprüft** (Kartenlayout als Webseite, Einheitstests ohne Studio), noch nicht in Studio gelaufen.

| Ort | Woher | Was das Bild trägt |
|---|---|---|
| Bubble Meadow | echtes Spielbild (`abschluss-wasserfaelle.jpg`, Ausschnitt) | Fälle, Lift, Kronenbäume, Wolkenmeer |
| Pink Dunes | `postcards.py` | Kamm der Großen Düne in S-Form, Basaltsäulen mit den Rose Spires, Oase |
| Crystal Hollow | `postcards.py` | Pulse Spire mit Lichtadern, dunkler Schiefer, ein warmes Lager |
| Frost Lake | `postcards.py` | Bogen des Fallen Comet, Eis mit Rissen, Ember Harbor als einziges warmes Licht |

Sobald ein Ort gebaut ist, ersetzt ein echtes Spielbild das gerechnete: ohne HUD, flache Sonne, großes Wahrzeichen in der rechten Hälfte.

## Neu rechnen
`pip install bpy` (gleiche Python-Version), dann `python tools/model/postcards.py ORDNER pompom_dunes 768 16` als Entwurf (etwa 30 s), `1280 80` als Endfassung (2 bis 6 Minuten), danach auf 1024 × 576 verkleinern. Studio wird nicht gebraucht.
Helfer in `tools/model/postcard_kit.py`: Gelände als Fächer, Tafelberg, Säulen, Kristalle, Tanne, Haus, Himmel mit Wolken, Sternen und Ringplanet, Dunst in jedem Material.

## Was gut wurde
- Ein Riese, eine Linie, die zu ihm führt, ein kleines warmes Licht oder Haus als Maßstab. Vorn dunkel, Mitte klar, hinten blass.
- Linkes Drittel ruhig halten: dort stehen Name, Zustand und Knopf. Oben und unten schneidet die Karte etwa 10 % ab.
- Sonne von der Seite und etwas von hinten: Der Dünenkamm trennt dann Licht und Schatten.
- Große Kristalle matt und dunkel, nur Adern und Spitzen leuchten. Lampen nicht im Wasser spiegeln lassen (`visible_glossy = False`), sonst liegt dort ein weißer Ball.
- Erst alle Bilder klein nebeneinander in der Karte ansehen, dann groß rechnen.

## Einbau
1. Mergen, dann `python tools/upload_paints.py places docs/bilder/orte` (vier Bilder, trägt die IDs in `PaintIds.places` ein). Ohne IDs zeigt die Karte nur Farbverläufe. IDs in `docs/assets.md` nachtragen, Zähler erhöhen.
2. `python tools/sync.py`. In Studio `StarPals/UI/PlanetArt` löschen (ersetzt durch `PlaceArt`, `sync.py` löscht nicht selbst).
3. **Ort freischalten:** in `Config/Sites` die Zeile `open = false` löschen. Abgefragt über `Logic/SiteAccess` von Server (Reise, Tor im All, Autopilot) und Client (Karte, Schilder im Flug).
   Wer beim Beitritt an einem gesperrten Ort gespeichert ist, startet auf Bubble Meadow.
4. **Was ein Ort vom Schiff verlangt:** Texte in `Config/Sites` (`ship`), Regel in `Logic/ShipFit`. Die Karte zeigt nur die Antwort von `ShipFit.check`, keine Preise.

## Testliste in Studio
- Karte am PC und in der Handy-Ansicht: vier Bilder scharf, Wörter lesbar, nichts abgeschnitten, Häkchen am eigenen Ort.
- Gesperrte Orte: „Opens soon“, kein Knopf. `server_plan.py 4` (5.1b) und `flight_test.py` mit `flight_x` (X7b).
- Im All in das Tor eines gesperrten Orts fliegen: Hinweis „… opens soon!“, kein Ortswechsel, kein Festhängen.
- Flugvorhang zeigt das Bild des Ziels und blendet sauber aus (Heimflug von der Station).
- Die Testhelfer öffnen alle Orte (`SP_AllSitesOpen`, wirkt nur in Studio), damit die alten Reisetests weiterlaufen. `menu_input.py` fliegt deshalb weiter nach Pink Dunes, braucht dafür aber ein passendes Schiff.
