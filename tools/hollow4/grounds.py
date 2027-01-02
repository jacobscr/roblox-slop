"""Crystal Hollow: catch grounds. They grow out of the relief like those of Pink Dunes.

  python tools/hollow4/grounds.py write [PICTURE]     grows all of SEEDS, writes world/hollow_grounds.json (outline in studs of the site), checks, draws
  python tools/hollow4/grounds.py place               folders with the tag CatchGround under World.glimmer_hollow.Grounds
  python tools/hollow4/grounds.py check               the same checks as on Bubble Meadow
"""
import importlib.util
import json
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve()
sys.path[:0] = [str(HERE.parents[1]), str(HERE.parent)]
import land  # noqa: E402


def load(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


G = load("growth", HERE.parents[1] / "grounds.py")
FILE = HERE.parents[2] / "world" / "hollow_grounds.json"
# id, title, habitat key, x, z, studs of area
SEEDS = [
    ("cap_shade", "Cap Shade", "shade", -112, 32, 1500),
    ("shard_bank", "Shard Bank", "shard", 74, 82, 2300), ("south_shards", "South Shards", "shard", -44, 184, 4200), ("cut_shards", "Cut Shards", "shard", 180, 84, 3800), ("crown_shards", "Crown Shards", "shard", 6, -182, 3600),
    ("camp_ferns", "Camp Ferns", "fern", -14, 76, 1900), ("grove_ferns", "Grove Ferns", "fern", -150, 72, 2000), ("lumen_ferns", "Lumen Ferns", "fern", -140, -44, 1700), ("west_ferns", "West Ferns", "fern", -184, 120, 4600), ("bank_ferns", "Bank Ferns", "fern", -62, 92, 1500),
    ("mirror_pool", "Mirror Pool", "pool", 0, 34, 5600), ("brook", "Glow Brook", "pool", 92, 16, 1100), ("spring", "Rim Spring", "pool", 57, -80, 900),
    ("wind_scree", "Wind Scree", "scree", 150, -128, 2000), ("shell_scree", "Shell Scree", "scree", -108, -72, 1700), ("ridge_scree", "Ridge Scree", "scree", -66, -170, 3600), ("climb_scree", "Climb Scree", "scree", -156, -120, 2200), ("down_scree", "Down Scree", "scree", 150, -66, 2200),
    ("edge_scree", "Cut Edge", "scree", 94, 0, 1300), ("fall_scree", "Fall Scree", "scree", 74, -62, 1300), ("crown_scree", "Crown Scree", "scree", 122, -186, 1800),
    ("glow_cave", "Glow Cave", "cave", -142, 14, 0), ("gem_mine", "Gem Mine", "cave", 98, 62, 0),
]
# special places (spots.luau): x, z, radius
SPOTS = {"hollow_garden": (50, 96, 9), "hollow_rim": (22, -178, 8)}  # the others lie in caves: see spots.luau
COVER = {"shard": "shard", "fern": "blue_fern", "shade": "cap_shade", "scree": "slate", "pool": "glow_reed", "cave": "fungus"}  # Logic/Cover.STYLES, others grow nothing
BUILT = {"dn_pad": 25, "market_stall_b": 9, "gh_tent": 8, "gh_grinder": 5, "gh_lamp": 2.5, "gh_lumen": 15, "gh_cap_a": 6, "gh_cap_b": 3.5, "gh_split_crown": 24, "gh_headframe": 12, "gh_telescope": 7, "gh_shelter": 8, "gh_vent": 8, "gh_mouth": 9,
         "gh_violet_a": 12, "gh_violet_b": 7, "gh_cyan_a": 5.5, "gh_slate_a": 7, "gh_slate_b": 5, "crate_case": 3, "crate_frame": 3, "solar_panel": 5, "cable_reel": 3}


def areas() -> list:
    from layout import base
    R = land.build()
    X, Z = np.meshgrid(G.AXIS, G.AXIS, indexing="ij")
    def up(grid, outside=0.0):
        a, b = (X + land.HALF) / land.VOXEL - 0.5, (Z + land.HALF) / land.VOXEL - 0.5
        i, k = np.clip(np.floor(a), 0, land.N - 2).astype(int), np.clip(np.floor(b), 0, land.N - 2).astype(int)
        s, t, g = a - i, b - k, grid.astype(float)
        out = (g[i, k] * (1 - s) + g[i + 1, k] * s) * (1 - t) + (g[i, k + 1] * (1 - s) + g[i + 1, k + 1] * s) * t
        return np.where((abs(X) > land.HALF - 8) | (abs(Z) > land.HALF - 8), outside, out)
    wet = np.maximum(R["water"], -60)
    h, slope, way, edge = up(R["h"], -99), up(R["slope"], 9), up(R["way"], 99), up(R["edge"], 9)
    water, pool, brook, grove, gorge = up(wet, -60), up(R["pool"], 9), up(R["brook"], 99), up(R["grove"], 9), up(R["gorge"]) > 0.5
    wall = up(R["lean"] > -900) > 0.05  # the shell of the geode
    deep = water - h
    blocked = np.zeros(X.shape, bool)
    for row in base.plan([]):
        r = BUILT.get(row["n"])
        if r and not row.get("inside") and row["g"] not in ("caves", "shell"):
            blocked |= np.hypot(X - row["p"][0], Z - row["p"][2]) < r * row["s"]
    blocked |= np.hypot(X - 1, (Z + 20) * 1.2) < 36  # the Three Sisters
    blocked |= np.hypot(X + 27, Z - 117) < 11  # stall
    for x, z, r in SPOTS.values():
        blocked |= np.hypot(X - x, Z - z) < r + 3
    rng = np.random.default_rng(5)
    noise = G.blur(rng.random(X.shape), 3); noise = (noise - noise.min()) / np.ptp(noise)
    dry = (R["edge"] < -6) & (wet - R["h"] < 2.5)
    reach = dry & (R["way"] < 1)
    while True:  # where one gets on foot from the ways, up to 45 degrees
        wide = reach.copy()
        for axis, step in ((0, 1), (0, -1), (1, 1), (1, -1)):
            wide |= np.roll(reach, step, axis) & dry & (abs(R["h"] - np.roll(R["h"], step, axis)) < 1.05 * land.VOXEL)
        if (wide == reach).all():
            break
        reach = wide
    foot = up(reach) > 0.5
    reach = G.blur(up(reach), 3) > 0.45  # the slate lies in steps: what counts is the slope of the whole hang, not of a single step
    even = G.blur(np.clip(slope, 0, 2.5), 4)
    blocked |= ~reach & (deep < 2.5)
    open_land = (edge < -10) & (way > 1.8) & (deep < 0) & ~blocked & ~wall
    free = {
        "shard": open_land & (even < 0.8), "fern": open_land & (even < 1.0), "shade": open_land & (even < 1.0) & (grove < 1.45), "scree": open_land & (even < 1.3),
        "pool": (deep > -0.6) & ((pool < 0.5) | (brook < 9)) & (way > 1) & (edge < -6) & (np.hypot(X - 1, (Z + 20) * 1.2) > 30),
    }
    price = {"shard": 1 + 2 * slope, "fern": 1 + slope, "shade": 1 + slope, "scree": 1 + 1.5 * (1 - np.clip(slope, 0, 1)), "pool": 1 + 0 * h}
    used, out = np.zeros(X.shape, bool), []
    for name, title, key, x, z, size in SEEDS:
        if key in ("cave",):
            one = land.CAVES[name]
            cx, _, cz, rx, _, rz = one["balls"][0]
            mask = ((X - cx) / (rx - 1.5)) ** 2 + ((Z - cz) / (rz - 1.5)) ** 2 < 1
            low, high = one["floor"] - 1.5, one["floor"] + 3
        else:
            if not (free[key] & ~used).any():
                print(f"{name:14s} NOTHING FREE")
                continue
            cells = np.argwhere(free[key] & ~used) * G.CELL - G.P.HALF + 1
            if np.hypot(*(cells - (x, z)).T).min() > 24:
                print(f"{name:14s} nothing free near {x}, {z}")
                continue
            try:
                mask = G.spread(price[key] * (0.5 + 1.4 * noise), free[key] & ~used, (x, z), size)
            except ValueError:
                print(f"{name:14s} only crumbs near {x}, {z}")
                continue
            used |= G.grow(mask, 1)
        if mask.sum() * 4 < 300:
            print(f"{name:14s} NO ROOM at {x}, {z}: {mask.sum() * 4} studs")
            continue
        line = G.outline(mask, blocked)
        mask = G.fill(line)
        if key not in ("cave",):
            high = float((np.maximum(h, water) if key == "pool" else h)[mask].max()) + 1
            low = float(h[mask].min()) - 1
        out.append(dict(id=name, title=title, habitat=key, cover=COVER[key], low=round(low, 1), high=round(high, 1), outline=line.round(1).tolist(), area=int(mask.sum() * 4)))
        print(f"{name:14s} {key:6s} {mask.sum() * 4:6d} of {size:5d}  y {low:.0f} to {high:.0f}  {len(line)} corners")
    every = np.zeros(X.shape, bool)
    for one in out:
        if one["habitat"] not in ("cave",):
            every |= G.fill(np.array(one["outline"]))
    for title, grid in (("free, slope < 1.05", free["scree"] & ~every), ("gentle, slope < 0.75", free["shard"] & ~every)):
        print(title, "columns x -200 to 200")
        for a in range(-200, 200, 40):
            print("  z", f"{a:5d}", " ".join(f"{(grid & (X >= b) & (X < b + 40) & (Z >= a) & (Z < a + 40)).sum() * 4:5d}" for b in range(-200, 200, 40)))
    print(f"walkable {foot.sum() * 4}, grounds on it {(every & foot).sum() / foot.sum():.0%}")
    for key in COVER:
        print(f"  {key}: {sum(o['area'] for o in out if o['habitat'] == key) / foot.sum() / 4:.1%}")
    if out:
        at = np.argwhere(every)[::3] * G.CELL - G.P.HALF + 1
        far = [(name, round(p[0]), round(p[1]), round(float(np.hypot(*(at - p[:2]).T).min()))) for name, (_, points) in land.WAYS.items() for p in points[::4]]
        bad = [f for f in far if f[3] > 60]
        print(f"way points within 60 studs: {1 - len(bad) / len(far):.0%}", bad[:6])
    areas.free = (free, every, X, Z)
    return out


def draw(out, path) -> None:
    from PIL import Image, ImageDraw
    land.picture(land.build(), Path(path))
    image = Image.open(path).convert("RGB")
    k = image.size[0] / (2 * land.HALF)
    pen = ImageDraw.Draw(image)
    free, every, X, Z = areas.free
    for key, color in (("scree", (150, 120, 40)), ("fern", (40, 80, 160)), ("shard", (40, 130, 120))):
        for x, z in np.argwhere(free[key] & ~every)[::2] * G.CELL - G.P.HALF + 1:
            pen.ellipse([(x + land.HALF) * k - 1.5, (z + land.HALF) * k - 1.5, (x + land.HALF) * k + 1.5, (z + land.HALF) * k + 1.5], fill=color)
    color = {"shard": (80, 255, 240), "fern": (70, 130, 255), "shade": (60, 230, 120), "scree": (255, 210, 60), "pool": (255, 255, 255), "cave": (240, 0, 200), }
    for one in out:
        p = [((x + land.HALF) * k, (z + land.HALF) * k) for x, z in one["outline"]]
        pen.line(p + [p[0]], fill=color[one["habitat"]], width=4)
        pen.text(p[0], one["id"], fill=(255, 255, 255))
    for name, (x, z, r) in SPOTS.items():
        pen.ellipse([(x - r + land.HALF) * k, (z - r + land.HALF) * k, (x + r + land.HALF) * k, (z + r + land.HALF) * k], outline=(255, 0, 0), width=4)
    image.save(path)


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    if sys.argv[1] == "write":
        out = areas()
        FILE.write_text("[\n" + ",\n".join(json.dumps(o) for o in out) + "\n]\n", encoding="utf-8", newline="\n")
        if len(sys.argv) > 2:
            draw(out, sys.argv[2])
        return
    from sync import Studio
    source = (HERE.parents[1] / "dunes4" / "grounds.py").read_text(encoding="utf-8")
    place = source.split('PLACE = """')[1].split('"""')[0].replace("pompom_dunes", "glimmer_hollow")
    rows = [dict(one, habitat="hollow_" + ("grotto" if one["habitat"] == "cave" else one["habitat"]), priority=1 if one["habitat"] == "cave" else 0, outline=";".join(f"{x:g},{3000 + z:g}" for x, z in one["outline"])) for one in json.loads(FILE.read_text())]
    studio = Studio()
    try:
        print(studio.run(place % json.dumps(rows)))
    finally:
        studio.close()


if __name__ == "__main__":
    main()
