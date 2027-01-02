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


def lamps(*places) -> None:
    """Lantern posts stand beside the way, their arm hangs over it."""
    for x, z in places:
        best = None
        for dx in np.arange(-9, 9.1, 0.75):
            for dz in np.arange(-9, 9.1, 0.75):
                a, b = x + dx, z + dz
                if 1.0 < way(a, b) < 2.6 and dry(a, b) and slope(a, b) < 0.5 and not taken(a, b, 1.5):
                    far = np.hypot(dx, dz)
                    if best is None or far < best[0]:
                        best = far, a, b
        if best:
            _, a, b = best
            gx, gz = way(a + 3, b) - way(a - 3, b), way(a, b + 3) - way(a, b - 3)
            put("gh_lamp", a, b, np.degrees(np.arctan2(gx, gz)), 1.0, foot=1, keep=2, light=[20, 0.8])


@group("camp")
def camp() -> None:
    """Slate Camp, first part: two tents look at the water, the grinder's bench stands between them, lanterns show the way."""
    put("gh_tent", 15, 109, 12, 1.0, foot=5, sink=0.1, keep=9, light=[16, 0.9])
    put("gh_tent", 30, 103, -14, 1.0, foot=5, sink=0.1, keep=9, light=[16, 0.9])
    put("gh_grinder", 23, 117, 170, 1.0, foot=2, keep=5)
    lamps((4, 99), (-27, 92), (-52, 72), (-66, 42), (38, 76), (60, 58), (-22, 126))


@group("sample")
def sample() -> None:
    # violet: the old crystals that lean out of the slate slope west of the water
    put("gh_slate_wall", -88, -14, 8, 0.9, foot=4, sink=3, keep=12)
    put("gh_slate_a", -76, 14, -6, 0.9, foot=3, sink=1, keep=8)
    put("gh_violet_a", -79, 0, 12, 1.15, foot=3, keep=7, glow=["v", 26, 1.2, 5])
    put("gh_violet_b", -70, -10, 30, 1.0, foot=2, keep=5)
    put("gh_violet_b", -66, 16, -20, 0.75, foot=2, keep=4)
    steep = lambda x, z: 0.55 < slope(x, z) < 2.2 and dry(x, z)
    spread(["gh_slate_a", "gh_slate_wall"], 9, (-118, -52, -62, 34), 13, steep, (0.8, 1.35), 14, sink=3.0, way=9, keep=7, room=1)
    spread(["gh_slate_a", "gh_slate_b"], 6, (34, -60, 84, -24), 11, steep, (0.8, 1.2), 14, sink=2.0, way=8, keep=6, room=1)
    # cyan: in the cracks at the foot of the Sisters and along the shore
    put("gh_cyan_a", -36, -6, 0, 1.0, foot=2, keep=5, glow=["c", 18, 1.1, 3])
    put("gh_cyan_a", 48, 54, 150, 0.9, foot=2, keep=5)
    for x, z, yaw, s in ((-44, 66, 0, 1.0), (-38, 70, 90, 0.7), (24, 74, 20, 0.9)):
        put("gh_cyan_b", x, z, yaw, s, foot=1, keep=3)
    for x, z, yaw in ((-50, 62, 10), (20, 77, 200), (44, 60, 80), (-34, 74, 140)):
        if way(x, z) > 1:
            put("gh_cyan_c", x, z, yaw, 1.0, foot=0.5, keep=2)
    # mushrooms: damp ground north-west of the camp, beside the way to the grove
    put("gh_cap_a", -72, 64, 20, 1.0, foot=3, keep=8, glow=["g", 30, 0.6, 22])
    put("gh_cap_b", -62, 84, 120, 1.05, foot=2, keep=5, glow=["g", 18, 0.5, 12])
    put("gh_cap_b", -80, 82, 250, 0.85, foot=2, keep=5)
    for x, z, yaw, s in ((-61, 73, 0, 1.0), (-69, 78, 90, 0.8), (-84, 70, 200, 1.1)):
        put("gh_cap_c", x, z, yaw, s, foot=1, keep=3)
    for x, z in ((-64, 66), (-66, 71), (-56, 80)):
        put("gh_cap_d", x, z, RNG.uniform(0, 360), 1.0, foot=0.5, keep=1)
    # catch field: crystal stalks between the way to the cut and the slope
    inside = lambda x, z: 2 < way(x, z) and dry(x, z) and slope(x, z) < 0.45 and ((x - 62) / 20) ** 2 + ((z - 88) / 13) ** 2 < 1
    spread(["gh_shards_a", "gh_shards_b"], 17, (40, 74, 84, 102), 6.2, inside, (0.85, 1.15), 180, lie=True, way=2.5, keep=3, room=1)
    spread(["gh_fern_a", "gh_fern_b"], 16, (-92, 56, -46, 92), 4.4, lambda x, z: dry(x, z) and slope(x, z) < 0.5, (0.85, 1.25), 180, way=1.5, keep=1.5, room=0.5)
    spread(["gh_slate_scree"], 3, (-70, 18, -46, 34), 9, lambda x, z: dry(x, z) and slope(x, z) < 0.6, (0.7, 0.9), 15, lie=True, way=5, keep=4)
    spread(["gh_slate_b"], 4, (40, -40, 74, 60), 14, lambda x, z: dry(x, z) and slope(x, z) < 0.6, (0.6, 0.9), 12, sink=0.8, way=6, keep=5)
    # reed: shallow bays, never where the way meets the water
    for x, z in ((-40, 48), (-44, 42), (-36, 54), (40, 44), (43, 37)):
        put("gh_reed", x, z, RNG.uniform(0, 360), 1.0, y=max(ground(x, z), land.POOL - 1.2), keep=2)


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
	_lamp = { M.Neon, 0, rgb(225, 205, 180), rgb(255, 226, 196) },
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
		if piece == "_core" and row.n:find("shards") then
			part.Color = rgb(150, 156, 166)
			part:SetAttribute("Day", part.Color) part:SetAttribute("Night", rgb(180, 188, 198))
		end
		if piece == "_core" and row.n:find("violet") then
			part.Color = rgb(198, 186, 196)
			part:SetAttribute("Day", part.Color) part:SetAttribute("Night", rgb(232, 220, 230))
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
