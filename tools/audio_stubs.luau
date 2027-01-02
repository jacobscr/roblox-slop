-- Stand-ins for the audio objects, so that the tests of our sound controllers run without Studio. Used by
-- test_flight_sound_lune.luau and test_soundscape_lune.luau. Call it before the first import of a controller.
-- An AudioPlayer has a play head that moves with Stubs.advance(); everything else only keeps its properties.

local modules = require("./lune_modules")

local Stubs = { players = {}, count = 0 } -- count = instances that were created and not destroyed

local LENGTH = {} -- asset -> seconds of the recording
for _, sound in modules.import(modules.shared.Children.Config.Children.Sounds).loops do
	LENGTH[`rbxassetid://{sound.id}`] = sound.to + 0.3
end
local OTHER_LENGTH = 6 -- single sounds

local function create(class)
	local object = { ClassName = class, Name = class, Volume = 1, PlaybackSpeed = 1, TimePosition = 0, IsPlaying = false, IsReady = true, WetLevel = 0 }
	local values = { Parent = nil }
	Stubs.count += 1
	function object.Play(self)
		self.IsPlaying = true
	end
	function object.Stop(self)
		self.IsPlaying = false
	end
	function object.SetDistanceAttenuation() end
	function object.FindFirstChildOfClass(_, name)
		return { ClassName = name }
	end
	function object.Destroy(self)
		if values.gone then
			return
		end
		values.gone = true
		Stubs.count -= 1
		self.IsPlaying = false
		local at = table.find(Stubs.players, self)
		if at then
			table.remove(Stubs.players, at)
		end
		for _, child in values.children or {} do
			child:Destroy()
		end
	end
	-- Parent is kept aside, so that destroying a parent takes its children along.
	setmetatable(object, {
		__index = function(_, key)
			return values[key]
		end,
		__newindex = function(self, key, value)
			values[key] = value
			if key == "Parent" and type(value) == "table" and value.adopt then
				value.adopt(self)
			end
		end,
	})
	values.children = {}
	values.adopt = function(child)
		table.insert(values.children, child)
	end
	if class == "AudioPlayer" then
		table.insert(Stubs.players, object)
	end
	return object
end
modules.globals.Instance = { new = create }
modules.globals.Enum = setmetatable({}, {
	__index = function(_, group)
		return setmetatable({}, { __index = function(_, item) return `{group}.{item}` end })
	end,
})

function Stubs.signal()
	local list = {}
	return {
		Connect = function(_, callback)
			list[callback] = true
			return { Disconnect = function() list[callback] = nil end }
		end,
		Fire = function(_, ...)
			for callback in table.clone(list) do
				callback(...)
			end
		end,
		Count = function()
			local count = 0
			for _ in list do
				count += 1
			end
			return count
		end,
	}
end
Stubs.heartbeat = Stubs.signal()
modules.services.RunService = { Heartbeat = Stubs.heartbeat }
modules.services.SoundService = {}

-- One frame: the play heads move, then everything that listens to Heartbeat runs.
function Stubs.advance(step)
	for _, player in table.clone(Stubs.players) do
		if player.IsPlaying then
			player.TimePosition += step * player.PlaybackSpeed
			if player.TimePosition >= (LENGTH[player.Asset] or Stubs.length or OTHER_LENGTH) then
				player.IsPlaying = false
			end
		end
	end
	Stubs.heartbeat:Fire(step)
end

return Stubs
