"""The tall cover of the catch grounds in the running game: pictures as a player sees them, and what it costs.

    python tools/cover_shots.py OUT ground_id ...        by day: at the edge, inside, from 60 and 120 studs, from above
    python tools/cover_shots.py OUT --night ground_id    the same by night
    python tools/cover_shots.py OUT --low ground_id      the same with the plants of a weak phone
    python tools/cover_shots.py OUT --eye x,y,z,x,y,z,NAME ground_id     one picture from there, the player stands in the middle of the ground
    python tools/cover_shots.py OUT --cost ground_id     triangles, draw calls, milliseconds on three graphics levels, with the cover and without it
"""

import io
import json
import sys
import time
from pathlib import Path

from PIL import Image, ImageDraw

from edit_shots import capture
from server_plan import CLEAN, HELPERS, PROFILE, warnings
from shots import EVENT_LIB
from sync import Studio, push

FIND = EVENT_LIB + """
local GroundMap = require(RS.StarPals.Shared.Logic.GroundMap)
local params = RaycastParams.new()
params.FilterType = Enum.RaycastFilterType.Include
params.FilterDescendantsInstances = { workspace.Terrain }
local function floor(x, z, from)
	local hit = workspace:Raycast(Vector3.new(x, from or CEILING, z), Vector3.new(0, -400, 0), params)
	return if hit then hit.Position.Y else nil
end
local function area(id)
	for _, folder in game.CollectionService:GetTagged("CatchGround") do
		if folder.Name == id then
			local points = GroundMap.parse(folder:GetAttribute("Outline"))
			return GroundMap.ground(id, "", "", points, 0, 0)
		end
	end
	error("no ground " .. id)
end
"""
PLACE_ = FIND + """
local one = area("ID")
local best, deep = nil, -1
for x = one.low.X, one.high.X, 3 do for z = one.low.Y, one.high.Y, 3 do
	local d = GroundMap.depth(one, x, z)
	if d > deep then best, deep = Vector2.new(x, z), d end
end end
go(Vector3.new(best.X, 200, best.Y), 0.5)
me:RequestStreamAroundAsync(Vector3.new(best.X, floor(best.X, best.Y) or 0, best.Y), 6)
task.wait(1)
local base = floor(best.X, best.Y)
-- the gentlest way out of the middle, so that the camera does not look into a wall
local way, flat = Vector2.new(0, 1), math.huge
for turn = 0, 345, 15 do
	local d = Vector2.new(math.cos(math.rad(turn)), math.sin(math.rad(turn)))
	local worst = 0
	for r = 6, 60, 6 do worst = math.max(worst, (floor(best.X + d.X * r, best.Y + d.Y * r) or 99) - base) end
	if worst < flat then way, flat = d, worst end
end
local edge = 0
while GroundMap.depth(one, best.X + way.X * edge, best.Y + way.Y * edge) > 0 do edge += 1 end
-- From 60 and 120 studs at eye height, where something of it can really be seen: the direction with the most free lines.
local views = {}
for _, far in { 60, 120 } do
	local most = -1
	for turn = 0, 350, 10 do
		local d = Vector2.new(math.cos(math.rad(turn)), math.sin(math.rad(turn)))
		local r = far + edge * 0.6
		local y = floor(best.X + d.X * r, best.Y + d.Y * r)
		if not y then continue end
		local eye, free = Vector3.new(best.X + d.X * r, y + 8, best.Y + d.Y * r), 0
		for k = -2, 2 do for s = -1, 1 do
			local x, z = best.X - d.Y * k * 6 + d.X * s * 8, best.Y + d.X * k * 6 + d.Y * s * 8
			local g = GroundMap.depth(one, x, z) > 0 and floor(x, z)
			if g and not workspace:Raycast(eye, Vector3.new(x, g + 3, z) - eye) then free += 1 end
		end end
		if free > most then most = free views[tostring(far)] = { eye.X, eye.Y, eye.Z, free } end
	end
end
return game.HttpService:JSONEncode({ views = views, x = best.X, z = best.Y, y = base, wx = way.X, wz = way.Y, edge = edge, deep = deep })
"""
STAND_ = FIND + """
local at, to = Vector3.new(AT), Vector3.new(TO)
me.Character.PrimaryPart.Anchored = false
go(Vector3.new(at.X, (floor(at.X, at.Z) or at.Y) + 4, at.Z), 1)
local root = me.Character.PrimaryPart
local dir = ((to - root.Position) * Vector3.new(1, 0, 1)).Unit
root.CFrame = CFrame.lookAt(root.Position, root.Position + dir)
local camera = workspace.CurrentCamera
camera.CameraType = Enum.CameraType.Scriptable
camera.CFrame = CFrame.lookAt(Vector3.new(EYE), Vector3.new(LOOK))
task.wait(3.5)
return tostring(game.Players.LocalPlayer.PlayerScripts ~= nil)
"""
COST = FIND.replace("CEILING", "200") + """
local Stats = game:GetService("Stats")
local camera = workspace.CurrentCamera
local lines = {}
for _, level in { 3, 10, 21 } do
	local rendering = (settings() :: any).Rendering
	rendering.QualityLevel = Enum.QualityLevel[string.format("Level%02d", level)]
	workspace:SetAttribute("TestDetail", if level < 7 then 1 elseif level < 15 then 2 else 3)
	for _, with in { true, false } do
		for _, folder in workspace.World.pompom_meadow.Grounds:GetChildren() do
			if with then game.CollectionService:AddTag(folder, "CatchGround") else game.CollectionService:RemoveTag(folder, "CatchGround") end
		end
		camera.CameraType = Enum.CameraType.Scriptable
		camera.CFrame = CFrame.lookAt(Vector3.new(EYE), Vector3.new(LOOK))
		task.wait(7)
		local began, frames = os.clock(), 0
		while os.clock() - began < 1.5 do task.wait() frames += 1 end
		local fx = workspace:FindFirstChild("GroundCover", true)
		table.insert(lines, string.format("level %2d %s: %4dk triangles, %4d draw calls, %.1f ms, %s plants", level, if with then "with cover   " else "without cover",
			Stats.SceneTriangleCount / 1000, Stats.SceneDrawcallCount, (os.clock() - began) / frames * 1000, tostring(fx and fx:GetAttribute("Shown"))))
	end
	rendering.QualityLevel = Enum.QualityLevel.Automatic
	workspace:SetAttribute("TestDetail", nil)
end
for _, folder in workspace.World.pompom_meadow.Grounds:GetChildren() do game.CollectionService:AddTag(folder, "CatchGround") end
camera.CameraType = Enum.CameraType.Custom
return table.concat(lines, "\\n")
"""


def text(v):
    return ", ".join(f"{c:.2f}" for c in v)


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    out, night = Path(sys.argv[1]), "--night" in sys.argv
    tail = ("_night" if night else "") + ("_low" if "--low" in sys.argv else "")
    out.mkdir(parents=True, exist_ok=True)
    studio = Studio()
    try:
        push(studio, HELPERS, [])
        studio.run(f'game.ServerStorage:SetAttribute("TestProfileKey", "{PROFILE}")')
        studio.call("start_stop_play", {"is_start": True, "studio_id": studio.studio_id})
        time.sleep(12)
        studio.run(EVENT_LIB + f'debug("sky", {1500 if night else 300}) call("Controllers/GuideController", "skip") debug("set", "tutorial", 6) return 1', "Client")
        if "--low" in sys.argv:
            studio.run('workspace:SetAttribute("TestDetail", 1) task.wait(4) return 1', "Client")
        for name in [a for a in sys.argv[2:] if a[:2] != "--" and "," not in a]:
            top = studio.run(f'for _, f in game.CollectionService:GetTagged("CatchGround") do if f.Name == "{name}" and f:GetAttribute("Cover") == "fungus" then return f:GetAttribute("MaxY") + 2.5 end end return 200', "Client")
            PLACE, STAND = (code.replace("CEILING", top) for code in (PLACE_, STAND_))
            p = json.loads(studio.run(PLACE.replace("ID", name), "Client", 60))
            way, mid = (p["wx"], p["wz"]), (p["x"], p["y"], p["z"])

            def on(r, up):  # so many studs from the middle towards the open side
                return (mid[0] + way[0] * r, mid[1] + up, mid[2] + way[1] * r)

            e = p["edge"]
            views = [  # name, player, eye, look
                ("edge", on(e - 1, 0), on(e + 11, 7.5), on(e - 12, 2)),
                ("inside", on(0, 0), on(11, 7), on(-12, 1)),
                ("60", on(e - 1, 0), p["views"].get("60", [0, 99, 0, 0])[:3], on(0, 1)),
                ("120", on(e - 1, 0), p["views"].get("120", [0, 99, 0, 0])[:3], on(0, 0)),
                ("above", on(0, 0), (mid[0] + 1, mid[1] + 75, mid[2]), mid),
            ]
            if top != "200":  # in a cave everything is close
                views = [("edge", on(e - 2, 0), on(e - 4, 5), on(-8, 1)), ("inside", on(0, 0), on(8, 5), on(-10, 1)), ("back", on(0, 0), on(-e + 5, 5), on(6, 1))]
            if "--eye" in sys.argv:
                *six, label = sys.argv[sys.argv.index("--eye") + 1].split(",")
                six = list(map(float, six))
                views = [(label, on(0, 0), six[:3], six[3:])]
            if "--cost" in sys.argv:
                for which in (1, 2):
                    view = views[which]
                    studio.run(STAND.replace("AT", text(view[1]), 1).replace("TO", text(mid if which != 1 else on(-12, 0)), 1).replace("EYE", text(view[2])).replace("LOOK", text(view[3])), "Client", 40)
                    print(f"{name}, {view[0]}\n" + studio.run(COST.replace("EYE", text(view[2])).replace("LOOK", text(view[3])), "Client", 120), flush=True)
                continue
            sheet = Image.new("RGB", (1920, 1080))
            for i, (label, at, eye, look) in enumerate(views):
                studio.run(STAND.replace("AT", text(at), 1).replace("TO", text(mid if i != 1 else on(-12, 0)), 1).replace("EYE", text(eye)).replace("LOOK", text(look)), "Client", 40)
                picture = Image.open(io.BytesIO(capture(studio, "cover", list(eye), list(look), "Client"))).convert("RGB")
                picture.save(out / f"{name}_{label}{tail}.jpg", quality=90)
                small = picture.resize((960, 540) if i < 1 else (480, 270) if i > 1 else (960, 540))
                at_ = [(0, 0), (960, 0), (0, 540), (480, 540), (960, 540)][i]
                sheet.paste(small, at_)
                ImageDraw.Draw(sheet).text((at_[0] + 6, at_[1] + 4), f"{name} {label}", fill=(255, 255, 0))
            sheet.crop((0, 0, 1920, 810)).save(out / f"sheet_{name}{tail}.jpg", quality=88)
            print(name, "free lines of 15:", [v[3] for v in p["views"].values()] if p["views"] else "", "depth", round(p["deep"]), "edge", e, flush=True)
        for line in warnings(studio):
            print("log:", line[:220])
    finally:
        studio.call("start_stop_play", {"is_start": False, "studio_id": studio.studio_id})
        time.sleep(1)
        print(studio.run(CLEAN))
        studio.close()


if __name__ == "__main__":
    main()
