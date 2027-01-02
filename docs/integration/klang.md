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
