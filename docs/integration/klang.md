# Klang: Einbau und Test

## Teil 1: Flugton (Fehler „auf einmal gar kein Ton mehr“)
**Ursache:** Es gab nur den Startton (`travel.launch`, 6 Sekunden). Danach lief nichts mehr, weder Triebwerk noch Umgebung.
**Lösung:** Ein Triebwerk aus sechs Schichten läuft vom Abheben bis zum Aufsetzen. Werte: `Config/Sounds`, `Logic/FlightAudio`. Abspielen: `FlightSoundController`, nahtlose Schleifen: `Util/SoundLoop`.

**Einbau:** Branch mergen, `python tools/sync.py`. Kein neues Remote, kein Upload, keine Änderung am Server oder an der Welt. `Main.client` kennt den neuen Controller schon.

**Test im Spiel**
1. Abheben, drei Minuten über der Bubble Meadow fliegen, ohne etwas zu drücken: Ton bleibt, keine Lücke, kein Klicken.
2. Schub an und aus: lauter und heller, danach zurück. Lenken: kurze Düsenstöße.
3. Ins All: dumpfer, kein Wind. Zwei Minuten stillstehen: leises Brummen der Kabine bleibt.
4. Im All fangen, landen, aussteigen: Ton klingt aus, am Boden läuft nichts vom Flug weiter.
5. Einstellungen, „Sounds“ aus und an, auch mitten im Flug.
6. Ausgabe ohne Fehler, Asset-Ladefehler melden. Messwert im Client: `require(...FlightSoundController).getLevels()`, im Flug nie alles 0.

**Schon geprüft (ohne Studio):** `run_specs_lune.luau` alle 21 grün; `test_flight_sound_lune.luau` fährt den echten Controller 17 Minuten: keine Lücke, startet nach Abbruch von selbst neu, läuft auch bei 8 Bildern je Sekunde.
**Nicht geprüft:** alles in Studio, und ob es gut klingt.

## Teil 2: Klangkulisse und Musik
**Neu:** `SoundscapeController` und `MusicController` (stehen schon in `Main.client`), `Config/Soundscape`, `Logic/Soundscape`, `Logic/Playlist`. `AudioController`: `hasMusic()` ist jetzt wahr, damit erscheint die Zeile „Music“ in den Einstellungen; neu `musicBus()`.
**Einbau:** mergen, `python tools/sync.py`. Kein Server, kein Remote, kein Upload, keine Änderung an der Welt.

**Später für die Pink Dunes:** Zonen und Quellen stehen in `Config/Soundscape` (`dunes`) nach `Dunes3Plan` und Fassung 4. Nach der Reliefprüfung die Zahlen nachziehen, dann `isReady = false` löschen.
Vorher klingen dort nur Wind und Rufe. Surfen: `SoundscapeController.setMotion("sand", 0..1)` mit dem Tempo aufrufen, am Ende 0. Der Sandsturm gehört zu Teil 3.

**Test im Spiel** (Messwert: `require(...SoundscapeController).getLevels()` gibt Ort und Lautstärken)
1. Dorf bei Tag, dann Nacht: Vögel gehen, Grillen kommen.
2. Am Fluss entlang laufen: das Rauschen läuft mit. Zum großen Fall: wird lauter und kommt aus der richtigen Richtung, auch beim Drehen der Kamera.
3. Root Cellar, Spore Cave: Vögel weg, Hall da. Auf der Wiese genau darüber kein Hall.
4. Durch hohes Gras laufen: Rascheln, beim Stehen still.
5. Fangen und Fliegen: Umgebung wird leiser, danach wieder normal.
6. Weltraum: leises Rauschen, im Nebel und am Kometen anders.
7. Einstellungen: „Sounds“ aus schaltet alles außer Musik aus, „Music“ nur die Musik. Erstes Stück nach 20 bis 45 Sekunden (`MusicController.getState()`).
8. Ausgabe auf Ladefehler ansehen, Bilder je Sekunde mit und ohne (`RunService` im Mikroprofiler, Ziel unter 0,3 ms).

**Schon geprüft (ohne Studio):** Specs, `test_soundscape_lune.luau` (18 Punkte: kein Loch auf einem Weg über die ganze Wiese, nichts sammelt sich an).
**Nicht geprüft:** alles in Studio, Hall und Richtung, Leistung auf dem Handy, und ob es gut klingt. Glimmer hat nur das Bett, Zonen folgen mit dem Umbau.

## Teil 3: Gefahren
**Braucht** `claude/project-thread-8wsieh` (ab 45b8b2e, hier schon eingemergt), weil es auf `HazardController.changed` hört. Neu: `HazardSoundController`, `Logic/HazardAudio`, Cues `hazard.*`.

| Gefahr | Klang |
|---|---|
| Sturm | 30 s vorher ein Horn, 10 s vorher noch eins, dazwischen kommt ein dumpfes Rauschen näher. Sandsturm, Static Storm und Blizzard klingen verschieden. Unter einem Dach dumpf und halb so laut |
| Unter Wasser | dumpfes Gluckern, Luftblasen immer öfter, ab halber Luft ein Herzschlag, der schneller wird (Handy und Gamepad ruckeln mit) |
| Hitze, Kälte, schlechte Luft | derselbe Herzschlag ab halber Anzeige |
| Lava | Zischen, solange man brennt. Die Glut selbst klingt über `Config/Soundscape` |
| Schiff überlastet | Ächzen ab 5 %, Alarm ab 35 %, beides schneller bis zum Ende |

**Test im Spiel**
1. `debug("storm", 5)` in den Dünen: Horn, Anschwellen, Sturm, unter ein Dach und wieder hinaus. Umgebung wird leiser und kommt danach zurück.
2. 20 s tauchen, auftauchen: Herzschlag wird schneller und hört auf. In Lava treten.
3. Ohne Heat Shield zu den Dünen: Ächzen, dann Alarm. Nach der Umkehr wieder still.
4. Sterben und neu starten: danach läuft nichts weiter.

**Schon geprüft (ohne Studio):** Specs und `test_hazard_sound_lune.luau`. **Nicht geprüft:** alles in Studio, Vibration, Klang nach Gehör.
