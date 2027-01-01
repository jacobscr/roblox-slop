"""Quick check while drawing: python look.py tuftle [hero|rest|any pose] -> /tmp/look_tuftle.png.

Left: front, side, back and the angled view. Right: the same views as black outlines, the front one largest,
because head, limbs and mark must read apart from the front as well.
"""
import importlib, shutil, sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ink import Drawing
from sheet import png, make
name, pose = sys.argv[1], (sys.argv[2] if len(sys.argv) > 2 else "rest")
m = importlib.import_module("species." + name)
a = make(m, pose)
lo, hi = a.bounds()
s = min(560 / (hi[1] - lo[1]), 760 / max(hi[0] - lo[0], hi[2] - lo[2]))
bg = "#2a2f3a" if m.INFO.get("dark") else "#d9d7cf"
out = [f'<svg xmlns="http://www.w3.org/2000/svg" width="2500" height="1300"><defs><filter id="glowbig" x="-60%" y="-60%" width="220%" height="220%"><feGaussianBlur stdDeviation="40"/></filter><filter id="glowsmall"><feGaussianBlur stdDeviation="10"/></filter></defs><rect width="2500" height="1300" fill="{bg}"/><rect x="1800" width="700" height="1300" fill="#e7e5dd"/>']
v = dict(yaw=36, pitch=10, eye=14); v.update(m.INFO.get("hero", {}))
slots = [(2150, 300, 0.42), (1985, 800, 0.22), (2150, 1160, 0.10), (2320, 800, 0.22)]
for i, kw in enumerate((dict(yaw=0), dict(yaw=90), dict(yaw=180), v)):
    d = Drawing(a, **{**kw, "scale": s}, ss=2, rim=float(bool(m.INFO.get("dark"))))
    out.append(f'<g transform="translate({450 + 900 * (i % 2) - d.w / 4} {325 + 650 * (i // 2) - d.h / 4}) scale(.5)">{d.svg("v%d" % i)}</g>')
    x, y, k = slots[i]
    out.append(f'<g transform="translate({x - d.w * k / 2} {y - d.h * k / 2}) scale({k})">{d.black()}</g>')
f = f"/tmp/look_{name}"
open(f + ".svg", "w").write("".join(out) + "</svg>")
png(f + ".svg", f + ".png", 2500, 1300)
shutil.copy(f + ".png", "/tmp/look.png")
print(name, "size", (hi - lo).round(2), "triangles", sum(len(p["mesh"].f) for p in a.parts))
