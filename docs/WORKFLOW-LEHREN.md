# Lehren aus der Arbeit

Fehler im Ablauf, damit sie nicht wieder passieren. Neueste oben.

## 31.12.2026, Etappe 1
- **`execute_luau` hat eigene Modul-Kopien.** Im Playtest nie `NetPort` oder `DataPort` damit laden, das legt Remotes doppelt an.
  Besser ein kurzes Probe-Skript einspielen und danach wieder entfernen.
- **Pivot ist nicht Position.** `AlienBuilder.animate` bewegt Teile mit `BulkMoveTo`, `GetPivot` bleibt stehen. Bewegung an den Teilen messen.
- **Prüfer streuen.** Trotz Verbesserungen fiel die Note von 8,5 auf 8,4 und 8,3, weil jeder Prüfer anders streng ist. Eine einzelne Note von 8,5 ist kein Beweis, die Liste der Mängel zählt mehr.
- **`Data.Sync` kann vor der Antwort auf `Data.Request` ankommen.** Der Client muss frühe Werte zurückhalten und danach anwenden (`State` tut das).
- **Zeilenenden:** Ältere Dateien haben CRLF, neue LF. Skripte, die Text ersetzen, müssen beides können.
- **Schutzsperren gelten.** Der Ordnerdialog für Uploads ist für Claude gesperrt. Nicht umgehen, Jacob klickt selbst.
- **Zwei Leute, ein Vertrag:** `Types`, `Net` und `Main` wurden parallel in Cloud und PC geändert und gaben Merge-Konflikte. Vertragsdateien ändert immer nur einer.
