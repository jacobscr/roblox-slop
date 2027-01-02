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
        put(name, x, z, 0, foot=6, sink=1.0, keep=keep, mirror=land.POOL, glow=["c", 44, 0.35, 8])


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
            put("gh_lamp", a, b, np.degrees(np.arctan2(gx, gz)), 1.0, foot=1, keep=2, light=[24, 1.5])


@group("camp")
def camp() -> None:
    """Slate Camp, first part: two tents look at the water, the grinder's bench stands between them, lanterns show the way."""
    put("gh_tent", 15, 109, 12, 1.0, foot=5, sink=0.1, keep=9, light=[22, 1.8])
    put("gh_tent", 30, 103, -14, 1.0, foot=5, sink=0.1, keep=9, light=[22, 1.8])
    put("gh_grinder", 23, 117, 170, 1.0, foot=2, keep=5)
    lamps((4, 99), (-27, 92), (-52, 72), (-66, 42), (38, 76), (60, 58), (-22, 126))


@group("shell")
def shell() -> None:
    """Broken slate faces on the inner wall of the geode, in two rows; the upper row hangs out over the lower one."""
    for points in land.SHELL:
        line = land.curve(points, step=1.0)
        far = np.concatenate([[0], np.cumsum([np.hypot(b[0] - a[0], b[1] - a[1]) for a, b in zip(line, line[1:])])])
        for row, lift in ((0, 0), (1, 25), (2, 46)):
            start = 9 + 11 * (row % 2)
            for s in np.arange(start - 3 + (16 if line[0][1] > 130 else 0), far[-1] - 4, 18):  # the camp stays in sight from the arrival
                i = int(np.argmin(np.abs(far - s)))
                x, z, top = line[i]
                a, b = line[max(i - 4, 0)], line[min(i + 4, len(line) - 1)]
                nx, nz = b[1] - a[1], -(b[0] - a[0])
                if nx * (2 - x) + nz * (32 - z) < 0:
                    nx, nz = -nx, -nz
                long = np.hypot(nx, nz)
                nx, nz = nx / long, nz / long
                side = ("e" if nx > 0 else "w") if abs(nx) > abs(nz) else ("s" if nz > 0 else "n")
                floor = read(R["floor0"], x + nx * 12, z + nz * 12)
                if lift > top - floor - 16:
                    continue
                inward = -(9 - 20 * float(land.smooth(4, 62, lift + 12)) ** 1.25) * min(1, 0.2 + min(s, far[-1] - s) / 22) - 3.5
                put(f"gh_slate_wall_{side}", x + nx * inward, z + nz * inward, RNG.uniform(-7, 7), RNG.uniform(0.86, 1.1), y=floor + lift - 1.5, keep=6 if row == 0 else None)

    # the broken ends of the wall: what one sees on arrival, and the cliff on both sides of the fall
    for side, x, z, lift, s in (("s", -76, 126, 0, 1.0), ("s", -90, 121, 24, 1.1), ("w", 22, 158, 24, 1.0), ("w", -13, 153, 0, 0.42), ("w", -11, 153, 12, 0.5), ("w", -8, 153, 25, 0.5), ("s", -92, 29, 0, 0.9), ("s", -90, 26, 24, 1.0), ("n", 97, 92, 0, 0.8), ("n", 94, 92, 20, 0.9), ("s", 34, -46, 0, 0.9), ("s", 80, -30, 0, 1.0), ("s", 74, -40, 24, 1.0), ("s", 40, -56, 24, 1.0)):
        put(f"gh_slate_wall_{side}", x, z, RNG.uniform(-6, 6), s, y=read(R["floor0"], x, z) * (1 if z > 0 else 0) + (0 if z > 0 else 9) + lift - 1.5)


@group("sample")
def sample() -> None:
    # violet: the old crystals that lean out of the foot of the western wall
    put("gh_violet_a", -66, 1, 62, 1.75, foot=4, sink=1.5, keep=10, glow=["v", 34, 0.9, 7])
    put("gh_violet_b", -60, -20, 50, 1.9, foot=3, sink=1, keep=7)
    put("gh_violet_a", 27, -62, -20, 1.6, foot=4, sink=1.5, keep=9, glow=["v", 30, 0.8, 7])
    put("gh_slate_a", -66, 22, 0, 0.8, foot=3, sink=1, keep=7)
    # cyan: in the cracks at the foot of the Sisters and along the shore
    put("gh_cyan_a", -36, -6, 0, 1.0, foot=2, keep=5, glow=["c", 16, 0.5, 2])
    put("gh_cyan_a", 48, 54, 150, 0.9, foot=2, keep=5)
    for x, z, yaw, s in ((-44, 66, 0, 1.0), (-38, 70, 90, 0.7), (24, 74, 20, 0.9)):
        put("gh_cyan_b", x, z, yaw, s, foot=1, keep=3)
    for x, z, yaw in ((-50, 62, 10), (20, 77, 200), (44, 60, 80), (-34, 74, 140)):
        if way(x, z) > 1:
            put("gh_cyan_c", x, z, yaw, 1.0, foot=0.5, keep=2)
    # mushrooms: damp ground north-west of the camp, beside the way to the grove
    put("gh_cap_a", -69, 70, 20, 1.0, foot=3, keep=8, glow=["g", 30, 0.6, 22])
    put("gh_cap_b", -61, 88, 120, 1.05, foot=2, keep=5, glow=["g", 18, 0.5, 12])
    put("gh_cap_b", -72, 90, 250, 0.85, foot=2, keep=5)
    for x, z, yaw, s in ((-61, 73, 0, 1.0), (-69, 78, 90, 0.8), (-72, 58, 200, 1.1)):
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
local BODY = M.SmoothPlastic
local LOOK = { -- material, transparency, colour by day, colour by night
	_core = { M.Neon, 0, rgb(150, 156, 160), rgb(205, 212, 215) },
	_body = { BODY, 0 },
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
	for _, piece in { "", "_rock", "_core", "_body", "_lamp", "_gills", "_wood", "_leaves", "_metal", "_fabric", "_glow", "_flesh" } do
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
		local hard = not boxes and (piece == "" or piece == "_rock" or piece == "_wood" or piece == "_metal" or piece == "_body") and not row.soft
		local source = Models.original(row.n .. piece)
		local part = Models.put(holder, row.n .. piece, at, row.s, { solid = hard, shadow = piece ~= "_core" and piece ~= "_lamp" and piece ~= "_gills" })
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
		if row.mirror and piece ~= "_rock" then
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

PAINT = """
-- the picture inside the crystals (tools/paint/crystal_murk.py), not uploaded: gone with the preview
local A, E = game:GetService("AssetService"), game:GetService("EncodingService")
local function image(first, last)
	local pixels, at = buffer.create(1024 * 1024 * 4), 0
	for index = first, last do
		local rgb = E:Base64Decode(buffer.fromstring(game.ServerStorage.PaintRun[tostring(index)].Value))
		for i = 0, buffer.len(rgb) - 1, 3 do
			buffer.writeu32(pixels, at, 0xFF000000 + buffer.readu16(rgb, i) + buffer.readu8(rgb, i + 2) * 0x10000)
			at += 4
		end
	end
	local one = A:CreateEditableImage({ Size = Vector2.new(1024, 1024) })
	one:WritePixelsBuffer(Vector2.zero, Vector2.new(1024, 1024), pixels)
	return Content.fromObject(one)
end
local murk = image(1, %d)
local n = 0
for _, d in workspace.World.glimmer_hollow:GetDescendants() do
	if d:IsA("MeshPart") and d.Material ~= Enum.Material.Neon and (d.Name:find("_body$") or d.Name:find("^gh_.*_mirror$")) and not d.Name:find("shards") then
		d.TextureContent = murk -- a SurfaceAppearance shows nothing when its picture is not uploaded
		n += 1
	end
end
game.ServerStorage.PaintRun:Destroy()
return n .. " crystals painted"
"""


def paint(studio, folder: Path) -> None:
    import base64
    from PIL import Image
    from upload_paints import SKY_PART, SKY_PARTS, SKY_ROWS, SKY_START
    rgb = Image.open(folder / "murk.png").convert("RGB").tobytes()
    step = 1024 * 3 * SKY_ROWS
    rows = [SKY_PART % (i + 1, base64.b64encode(rgb[at:at + step]).decode()) for i, at in enumerate(range(0, len(rgb), step))]
    studio.run(SKY_START)
    for i in range(0, len(rows), SKY_PARTS):
        studio.run("".join(rows[i:i + SKY_PARTS]) + 'return "strips"')
    print(studio.run(PAINT % len(rows)))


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
        if what == "paint":
            paint(studio, Path(names[0]))
            return
        rows = base.plan(names)
        print(studio.run(empty % (" ".join(names or base.GROUPS), "true")))
        for start in range(0, len(rows), 60):
            print(studio.run(PLACE % json.dumps(rows[start:start + 60])))
    finally:
        studio.close()


if __name__ == "__main__":
    main()
