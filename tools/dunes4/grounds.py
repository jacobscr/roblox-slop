"""Pink Dunes: catch grounds. They grow out of the relief; the soft sand of the terrain follows the same lines afterwards.

  python tools/dunes4/grounds.py write [PICTURE]     grows all of SEEDS, writes world/dunes_grounds.json (outline in studs of the site), checks, draws
  python tools/dunes4/grounds.py place               folders with the tag CatchGround under World.pompom_dunes.Grounds
After write: voxels.py build (sand), layout.py place grove wild cover (plants), then place.
"""
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).parent.parent))
import relief  # noqa: E402

FILE = Path(__file__).resolve().parents[2] / "world" / "dunes_grounds.json"
# id, title, habitat key, x, z, studs of area
SEEDS = [
    ("old_sentinel", "Old Sentinel", "sentinel", -176, 34, 3200), ("thorn_side", "Thorn Side", "sentinel", -186, 134, 2900),
    ("ring_hollow", "Ring Hollow", "sand", 50, -8, 1500), ("village_lee", "Village Lee", "sand", -54, 50, 1900), ("grove_hollow", "Grove Hollow", "sand", -116, 0, 3500),
    ("board_slope", "Board Slope", "sand", -176, -66, 3300), ("fog_edge", "Fog Edge", "sand", -131, 138, 2800), ("bowl_drift", "Singing Drift", "sand", 12, -152, 3500), ("ring_lee", "Lee of the Ring", "sand", 62, -140, 2600), ("north_drift", "North Drift", "sand", -140, -165, 4400),
    ("dune_foot", "Dune Foot", "grass", -48, -58, 5600), ("pad_terrace", "Pad Terrace", "grass", -84, 118, 3600), ("bowl_rim", "Bowl Rim", "grass", 44, -84, 3600),
    ("hoodoo_foot", "Hoodoo Foot", "scree", 92, 56, 2000), ("basalt_reef", "Basalt Reef", "scree", -100, 46, 2400), ("hull_bank", "Hull Bank", "scree", 146, 106, 1700), ("ember_rim", "Ember Rim", "scree", 180, -62, 1400),
    ("canyon_floor", "Canyon Floor", "canyon", 128, -50, 3200),
    ("oasis", "Oasis", "oasis", 14, 16, 1500), ("mirror_lake", "Mirror Lake", "salt", 54, 126, 2000), ("salt_shallows", "Salt Shallows", "salt", 50, 178, 5400),
    ("geode", "Hidden Geode", "cave", 99, -105, 620), ("hum_hall", "Hum Hall", "cave", -84, -132, 900),
]
SPOTS = [(-18, 24, 9), (2, -128, 13), (-176, 104, 9), (186, 46, 9)]  # special places of spots.luau, the one in the geode lies inside its ground
COVER = {"sand": "sand", "grass": "dune_grass", "sentinel": "fog_wood", "scree": "basalt", "canyon": "canyon", "oasis": "water", "salt": "water", "cave": "none"}  # Logic/Cover.STYLES, others grow nothing
HABITAT = {key: "dunes_" + key for key in COVER}
BUILT = {"dn_pad": 24, "clay_house": 11, "dn_kite_post": 9, "dn_rock_house": 12, "dn_hull": 31, "dn_dig": 9, "dn_bridge": 7, "dn_grinder": 6, "dn_board_shack": 9, "dn_crane": 7, "dn_salt_pans": 12, "dn_sail_car": 6, "dn_salt_pier": 9,
         "dust_filter": 4, "dune_well": 4, "sail_roof": 11, "dn_wind_mast": 8, "dn_longneck": 10, "dn_organ": 16, "dn_rose_spires": 18, "wind_ring_low": 20, "dn_sentinel_old": 9}


def areas() -> list:
    import grounds as G  # the same growth and the same outline as on Bubble Meadow
    from layout import plan, read
    R = relief.build(natural=True)
    X, Z = np.meshgrid(G.AXIS, G.AXIS, indexing="ij")
    def up(grid, outside=0.0):
        a, b = (X + relief.HALF) / relief.VOXEL - 0.5, (Z + relief.HALF) / relief.VOXEL - 0.5
        i, k = np.clip(np.floor(a), 0, relief.N - 2).astype(int), np.clip(np.floor(b), 0, relief.N - 2).astype(int)
        s, t, g = a - i, b - k, grid.astype(float)
        out = (g[i, k] * (1 - s) + g[i + 1, k] * s) * (1 - t) + (g[i, k + 1] * (1 - s) + g[i + 1, k + 1] * s) * t
        return np.where((abs(X) > relief.HALF - 8) | (abs(Z) > relief.HALF - 8), outside, out)
    h, slope, way, edge = up(R["h"], -99), up(R["slope"], 9), up(R["way"], 99), up(R["edge"], 9)
    water, rock, soft, beck, flat, pool, stream = up(np.maximum(R["water"], -60), -60), up(R["rock"] > 0), up(R["soft"]), up(R["beck"], 99), up(R["flat"], 9), up(R["pool"], 9), up(R["stream"], 99)
    deep = water - h
    blocked = np.zeros(X.shape, bool)
    for row in plan(["village", "canyon", "dune", "flats", "grove", "wild"]):
        r = BUILT.get(row["n"])
        if r:
            blocked |= np.hypot(X - row["p"][0], Z - row["p"][2]) < r
    blocked |= np.hypot(X - 183, Z) < 26  # the cleft belongs to Razkorn
    for x, z, r in SPOTS:
        blocked |= np.hypot(X - x, Z - z) < r + 3
    rng = np.random.default_rng(5)
    noise = G.blur(rng.random(X.shape), 3); noise = (noise - noise.min()) / np.ptp(noise)
    # where one gets on foot from the ways, up to 45 degrees
    dry = (R["edge"] < -6) & (np.maximum(R["water"], -60) - R["h"] < 2.5) & ~R["lava"]
    reach = dry & (R["way"] < 1)
    while True:
        wide = reach.copy()
        for axis, step in ((0, 1), (0, -1), (1, 1), (1, -1)):
            wide |= np.roll(reach, step, axis) & dry & (abs(R["h"] - np.roll(R["h"], step, axis)) < 1.05 * relief.VOXEL)
        if (wide == reach).all():
            break
        reach = wide
    reach = up(reach) > 0.5
    blocked |= np.hypot(X + 34, Z - 50) < 11  # kiosk
    blocked |= ~reach & (deep < 2.5)
    land = (edge < -12) & (way > 2.2) & (deep < 0) & ~blocked
    free = {
        "sand": land & (rock < 0.3) & (slope < 0.62) & (deep < -1), "grass": land & (rock < 0.6) & (slope < 0.7),
        "sentinel": land & (slope < 0.7) & (X < -104), "scree": land & (slope < 1.0), "canyon": (edge < -12) & (way > 0.4) & (beck < 19) & (h < 4) & (slope < 1.0) & (deep < 2.4) & ~blocked,
        "oasis": (deep > 0.3) & ((pool < 0.9) | (stream < 16)) & (h > -22) & (way > 1), "salt": (deep > 0.3) & (flat < 0.9) & (edge < -6) & (way > 1) & ~blocked,
    }
    price = {"sand": 1.1 + 2.5 * (1 - np.clip(soft, 0, 1)) + 2 * slope, "grass": 1 + 2 * slope, "sentinel": 1 + slope, "scree": 1 + 3 * (1 - np.clip(rock, 0, 1)), "canyon": 1 + slope, "oasis": 1 + 0 * h, "salt": 1 + 0 * h}
    used, out = np.zeros(X.shape, bool), []
    for name, title, key, x, z, size in SEEDS:
        if key == "cave":
            one = relief.CAVES[name]
            cx, _, cz, rx, _, rz = one["balls"][0]
            mask = ((X - cx) / (rx - 1.5)) ** 2 + ((Z - cz) / (rz - 1.5)) ** 2 < 1
            low, high = one["floor"] - 1.5, one["floor"] + 3
        else:
            if not (free[key] & ~used).any():
                print(f"{name:14s} NOTHING FREE")
                continue
            mask = G.spread(price[key] * (0.5 + 1.4 * noise), free[key] & ~used, (x, z), size)
            used |= G.grow(mask, 1)
        if mask.sum() * 4 < 300:
            i, k = int((x + G.P.HALF) // G.CELL), int((z + G.P.HALF) // G.CELL)
            around = (free[key] & ~used)[i - 12:i + 13, k - 12:k + 13]
            print(f"{name:14s} NO ROOM at {x}, {z}: {mask.sum() * 4} studs, {around.mean():.0%} free within 24 studs")
            continue
        line = G.outline(mask, blocked)
        mask = G.fill(line)
        if key != "cave":
            high = float(max((water if key in ("oasis", "salt") else np.maximum(h, water if key == "canyon" else -99))[mask].max(), h[mask].max() if key not in ("oasis", "salt") else -99)) + 1
            low = float(h[mask].min()) - 1
        out.append(dict(id=name, title=title, habitat=key, cover=COVER[key], low=round(low, 1), high=round(high, 1), outline=line.round(1).tolist(), area=int(mask.sum() * 4)))
        print(f"{name:14s} {key:9s} {mask.sum() * 4:6d} of {size:5d}  y {low:.0f} to {high:.0f}  {len(line)} corners")
    walk = reach
    wet = (edge < -6) & (deep >= 2.5)
    every = np.zeros(X.shape, bool)
    for one in out:
        if one["habitat"] != "cave":
            every |= G.fill(np.array(one["outline"]))
    left = land & (way > 1.5) & (slope < 0.8) & ~every & (rock < 2)
    for a in range(-200, 200, 40):
        print("   free", a, " ".join(f"{(left & (X >= b) & (X < b + 40) & (Z >= a) & (Z < a + 40)).sum() * 4:5d}" for b in range(-200, 200, 40)))
    print(f"walkable {walk.sum() * 4}, grounds on it {(every & walk).sum() / walk.sum():.0%}, deep water {wet.sum() * 4}, grounds on it {(every & wet).sum() / max(wet.sum(), 1):.0%}")
    for key in COVER:
        print(f"  {key}: {sum(o['area'] for o in out if o['habitat'] == key) / walk.sum() / 4:.1%}")
    at = np.argwhere(every)[::3] * G.CELL - G.P.HALF + 1
    far = [(name, round(p[0]), round(p[1]), round(float(np.hypot(*(at - p[:2]).T).min()))) for name, (_, points) in relief.WAYS.items() for p in points[::4]]
    bad = [f for f in far if f[3] > 60]
    print(f"way points within 60 studs: {1 - len(bad) / len(far):.0%}", bad[:6])
    return out


def draw(out, path) -> None:
    from PIL import Image, ImageDraw
    relief.picture(relief.build(natural=True), Path(path))
    image = Image.open(path).convert("RGB")
    k = image.size[0] / (2 * relief.HALF)
    pen = ImageDraw.Draw(image)
    color = {"sand": (150, 60, 120), "grass": (200, 170, 30), "sentinel": (40, 130, 60), "scree": (30, 30, 30), "canyon": (0, 170, 120), "oasis": (0, 90, 220), "salt": (0, 160, 240), "cave": (240, 0, 200)}
    for one in out:
        p = [((x + relief.HALF) * k, (z + relief.HALF) * k) for x, z in one["outline"]]
        pen.line(p + [p[0]], fill=color[one["habitat"]], width=4)
        pen.text(p[0], one["id"], fill=(255, 255, 255))
    image.save(path)


PLACE = """
local CollectionService = game:GetService("CollectionService")
local site = workspace.World.pompom_dunes
local old = site:FindFirstChild("Grounds") if old then old:Destroy() end
local folder = Instance.new("Folder") folder.Name = "Grounds"
for _, one in game.HttpService:JSONDecode([==[%s]==]) do
	local marker = Instance.new("Folder")
	marker.Name = one.id
	marker:SetAttribute("GroundId", one.id)
	marker:SetAttribute("HabitatId", one.habitat)
	marker:SetAttribute("Title", one.title)
	marker:SetAttribute("Cover", one.cover)
	marker:SetAttribute("Outline", one.outline)
	marker:SetAttribute("MinY", one.low)
	marker:SetAttribute("MaxY", one.high)
	marker:SetAttribute("Priority", one.priority)
	CollectionService:AddTag(marker, "CatchGround")
	marker.Parent = folder
end
folder.Parent = site
return #folder:GetChildren() .. " grounds"
"""


def check_source() -> str:
    """tools/check_grounds.luau for this place: its ways, and only what is built counts as in the way."""
    text = (Path(__file__).resolve().parents[1] / "check_grounds.luau").read_text(encoding="utf-8")
    R = relief.build()
    rows = []
    for name, (half, points) in relief.WAYS.items():
        line = ", ".join(f"Vector3.new({x:.1f}, {p[0] if p else float(R['h'][int((x + relief.HALF) // 4), int((z + relief.HALF) // 4)]):.1f}, {z:.1f})" for x, z, *p in points[::3])
        rows.append(f'{{ kind = "{name}", half = {half / 2:g}, points = {{ {line} }} }}')
    a, b = text.index("local builders = "), text.index("local folder = ")
    text = text[:a] + "local Site = { ORIGIN = Vector3.new(3000, 0, 0), ways = { " + ", ".join(rows) + " } }\n" + text[b:]
    text = text.replace('SITE = "pompom_meadow"', 'SITE = "pompom_dunes"').replace("local ServerStorage, CollectionService = game:GetService(\"ServerStorage\"), ", "local CollectionService = ")
    built = ", ".join(f'"{n}"' for n in BUILT if n != "wind_ring_low")
    return text.replace("if isNature(name) then", f"local built = false for _, one in {{ {built} }} do built = built or string.sub(name, 1, #one) == one end if not built then")


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    if sys.argv[1] == "write":
        out = areas()
        FILE.write_text("[\n" + ",\n".join(json.dumps(o) for o in out) + "\n]\n", encoding="utf-8", newline="\n")
        if len(sys.argv) > 2:
            draw(out, sys.argv[2])
        return
    from sync import Studio
    rows = [dict(one, priority=1 if one["habitat"] == "cave" else 0, outline=";".join(f"{3000 + x:g},{z:g}" for x, z in one["outline"])) for one in json.loads(FILE.read_text())]
    studio = Studio()
    try:
        if sys.argv[1] == "check":
            print(studio.run(check_source()))
            return
        print(studio.run(PLACE % json.dumps(rows)))
    finally:
        studio.close()


if __name__ == "__main__":
    main()
