"""Every robot of Bubble Meadow (or with --site pompom_dunes of that place) in the running game: pictures from three sides where it works, feet on the ground, nothing walked through.

    python tools/robots.py OUT [--night] [--site pompom_dunes] [--minutes 3] [names ...]

Starts and stops the playtest itself. Writes OUT/robots_0.jpg ... and prints one line per robot; the walkers are measured while they walk."""

import io
import json
import sys
import time
from pathlib import Path

from PIL import Image, ImageDraw

from edit_shots import capture
from server_plan import CLEAN, HELPERS, PROFILE, warnings
from sync import Studio, push

LIB = """
local RS = game.ReplicatedStorage
local dev = RS:WaitForChild("DevBridge", 10)
local me = game.Players.LocalPlayer
local fx = workspace:FindFirstChild("StarPalsClientFx")
local function feet(model)
	local part = model:FindFirstChild("paint") or model:FindFirstChildWhichIsA("MeshPart")
	return part and part:GetPivot()
end
local params = RaycastParams.new()
params.RespectCanCollide, params.IgnoreWater = true, true
if me.Character then params.FilterDescendantsInstances = { me.Character } end
local function ground(at)
	local hit = workspace:Raycast(at + Vector3.new(0, 3, 0), Vector3.new(0, -12, 0), params)
	return hit and at.Y - hit.Position.Y
end
"""
TOWN = """
local Townsfolk = require(RS.StarPals.Shared.Config.Townsfolk)
local function whereIs(id, ahead)
	for _, folder in game.CollectionService:GetTagged("TownRoute") do
		if folder:GetAttribute("Walker") == id then
			local def = Townsfolk.byId[id]
			local route = Townsfolk.plan(Townsfolk.parse(folder:GetAttribute("Points"), folder:GetAttribute("Acts") or ""), def.sleeper, def.start)
			return Townsfolk.sample(route, workspace:GetServerTimeNow() + (workspace:GetAttribute("SP_DebugTimeOffset") or 0) + (ahead or 0)).position
		end
	end
	return nil
end
"""
NAMES = LIB + """
local list = {}
for _, model in fx:GetChildren() do
end
for _, folder in game.CollectionService:GetTagged("TownRoute") do
	local id = folder:GetAttribute("Walker")
	if folder:IsDescendantOf(workspace.World[SITE]) then table.insert(list, "Townsfolk_" .. id) end
end
for _, marker in game.CollectionService:GetTagged("Resident") do
	local id = marker:GetAttribute("ResidentId") or marker:GetAttribute("Resident") or marker.Name
	local at = marker:GetPivot().Position
	if marker:IsDescendantOf(workspace.World[SITE]) then table.insert(list, `Resident_{id};{at.X};{at.Y};{at.Z}`) end
end
return game.HttpService:JSONEncode(list)
"""
WHERE = LIB + TOWN + """
local name, x, y, z = NAME
if x then me:RequestStreamAroundAsync(Vector3.new(x, y, z), 3) dev:InvokeServer("place", Vector3.new(x, y + 4, z) + Vector3.new(14, 0, 0)) task.wait(3) end
local model = fx:FindFirstChild(name)
if not model and not x then
	for _ = 1, 6 do
		local goal = whereIs(string.sub(name, 11), 2)
		me:RequestStreamAroundAsync(goal, 3)
		dev:InvokeServer("place", goal + Vector3.new(14, 6, 0)) task.wait(2)
		model = fx:FindFirstChild(name)
		if model then break end
	end
end
if not model then return "null" end
local at = feet(model)
if not at then return "null" end
if not x then
	dev:InvokeServer("place", at.Position + Vector3.new(16, 6, 0)) task.wait(2.5)
	model = fx:FindFirstChild(name) -- it may have been built anew meanwhile
	at = model and feet(model)
	if not at then return "null" end
end
me.Character:PivotTo(CFrame.new(at.Position + at.LookVector * -60 + Vector3.new(0, 30, 0)))
me.Character.PrimaryPart.Anchored = true
local size = select(2, model:GetBoundingBox())
return game.HttpService:JSONEncode({ p = { at.X, at.Y, at.Z }, look = { at.LookVector.X, 0, at.LookVector.Z }, right = { at.RightVector.X, 0, at.RightVector.Z }, gap = ground(at.Position) or 99, size = { size.X, size.Y, size.Z } })
"""
FREE = LIB + 'me.Character.PrimaryPart.Anchored = false return "ok"'
WALK = LIB + TOWN + """
local seen = {}
local overlap = OverlapParams.new()
overlap.RespectCanCollide = true
overlap.FilterDescendantsInstances = { workspace.Terrain, me.Character, fx }
local stop, nextHop = os.clock() + SECONDS, 0
me.Character.PrimaryPart.Anchored = true
while os.clock() < stop do
	if os.clock() > nextHop then
		nextHop = os.clock() + 2
		local goal = whereIs("FOLLOW", 1)
		me.Character:PivotTo(CFrame.new(goal + Vector3.new(0, 45, 0)))
	end
	for _, model in fx:GetChildren() do
		if string.find(model.Name, "^Townsfolk_") then
			local s = seen[model.Name] or { n = 0, high = 0, low = 0, far = 0, hits = {}, last = nil, worst = "" }
			seen[model.Name] = s
			local at = feet(model)
			if not at then continue end
			if (at.Position - workspace.CurrentCamera.CFrame.Position).Magnitude > 2000 then continue end
			local gap = ground(at.Position)
			s.n += 1
			if gap then
				if gap > s.high then s.high, s.worst = gap, `{math.round(at.X)},{math.round(at.Z)}` end
				s.low = math.min(s.low, gap)
			end
			if s.last then s.far += (at.Position - s.last).Magnitude end
			s.last = at.Position
			for _, part in workspace:GetPartBoundsInBox(at * CFrame.new(0, 3.4, 0), Vector3.new(2, 3, 2), overlap) do
				s.hits[part.Name .. " " .. part.Parent.Name .. ` {math.round(at.X / 4) * 4},{math.round(at.Z / 4) * 4}`] = true
			end
		end
	end
	task.wait(0.2)
end
me.Character.PrimaryPart.Anchored = false
for _, s in seen do local h = {} for k in s.hits do table.insert(h, k) end s.hits, s.last = h, nil end
return game.HttpService:JSONEncode(seen)
"""


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    out, night = Path(sys.argv[1]), "--night" in sys.argv
    site = sys.argv[sys.argv.index("--site") + 1] if "--site" in sys.argv else "pompom_meadow"
    minutes = float(sys.argv[sys.argv.index("--minutes") + 1]) if "--minutes" in sys.argv else 0
    only = [a for a in sys.argv[2:] if not a.startswith("--") and a != site and not a.replace(".", "").isdigit()]
    out.mkdir(parents=True, exist_ok=True)
    studio = Studio()
    rows = []
    try:
        push(studio, HELPERS, [])
        studio.run(f'game.ServerStorage:SetAttribute("TestProfileKey", "{PROFILE}")')
        studio.call("start_stop_play", {"is_start": True, "studio_id": studio.studio_id})
        time.sleep(12)
        studio.run(f'return game.ReplicatedStorage.DevBridge:InvokeServer("sky", {1500 if night else 300})', "Client")
        if site != "pompom_meadow":
            studio.run(f'local b = game.ReplicatedStorage.DevBridge b:InvokeServer("set", "tutorial", 6) b:InvokeServer("gear", "rocket", 1) b:InvokeServer("gear", "suit", 3) b:InvokeServer("set", "site", "{site}") b:InvokeServer("place", Vector3.new(3006, 8, 62)) task.wait(4) return 1', "Client", 30)
        names = json.loads(studio.run(NAMES.replace("SITE", f'"{site}"'), "Client"))
        print(len(names), "robots")
        for entry in names:
            name, *at = entry.split(";")
            if only and not any(o in name for o in only):
                continue
            answer = studio.run(WHERE.replace("NAME", ", ".join([f'"{name}"', *at]), 1), "Client", 40)
            if answer == "null":
                print("!!", name, "is not there", at)
                continue
            r = json.loads(answer)
            print(f"{name:26} at {r['p'][0]:.0f}, {r['p'][1]:.1f}, {r['p'][2]:.0f}  feet over the ground {r['gap']:.2f}  size {', '.join(f'{v:.1f}' for v in r['size'])}", flush=True)
            strip = Image.new("RGB", (1920, 360))
            high = [r["p"][0], r["p"][1] + 3.4, r["p"][2]]
            for i, (a, b, d) in enumerate(((1, 0.35, 11), (0.1, 1, 11), (-1, -0.35, 12))):
                if not at:  # it walked on meanwhile
                    r = json.loads(studio.run(LIB + f'local at = feet(fx["{name}"]) return game.HttpService:JSONEncode({{ p = {{ at.X, at.Y, at.Z }}, look = {{ at.LookVector.X, 0, at.LookVector.Z }}, right = {{ at.RightVector.X, 0, at.RightVector.Z }} }})', "Client"))
                    high = [r["p"][0], r["p"][1] + 3.4, r["p"][2]]
                eye = [high[k] + (r["look"][k] * a + r["right"][k] * b) * d + (1.5 if k == 1 else 0) for k in range(3)]
                strip.paste(Image.open(io.BytesIO(capture(studio, "robot", eye, high, "Client"))).convert("RGB").resize((640, 360)), (640 * i, 0))
            ImageDraw.Draw(strip).text((6, 4), name, fill=(255, 255, 0))
            rows.append(strip)
            studio.run(FREE, "Client")
        for start in range(0, len(rows), 4):
            sheet = Image.new("RGB", (1920, 360 * len(rows[start : start + 4])))
            for i, strip in enumerate(rows[start : start + 4]):
                sheet.paste(strip, (0, 360 * i))
            sheet.save(out / f"robots_{'night_' if night else ''}{start // 4}.jpg", quality=86)
        for entry in names:  # every walker is followed for a while; the ground near it has to be streamed in
            if minutes and entry.startswith("Townsfolk_") and (not only or any(o in entry for o in only)):
                for _ in range(max(1, int(minutes * 60 / 45))):
                    code = WALK.replace("SECONDS", "45").replace("FOLLOW", entry[10:])
                    for name, s in json.loads(studio.run(code, "Client", 80)).items():
                        if name == entry:
                            print(f"{name:26} {s['n']} looks, {s['far']:.0f} studs walked, feet {s['low']:.2f} to {s['high']:.2f} (at {s['worst']}), walked through: {'; '.join(s['hits']) or 'nothing'}", flush=True)
        for line in warnings(studio):
            print("log:", line[:220])
    finally:
        studio.call("start_stop_play", {"is_start": False, "studio_id": studio.studio_id})
        time.sleep(1)
        print(studio.run(CLEAN))
        studio.close()


if __name__ == "__main__":
    main()
