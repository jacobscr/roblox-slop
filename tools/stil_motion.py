"""Films the animals of the style sample frame by frame in Edit (previews do not exist in a playtest).

  python tools/stil_motion.py OUT.gif FRAMES SECONDS x,y,z,x,y,z
"""
import io
import sys
import time

from PIL import Image

from edit_shots import capture
from stil import AT
from sync import Studio

PREPARE = """
local run = game.ServerStorage:FindFirstChild("StilMotion") if run then run:Destroy() end
run = game.ServerStorage.StarPalsWorld:Clone() run.Name = "StilMotion" run.Parent = game.ServerStorage
return "ok"
"""
POSE = """
local run = game.ServerStorage.StilMotion
local Sample, Rig = require(run.stilprobe), require(run.Rig)
local t, origin = %f, Vector3.new(-3000, 0, -3000)
local params = RaycastParams.new() params.FilterType = Enum.RaycastFilterType.Include params.FilterDescendantsInstances = { workspace.Terrain }
local function ground(x, z) local hit = workspace:Raycast(Vector3.new(x, 100, z), Vector3.new(0, -200, 0), params) return hit.Position.Y, hit.Normal end
local WALK = { ridgeback = 2.6, glider = 5 }
for _, model in workspace.World.stilprobe.Things:GetChildren() do
	local index = model:GetAttribute("Index")
	if not index then continue end
	local one = Sample.herd[index]
	local parts = {} for _, p in model:GetChildren() do parts[p.Name] = p end
	local animal = { model = model, species = one.species, parts = parts, scale = one.scale or 1 }
	local turn = CFrame.Angles(0, math.rad(one.yaw), 0)
	local at = origin + Vector3.new(one.x, 0, one.z) + turn.LookVector * (if one.moving then WALK[one.species] or 0 else 0) * t
	local when = t + (one.t or index * 0.37)
	if one.y then
		Rig.pose(animal, CFrame.new(at.X, one.y, at.Z) * turn * CFrame.Angles(0, 0, math.rad(one.roll or 0)), when, true)
	else
		local e, w, s, n = ground(at.X + 2.4, at.Z), ground(at.X - 2.4, at.Z), ground(at.X, at.Z + 2.4), ground(at.X, at.Z - 2.4)
		local up = Vector3.yAxis:Lerp(Vector3.new(0, s - n, 4.8):Cross(Vector3.new(4.8, e - w, 0)).Unit, 0.9).Unit
		local place = Vector3.new(at.X, (ground(at.X, at.Z)), at.Z)
		local frame = CFrame.fromMatrix(place, turn.LookVector:Cross(up).Unit, up)
		Rig.pose(animal, frame, when, one.moving == true)
		Rig.pose(animal, frame - Vector3.new(0, Rig.gap(animal, function(x, z) return (ground(x, z)) end), 0), when, one.moving == true)
	end
end
return "ok"
"""


def main() -> None:
    out, count, seconds, view = sys.argv[1], int(sys.argv[2]), float(sys.argv[3]), [float(n) for n in sys.argv[4].split(",")]
    eye, to = [a + b for a, b in zip(AT, view[:3])], [a + b for a, b in zip(AT, view[3:])]
    studio = Studio()
    frames = []
    try:
        print(studio.run(PREPARE))
        studio.run(POSE % 0.0)
        capture(studio, "motion", eye, to)
        time.sleep(2)
        for index in range(count):
            answer = studio.run(POSE % (index * seconds / count))
            assert "ok" in str(answer), answer
            frames.append(Image.open(io.BytesIO(capture(studio, "motion", eye, to))).convert("RGB").resize((960, 504)))
        studio.run('game.ServerStorage.StilMotion:Destroy() return 1')
    finally:
        studio.close()
    frames[0].save(out, save_all=True, append_images=frames[1:], duration=int(seconds / count * 1000), loop=0)
    print(len(frames), "frames")


if __name__ == "__main__":
    main()
