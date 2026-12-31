"""blender -b --factory-startup --python tools/model/trees.py -- OUT_DIR [names]"""
import math
import random
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).parent))
import kit as k

P = k.PALETTE


def cloud_tree(seed=3, crown=("berry", "pink", "blush"), height=20):
    """Bent trunk with root flares and forks; the crown is a stack of leaning cushions made of many leaf tufts."""
    rng = random.Random(seed)
    dark, middle, light = (P[c] for c in crown)
    h = height
    wood = [k.tube([(0, 0, -0.6, h * 0.085), (0.3, 0, h * 0.12, h * 0.055), (1.3, 0.2, h * 0.3, h * 0.045), (0.6, 0.1, h * 0.52, h * 0.038), (0.2, 0, h * 0.72, h * 0.02)], P["bark"], sides=14)]
    for i in range(5):
        a = i / 5 * math.tau + rng.uniform(-0.25, 0.25)
        r = h * rng.uniform(0.15, 0.2)
        wood.append(k.tube([(0.1, 0, h * 0.13, h * 0.03), (math.cos(a) * r * 0.45, math.sin(a) * r * 0.45, h * 0.045, h * 0.034), (math.cos(a) * r, math.sin(a) * r, -0.35, h * 0.018)], P["bark"], sides=8))
    pads = [  # x, y, z, size: every cushion hangs on its own branch
        (-h * 0.24, -h * 0.03, h * 0.52, h * 0.34), (h * 0.27, -h * 0.05, h * 0.6, h * 0.36), (-h * 0.05, h * 0.2, h * 0.63, h * 0.34),
        (-h * 0.12, -h * 0.1, h * 0.78, h * 0.42), (h * 0.13, h * 0.03, h * 0.86, h * 0.38), (0.2, 0, h * 0.99, h * 0.26),
    ]
    for x, y, z, _ in pads[:3]:
        wood.append(k.tube([(0.9, 0.1, h * 0.36, h * 0.03), (x * 0.55, y * 0.55, z - h * 0.1, h * 0.022), (x, y, z, h * 0.014)], P["bark"], sides=8))
    trunk = k.fuse(wood, voxel=h * 0.011, triangles=1100, smooth=5, name="Trunk")
    crowns = []
    for index, (x, y, z, size) in enumerate(pads):
        tufts = [k.blob((x, y, z), (size, size * 0.95, size * 0.62), middle, lumps=0.2, scale=1.4, seed=seed + index, flat_below=0.55)]
        count = 9
        for i in range(count):
            a = i / count * math.tau + index
            r = size * 0.42
            s = size * rng.uniform(0.3, 0.42)
            tufts.append(k.blob((x + math.cos(a) * r, y + math.sin(a) * r, z - size * 0.02 + rng.uniform(-0.04, 0.05) * size), (s, s, s * 0.85), dark if i % 3 == 0 else middle, lumps=0.25, detail=2, seed=i + index * 10))
        for i in range(5):
            a = i / 5 * math.tau + index * 1.3
            r = size * 0.22
            s = size * rng.uniform(0.32, 0.42)
            tufts.append(k.blob((x + math.cos(a) * r, y + math.sin(a) * r, z + size * 0.22), (s, s, s * 0.8), light, lumps=0.25, detail=2, seed=i * 3 + index))
        crowns.append(k.fuse(tufts, voxel=size * 0.035, triangles=620, smooth=3, blend=size * 0.1, name=f"Pad{index}"))
    tree = k.keep([trunk] + crowns, name="CloudTree")
    return k.finish(tree, reach=h * 0.16, shade=0.8, light=0.22)


MODELS = {"cloud_tree": cloud_tree, "cloud_tree_lilac": lambda: cloud_tree(8, ("violet", "lilac", "cream"), 24)}

if __name__ == "__main__":
    arguments = sys.argv[sys.argv.index("--") + 1 :]
    folder = Path(arguments[0])
    folder.mkdir(parents=True, exist_ok=True)
    for name in arguments[1:] or MODELS:
        k.reset()
        ob = MODELS[name]()
        ob.name = name
        k.export(ob, folder / f"{name}.json")
        k.render(ob, folder / name)
