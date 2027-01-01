-- Loads modules of src/ in Lune, without Roblox Studio. Used by run_specs_lune.luau and test_space_service_lune.luau.
-- Only the data types of Roblox are real here. Random, services and the tree of instances are small stand-ins.

local fs = require("@lune/fs")
local luau = require("@lune/luau")
local roblox = require("@lune/roblox")
local task = require("@lune/task")

-- A tiny tree of modules: enough of Instance for `require(script.Parent.Config.Sites)`.
local Node = {}
Node.__index = function(self, key)
	local method = Node[key]
	if method ~= nil then
		return method
	end
	return rawget(self, "Children")[key] or error(`{rawget(self, "Name")} has no child "{key}"`, 2)
end
function Node.FindFirstChild(self, name)
	return self.Children[name]
end
function Node.WaitForChild(self, name)
	return self.Children[name]
end
function Node.GetFullName(self)
	return self.Path
end
function Node.IsA(self, class)
	return class == "ModuleScript" and self.Path ~= nil
end

local function node(name, parent, path)
	local self = setmetatable({ Name = name, Parent = parent, Children = {}, Path = path }, Node)
	if parent then
		parent.Children[name] = self
	end
	return self
end

local function scan(folder, into)
	for _, entry in fs.readDir(folder) do
		local path = `{folder}/{entry}`
		if fs.isDir(path) then
			scan(path, node(entry, into, nil))
		elseif string.match(entry, "%.luau$") then
			node((string.gsub(entry, "%.luau$", "")), into, path)
		end
	end
end

local starPals = node("StarPals", node("ReplicatedStorage", nil, nil), nil)
local shared = node("Shared", starPals, nil)
scan("src/shared", shared)

local services = {} -- stand-ins of a test, by name
local globals = {
	task = task,
	game = {
		GetService = function(_, name)
			if services[name] then
				return services[name]
			elseif name == "ReplicatedStorage" then
				return starPals.Parent
			elseif name == "RunService" then
				return { IsClient = function() return false end, IsServer = function() return true end }
			elseif name == "Workspace" then
				return {}
			elseif name == "CollectionService" then
				return { GetTagged = function() return {} end }
			end
			error(`service {name} does not exist outside of Studio`, 2)
		end,
	},
}
for _, name in {
	"Axes", "BrickColor", "CFrame", "Color3", "ColorSequence", "ColorSequenceKeypoint", "Enum", "Faces", "Font", "Instance",
	"NumberRange", "NumberSequence", "NumberSequenceKeypoint", "PhysicalProperties", "Ray", "Rect", "Region3", "UDim", "UDim2",
	"Vector2", "Vector3",
} do
	globals[name] = (roblox :: any)[name]
end
-- Not in Lune. The specs only need a stream that is the same for the same seed; the numbers differ from Studio.
globals.Random = {
	new = function(seed)
		local state = math.floor(seed or 1) % 2147483647
		if state <= 0 then
			state += 2147483646
		end
		local function step()
			state = state * 48271 % 2147483647
			return state / 2147483647
		end
		for _ = 1, 5 do
			step()
		end
		local random = {}
		function random.NextNumber(_, low, high)
			return (low or 0) + step() * ((high or 1) - (low or 0))
		end
		function random.NextInteger(_, low, high)
			return math.min(high, low + math.floor(step() * (high - low + 1)))
		end
		function random.NextUnitVector()
			local z, turn = step() * 2 - 1, step() * 2 * math.pi
			local side = math.sqrt(1 - z * z)
			return globals.Vector3.new(side * math.cos(turn), side * math.sin(turn), z)
		end
		function random.Shuffle(_, list)
			for index = #list, 2, -1 do
				local other = 1 + math.floor(step() * index)
				list[index], list[other] = list[other], list[index]
			end
		end
		return random
	end,
}
globals.typeof = function(value)
	if type(value) == "table" and getmetatable(value) == Node then
		return "Instance"
	end
	return typeof(value)
end

-- The two methods of Model that the specs use.
local function pivot(model)
	local primary = model.PrimaryPart
	return if primary then primary.CFrame * primary.PivotOffset else model.WorldPivot
end
roblox.implementMethod("Model", "GetPivot", pivot)
roblox.implementMethod("Model", "GetBoundingBox", function(model)
	local primary = model.PrimaryPart
	local base = if primary then primary.CFrame else pivot(model)
	local V = globals.Vector3
	local low, high = V.new(math.huge, math.huge, math.huge), V.new(-math.huge, -math.huge, -math.huge)
	for _, item in model:GetDescendants() do
		if item:IsA("BasePart") then
			local at, half = base:Inverse() * item.CFrame, item.Size / 2
			local r, u, l = at.RightVector * half.X, at.UpVector * half.Y, at.LookVector * half.Z
			local reach = V.new(
				math.abs(r.X) + math.abs(u.X) + math.abs(l.X),
				math.abs(r.Y) + math.abs(u.Y) + math.abs(l.Y),
				math.abs(r.Z) + math.abs(u.Z) + math.abs(l.Z)
			)
			low, high = low:Min(at.Position - reach), high:Max(at.Position + reach)
		end
	end
	return base * globals.CFrame.new((low + high) / 2), high - low
end)

local loaded = {}
local stubs = {} -- path -> what `require` answers instead of the module
local function import(module)
	assert(type(module) == "table" and rawget(module, "Path"), "require needs a module")
	local stub = stubs[module.Path]
	if stub ~= nil then
		return stub
	end
	local entry = loaded[module]
	if entry == nil then
		entry = { busy = true, value = nil }
		loaded[module] = entry
		local environment = table.clone(globals) :: any
		environment.script = module
		environment.require = import
		local code = luau.compile(fs.readFile(module.Path), { debugLevel = 2 })
		entry.value = luau.load(code, { debugName = module.Path, environment = environment, injectGlobals = true })()
		entry.busy = false
	end
	assert(not entry.busy, `circular require of {module.Path}`)
	return entry.value
end

return {
	starPals = starPals,
	shared = shared,
	node = node,
	scan = scan,
	import = import,
	globals = globals,
	services = services,
	stubs = stubs,
}
