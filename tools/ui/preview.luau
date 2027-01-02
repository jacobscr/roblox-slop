-- Runs the real interface code on the stand-ins of mock.luau and writes pages for tools/ui/shot.js:
--   lune run tools/ui/preview.luau OUT_DIR [pc|phone|pad|all] [preview names of App.luau, or "hud" ...]
local fs = require("@lune/fs")
local process = require("@lune/process")
local modules = require("../lune_modules")
local Mock = require("./mock")
local globals, services, stubs = modules.globals, modules.services, modules.stubs
local V2 = globals.Vector2

local OUT = process.args[1]
local DEVICE = process.args[2] or "pc"
local wanted = {}
for index = 3, #process.args do table.insert(wanted, process.args[index]) end
local DEVICES = {
	pc = { size = V2.new(1920, 1080), inset = { left = 0, top = 58, right = 0, bottom = 0 }, display = "Medium", kind = "mouse" },
	pad = { size = V2.new(1920, 1080), inset = { left = 0, top = 58, right = 0, bottom = 0 }, display = "Medium", kind = "gamepad" },
	phone = { size = V2.new(852, 393), inset = { left = 59, top = 38, right = 59, bottom = 21 }, display = "Small", kind = "touch" },
}
local device = DEVICES[DEVICE]
Mock.viewport, Mock.inset = device.size, device.inset
local problems = 0

-- Clock and tasks --------------------------------------------------------------
local clock, sleepers, frameSignals = 100, {}, {}
local function resume(thread, ...)
	if coroutine.status(thread) == "dead" then return end
	local good, message = coroutine.resume(thread, ...)
	if not good then
		problems += 1
		print("ERROR " .. tostring(message) .. "\n" .. debug.traceback(thread))
	end
end
globals.os = setmetatable({ clock = function() return clock end }, { __index = os })
globals.task = {
	spawn = function(what, ...) local thread = if type(what) == "thread" then what else coroutine.create(what) resume(thread, ...) return thread end,
	defer = function(what, ...) local thread = if type(what) == "thread" then what else coroutine.create(what) table.insert(sleepers, { at = clock, thread = thread, args = { ... } }) return thread end,
	delay = function(seconds, what, ...) local thread = coroutine.create(what) table.insert(sleepers, { at = clock + seconds, thread = thread, args = { ... } }) return thread end,
	wait = function(seconds) table.insert(sleepers, { at = clock + (seconds or 0), thread = coroutine.running(), args = { seconds or 0 } }) return coroutine.yield() end,
	cancel = function(thread) for index = #sleepers, 1, -1 do if sleepers[index].thread == thread then table.remove(sleepers, index) end end end,
}
globals.warn = function(...) problems += 1 print("WARN", ...) end
globals.Enum = Mock.Enum
globals.workspace = nil
local root = Mock.new("Folder")
globals.Instance = { new = function(class, parent) local item = Mock.new(class) if class == "ScreenGui" then Mock.safe(item) end if parent then item.Parent = parent end return item end }
local plainTypeof = globals.typeof
globals.typeof = function(value) if type(value) == "table" and rawget(value, "__p") then return "Instance" end return plainTypeof(value) end

-- Services ----------------------------------------------------------------------
local function service(name, fields) local item = Mock.new(name) for key, value in fields or {} do rawset(item, key, value) end services[name] = item return item end
local function frameSignal()
	local signal = Mock.signal()
	table.insert(frameSignals, signal)
	signal.Wait = function() return globals.task.wait(1 / 60) end
	return signal
end
local pre, beat = frameSignal(), frameSignal()
service("RunService", { IsClient = function() return true end, IsServer = function() return false end, IsStudio = function() return true end,
	PreRender = pre, RenderStepped = pre, Heartbeat = beat, PreSimulation = beat, Stepped = beat, PostSimulation = beat, BindToRenderStep = function() end, UnbindFromRenderStep = function() end })
local playerGui = Mock.new("PlayerGui")
playerGui.Name = "PlayerGui"
local player = Mock.new("Player")
player.Name, player.DisplayName, player.UserId = "Explorer", "Explorer", 1
playerGui.Parent = player
service("Players", { LocalPlayer = player, GetPlayers = function() return { player } end })
service("GuiService", { ViewportDisplaySize = Mock.Enum.DisplaySize[device.display], PreferredTransparency = 1, ReducedMotionEnabled = false,
	IsTenFootInterface = function() return false end, TouchControlsEnabled = true, PreferredTextSize = Mock.Enum.PreferredTextSize.Medium,
	GetGuiInset = function() return V2.new(0, 58), V2.zero end, Select = function() end })
service("UserInputService", { TouchEnabled = DEVICE == "phone", GetMouseLocation = function() return V2.zero end,
	PreferredInput = Mock.Enum.PreferredInput[if device.kind == "touch" then "Touch" elseif device.kind == "gamepad" then "Gamepad" else "KeyboardAndMouse"],
	GetStringForKeyCode = function(_, code) return code.Name end, GetImageForKeyCode = function() return "" end, GetLastInputType = function() return Mock.Enum.UserInputType.None end })
service("TweenService", { GetValue = function(_, x) return x end, Create = function(_, item, info, goal)
	local tween = { Completed = Mock.signal() }
	function tween.Play() for key, value in goal do item[key] = value end globals.task.defer(function() tween.Completed:Fire() end) end
	function tween.Cancel() end
	tween.Pause = tween.Cancel
	tween.Destroy = tween.Cancel
	return tween
end })
globals.TweenInfo = { new = function(seconds) return { Time = seconds or 1 } end }
service("TextService", { GetTextBoundsAsync = function(_, params) return V2.new(Mock.textWidth(params.Text, params.Font, params.Size), params.Size) end, GetTextSize = function(_, text, size) return V2.new(Mock.textWidth(text, nil, size), size) end })
service("ContentProvider", { PreloadAsync = function() end, RequestQueueSize = 0 })
service("ProximityPromptService", { Enabled = true })
service("StarterGui", { SetCoreGuiEnabled = function() end, SetCore = function() end })
service("SoundService")
service("Lighting")
service("TextChatService")
service("VRService", { VREnabled = false })
service("CollectionService", { GetTagged = function() return {} end, GetInstanceAddedSignal = function() return Mock.signal() end, GetInstanceRemovedSignal = function() return Mock.signal() end })
local camera = Mock.new("Camera")
camera.ViewportSize, camera.CFrame, camera.FieldOfView = device.size, globals.CFrame.identity, 70
rawset(camera, "WorldToViewportPoint", function() return globals.Vector3.new(device.size.X * 0.55, device.size.Y * 0.45, 30), true end)
rawset(camera, "WorldToScreenPoint", rawget(camera, "WorldToViewportPoint"))
local world = service("Workspace", { GetServerTimeNow = function() return 1767312000 + clock end })
world.CurrentCamera = camera
globals.workspace = world

-- Modules: the whole client, its controllers replaced by quiet ones -------------
local client = modules.node("Client", modules.starPals, nil)
modules.scan("src/client", client)
for key, value in { __c = {}, __e = {} } do rawset(modules.starPals.Parent, key, value) end

local SIGNAL = { changed = true, primaryUp = true, primaryDown = true, lured = true }
local function quiet(fields)
	return setmetatable(fields or {}, { __index = function(self, key)
		local value
		if (SIGNAL[key] or string.match(key, "Found$")) or string.match(key, "ed$") or string.match(key, "Changed$") or key == "result" or key == "drawn" then value = Mock.signal()
		elseif string.match(key, "^is") or string.match(key, "^has") then value = function() return false end
		else value = function() return nil end end
		rawset(self, key, value)
		return value
	end })
end
for _, file in fs.readDir("src/client/Controllers") do stubs["src/client/Controllers/" .. file] = quiet() end
local function control(name) return stubs[`src/client/Controllers/{name}.luau`] end
control("InputController").kind = function() return device.kind end
control("InputController").hintKey = function(action)
	local keys = if device.kind == "gamepad" then { primary = "ButtonR2", cancel = "ButtonB" } else { primary = "MouseLeftButton", cancel = "Q" }
	return if device.kind == "touch" then nil else Mock.Enum.KeyCode[keys[action] or "E"]
end
control("HiddenSpotController").shouldMark = function() return true end
control("CatchController").getPhase = function() return "idle" end
control("CatchController").getProgress = function() return 0 end
control("FlightController").getMarks = function() return {} end
control("FlightController").getState = function() return "off" end
control("SpaceController").getMarks = function() return {} end
control("SpaceController").getTide = function() return { left = 300, next = nil } end
control("CatchController").getInfo = function() return { catchId = 0, quick = false, auto = false, call = false, again = false, gap = 0, nerves = 0, scares = 0 } end
control("ResidentController").getTracked = function() return {} end
control("HazardController").getView = function() return {} end
control("GuideController").getStep = function() return 0 end
local Aliens = modules.import(modules.shared.Config.Aliens)
local Sites = modules.import(modules.shared.Config.Sites)
-- No 3D here: a drawn stand-in with the size of the real picture.
stubs["src/client/UI/Portrait.luau"] = { new = function(parent)
	local frame = Mock.new("ViewportFrame")
	frame.Name, frame.Size, frame.BackgroundTransparency = "Portrait", globals.UDim2.fromScale(1, 1), 1
	frame.Parent = parent
	return { frame = frame, show = function(caught) frame:SetAttribute("alien", caught.a) end, clear = function() frame:SetAttribute("alien", nil) end,
		setDark = function() end, showRobot = function() return false end }
end }

local index, backpack = {}, {}
for order, alien in Aliens.list do
	if order % 5 ~= 0 and order < 48 then
		index[alien.id] = { n = order % 7 + 1, best = if order % 3 == 0 then "giant" else "big", sh = order % 4 == 1, wv = order % 6 == 1, t = 0 }
		if #backpack < 17 then table.insert(backpack, { u = "u" .. order, a = alien.id, z = if order % 3 == 0 then "big" else "normal", t = order, sh = order % 4 == 1 }) end
	end
end
local Quests = modules.import(modules.shared.Config.Economy).quests
local quests = {}
for i = 1, 3 do local def = Quests.list[i] table.insert(quests, { id = def.id, progress = if i == 1 then 7 else def.goal, claimed = i == 3 }) end
local DefaultProfile = {
	version = 1, stardust = 12480, gear = { beamer = 2, scanner = 1, pack = 1, suit = 1, rocket = 1 }, treats = { speedy_snack = 3, star_candy = 1, moon_cake = 0 }, backpack = backpack, companion = backpack[2].u,
	index = index, claimed = {}, stats = { catches = 143, flees = 20, playtime = 4000, sold = 80 }, tutorial = 99, site = Sites.startSite,
	settings = { music = true, sounds = true }, fleeStreak = 0, gift = { nextAt = 4200, day = 0, count = 2 }, quests = { day = 99999, list = quests },
	stamps = {}, stones = {}, residents = {}, capsules = { day = 0, sites = {} }, landed = { [Sites.startSite] = true }, space = { photos = {}, holes = {}, races = {} },
}
local planets, nextWeather = {}, {}
for _, site in Sites.list do planets[site.planet] = { id = "bubble_rain", left = 70 } nextWeather[site.planet] = 300 end
local conditions = { night = false, phaseLeft = 220, weather = { [Sites.byId[Sites.startSite].planet] = planets[Sites.byId[Sites.startSite].planet] }, nextWeather = nextWeather }
stubs["src/client/Net.luau"] = quiet({ on = function() end, fire = function() end, call = function(name)
	if name == "Data.Request" then return { ok = true, profile = DefaultProfile, conditions = conditions } end
	return { ok = false, error = "invalid" }
end })

-- Pages -------------------------------------------------------------------------
local function num(value) return string.format("%.2f", value) end
local function rgba(color, alpha) return `rgba({math.round(color.R * 255)},{math.round(color.G * 255)},{math.round(color.B * 255)},{num(math.clamp(alpha, 0, 1))})` end
local function escape(text) return (string.gsub(string.gsub(string.gsub(text, "&", "&amp;"), "<", "&lt;"), "\n", "<br>")) end
local LineIcons = modules.import(modules.shared.Config.LineIcons)
local PaintIds = modules.import(modules.shared.Config.PaintIds)
PaintIds.lines = { ui = "rbxassetid://777" }
local function page(name)
	local out, stack = {}, {}
	local ax, ay = 0, 0
	Mock.layout(playerGui:GetChildren(), function(item, x, y, w, h, s)
		if item == nil then table.insert(out, "</div>") local top = table.remove(stack) ax, ay = top[1], top[2] return end
		table.insert(stack, { ax, ay })
		local style = { `left:{num(x - ax)}px;top:{num(y - ay)}px;width:{num(w)}px;height:{num(h)}px;` }
		local function add(text) table.insert(style, text) end
		ax, ay = x, y
		if item.ClassName == "ScreenGui" then table.insert(out, `<div style="{style[1]}">`) return end
		local corner, stroke, gradient = item:FindFirstChildOfClass("UICorner"), item:FindFirstChildOfClass("UIStroke"), item:FindFirstChildOfClass("UIGradient")
		if corner then add(`border-radius:{num(corner.CornerRadius.Scale * math.min(w, h) + corner.CornerRadius.Offset * s)}px;`) end
		if item.Rotation ~= 0 then add(`transform:rotate({num(item.Rotation)}deg);`) end
		if item.ClassName == "CanvasGroup" then add(`opacity:{num(1 - item.GroupTransparency)};overflow:hidden;`) end
		if item.ClipsDescendants or item.ClassName == "ScrollingFrame" then add("overflow:hidden;") end
		local alpha = 1 - item.BackgroundTransparency
		local back = ""
		if alpha > 0 then
			if gradient and not string.match(item.ClassName, "^Text") then
				local stops = {}
				local colors = if gradient.Color and typeof(gradient.Color) == "ColorSequence" then gradient.Color.Keypoints else nil
				local clear = if type(gradient.Transparency) ~= "number" then gradient.Transparency.Keypoints else nil
				local function colorAt(t) if not colors then return item.BackgroundColor3 end for i = 2, #colors do if t <= colors[i].Time then local a, b = colors[i - 1], colors[i] return a.Value:Lerp(b.Value, (t - a.Time) / math.max(1e-4, b.Time - a.Time)) end end return colors[#colors].Value end
				for _, key in clear or colors or {} do table.insert(stops, `{rgba(colorAt(key.Time), alpha * (if clear then 1 - key.Value else 1))} {num(key.Time * 100)}%`) end
				back = `background:linear-gradient({num(90 + gradient.Rotation)}deg,{table.concat(stops, ",")});`
			else back = `background:{rgba(item.BackgroundColor3, alpha)};` end
			add(back)
		end
		local isText = string.match(item.ClassName, "^Text") and item.Text ~= "" and item.MaxVisibleGraphemes ~= 0
		if stroke and stroke.Enabled and not string.match(item.ClassName, "^Text") then add(`box-shadow:0 0 0 {num(stroke.Thickness * s)}px {rgba(stroke.Color, 1 - stroke.Transparency)};`) end
		local inner = ""
		if isText then
			local font, size = item.FontFace, item.TextSize * s
			local josefin = font and string.match(font.Family, "Josefin")
			local css = { `font:{if font and font.Weight.Name ~= "Regular" then 600 else 400} {num(size / (if josefin then 1 else 1.257))}px/{num(size)}px {if josefin then "'Josefin Sans'" else "'Source Sans 3','Source Sans Pro'"},sans-serif;color:{rgba(item.TextColor3, 1 - item.TextTransparency)};` }
			if stroke and stroke.Enabled then table.insert(css, `text-shadow:0 0 {num(stroke.Thickness * s * 1.5)}px {rgba(stroke.Color, 1 - stroke.Transparency)},0 0 {num(stroke.Thickness * s)}px {rgba(stroke.Color, 1 - stroke.Transparency)};`) end
			local align, vertical = item.TextXAlignment.Name, item.TextYAlignment.Name
			table.insert(css, `justify-content:{if align == "Left" then "flex-start" elseif align == "Right" then "flex-end" else "center"};text-align:{string.lower(align)};align-items:{if vertical == "Top" then "flex-start" elseif vertical == "Bottom" then "flex-end" else "center"};`)
			table.insert(css, if item.TextWrapped and item.TextBounds.Y > item.TextSize * s * 1.5 then "white-space:pre-wrap;" else "white-space:pre;")
			inner = `<span class="t" style="{table.concat(css)}"><span>{if item.RichText then item.Text else escape(item.Text)}</span></span>`
		elseif string.match(item.ClassName, "^Image") and item.Image ~= "" and item.ImageTransparency < 1 then
			if string.match(item.Image, "777$") then
				local cell = LineIcons.cell
				local column, row = item.ImageRectOffset.X / cell, item.ImageRectOffset.Y / cell
				inner = `<i class="ic" style="background:{rgba(item.ImageColor3, 1 - item.ImageTransparency)};-webkit-mask-position:{num(column / 7 * 100)}% {num(row / 7 * 100)}%;-webkit-mask-size:800% 800%;"></i>`
			else
				inner = `<i class="im"></i>`
			end
		elseif item.ClassName == "ViewportFrame" then
			local id = item:GetAttribute("alien")
			local alien = if id then Aliens.byId[id] else nil
			if alien and fs.isFile(`{OUT}/{id}.png`) then
				inner = `<i class="im3" style="background-image:url({id}.png)"></i>`
			elseif alien then
				local hue = 0
				for letter in string.gmatch(id, ".") do hue = (hue * 7 + string.byte(letter)) % 360 end
				inner = `<svg viewBox="0 0 100 100" class="im2"><g fill="hsl({hue},30%,52%)"><ellipse cx="50" cy="60" rx="30" ry="22"/><circle cx="74" cy="38" r="15"/><path d="M30 75l-4 18h9l4-15zM62 75l2 18h9l-2-18zM24 55L4 44l16 24z"/></g><circle cx="79" cy="35" r="2.5" fill="#111"/></svg>`
			end
		end
		table.insert(out, `<div data-n="{item.Name}" style="{table.concat(style)}">{inner}`)
	end)
	fs.writeFile(`{OUT}/{DEVICE}_{name}.html`, `<!DOCTYPE html><meta charset="utf-8"><link rel="stylesheet" href="fonts.css"><style>html,body\{margin:0;background:#789 url(back.jpg) center/cover;overflow:hidden;width:{device.size.X}px;height:{device.size.Y}px}div\{position:absolute;box-sizing:border-box}.t\{position:absolute;inset:0;display:flex}.ic,.im,.im2\{position:absolute;inset:0;width:100%;height:100%}.im3\{position:absolute;inset:0;background:center/contain no-repeat}.im\{background:repeating-linear-gradient(45deg,#8886 0 6px,#aaa6 6px 12px)}</style>{table.concat(out)}`)
end

-- Run -----------------------------------------------------------------------------
local silent = true
local function pass(seconds)
	local goal = clock + seconds
	while clock < goal do
		clock += 1 / 20
		local due = {}
		for i = #sleepers, 1, -1 do if sleepers[i].at <= clock then table.insert(due, 1, table.remove(sleepers, i)) end end
		for _, item in due do resume(item.thread, table.unpack(item.args)) end
		pre:Fire(1 / 20)
		beat:Fire(1 / 20)
		if silent then Mock.layout(playerGui:GetChildren()) end
	end
end
local State = modules.import(client.State)
local App = modules.import(client.UI.App)
globals.task.spawn(App.start)
State.start()
pass(0.3)
State.setSpot(Sites.startSpot)
pass(4)
if #wanted == 0 then wanted = { "hud" } end
for _, name in wanted do
	if name ~= "hud" then App.debugShow(name) end
	pass(if name == "hud" then 0.2 else 1.2)
	page(name)
	App.debugShow("off")
	local Windows = modules.import(client.UI.Windows)
	if Windows.closeAll then Windows.closeAll() end
	for _, id in { "Book", "Backpack", "StarMap", "Tasks", "Settings", "Kiosk", "Odds" } do pcall(Windows.close, id) end
	pass(0.5)
end
print(`{DEVICE}: {#wanted} pages, {problems} problems`)
