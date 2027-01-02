"""The far stone of the Bubble Meadow in the colours of Pink Dunes: same shapes, sandstone bands instead of slate. No Blender.

  python tools/model/dunes_far.py IN_DIR OUT_DIR name ...      (JSONs of far_stone.py / horizon.py)
"""
import json
import sys
from pathlib import Path

import numpy as np

BANDS = np.array([(196, 128, 100), (160, 92, 72), (206, 142, 112), (226, 190, 158), (190, 120, 94), (148, 84, 68)], float)
source, out = Path(sys.argv[1]), Path(sys.argv[2])
out.mkdir(parents=True, exist_ok=True)
for name in sys.argv[3:]:
    d = json.loads((source / f"{name}.json").read_text())
    v, c = np.array(d["v"], float), np.array(d["c"], float)
    light = c[:, :3].mean(1)
    light = light / np.median(light)
    y = v[:, 1] + 6 * np.sin(v[:, 0] / 70) + 5 * np.cos(v[:, 2] / 50)
    step = np.ptp(v[:, 1]) / 9
    band = BANDS[np.floor(y / step).astype(int) % len(BANDS)]
    if "range" in name:  # pale: three parts air
        band = band * 0.55 + np.array((226, 206, 196)) * 0.45
    d["c"] = np.clip(band * np.clip(light, 0.45, 1.35)[:, None], 0, 255).round().astype(int).tolist()
    d["name"] = "dn_" + name
    (out / f"dn_{name}.json").write_text(json.dumps(d))
    print("dn_" + name, len(d["f"]))
