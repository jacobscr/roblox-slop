"""Writes docs/konzept-art/README.md from the animal files, so text and sheets never drift apart."""
import importlib
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from overview_order import ORDER
from sheet import OUT, make, num

o = ["# Vorlagen für die Aliens: Bubble Meadow und Razkorn", "",
     "Ablauf und Maßstäbe: [heldenstuecke.md](../stil/heldenstuecke.md). Arten: [kreaturen.md](../stil/kreaturen.md). Alle auf einen Blick: [sammelblatt.png](sammelblatt.png).", "",
     "Diese Datei wird erzeugt (`tools/concept/readme.py`), nicht von Hand ändern. Die Texte stehen in `tools/concept/species/<id>.py`.", "",
     "**Wie die Blätter entstehen:** Jedes Tier ist einmal räumlich beschrieben, in Studs, vorn ist +z. Daraus werden alle Ansichten, der Umriss und die Maße gezeichnet.",
     "Darum passen vorn, Seite, hinten und schräg genau zusammen. Die Beschreibung ist Zeichenhilfe und keine Spielgeometrie (zu viele Dreiecke, Teile stecken ineinander).", "",
     "**Maße:** gemessen an der stehenden Zeichnung, Zeilen mit „ca.“ sind geschätzt, weil das Teil mit dem Rumpf verschmolzen ist. Die Höhe entspricht `look.scale` im Spiel.",
     "Ausnahme Glubbin: auf 4,0 Studs Länge gezeichnet, dabei 2,0 statt 2,3 hoch. Breite und Länge weichen bei einigen Arten von kreaturen.md ab, es gilt das Blatt.", "",
     "**Merkmal, das hängen bleibt,** haben nur die Arten ab „selten“ (Jacob, 01.01.2027, 17:41).", "",
     "**Razkorn:** Bubble Meadow hat kein eigenes mythisches Tier. Razkorn lebt in Pink Dunes und ist das erste der drei mythischen.", "",
     "Neu zeichnen: `python tools/concept/sheet.py tuftle`, Sammelblatt: `python tools/concept/overview.py`. Braucht numpy, numba, scikit-image, opencv-python-headless und Playwright für das PNG.", ""]
for n in ORDER:
    m = importlib.import_module("species." + n)
    I = m.INFO
    a = make(m, "rest")
    lo, hi = a.bounds()
    o += [f"## {I['name']} (`{n}`), {I['rarity']}", f"![{I['name']}]({n}.png)", "", " ".join(I["profile"]), ""]
    if I.get("mark"):
        o += [f"- **Merkmal:** {I['mark']}"]
    o += [f"- **Beim Fang:** {I['catch']['text']}",
          "- **Bewegung:** " + " ".join(f"*{p}:* {w}" for p, w in I["motion"]),
          "- **Maße (Breite × Höhe × Länge):** " + " × ".join(num(x) for x in hi - lo) + " Studs",
          "- **Farben:** " + " · ".join(f"`{c}` {I['labels'][k]}" for k, c in list(a.palette.items()) + ([("glow", a.glow)] if a.glow else [])), ""]
open(os.path.join(OUT, "README.md"), "w").write("\n".join(o))
