--!nocheck
-- python tools/sync.py --run tools/check_cover.luau
-- Every clump of the tall cover of ALL catch grounds (world/MeadowGrounds), also of those that are not built yet: how far do its
-- leaves reach over a way? And is there enough cover in every ground? Last line: COVER OK or COVER NOT OK.
local LEAN = 0.5 -- studs of leaf tips that may hang over the edge of a way
local ServerStorage = game:GetService("ServerStorage")
local shared = game:GetService("ReplicatedStorage").StarPals.Shared:Clone()
local Cover, GroundCover, GroundMap = require(shared.Logic.Cover), require(shared.Logic.GroundCover), require(shared.Logic.GroundMap)
local builders = ServerStorage.StarPalsWorld:Clone()
builders.Parent = ServerStorage
local good, Site = pcall(require, builders.pompom_meadow)
local good2, list = pcall(require, builders.MeadowGrounds)
builders:Destroy()
assert(good and good2, Site)
local models = game.ReplicatedStorage.StarPals.Assets.GroundCover

local segments = {}
for _, way in Site.ways do
	for n = 1, #way.points - 1 do
		table.insert(segments, { way.points[n], way.points[n + 1], way.half, way.kind })
	end
end
local function wayAway(x, z, low, high)
	local best, kind = math.huge, ""
	for _, s in segments do
		local a, b = Vector2.new(s[1].X, s[1].Z), Vector2.new(s[2].X, s[2].Z)
		local d = b - a
		local t = math.clamp((Vector2.new(x, z) - a):Dot(d) / math.max(d:Dot(d), 0.01), 0, 1)
		local height = s[1].Y + (s[2].Y - s[1].Y) * t
		if height > low - 6 and height < high + 6 then -- a bridge high above is no way here
			local away = (Vector2.new(x, z) - a - d * t).Magnitude - s[3]
			if away < best then
				best, kind = away, s[4]
			end
		end
	end
	return best, kind
end

local rows, bad = {}, 0
for _, area in list do
	if not Cover.STYLES[area.cover] then
		continue
	end
	local points = {}
	for n = 1, #area.outline, 2 do
		table.insert(points, Vector2.new(area.outline[n], area.outline[n + 1]))
	end
	local ground = GroundMap.ground(area.id, "", "", points, area.low, area.high)
	local areas = { { cover = area.cover, ground = ground } }
	local count, over, worst, where, room = 0, 0, 0, "", math.huge
	local cell = GroundCover.CELL
	for i = ground.low.X // cell, ground.high.X // cell do
		for k = ground.low.Y // cell, ground.high.Y // cell do
			local plan = Cover.extend(GroundCover.plan(i, k), i, k, areas, {})
			for _, item in plan.items do
				local clump = plan.clumps[item.clump]
				if clump.cover == nil then
					continue
				end
				count += 1
				for ring = 1, 3 do
					local kind, size = Cover.look(area.cover, item, ring)
					local part = models:FindFirstChild(kind)
					if part == nil then
						continue
					end
					local reach = math.max(part.Size.X, part.Size.Z) / 2 * Cover.KINDS[kind].sizes[size]
					local away, way = wayAway(clump.x, clump.z, area.low, area.high)
					room = math.min(room, away - reach)
					if reach - away > LEAN and (ring == 3 or reach - away > 1.5) then
						over += 1
						if reach - away > worst then
							worst, where = reach - away, `{kind} at ({math.round(clump.x)}, {math.round(clump.z)}), {way}, ring {ring}`
						end
					end
				end
			end
		end
	end
	if over > 0 then
		bad += 1
	end
	table.insert(rows, string.format("%-16s %-6s %4d clumps, %5.1f sq studs each, closest to a way %.1f, over a way %d %s", area.id, area.cover, count, ground.area / math.max(count, 1), room, over, if over > 0 then string.format("worst %.1f %s", worst, where) else ""))
end
shared:Destroy()
return table.concat(rows, "\n") .. "\n" .. (if bad == 0 then "COVER OK" else "COVER NOT OK")
