-- A small stand-in for the engine's interface objects: real module code runs on it in Lune, a layout pass computes where
-- everything stands, and preview.luau writes that down for a picture. Good enough to find errors and bad layouts, not a
-- proof: only a playtest is.
local modules = require("../lune_modules")
local roblox = require("@lune/roblox")
local Mock = {}
local V2, UD2, UD, C3 = roblox.Vector2, roblox.UDim2, roblox.UDim, roblox.Color3
Mock.viewport = V2.new(1920, 1080)
Mock.inset = { left = 0, top = 0, right = 0, bottom = 0 }

-- Enums: unknown items (newer than Lune) become a stand-in with a Name.
local stand = {}
local function soft(real, path)
	return setmetatable({}, { __index = function(_, key)
		local fine, value = pcall(function() return real[key] end)
		if fine and value ~= nil then return value end
		stand[path .. key] = stand[path .. key] or { Name = key }
		return stand[path .. key]
	end })
end
Mock.Enum = setmetatable({}, { __index = function(_, key)
	local fine, value = pcall(function() return (roblox.Enum :: any)[key] end)
	return soft(if fine then value else {}, key .. ".")
end })
local E = Mock.Enum

function Mock.signal()
	local list = {}
	local self = {}
	function self.Connect(_, callback)
		local connection = { callback = callback }
		function connection.Disconnect() connection.callback = nil end
		table.insert(list, connection)
		return connection
	end
	self.Once = self.Connect
	function self.Fire(_, ...)
		for _, connection in table.clone(list) do
			if connection.callback then modules.globals.task.spawn(connection.callback, ...) end
		end
	end
	return self
end

local GUI = { Frame = true, TextLabel = true, TextButton = true, ImageLabel = true, ImageButton = true, ScrollingFrame = true, ViewportFrame = true, CanvasGroup = true }
local DEFAULT = {
	Visible = true, Size = UD2.new(), Position = UD2.new(), AnchorPoint = V2.zero, LayoutOrder = 0, ZIndex = 1, Rotation = 0,
	BackgroundTransparency = 0, BackgroundColor3 = C3.new(0.64, 0.64, 0.64), TextTransparency = 0, ImageTransparency = 0, Text = "", TextSize = 14,
	TextColor3 = C3.new(), ImageColor3 = C3.new(1, 1, 1), Image = "", ImageRectOffset = V2.zero, ImageRectSize = V2.zero, Enabled = true, Scale = 1,
	CanvasPosition = V2.zero, CanvasSize = UD2.new(), AbsoluteSize = V2.zero, AbsolutePosition = V2.zero, AbsoluteWindowSize = V2.zero,
	AbsoluteCanvasSize = V2.zero, TextBounds = V2.zero, Selectable = true, ClipsDescendants = false, TextWrapped = false, GroupTransparency = 0,
	TextXAlignment = E.TextXAlignment.Center, TextYAlignment = E.TextYAlignment.Center, AutomaticSize = E.AutomaticSize.None, Padding = UD.new(),
	FillDirection = E.FillDirection.Vertical, HorizontalAlignment = E.HorizontalAlignment.Left, VerticalAlignment = E.VerticalAlignment.Top,
	PaddingLeft = UD.new(), PaddingRight = UD.new(), PaddingTop = UD.new(), PaddingBottom = UD.new(), Transparency = 0, Thickness = 1,
	CellSize = UD2.fromOffset(100, 100), CellPadding = UD2.fromOffset(5, 5), FillDirectionMaxCells = 0, Color = C3.new(), Wraps = false, Value = 0,
	CornerRadius = UD.new(0, 8), DisplayOrder = 0, MaxSize = V2.new(math.huge, math.huge),
}
local EVENTS = {}
for _, name in { "Activated", "MouseEnter", "MouseLeave", "MouseMoved", "MouseButton1Down", "MouseButton1Up", "MouseButton1Click", "InputBegan", "InputChanged", "InputEnded",
	"SelectionGained", "SelectionLost", "WindowFocusReleased", "WindowFocused", "Changed", "ChildAdded", "ChildRemoved", "DescendantAdded", "DescendantRemoving",
	"AncestryChanged", "Destroying", "Pressed", "Released", "StateChanged", "LastInputTypeChanged", "MenuOpened", "MenuClosed", "PromptShown", "PromptHidden",
	"PromptTriggered", "Triggered", "TriggerEnded", "CharacterAdded", "CharacterRemoving", "PlayerAdded", "PlayerRemoving", "Died", "FocusLost", "JumpRequest" } do
	EVENTS[name] = true
end
local METHODS = {}
local Meta = {}
local function object(item) return rawget(item, "__p") end
function Meta.__index(item, key)
	local method = METHODS[key]
	if method then return method end
	local value = object(item)[key]
	if value ~= nil then return value end
	if item.__e[key] then return item.__e[key] end
	if key == "Parent" then return nil end
	if DEFAULT[key] ~= nil then return DEFAULT[key] end
	for _, child in item.__c do if child.Name == key then return child end end
	if EVENTS[key] then
		item.__e[key] = Mock.signal()
		return item.__e[key]
	end
	return nil
end
function Meta.__newindex(item, key, value)
	if key == "Parent" then
		local old = object(item).Parent
		if old then table.remove(old.__c, table.find(old.__c, item)) end
		object(item).Parent = value
		if value then
			table.insert(value.__c, item)
			if value.__e.ChildAdded then value.__e.ChildAdded:Fire(item) end
		end
		return
	end
	local before = item[key]
	object(item)[key] = value
	if before ~= value then
		if item.__s[key] then item.__s[key]:Fire() end
		if key == "Value" and item.__e.Changed then item.__e.Changed:Fire(value) end
	end
end
function METHODS.IsA(item, class)
	local own = item.ClassName
	return own == class or (GUI[own] and (class == "GuiObject" or class == "GuiBase2d" or (class == "GuiButton" and string.match(own, "Button$") ~= nil)))
		or (class == "LayerCollector" and string.match(own, "Gui$") ~= nil)
end
function METHODS.GetPropertyChangedSignal(item, key) item.__s[key] = item.__s[key] or Mock.signal() return item.__s[key] end
function METHODS.GetChildren(item) return table.clone(item.__c) end
function METHODS.GetDescendants(item)
	local all = {}
	local function walk(node) for _, child in node.__c do table.insert(all, child) walk(child) end end
	walk(item)
	return all
end
function METHODS.FindFirstChild(item, name, deep)
	for _, child in if deep then item:GetDescendants() else item.__c do if child.Name == name then return child end end
	return nil
end
METHODS.WaitForChild = METHODS.FindFirstChild
function METHODS.FindFirstChildOfClass(item, class) for _, child in item.__c do if child.ClassName == class then return child end end return nil end
METHODS.FindFirstChildWhichIsA = METHODS.FindFirstChildOfClass
function METHODS.IsDescendantOf(item, other) local up = item.Parent while up do if up == other then return true end up = up.Parent end return false end
function METHODS.Destroy(item) item.Parent = nil for _, child in table.clone(item.__c) do child:Destroy() end end
function METHODS.SetAttribute(item, name, value)
	item.__a[name] = value
	if item.__s["@" .. name] then item.__s["@" .. name]:Fire() end
end
function METHODS.GetAttribute(item, name) return item.__a[name] end
function METHODS.GetAttributeChangedSignal(item, name) item.__s["@" .. name] = item.__s["@" .. name] or Mock.signal() return item.__s["@" .. name] end
function METHODS.Clone(item) return Mock.new(item.ClassName) end
function Mock.new(class)
	return setmetatable({ __p = { ClassName = class, Name = class }, __c = {}, __e = {}, __s = {}, __a = {} }, Meta)
end

-- Text -----------------------------------------------------------------------
-- Widths of an em per letter, averaged; the picture uses the real fonts.
local function em(font) -- height of a line in em
	if font and string.match(font.Family, "Josefin") then
		return 1, 0.56
	end
	return 1.257, 0.515
end
function Mock.textWidth(text, font, size)
	local line, average = em(font)
	local wide = 0
	for _, code in utf8.codes(text) do
		wide += if code == 32 or code == 0x2E or code == 0x2C or code == 0x69 or code == 0x6C then 0.22 elseif code == 0x2003 then 1 elseif code == 0x2002 then 0.5
			elseif code > 0x2000 then 0.9 elseif code >= 65 and code <= 90 then average * 1.22 elseif code == 109 or code == 119 then average * 1.55 else average
	end
	return wide * size / line
end
local function textBounds(item, size, limit)
	local most, lines = 0, 0
	for _, line in string.split(item.Text, "\n") do
		local wide = Mock.textWidth(line, item.FontFace, size)
		if item.TextWrapped and limit > 0 and wide > limit then
			lines += math.ceil(wide / limit * 1.06)
			most = limit
		else
			lines += 1
			most = math.max(most, wide)
		end
	end
	return if item.Text == "" then V2.zero else V2.new(most, lines * size)
end

-- Layout -----------------------------------------------------------------------
local function auto(item, axis) local name = item.AutomaticSize.Name return name == "XY" or name == axis end
local function kids(item)
	local list = {}
	for _, child in item.__c do if GUI[child.ClassName] and child.Visible then table.insert(list, child) end end
	return list
end
local function sorted(list) for i, c in list do c.__i = i end table.sort(list, function(a, b) return if a.LayoutOrder == b.LayoutOrder then a.__i < b.__i else a.LayoutOrder < b.LayoutOrder end) return list end
local measure
local function padding(item, scale, w, h)
	local p = item:FindFirstChildOfClass("UIPadding")
	if not p then return 0, 0, 0, 0 end
	return p.PaddingLeft.Offset * scale, p.PaddingTop.Offset * scale, p.PaddingRight.Offset * scale, p.PaddingBottom.Offset * scale
end
-- Rows of a list or grid inside a box: { item, x, y, w, h } and the whole extent.
local function arrange(item, scale, w, h)
	local list, grid = item:FindFirstChildOfClass("UIListLayout"), item:FindFirstChildOfClass("UIGridLayout")
	local out, width, height = {}, 0, 0
	local items = sorted(kids(item))
	if grid then
		local cw, ch = grid.CellSize.X.Scale * w + grid.CellSize.X.Offset * scale, grid.CellSize.Y.Scale * h + grid.CellSize.Y.Offset * scale
		local gx, gy = grid.CellPadding.X.Offset * scale, grid.CellPadding.Y.Offset * scale
		local columns = math.max(1, math.floor((w + gx + 0.5) / (cw + gx)))
		if grid.FillDirectionMaxCells > 0 then columns = math.min(columns, grid.FillDirectionMaxCells) end
		for index, child in items do
			local column, row = (index - 1) % columns, (index - 1) // columns
			table.insert(out, { child, column * (cw + gx), row * (ch + gy), cw, ch })
			width, height = math.max(width, column * (cw + gx) + cw), row * (ch + gy) + ch
		end
		return out, width, height
	elseif not list then
		return nil, 0, 0
	end
	local flat, gap = list.FillDirection.Name == "Horizontal", list.Padding.Offset * scale
	local lines, line = {}, { size = 0, across = 0 }
	for _, child in items do
		local cw, ch = measure(child, scale, w, h)
		local along, across = if flat then cw else ch, if flat then ch else cw
		if list.Wraps and #line > 0 and line.size + gap + along > (if flat then w else h) + 0.5 then
			table.insert(lines, line)
			line = { size = 0, across = 0 }
		end
		line.size += along + (if #line > 0 then gap else 0)
		line.across = math.max(line.across, across)
		table.insert(line, { child, cw, ch })
	end
	table.insert(lines, line)
	local total, widest = -gap, 0
	for _, each in lines do total += each.across + gap widest = math.max(widest, each.size) end
	total = math.max(0, total)
	local function share(name) return if name == "Center" then 0.5 elseif name == "Right" or name == "Bottom" then 1 else 0 end
	local hx, hy = share(list.HorizontalAlignment.Name), share(list.VerticalAlignment.Name)
	local cross = if flat then (h - total) * hy else (w - total) * hx
	for _, each in lines do
		local at = if flat then (w - each.size) * hx else (h - each.size) * hy
		local room = if #lines == 1 then (if flat then h else w) else each.across
		if #lines == 1 then cross = 0 end
		for _, entry in ipairs(each) do
			local child, cw, ch = entry[1], entry[2], entry[3]
			if flat then table.insert(out, { child, at, cross + (room - ch) * hy, cw, ch }) at += cw + gap
			else table.insert(out, { child, cross + (room - cw) * hx, at, cw, ch }) at += ch + gap end
		end
		cross += each.across + gap
	end
	return out, if flat then widest else total, if flat then total else widest
end
function measure(item, scale, pw, ph)
	local own = 1
	for _, child in item.__c do if child.ClassName == "UIScale" then own *= child.Scale end end
	local s = scale * own
	local w, h = pw * item.Size.X.Scale * own + item.Size.X.Offset * s, ph * item.Size.Y.Scale * own + item.Size.Y.Offset * s
	local limit = item:FindFirstChildOfClass("UISizeConstraint")
	local most = if limit then limit.MaxSize.X * s else math.huge
	local ax, ay = auto(item, "X"), auto(item, "Y")
	if ax or ay then
		local l, t, r, b = padding(item, s, w, h)
		local cw, ch = 0, 0
		if string.match(item.ClassName, "^Text") then
			local bounds = textBounds(item, item.TextSize * s, if ax then (if most < math.huge then most else 0) else w)
			cw, ch = bounds.X, bounds.Y
		end
		local rows, width, height = arrange(item, s, math.max(0, w - l - r), math.max(0, h - t - b))
		if rows then cw, ch = math.max(cw, width), math.max(ch, height)
		else
			for _, child in kids(item) do
				local kw, kh = measure(child, s, math.max(0, w - l - r), math.max(0, h - t - b))
				cw = math.max(cw, child.Position.X.Offset * s + kw)
				ch = math.max(ch, child.Position.Y.Offset * s + kh)
			end
		end
		if ax then w = math.max(w, cw + l + r) end
		if ay then h = math.max(h, ch + t + b) end
	end
	return math.min(w, most), h, s
end
local function set(item, key, value) if object(item)[key] ~= value then item[key] = value end end
local function place(item, x, y, w, h, scale, draw)
	local _, _, s = measure(item, scale, w, h)
	set(item, "AbsolutePosition", V2.new(x, y))
	set(item, "AbsoluteSize", V2.new(w, h))
	if string.match(item.ClassName, "^Text") then set(item, "TextBounds", textBounds(item, item.TextSize * s, w)) end
	if draw then draw(item, x, y, w, h, s) end
	local l, t, r, b = padding(item, s, w, h)
	local iw, ih = w - l - r, h - t - b
	local ox, oy = x + l, y + t
	local rows, width, height = arrange(item, s, iw, ih)
	if item.ClassName == "ScrollingFrame" then
		local cy = math.max(item.CanvasSize.Y.Offset * s, height + t + b)
		set(item, "AbsoluteWindowSize", V2.new(w, h))
		set(item, "AbsoluteCanvasSize", V2.new(w, math.max(cy, h)))
		if rows and height > ih then -- a list that scrolls starts at the top
			rows, width, height = arrange(item, s, iw, height)
		end
		oy -= item.CanvasPosition.Y
	end
	local list = {}
	if rows then
		for _, row in rows do table.insert(list, { row[1], ox + row[2], oy + row[3], row[4], row[5] }) end
	else
		for _, child in kids(item) do
			local cw, ch = measure(child, s, iw, ih)
			table.insert(list, { child, ox + iw * child.Position.X.Scale + child.Position.X.Offset * s - cw * child.AnchorPoint.X,
				oy + ih * child.Position.Y.Scale + child.Position.Y.Offset * s - ch * child.AnchorPoint.Y, cw, ch })
		end
	end
	for i, entry in list do entry[6] = i end
	for _, child in item.__c do -- hidden things have a size as well
		if GUI[child.ClassName] and not child.Visible then set(child, "AbsoluteSize", V2.new(measure(child, s, iw, ih))) end
	end
	table.sort(list, function(a, c) return if a[1].ZIndex == c[1].ZIndex then a[6] < c[6] else a[1].ZIndex < c[1].ZIndex end)
	for _, entry in list do place(entry[1], entry[2], entry[3], entry[4], entry[5], s, draw) end
	if draw then draw(nil) end
end
function Mock.layout(guis, draw)
	local list = {}
	for index, gui in guis do if gui.ClassName == "ScreenGui" and gui.Enabled then table.insert(list, { gui, index }) end end
	table.sort(list, function(a, b) return if a[1].DisplayOrder == b[1].DisplayOrder then a[2] < b[2] else a[1].DisplayOrder < b[1].DisplayOrder end)
	for _, entry in list do
		local gui, full, i = entry[1], Mock.viewport, Mock.inset
		if gui.ScreenInsets and gui.ScreenInsets.Name ~= "CoreUISafeInsets" then i = { left = 0, top = 0, right = 0, bottom = 0 } end
		place(gui, i.left, i.top, full.X - i.left - i.right, full.Y - i.top - i.bottom, 1, draw)
	end
end
function Mock.safe(gui)
	local i = if gui.ScreenInsets and gui.ScreenInsets.Name ~= "CoreUISafeInsets" then { left = 0, top = 0, right = 0, bottom = 0 } else Mock.inset
	object(gui).AbsoluteSize = V2.new(Mock.viewport.X - i.left - i.right, Mock.viewport.Y - i.top - i.bottom)
end
return Mock
