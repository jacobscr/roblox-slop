"""Crystal Hollow: where everything stands. Heights come from land.py, the tools (put, spread, check ...) from tools/dunes4/layout.py.

  python tools/hollow4/layout.py place [group ...]     builds World.glimmer_hollow.Quarters.<group> again (models from ServerStorage.StarPalsModels)
  python tools/hollow4/layout.py check                 without Studio: overlaps, ways, water, slopes
  python tools/hollow4/layout.py clear                 all groups away

Yaw 0 keeps the dip of the beds: slate models are never turned by more than a few degrees.
"""

import importlib.util
import json
import sys
from pathlib import Path

import numpy as np

sys.path[:0] = [str(Path(__file__).parent.parent), str(Path(__file__).parent)]
import land  # noqa: E402

sys.modules["relief"] = land  # the tools below read the land of this place
spec = importlib.util.spec_from_file_location("dunes_layout", Path(__file__).resolve().parents[1] / "dunes4" / "layout.py")
base = importlib.util.module_from_spec(spec)
spec.loader.exec_module(base)
base.GROUPS.clear()
put, spread, group, ground, slope, over, read, taken, KEEP, R, RNG = base.put, base.spread, base.group, base.ground, base.slope, base.over, base.read, base.taken, base.KEEP, base.R, base.RNG
AT = (0, 0, 3000)
way = lambda x, z: read(R["way"], x, z)
dry = lambda x, z: over(x, z) > 0.8 and read(R["edge"], x, z) < -9


@group("sisters")
def sisters() -> None:
    for name, x, z, keep in (("gh_sister_a", 1, -23, 15), ("gh_sister_b", -25, -18, 11), ("gh_sister_c", 25, -18, 11)):
        put(name, x, z, 0, foot=6, sink=1.0, keep=keep, mirror=land.POOL)


@group("sample")
def sample() -> None:
    put("gh_violet_a", -76, 6, 0, 1.0, foot=3, keep=8)
    put("gh_violet_a", -84, -22, 20, 1.15, foot=3, keep=8)
    put("gh_violet_b", -70, 18, 30, 1.0, foot=2, keep=6)
    put("gh_violet_b", -74, -8, -20, 0.8, foot=2, keep=6)
    put("gh_cyan_a", -46, -8, 0, 1.0, foot=2, keep=5)
    put("gh_cyan_a", 46, 52, 150, 0.9, foot=2, keep=5)
    put("gh_cyan_b", 40, 62, 0, 1.0, foot=1, keep=3)
    for x, z, yaw in ((-36, 72, 0), (-20, 78, 90), (6, 78, 200), (26, 72, 20)):
        put("gh_cyan_b", x, z, yaw, 0.9, foot=1, keep=3)
    for x, z in ((52, 84), (58, 80), (47, 90), (57, 89), (64, 84), (52, 96)):
        put("gh_shards_a" if x % 2 else "gh_shards_b", x, z, RNG.uniform(0, 360), 1.0, lie=True, keep=4)


PLACE = """
local Models = require(game.ServerStorage.StarPalsWorld.Models:Clone())
local facts = require(game.ServerStorage.StarPalsWorld.ModelFacts:Clone())
local CollectionService = game:GetService("CollectionService")
local world, M, rgb = workspace.World.glimmer_hollow, Enum.Material, Color3.fromRGB
local all = world.Quarters
local LOOK = { -- material, transparency, colour by day, colour by night
	_core = { M.Neon, 0, rgb(150, 156, 166), rgb(205, 212, 222) },
	_shell = { M.Glass, 0.62, rgb(255, 255, 255), rgb(255, 255, 255) },
	_rock = { M.Slate, 0 },
	_lamp = { M.Neon, 0, rgb(255, 196, 120), rgb(255, 180, 100) },
	_gills = { M.Neon, 0, rgb(120, 150, 150), rgb(185, 215, 210) },
}
local missing, count = {}, 0
for _, row in game.HttpService:JSONDecode([==[%s]==]) do
	local folder, about = all[row.g], facts[row.n]
	local boxes = about and #about.colliders > 0
	local at = CFrame.new(row.p[1], row.p[2], 3000 + row.p[3])
	if row.up then
		local up = Vector3.new(row.up[1], row.up[2], row.up[3])
		at = CFrame.fromMatrix(at.Position, up:Cross(Vector3.zAxis).Unit, up)
	end
	at *= CFrame.Angles(0, math.rad(row.yaw), 0)
	local pieces = {}
	for _, piece in { "", "_rock", "_core", "_shell", "_lamp", "_gills", "_wood", "_leaves", "_metal", "_fabric", "_glow", "_flesh" } do
		if Models.has(row.n .. piece) then table.insert(pieces, piece) end
	end
	if #pieces == 0 then missing[row.n] = true continue end
	local holder = folder
	if #pieces > 1 or boxes then
		holder = Instance.new("Model")
		holder.Name = row.n
		holder.ModelStreamingMode = Enum.ModelStreamingMode.Atomic
		holder.Parent = folder
	end
	local biggest
	for _, piece in pieces do
		local look = LOOK[piece]
		local hard = not boxes and (piece == "" or piece == "_rock" or piece == "_wood" or piece == "_metal" or piece == "_core") and not row.soft
		local source = Models.original(row.n .. piece)
		local part = Models.put(holder, row.n .. piece, at, row.s, { solid = hard, shadow = piece ~= "_shell" and piece ~= "_lamp" and piece ~= "_gills" })
		part.Material = if look then look[1] else source.Material
		if look then
			part.Transparency = look[2]
			if look[3] then
				part.Color = look[3]
				part:SetAttribute("Day", look[3])
				part:SetAttribute("Night", look[4])
			end
		end
		if row.tint then part.Color = rgb(row.tint[1], row.tint[2], row.tint[3]) end
		if row.mirror and piece == "_core" then
			local twin = part:Clone()
			local p = at.Position
			local low = CFrame.new(p.X, 2 * row.mirror - p.Y, p.Z) * CFrame.Angles(math.pi, 0, 0) * at.Rotation
			twin.Name = row.n .. "_mirror"
			twin.CanCollide, twin.CanQuery, twin.CanTouch, twin.CastShadow = false, false, false, false
			twin.CFrame = low * at:ToObjectSpace(part.CFrame)
			twin.Parent = folder
		end
		if piece == "_lamp" and row.light then
			local lamp = Instance.new("PointLight")
			lamp.Color, lamp.Range, lamp.Shadows = rgb(255, 184, 108), row.light[1], false
			lamp:SetAttribute("Day", row.light[2] * 0.7) lamp:SetAttribute("Night", row.light[2])
			lamp.Brightness = row.light[2]
			lamp.Parent = part
		end
		if not biggest or part.Size.Magnitude > biggest.Size.Magnitude then biggest = part end
		count += 1
	end
	if row.glow then -- soft light of a crystal or a cap on the ground around it: colour, range, brightness, studs above the foot
		local carrier = Instance.new("Attachment")
		carrier.Parent = biggest
		carrier.WorldPosition = at.Position + Vector3.yAxis * (row.glow[4] or 4)
		local lamp = Instance.new("PointLight")
		lamp.Color, lamp.Range, lamp.Shadows = (if row.glow[1] == "v" then rgb(168, 120, 230) elseif row.glow[1] == "g" then rgb(120, 220, 200) else rgb(96, 204, 224)), row.glow[2], false
		lamp:SetAttribute("Day", row.glow[3] * 0.6) lamp:SetAttribute("Night", row.glow[3])
		lamp.Brightness = row.glow[3]
		lamp.Parent = carrier
	end
	if boxes then
		for _, box in about.colliders do
			local part = Instance.new("Part")
			part.Name = if box.walk then "Walk" else "Solid"
			part.Anchored, part.CanTouch, part.CastShadow, part.Transparency = true, false, false, 1
			part.Size = Vector3.new(box.size[1], box.size[2], box.size[3]) * row.s
			local turn = box.turn or { box.tilt or 0, box.yaw or 0, 0 }
			part.CFrame = at * CFrame.new(Vector3.new(box.at[1], box.at[2], box.at[3]) * row.s) * CFrame.fromOrientation(math.rad(turn[1]), math.rad(turn[2]), math.rad(turn[3]))
			part.Parent = holder
			if box.walk then CollectionService:AddTag(part, "SP_Ground") end
		end
	end
	if holder ~= folder then
		holder.PrimaryPart = biggest
		biggest.PivotOffset = biggest.CFrame:ToObjectSpace(at)
	end
end
local names = {} for name in missing do table.insert(names, name) end
return count .. " parts, missing: " .. table.concat(names, " ")
"""


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    what, names = sys.argv[1], sys.argv[2:]
    if what == "check":
        base.check(base.plan(names))
        return
    from sync import Studio
    studio = Studio()
    empty = base.EMPTY.replace("pompom_dunes", "glimmer_hollow")
    try:
        if what == "clear":
            print(studio.run(empty % (" ".join(names or base.GROUPS), "false")))
            return
        rows = base.plan(names)
        print(studio.run(empty % (" ".join(names or base.GROUPS), "true")))
        for start in range(0, len(rows), 60):
            print(studio.run(PLACE % json.dumps(rows[start:start + 60])))
    finally:
        studio.close()


if __name__ == "__main__":
    main()
