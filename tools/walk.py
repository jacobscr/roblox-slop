"""Sends dummies along every path of Bubble Meadow and against its edge, in a playtest (tools/playtest/walk.luau).

  python tools/walk.py
  python tools/walk.py highland      every way, cave and the edge of the new Bubble Meadow
  python tools/walk.py dunes         every way of Pink Dunes, there and back
  python tools/walk.py hollow        the same for Crystal Hollow
  python tools/walk.py wilds [name ...]   stairs, decks and bridges of the quarters outside the village; only routes that begin with a name
"""

import importlib
import json
import math
import sys
import time

from server_plan import play
from sync import ROOT, Studio, read


def turned(vector: list, pitch: float, yaw: float, roll: float) -> list:
    """Like CFrame.fromOrientation: roll, then pitch, then yaw."""
    x, y, z = vector
    a, b, c = (math.radians(value) for value in (pitch, yaw, roll))
    x, y = x * math.cos(c) - y * math.sin(c), x * math.sin(c) + y * math.cos(c)
    y, z = y * math.cos(a) - z * math.sin(a), y * math.sin(a) + z * math.cos(a)
    x, z = x * math.cos(b) + z * math.sin(b), -x * math.sin(b) + z * math.cos(b)
    return [x, y, z]


def wilds() -> list:
    """Routes over the placed models: the walk boxes of stairs in the order they were modelled, bridges piece after piece."""
    facts, places = {}, {}
    for path in (ROOT / "world" / "anchors").glob("*.json"):
        facts.update(json.loads(path.read_text(encoding="utf-8")))
    for path in (ROOT / "world" / "places").glob("*.json"):
        places[path.stem] = json.loads(path.read_text(encoding="utf-8"))
    every = [row for rows in places.values() for row in rows]

    def put(row: dict, local: list) -> list:
        scale = row.get("scale", 1)
        local = [local[0] * scale, local[1] * scale, local[2] * scale * row.get("stretch", 1)]
        moved = turned(turned(local, 0, 0, row.get("roll", 0)), row.get("pitch", 0), row["yaw"], 0)
        return [round(row[key] + value, 2) for key, value in zip("xyz", moved)]

    def first(model: str) -> dict:
        return next(row for row in every if row["model"] == model)

    def anchor(model: str, name: str) -> list:
        return put(first(model), facts[model]["anchors"][name]["at"])

    def boxes(model: str, numbers: range) -> list:
        """Lower and upper end of every ramp, the middle of every floor, on top of the box."""
        walk, points = [box for box in facts[model]["colliders"] if box["walk"]], []
        for number in numbers:
            box = walk[number]
            turn, half = box.get("turn", [0, 0, 0]), box["size"][2] / 2 - 1
            up = turned([0, box["size"][1] / 2, 0], *turn)
            ends = [[0, 0, 0]] if abs(turn[0]) < 2 else sorted((turned([0, 0, side * half], *turn) for side in (-1, 1)), key=lambda end: end[1])
            points += [put(first(model), [box["at"][i] + end[i] + up[i] for i in range(3)]) for end in ends]
        return points

    def chain(rows: list, name: str) -> dict:
        return {"name": name, "points": [[row["x"], row["y"], row["z"]] for row in rows]}

    forest, lake = places["forest"], places["lake"]
    ropes = [row for row in forest if row["model"] == "rope_bridge"]
    routes = [
        {"name": "tree_a_ground", "points": [anchor("canopy_tree_a", "stair_ground_foot"), *boxes("canopy_tree_a", range(10, 13)), anchor("canopy_tree_a", "deck_30")]},
        {"name": "tree_a_middle", "points": [anchor("canopy_tree_a", "stair_30_55_foot"), *boxes("canopy_tree_a", range(13, 16)), anchor("canopy_tree_a", "deck_55")]},
        {"name": "tree_a_high", "points": [anchor("canopy_tree_a", "stair_55_80_foot"), *boxes("canopy_tree_a", range(16, 19)), anchor("canopy_tree_a", "deck_80")]},
        {"name": "tree_b", "points": [anchor("canopy_tree_b", "stair_30_80_foot"), *boxes("canopy_tree_b", range(8, 14)), anchor("canopy_tree_b", "stair_30_80_top")]},
        {"name": "tree_c", "points": [anchor("canopy_tree_c", "stair_30_55_foot"), *boxes("canopy_tree_c", range(8, 11)), anchor("canopy_tree_c", "stair_30_55_top")]},
        {"name": "stump_steps", "points": [anchor("hollow_stump", "steps_foot"), *boxes("hollow_stump", range(0, 9))]},
        {"name": "lighthouse", "points": [*boxes("lighthouse", range(0, 13)), anchor("lighthouse", "bridge")]},
        {"name": "lighthouse_top", "points": [anchor("lighthouse", "bridge"), anchor("lighthouse", "stair_2_foot"), *boxes("lighthouse", range(16, 24))]},
        {"name": "giant", "points": [anchor("mycel_giant", "path_end"), anchor("mycel_giant", "way_start"), *boxes("mycel_giant", range(0, 9))]},
        {"name": "giant_deck", "points": boxes("mycel_giant", range(7, 8)) + boxes("mycel_giant", range(14, 16))},
        {"name": "giant_top", "points": boxes("mycel_giant", range(8, 14)) + boxes("mycel_giant", range(17, 18))},
        {"name": "gauge", "points": [anchor("gauge_station", "foot"), *boxes("gauge_station", range(1, 2)), anchor("gauge_station", "work")]},
        {"name": "rock_bridge", "points": [anchor("rock_bridge", "start"), anchor("rock_bridge", "top"), anchor("rock_bridge", "end")]},
        chain(ropes[0:3], "rope_ab_30"), chain(ropes[3:7], "rope_bc_30"), chain(ropes[7:10], "rope_ac_55"), chain(ropes[10:13], "rope_ab_80"),
        chain(ropes[13:17], "rope_ravine"), chain(ropes[17:21], "rope_north"),
        chain([row for row in lake if row["model"].startswith("boardwalk")], "boardwalk"),
        chain([row for row in lake if row["model"] == "bridge_long"][:10], "lighthouse_bridge"),
        chain([row for row in lake if row["model"] == "bridge_long"][10:], "outflow_bridge"),
    ]
    for name, points in {  # laid by MeadowWilds.bridges, with a few steps on the banks
        "ravine_bridge": [[30, 27, -254], [36, 26, -247], [45, 25.8, -223], [55, 20, -198], [61, 19, -191]],
        "tram_bridge": [[85, 2, 94], [88, 2, 101], [100, 5, 124], [111, 3, 146], [103, 3, 156]],
        "south_bridge": [[2, 1, 118], [2, 0.4, 127], [2, 4, 150], [2, 2, 174]],
        "west_bridge": [[-86, 9, 12], [-90, 8.5, 12], [-112, 6, 11], [-134, 7, 10], [-139, 7, 8]],
    }.items():
        routes.append({"name": name, "points": points})
    return [route for route in routes if not sys.argv[2:] or route["name"].startswith(tuple(sys.argv[2:]))]


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    studio = Studio()
    kind = sys.argv[1] if len(sys.argv) > 1 else ""
    code = read(ROOT / "tools" / "playtest" / {"highland": "walk_highland.luau", "wilds": "walk_wilds.luau", "dunes": "walk_dunes.luau", "hollow": "walk_dunes.luau"}.get(kind, "walk.luau"))
    if kind == "wilds":
        code = code.replace("ROUTES", json.dumps(wilds()))
    if kind in ("dunes", "hollow"):
        folder, module, origin = {"dunes": ("dunes4", "relief", "3000, 0, 0"), "hollow": ("hollow4", "land", "0, 0, 3000")}[kind]
        sys.path.insert(0, str(ROOT / "tools" / folder))
        relief = importlib.import_module(module)
        code = code.replace("ORIGIN", origin)

        code = code.replace("ROUTES", json.dumps({name: [[round(float(v), 2) for v in p] for p in points] for name, (_, points) in relief.WAYS.items()}))
    play(studio, True)
    try:
        print(studio.run(code, "Server"), flush=True)
        for _ in range(18):
            time.sleep(10)
            state = json.loads(studio.run(code, "Server"))
            if state["open"] == 0:
                break
        for item in sorted(state["results"], key=lambda entry: entry["name"]):
            print(json.dumps(item))
    finally:
        play(studio, False)
        studio.close()


if __name__ == "__main__":
    main()
