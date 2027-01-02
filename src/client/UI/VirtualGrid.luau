--!strict
-- Scrolling grid that only builds the cards on screen, for long lists such as a backpack with 150 aliens.
-- Card n always uses the same frame of the pool, so the gamepad focus stays where it is while scrolling.

local Kit = require(script.Parent.Kit)

export type Cell = { button: GuiButton, bind: (item: any, index: number) -> () }
export type Grid = {
	frame: ScrollingFrame,
	setItems: (items: { any }) -> (), -- draws every visible card again
	refresh: () -> (), -- same items, new look (for example another selection)
	toTop: () -> (),
	first: () -> GuiObject?,
}
export type Props = {
	name: string,
	cell: Vector2, -- units; the width is the smallest one, cards grow to fill the row
	gap: number,
	create: (parent: Instance) -> Cell,
}

local SPARE_ROWS = 2 -- one above and one below, so the focus can walk out of the window
local PROBE = 100
local PADDING = 6

local VirtualGrid = {}

function VirtualGrid.new(parent: Instance, props: Props): Grid
	local frame = Kit.scroller(parent, props.name)
	frame.AutomaticCanvasSize = Enum.AutomaticSize.None
	for _, class in { "UIListLayout", "UIPadding" } do
		local item = frame:FindFirstChildOfClass(class :: any)
		if item then
			item:Destroy()
		end
	end
	-- Tells how many pixels one unit has, whatever scales are above.
	local probe = Kit.box(frame, { name = "Probe", size = UDim2.fromOffset(PROBE, 0) })

	local items: { any } = {}
	local cells: { Cell } = {}
	local bound: { number } = {} -- cell -> index it shows, 0 = hidden
	local columns, visibleRows, width = 1, 1, props.cell.X
	local rowHeight = props.cell.Y + props.gap

	local function show(redraw: boolean)
		local scale = probe.AbsoluteSize.X / PROBE
		if scale <= 0 then
			return
		end
		local top = frame.CanvasPosition.Y / scale - PADDING
		local firstRow = math.max(0, math.floor(top / rowHeight) - 1)
		local from = firstRow * columns + 1
		local size = columns * (visibleRows + SPARE_ROWS)
		while #cells < size do
			table.insert(cells, props.create(frame))
			table.insert(bound, 0)
		end
		local wanted: { [number]: number } = {}
		for index = from, math.min(from + size - 1, #items) do
			wanted[(index - 1) % size + 1] = index
		end
		for slot, cell in cells do
			local index = wanted[slot] or 0
			if index ~= bound[slot] or redraw then
				bound[slot] = index
				cell.button.Visible = index > 0
				if index > 0 then
					local row = math.floor((index - 1) / columns)
					local column = (index - 1) % columns
					cell.button.Size = UDim2.fromOffset(width, props.cell.Y)
					cell.button.Position = UDim2.fromOffset(PADDING + column * (width + props.gap), PADDING + row * rowHeight)
					cell.button.LayoutOrder = index
					cell.bind(items[index], index)
				end
			end
		end
	end

	local function measure()
		local scale = probe.AbsoluteSize.X / PROBE
		if scale <= 0 then
			return
		end
		local window = frame.AbsoluteWindowSize / scale
		local room = window.X - PADDING * 2 - 4
		local newColumns = math.max(1, math.floor((room + props.gap + 0.5) / (props.cell.X + props.gap)))
		local newWidth = math.floor((room - (newColumns - 1) * props.gap) / newColumns)
		local newRows = math.ceil(window.Y / rowHeight) + 1
		local changed = newColumns ~= columns or newRows ~= visibleRows or newWidth ~= width
		columns, visibleRows, width = newColumns, newRows, newWidth
		local rows = math.ceil(#items / columns)
		frame.CanvasSize = UDim2.fromOffset(0, rows * rowHeight - props.gap + PADDING * 2)
		show(changed)
	end

	frame:GetPropertyChangedSignal("CanvasPosition"):Connect(function()
		show(false)
	end)
	frame:GetPropertyChangedSignal("AbsoluteWindowSize"):Connect(measure)
	probe:GetPropertyChangedSignal("AbsoluteSize"):Connect(measure)
	Kit.onLayout(measure)

	return {
		frame = frame,
		setItems = function(newItems: { any })
			items = newItems
			measure()
			show(true)
		end,
		refresh = function()
			show(true)
		end,
		toTop = function()
			frame.CanvasPosition = Vector2.zero
		end,
		first = function(): GuiObject?
			for slot, cell in cells do
				if bound[slot] == 1 then
					return cell.button
				end
			end
			return nil
		end,
	}
end

return VirtualGrid
