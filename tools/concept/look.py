"""Quick check while drawing: python look.py tuftle [hero|rest] -> /tmp/look.png with four views."""
import importlib, sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ink import Drawing
from sheet import png, make
name, pose = sys.argv[1], (sys.argv[2] if len(sys.argv) > 2 else "rest")
m = importlib.import_module("species." + name)
a = make(m, pose)
lo, hi = a.bounds()
s = min(560 / (hi[1] - lo[1]), 760 / max(hi[0] - lo[0], hi[2] - lo[2]))
bg = "#2a2f3a" if m.INFO.get("dark") else "#d9d7cf"
out = [f'<svg xmlns="http://www.w3.org/2000/svg" width="1800" height="1300"><defs><filter id="glowbig" x="-60%" y="-60%" width="220%" height="220%"><feGaussianBlur stdDeviation="40"/></filter><filter id="glowsmall"><feGaussianBlur stdDeviation="10"/></filter></defs><rect width="1800" height="1300" fill="{bg}"/>']
v = dict(yaw=36, pitch=10, eye=14); v.update(m.INFO.get("hero", {}))
for i, kw in enumerate((dict(yaw=0), dict(yaw=90), dict(yaw=180), v)):
    d = Drawing(a, **{**kw, "scale": s}, ss=2, rim=float(bool(m.INFO.get("dark"))))
    out.append(f'<g transform="translate({450 + 900 * (i % 2) - d.w / 4} {325 + 650 * (i // 2) - d.h / 4}) scale(.5)">{d.svg("v%d" % i)}</g>')
open("/tmp/look.svg", "w").write("".join(out) + "</svg>")
png("/tmp/look.svg", "/tmp/look.png", 1800, 1300)
print("size", (hi - lo).round(2), "triangles", sum(len(p["mesh"].f) for p in a.parts))
