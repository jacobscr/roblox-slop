"""Catching in a large ground as the player sees it, with the whole screen: a trace, the catch, the grey button that shows the way.

    python tools/ground_shots.py OUT [--night] [--traces]      --traces: only a trace in every kind of cover, three pictures each
    python tools/ground_shots.py OUT at:NAME:x,y,z ...         the whole catch at these places, seen from where nothing is in the way
"""

import json
import sys
import time
from pathlib import Path

from cover_shots import FIND
from edit_shots import capture
from server_plan import CLEAN, HELPERS, PROFILE, warnings
from shots import EVENT_LIB, Camera
from sync import Studio, push

LIB = FIND.replace("CEILING", "200") + """
local dev = RS:WaitForChild("DevClient", 10)
local function look(at, towards, up, back)
	local flat = (towards - at) * Vector3.new(1, 0, 1)
	me.Character.PrimaryPart.CFrame = CFrame.lookAlong(me.Character.PrimaryPart.Position, flat.Unit)
	local camera = workspace.CurrentCamera
	camera.CameraType = Enum.CameraType.Custom
	task.wait(0.1)
	local head = me.Character.PrimaryPart.Position + Vector3.new(0, 1.5, 0)
	camera.CFrame = CFrame.lookAt(head - flat.Unit * (back or 12) + Vector3.new(0, up or 5, 0), head + flat.Unit * 6)
	task.wait(0.6)
end
"""
TRACE = LIB + """
local one = area("GROUND")
local c = (one.low + one.high) / 2
go(Vector3.new(AT), 0.6)
me:RequestStreamAroundAsync(Vector3.new(AT), 5)
local id = debug("trace")
task.wait(1)
for _, t in call("Controllers/GroundController", "getTraces") do
	if t.id == id then
		local from = t.position + (Vector3.new(AT) - t.position) * Vector3.new(1, 0, 1)
		local way = (from - t.position).Magnitude > 2 and (from - t.position).Unit or Vector3.new(1, 0, 0)
		local stand = t.position + way * 13
		go(Vector3.new(stand.X, (floor(stand.X, stand.Z, t.position.Y + 6) or t.position.Y) + 3, stand.Z), 0.6)
		look(stand, t.position)
		task.wait(2)
		return game.HttpService:JSONEncode({ t.position.X, t.position.Y, t.position.Z, stand.X, stand.Y, stand.Z })
	end
end
return "null"
"""
CATCH = LIB + """
dev:Invoke("pilot", "perfect") dev:Invoke("log") dev:Invoke("lure")
local t = os.clock()
repeat task.wait(0.05) until dev:Invoke("phase") == "PHASE" or os.clock() - t > 15
task.wait(1)
return tostring(dev:Invoke("phase"))
"""
CLEAR = LIB + """
local all = RaycastParams.new()
all.FilterDescendantsInstances = { me.Character }
local from = Vector3.new(AT)
go(from, 1)
from = me.Character.PrimaryPart.Position
local best, score = Vector3.zAxis, -1
for turn = 0, 345, 15 do
	local d = Vector3.new(math.cos(math.rad(turn)), 0, math.sin(math.rad(turn)))
	local eye, free = from - d * 14 + Vector3.new(0, 7, 0), 0
	for side = -3, 3 do
		for _, far in { 0, 10, 24 } do
			local aim = from + d * far + Vector3.new(-d.Z, 0, d.X) * side * (1 + far / 8) + Vector3.new(0, 3, 0)
			if not workspace:Raycast(eye, aim - eye, all) then free += 1 end
		end
	end
	if free > score then best, score = d, free end
end
look(from, from + best * 20, 7, 14)
return score .. " of 21 at " .. tostring(from) .. " in " .. tostring(call("Controllers/SpotController", "getCurrent"))
"""
BARE = LIB + """
go(Vector3.new(AT), 1)
look(Vector3.new(AT), Vector3.new(TO))
task.wait(1)
local seek = call("Controllers/GroundController", "getSeek")
return seek and game.HttpService:JSONEncode(seek) or "no seek"
"""


ROTATION = LIB + """
local out = {}
for _, gui in me.PlayerGui:GetDescendants() do
	if gui.Name == "Arrow" and gui:IsA("TextLabel") and gui.Visible then table.insert(out, gui.Parent.Name .. " " .. math.floor(gui.Rotation) .. " " .. math.floor(gui.AbsoluteRotation)) end
end
return table.concat(out, "; ")
"""
PLACES = {  # one ground per kind of cover, and where to stand
    "terrace_grass": "-62, 5, 62", "canopy_litter": "-30, 15, -140", "north_road": "34, 20, -158", "lake_west": "140, -20, 10",
    "drill_scree": "206, 30, 196", "spore_cave": "-220, 16, -18",
}


EYES = LIB + """
-- From where one sees the trace: near and far, the direction with a free line that looks least into plants.
local at = Vector3.new(AT)
local all = RaycastParams.new()
all.FilterDescendantsInstances = { me.Character }
local out = {}
for _, far in { 13, 38 } do
	local best, score = nil, -1
	for turn = 0, 345, 15 do
		local d = Vector3.new(math.cos(math.rad(turn)), 0, math.sin(math.rad(turn)))
		local up = if far < 20 then 6.5 else 12
		local eye = at + d * far + Vector3.new(0, up, 0)
		local ground = workspace:Raycast(at + d * far + Vector3.new(0, 30, 0), Vector3.new(0, -60, 0), all)
		local free = 0
		for side = -2, 2 do
			local aim = at + Vector3.new(-d.Z, 0, d.X) * side * 2 + Vector3.new(0, 1.5, 0)
			if not workspace:Raycast(eye, aim - eye, all) and not workspace:Raycast(aim, eye - aim, all) then free += 1 end
		end
		if free > score then best, score = eye, free end
	end
	table.insert(out, { best.X, best.Y, best.Z, score })
end
return game.HttpService:JSONEncode(out)
"""


def traces(studio, out, tail) -> None:
    only = [name for name in PLACES if name in sys.argv]
    for ground, at in PLACES.items():
        if only and ground not in only:
            continue
        spot = json.loads(studio.run(TRACE.replace("GROUND", ground).replace("AT", at), "Client", 60))
        if not spot:
            print(ground, "no trace")
            continue
        x, y, z = spot[:3]
        near, wide = json.loads(studio.run(EYES.replace("AT", f"{x}, {y}, {z}"), "Client", 40))
        for turn, eye in enumerate((near, near, near, wide)):
            (out / f"{ground}_{turn}{tail}.jpg").write_bytes(capture(studio, "trace", eye[:3], [x, y + 1, z], "Client"))
            time.sleep(0.4)
        print(ground, [round(v) for v in spot], "free lines of 5:", near[3], wide[3], flush=True)


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    out, night = Path(sys.argv[1]), "--night" in sys.argv
    out.mkdir(parents=True, exist_ok=True)
    studio = Studio()
    try:
        push(studio, HELPERS, [])
        studio.run(f'game.ServerStorage:SetAttribute("TestProfileKey", "{PROFILE}")')
        studio.call("start_stop_play", {"is_start": True, "studio_id": studio.studio_id})
        time.sleep(12)
        camera = Camera(studio, out, "night" if night else "day")
        studio.run(EVENT_LIB + f'debug("sky", {1500 if night else 300}) call("Controllers/GuideController", "skip") debug("set", "tutorial", 6) return 1', "Client")
        if "--traces" in sys.argv:
            traces(studio, out, "_night" if night else "")
        for spot in [a.split(":") for a in sys.argv if a.startswith("at:")]:  # at:NAME:x,y,z  the whole catch from a clear place
            print(spot[1], studio.run(CLEAR.replace("AT", spot[2]), "Client", 60))
            camera.shoot(f"ready_{spot[1]}")
            print(studio.run(CATCH.replace("PHASE", "Luring"), "Client", 60))
            camera.shoot(f"luring_{spot[1]}")
            print(studio.run(CATCH.replace('dev:Invoke("lure")', "").replace("PHASE", "Beaming"), "Client", 60))
            camera.shoot(f"beaming_{spot[1]}")
            time.sleep(8)
        for ground, at in () if "--traces" in sys.argv or any(a.startswith("at:") for a in sys.argv) else (("terrace_grass", "-62, 5, 62"), ("drill_scree", "206, 30, 196"), ("canopy_litter", "-30, 15, -140")):
            print(ground, studio.run(TRACE.replace("GROUND", ground).replace("AT", at), "Client", 60))
            camera.shoot(f"trace_{ground}")
            for phase in ("Luring", "Beaming"):
                print(phase, studio.run(CATCH.replace("PHASE", phase) if phase == "Luring" else CATCH.replace('dev:Invoke("lure")', "").replace("PHASE", phase), "Client", 60))
                camera.shoot(f"{phase.lower()}_{ground}")
            time.sleep(8)
        for name, at, to in () if "--traces" in sys.argv or any(a.startswith("at:") for a in sys.argv) else (("grey_village", "36, 8, 62", "0, 8, 62"), ("grey_back", "36, 8, 62", "80, 8, 62"), ("grey_market", "20, 8, 100", "20, 8, 40")):
            print(name, studio.run(BARE.replace("AT", at).replace("TO", to), "Client", 60), studio.run(ROTATION, "Client"))
            camera.shoot(name)
        for line in warnings(studio):
            print("log:", line[:220])
    finally:
        studio.call("start_stop_play", {"is_start": False, "studio_id": studio.studio_id})
        time.sleep(1)
        print(studio.run(CLEAN))
        studio.close()


if __name__ == "__main__":
    main()
