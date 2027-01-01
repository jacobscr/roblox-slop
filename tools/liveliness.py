"""Is something going on everywhere? Measures the rule of docs/KONZEPT.md ("Lebendigkeits-Regel") in a playtest.

  python tools/liveliness.py            all points of the 60 stud grid (several minutes)
  python tools/liveliness.py quick      every third point
  python tools/liveliness.py paths      every 40 studs along the paths instead of the grid
  python tools/liveliness.py --write    also writes the table into docs/testergebnisse.md

A point is fine with 8 moving things of at least 3 kinds within 70 studs and something that answers to the player within
30 studs. Kinds: fauna (critters, birds, butterflies, fish), particles (emitters that are on), nature (plants that sway,
windmills, bubbles, water), traffic and robots. There is no minimum of animals: none that can be caught runs around
(docs/KONZEPT.md, "Leben ohne frei laufende Fangtiere").
"""

import json
import re
import sys
import time

from server_plan import CLEAN, HELPERS, PROFILE, warnings
from sync import ROOT, Studio, push, read

STEP, WAIT, CHUNK = 60, 6, 12  # seconds: swarms and robots appear one after the other
KINDS = {"fauna": "Kleintiere", "particles": "Partikel", "nature": "Natur", "traffic": "Verkehr", "robots": "Roboter"}
MARK = ("<!-- liveliness -->", "<!-- /liveliness -->")
# Grid points on which a player can walk, from the built world. The plan is Meadow3Plan.
WALKABLE = """
local copy = game.ServerStorage.StarPalsWorld:Clone() copy.Parent = game.ServerStorage
local good, text = pcall(function()
	local Kit, Plan = require(copy.Kit), require(copy.Meadow3Plan)
	local params = RaycastParams.new() params.FilterType = Enum.RaycastFilterType.Include params.FilterDescendantsInstances = { workspace.Terrain }
	local list, buried = {}, {}
	local solid = OverlapParams.new() solid.FilterType = Enum.RaycastFilterType.Exclude solid.FilterDescendantsInstances = { workspace.Terrain } solid.RespectCanCollide = true
	local function try(x, z)
		if Kit.borderDistance(Plan.BORDER, x, z) > -9 then return end
		local hit = workspace:Raycast(Vector3.new(x, 190, z), Vector3.new(0, -270, 0), params)
		if hit and hit.Normal.Y >= 0.82 and hit.Position.Y >= Plan.WATER_TOP + 0.4 then
			-- Inside a rock or a house nobody can stand: the same test for every point, and the result names how many there are.
			local inside = #workspace:GetPartBoundsInBox(CFrame.new(hit.Position + Vector3.new(0, 3.6, 0)), Vector3.new(1.5, 4, 1.5), solid) > 0
			table.insert(list, { math.round(x), math.round(z) })
			if inside then table.insert(buried, { math.round(x), math.round(z) }) end
		end
	end
	if MODE == "paths" then
		for _, path in Plan.PATHS do
			local left = 0
			for index = 1, #path.points - 1 do
				local a, b = path.points[index], path.points[index + 1]
				local t = left
				while t < (b - a).Magnitude do local p = a + (b - a).Unit * t try(p.X, if typeof(p) == "Vector3" then p.Z else p.Y) t += 40 end
				left = t - (b - a).Magnitude
			end
		end
	else
		for column = -5, 5 do for row = -5, 5 do
			try(column * 60, (if column % 2 == 0 then row else -row) * 60) -- a snake, so that every step is short
		end end
	end
	return game:GetService("HttpService"):JSONEncode({ list = list, buried = buried })
end)
copy:Destroy()
return text
"""


def district(x: float, z: float) -> str:
    if x > 110 and -185 < z < 125:
        return "Crater Lake"
    if x > 100 and z <= -120:
        return "Springhead Falls"
    if z < -120:
        return "The Greatwood"
    if z > 128:
        return "Windward Terraces"
    return "Spore Mountain" if x < -105 else "Village"


def problems(p: dict) -> list:
    found = []
    total, kinds = sum(p["near"].values()), [k for k in KINDS if p["near"][k]]
    if total < 8:
        found.append(f"{total} bewegt (in Sicht {sum(p['seen'].values())})")
    if len(kinds) < 3:
        found.append(f"nur {', '.join(KINDS[k] for k in kinds) or 'nichts'}")
    if p["answer"] > 30:
        found.append(f"{p['answer']} Studs bis {p['kind']}")
    return found


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    mode = next((a for a in sys.argv[1:] if not a.startswith("--")), "grid")
    studio = Studio()
    points, costs, log = [], [], []
    try:
        found = json.loads(studio.run(f'local MODE = "{mode}"\n' + WALKABLE))
        grid, buried = found["list"], found["buried"]
        if mode == "quick":
            grid = grid[::3]
        push(studio, HELPERS, [])
        studio.run(f'game.ServerStorage:SetAttribute("TestProfileKey", "{PROFILE}")')
        studio.call("start_stop_play", {"is_start": True, "studio_id": studio.studio_id})
        time.sleep(9)
        for start in range(0, len(grid), CHUNK):
            part = grid[start : start + CHUNK]
            head = f"local WAIT = {WAIT}\nlocal POINTS = {{{','.join('{%s,%s}' % tuple(p) for p in part)}}}\n"
            answer = json.loads(studio.run(head + read(ROOT / "tools" / "playtest" / "liveliness.luau"), "Client", 200))
            points += answer["points"]
            costs.append(answer["cost"])
        log = [line for line in warnings(studio) if "[StarPals]" not in line or "error" in line.lower()]
    finally:
        studio.call("start_stop_play", {"is_start": False, "studio_id": studio.studio_id})
        time.sleep(1)
        print(studio.run(CLEAN))
        studio.close()

    text = [f"{len(points)} Prüfpunkte ({mode}), Regel: 8 bewegte Dinge aus 3 Arten in 70 Studs, 30 Studs bis zur nächsten Reaktion.",
            f"Mitgezählt, obwohl dort Fels, ein Baum oder ein Haus steht: {len(buried)} ({', '.join(f'{x}, {z}' for x, z in buried)}).", ""]
    text += [f"| Viertel | Punkte | erfüllt | bewegt (Mittel, min) | davon in Sicht | {' | '.join(KINDS.values())} | weitester Weg zu einer Reaktion |", "|---" * (6 + len(KINDS)) + "|"]
    groups = {}
    for p in points:
        groups.setdefault(district(p["x"], p["z"]), []).append(p)
    for name, group in sorted(groups.items()):
        near, seen = [sum(p["near"].values()) for p in group], [sum(p["seen"].values()) for p in group]
        parts = " | ".join(f"{sum(p['near'][k] for p in group) / len(group):.1f}" for k in KINDS)
        good = sum(not problems(p) for p in group)
        text.append(
            f"| {name} | {len(group)} | {good} | {sum(near) / len(near):.1f}, {min(near)} "
            f"| {sum(seen) / len(seen):.1f} | {parts} | {max(p['answer'] for p in group):.0f} |"
        )
    names = sorted({name for cost in costs for name in cost})
    average = {n: sum(c.get(n, {"average": 0})["average"] for c in costs) / len(costs) for n in names}
    worst = {n: max(c.get(n, {"worst": 0})["worst"] for c in costs) for n in names}
    text += ["", "Skriptzeit je Bild am PC: " + ", ".join(f"{n} {average[n]:.2f} ms (Spitze {worst[n]:.1f})" for n in names)
             + f". **Zusammen {sum(average.values()):.2f} ms** (Grenze 4 ms)."]
    text += ["", f"Beim Messen: {min(p['rate'] for p in points)} bis {max(p['rate'] for p in points)} Bilder/s, {min(p['out'] for p in points)} bis {max(p['out'] for p in points)} Roboter geladen."]
    bad = [p for p in points if problems(p)]
    inside = {tuple(b) for b in buried}
    text += ["", "Unter der Regel: " + ("nichts." if not bad else "")]
    text += [f"- ({p['x']}, {p['z']}) {district(p['x'], p['z'])}: {', '.join(problems(p))}{' [im Fels]' if (p['x'], p['z']) in inside else ''} ({p['out']} geladen, {p['rate']} B/s)" for p in bad]
    print("\n".join(text))
    for line in log:
        print("console:", line)
    if "--write" in sys.argv:
        target = ROOT / "docs" / "testergebnisse.md"
        old = target.read_text(encoding="utf-8")
        block = MARK[0] + "\n" + "\n".join(text) + "\n" + MARK[1]
        if MARK[0] in old:
            new = re.sub(re.escape(MARK[0]) + ".*?" + re.escape(MARK[1]), lambda _: block, old, flags=re.S)
        else:
            new = old.rstrip() + "\n\n## Lebendigkeits-Regel, gemessen (tools/liveliness.py)\n" + block + "\n"
        target.write_text(new, encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
