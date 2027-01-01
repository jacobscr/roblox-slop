-- The game on a phone: run with the device simulator on (see docs/TECHNIK.md). Goes through the screens, holds each one long
-- enough for a picture and measures: buttons a thumb can hit, nothing outside the glass, no button over another, text size, frame rate.
local RunService = game:GetService("RunService")
local GuiService = game:GetService("GuiService")
local UserInputService = game:GetService("UserInputService")
local gui = me:WaitForChild("PlayerGui")
local THUMB, TEXT = 40, 9 -- pixels of the phone: smallest side of a button, height of a line
local function seen(item)
	while item and item ~= gui do
		if item:IsA("GuiObject") and not item.Visible or item:IsA("LayerCollector") and not item.Enabled then return false end
		if item:IsA("CanvasGroup") and item.GroupTransparency > 0.9 then return false end
		item = item.Parent
	end
	return true
end
local function short(item)
	local root = item:FindFirstAncestorWhichIsA("LayerCollector")
	return (root and root.Name or "?") .. "/" .. (item.Parent and item.Parent.Name or "") .. "/" .. item.Name
end
-- What a scrolling list or a clipping frame really leaves to see
local function cut(item)
	local low, high = item.AbsolutePosition, item.AbsolutePosition + item.AbsoluteSize
	local parent, scrolls = item.Parent, false
	while parent and parent ~= gui do
		if parent:IsA("GuiObject") and parent.ClipsDescendants then
			scrolls = scrolls or parent:IsA("ScrollingFrame")
			low, high = low:Max(parent.AbsolutePosition), high:Min(parent.AbsolutePosition + parent.AbsoluteSize)
		end
		parent = parent.Parent
	end
	return low, high, scrolls
end
local function look(name)
	task.wait(3.2)
	local glass = workspace.CurrentCamera.ViewportSize
	local inset = GuiService:GetGuiInset()
	local buttons, small, outside, over, tiny, found = {}, {}, {}, {}, {}, 0
	for _, item in gui:GetDescendants() do
		if not item:IsA("GuiObject") or not seen(item) or item:FindFirstAncestorWhichIsA("SurfaceGui") or item:FindFirstAncestorWhichIsA("BillboardGui") then continue end
		local size, low, high, scrolls = item.AbsoluteSize, cut(item)
		if high.X - low.X < 2 or high.Y - low.Y < 2 then continue end
		if item:IsA("GuiButton") and item.Active and item.Interactable and math.max(size.X, size.Y) < glass.X * 0.8 then
			found += 1
			if math.min(size.X, size.Y) < THUMB then table.insert(small, string.format("%s %dx%d", short(item), size.X, size.Y)) end
			if not scrolls and (low.X < -1 or low.Y + inset.Y < -1 or high.X > glass.X + 1 or high.Y + inset.Y > glass.Y + 1) then table.insert(outside, short(item)) end
			for _, other in buttons do
				if other.item:IsDescendantOf(item) or item:IsDescendantOf(other.item) then continue end
				local wide, tall = math.min(high.X, other.high.X) - math.max(low.X, other.low.X), math.min(high.Y, other.high.Y) - math.max(low.Y, other.low.Y)
				if wide > 3 and tall > 3 then
					-- Roblox' own jump button lies behind our windows; it only matters where it is the one on top.
					local x, y = (math.max(low.X, other.low.X) + math.min(high.X, other.high.X)) / 2, (math.max(low.Y, other.low.Y) + math.min(high.Y, other.high.Y)) / 2
					local top
					for _, hit in gui:GetGuiObjectsAtPosition(x, y) do if hit.Active then top = hit break end end
					local native = item:FindFirstAncestor("TouchGui") or other.item:FindFirstAncestor("TouchGui")
					if native and top and not top:IsDescendantOf(native) then continue end
					table.insert(over, short(item) .. " + " .. short(other.item) .. " top: " .. (top and short(top) or "-"))
				end
			end
			table.insert(buttons, { item = item, low = low, high = high })
		elseif (item:IsA("TextLabel") or item:IsA("TextButton")) and item.TextTransparency < 0.5 and #item.ContentText > 1 and not string.find(item.ContentText, "\n") then
			local tall = item.TextBounds.Y
			if tall > 0 and tall < TEXT then table.insert(tiny, string.format("%s %dpx '%s'", short(item), tall, string.sub(item.ContentText, 1, 20))) end
		end
	end
	local frames, began, worst = 0, os.clock(), 0
	while os.clock() - began < 3 do
		worst = math.max(worst, RunService.RenderStepped:Wait())
		frames += 1
	end
	check("P " .. name, #small + #outside + #over + #tiny == 0, { buttons = found, fps = math.floor(frames / (os.clock() - began) + 0.5), worst = math.floor(worst * 1000) })
	for kind, list in { ["small button"] = small, ["outside"] = outside, ["one over another"] = over, ["tiny text"] = tiny } do
		for index, text in list do if index <= 8 then table.insert(lines, "   " .. kind .. ": " .. text) end end
	end
end
local WINDOWS = { "Backpack", "Book", "Kiosk", "Odds", "Settings", "StarMap", "Tasks" }
local function ui(module, name, ...) return dev:Invoke("call", "UI/" .. module, name, ...) end
table.insert(lines, string.format("glass %dx%d, input %s, quality %s", workspace.CurrentCamera.ViewportSize.X, workspace.CurrentCamera.ViewportSize.Y, tostring(UserInputService.PreferredInput), tostring(settings().Rendering.QualityLevel)))
debug("set", "stardust", 5000) debug("fill", 12)
look("on foot in the village")
debug("standAt", "meadow_pond")
look("at a spot")
for _, screen in { "curious", "warning", "legendary", "line" } do
	ui("App", "debugShow", screen)
	look(screen)
	ui("App", "debugShow", "off")
	task.wait(4)
end
for _, screen in { "sell", "upgrade", "odds", "book", "pack", "map", "tasks", "settings", "treats" } do
	ui("App", "debugShow", screen)
	look(screen)
	for _, window in WINDOWS do ui("Windows", "close", window) end
	ui("App", "debugShow", "off")
	task.wait(0.6)
end
for _, item in CollectionService:GetTagged("LandingPad") do
	if item:GetAttribute("PadId") == "LandingPad" then debug("place", item:GetPivot().Position + Vector3.new(8, 5, 0)) end
end
task.wait(1)
look("beside the rocket")
flight("board", "LandingPad")
waitState("SiteFlight", 10)
flight("setTouchSteer", Vector2.new(0.15, 0.05)) task.wait(2)
look("flying over the island")
flight("setTouchSteer", nil)
flight("press", "space")
check("P space", waitState("SpaceFlight", 30))
task.wait(2.5)
flight("setTouchSteer", Vector2.new(0.1, 0))
look("flying in space")
flight("setTouchSteer", nil)
warp(inside(Zones.byId.space_nebula))
look("in the nebula")
return table.concat(lines, "\n")
