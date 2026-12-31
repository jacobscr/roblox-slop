--!strict
-- Sugar Lake, all builders of the district in one table. Edit mode only.
--   local Lake = require(world.meadow3.lake)
--   Lake.Lighthouse.build(parent, at, { seed = 3 })
--   Lake.preview(workspace)      everything in rows, 60 studs apart, each with its name above it
-- Numbers, attach points and critique: docs/welt/meadow3/lake.md

local World = script.Parent.Parent
local Kit = require(World.Kit)

local Util = require(script.Util)
local Lighthouse = require(script.Lighthouse)
local Boardwalk = require(script.Boardwalk)
local SeaStacks = require(script.SeaStacks)
local Grotto = require(script.Grotto)
local Water = require(script.Water)
local Props = require(script.Props)
local Cover = require(script.Cover)

local v3 = Vector3.new

local Lake = {
	Util = Util,
	Lighthouse = Lighthouse,
	Boardwalk = Boardwalk,
	SeaStacks = SeaStacks,
	Grotto = Grotto,
	Water = Water,
	Props = Props,
	Cover = Cover,
}

-- A name above a piece, for the gallery only.
local function label(parent: Instance, position: Vector3, text: string)
	local carrier = Kit.carrier(parent, "GalleryLabel", CFrame.new(position))
	local gui = Instance.new("BillboardGui")
	gui.Size = UDim2.fromOffset(260, 36)
	gui.AlwaysOnTop = true
	gui.MaxDistance = 400
	gui.Adornee = carrier
	local line = Instance.new("TextLabel")
	line.Size = UDim2.fromScale(1, 1)
	line.BackgroundTransparency = 1
	line.TextScaled = true
	line.TextColor3 = Kit.INK
	line.TextStrokeColor3 = Kit.WHITE
	line.TextStrokeTransparency = 0.2
	line.Text = text
	line.Parent = gui
	gui.Parent = carrier
end

type Show = { name: string, room: number, high: number, build: (Instance, CFrame) -> Instance }

-- Lays a row along +X; `room` is the width a piece gets.
local function row(folder: Folder, origin: CFrame, list: { Show })
	local x = 0
	for _, show in list do
		local at = origin * CFrame.new(x + show.room / 2, 0, 0)
		local made = show.build(folder, at)
		local count = made:GetAttribute("PartCount")
		label(folder, (at * CFrame.new(0, show.high, 0)).Position, `{show.name} ({count or "?"})`)
		x += show.room
	end
end

-- Builds the gallery into a folder "LakeGallery" under `parent`; an older gallery there is replaced.
-- The floor lies just below the water line, feet of rocks and stilts go into it.
-- Row 1 (z 0): landmark and set pieces. Row 2 (z -110): water. Rows 3 and 4 (z -170, -200): props.
function Lake.preview(parent: Instance, origin: CFrame?): Folder
	local old = parent:FindFirstChild("LakeGallery")
	if old then
		old:Destroy()
	end
	local home = origin or CFrame.identity
	local folder = Kit.folder(parent, "LakeGallery")
	local size = v3(500, 1, 300)
	Kit.part(folder, "GalleryFloor", "Block", size, home * CFrame.new(240, -0.9, -100), Util.C.lakebed, { collide = true })

	row(folder, home, {
		{ name = "Lighthouse", room = 90, high = 92, build = function(where: Instance, at: CFrame) return Lighthouse.build(where, at) end },
		{ name = "Sea stack 20", room = 26, high = 28, build = function(where, at) return SeaStacks.stack(where, at, { size = 20, seed = 2 }) end },
		{ name = "Sea stack 35", room = 32, high = 48, build = function(where, at) return SeaStacks.stack(where, at, { size = 35, seed = 5 }) end },
		{ name = "Sea stack 50", room = 40, high = 66, build = function(where, at) return SeaStacks.stack(where, at, { size = 50, seed = 7 }) end },
		{ name = "Rock arch", room = 56, high = 40, build = function(where, at) return SeaStacks.arch(where, at, { seed = 3 }) end },
		{ name = "Boardwalk set", room = 44, high = 20, build = function(where, at) return Boardwalk.build(where, at * CFrame.new(4, 3.5, 6)) end },
		{ name = "Water steps", room = 20, high = 12, build = function(where, at) return Boardwalk.stairs(where, at * CFrame.new(0, 3.5, 0)) end },
		{ name = "Grotto room", room = 52, high = 24, build = function(where, at) return Grotto.room(where, at) end },
		{ name = "Grotto entrance", room = 36, high = 36, build = function(where, at) return Grotto.entrance(where, at * CFrame.new(0, 12, 0)) end },
		{
			name = "Bubble tunnel", room = 30, high = 14,
			build = function(where, at)
				local points = {}
				for _, spot in { v3(0, 0.6, 20), v3(4, 0.6, -4), v3(-4, 1.6, -28) } do
					table.insert(points, (at * CFrame.new(spot)).Position)
				end
				return Grotto.tunnel(where, points, Random.new(4))
			end,
		},
	} :: { Show })

	row(folder, home * CFrame.new(0, 0, -110), {
		{ name = "Sugar falls 30", room = 50, high = 38, build = function(where: Instance, at: CFrame) return Water.waterfall(where, at, { height = 30, width = 20 }) end },
		{ name = "Sugar falls 14", room = 36, high = 20, build = function(where, at) return Water.waterfall(where, at, { height = 14, width = 14, seed = 6 }) end },
		{ name = "Cloud spill", room = 54, high = 58, build = function(where, at) return Water.outflow(where, at * CFrame.new(0, 48, 0)) end },
		{ name = "Lake surface", room = 70, high = 8, build = function(where, at) return Water.surface(where, at, Vector2.new(60, 40)) end },
		{
			name = "Stepping stones", room = 50, high = 8,
			build = function(where, at)
				local points = { (at * CFrame.new(-20, 0, 8)).Position, (at * CFrame.new(2, 0, -4)).Position, (at * CFrame.new(20, 0, 4)).Position }
				return Water.steppingStones(where, points, Random.new(8))
			end,
		},
		{
			name = "Shore foam", room = 50, high = 8,
			build = function(where, at)
				local points = { (at * CFrame.new(20, 0, 6)).Position, (at * CFrame.new(0, 0, 0)).Position, (at * CFrame.new(-20, 0, 6)).Position }
				return Water.shoreFoam(where, points, Random.new(9))
			end,
		},
		{ name = "Shore cover", room = 26, high = 8, build = function(where, at) return Cover.build(where, at) end },
	} :: { Show })

	local props: { Show } = {}
	for _, entry in Props.FAMILIES do
		local build = (Props :: any)[entry.name] :: Props.Builder
		for variant = 1, entry.variants do
			table.insert(props, {
				name = `{entry.name} {variant}`, room = 20, high = 12,
				build = function(where: Instance, at: CFrame): Instance
					return build(where, at, { variant = variant, seed = variant * 7 })
				end,
			})
		end
	end
	local half = math.ceil(#props / 2)
	row(folder, home * CFrame.new(0, 0, -170), table.move(props, 1, half, 1, {} :: { Show }))
	row(folder, home * CFrame.new(0, 0, -200), table.move(props, half + 1, #props, 1, {} :: { Show }))
	return folder
end

return Lake
