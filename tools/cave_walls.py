"""Invisible walls for the cave linings: python tools/cave_walls.py LININGS_DIR
Reads cave_<name>_stone.json, writes upright boxes (note "wall") into world/anchors/caves.json. Doors and ways stay open."""
import json, math, re, sys
import numpy as np

ROOT = "D:/roblox-slop/"
WAYS = {"glow": "GlowCave", "spore": "SporeCave", "root": "RootCellar", "mole": "MoleRun", "blue": "BlueGrotto"}
STEP = 12


def ways():
    text = open(ROOT + "world/Meadow3Plan.luau", encoding="utf-8").read()
    text = text[text.index("Plan.UNDER_PATHS"):text.index("Plan.CAVES")]
    out = {}
    for name, body in re.findall(r'name = "(\w+)", points = \{(.*?)\} \}', text):
        out.setdefault(name, []).append([tuple(float(v) for v in p.split(",")) for p in re.findall(r"v3\(([^)]*)\)", body)])
    return out


def near(x, z, lines):
    best = 99.0
    for line in lines:
        for a, b in zip(line, line[1:]):
            dx, dz = b[0] - a[0], b[2] - a[2]
            t = min(max(((x - a[0]) * dx + (z - a[2]) * dz) / (dx * dx + dz * dz), 0), 1)
            best = min(best, math.hypot(x - a[0] - dx * t, z - a[2] - dz * t))
    return best


def main(folder):
    path = ROOT + "world/anchors/caves.json"
    facts, lines = json.load(open(path)), ways()
    for name, way in WAYS.items():
        about = facts["cave_" + name]
        mesh = json.load(open(f"{folder}/cave_{name}_stone.json"))
        v, f = np.array(mesh["v"]), np.array(mesh["f"])[:, :3]
        a, e1, e2 = v[f[:, 0]], v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]

        def hit(height, az):
            d = np.array([math.sin(az), 0, math.cos(az)])
            p = np.cross(d, e2); det = (e1 * p).sum(1); inv = 1 / np.where(abs(det) > 1e-9, det, 1e9)
            t = np.array([0, height, 0]) - a; u = (t * p).sum(1) * inv; q = np.cross(t, e1); w = q @ d * inv
            r = (e2 * q).sum(1) * inv; ok = (u >= 0) & (w >= 0) & (u + w <= 1) & (r > 9)
            return r[ok].min() if ok.any() else 99.0

        boxes, doors = [], []
        half = about["size"][0] / 2, about["size"][2] / 2
        for turn in range(0, 360, STEP):
            far = [hit(h, math.radians(turn + s)) for h in (2.5, 4.5, 6.5) for s in (-4, 0, 4)]
            wide = math.hypot(half[0] * math.sin(math.radians(turn)), half[1] * math.cos(math.radians(turn)))
            dist = float(np.median(far))
            x, z = math.sin(math.radians(turn)) * dist, math.cos(math.radians(turn)) * dist
            px, _, pz = about["place"]
            size = 2 * math.tan(math.radians(STEP / 2)) * dist + 0.6
            if sum(r > wide + 3 for r in far) >= 2 or near(x + px, z + pz, lines[way]) < size / 2 + 4:
                doors.append(turn)
                continue
            out = dist + 1.6
            boxes.append({"at": [round(math.sin(math.radians(turn)) * out, 2), 5, round(math.cos(math.radians(turn)) * out, 2)],
                          "size": [round(size, 2), 15, 3], "turn": [0, turn, 0], "walk": False, "note": "wall"})
        about["colliders"] = [c for c in about["colliders"] if c.get("note") != "wall"] + boxes
        print(name, len(boxes), "walls, open at", doors)
    text = json.dumps(facts, indent=1)
    text = re.sub(r"\[\s+(-?[\d.]+),\s+(-?[\d.]+),\s+(-?[\d.]+)\s+\]", r"[\1, \2, \3]", text)
    open(path, "w", encoding="utf-8", newline="\n").write(text + "\n")


main(sys.argv[1])
