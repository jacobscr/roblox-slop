--!strict
-- Starts the client. Controllers come first and in a fixed order, then the UI, then the profile request.
-- A part that fails is reported and skipped; the others keep running.

-- After this ReplicatedStorage is complete, so modules can index it directly.
if not game:IsLoaded() then
	game.Loaded:Wait()
end

local StarPals = script.Parent
local Controllers = StarPals:WaitForChild("Controllers")

-- Listeners before senders: whoever reacts to a signal starts before the profile request goes out.
local ORDER = {
	"AudioController",
	"InputController",
	"GroundController", -- SpotController asks it
	"SpotController",
	"TravelController",
	"LightingController",
	"AmbientController", -- listens to LightingController
	"ScenicController",
	"GroundCoverController",
	"DistanceController", -- asks GroundCoverController for the graphics level
	"AlienPresenter", -- listens to CatchController
	"AimPresenter",
	"CatchController",
	"RemoteCatchController",
	"EntryFxController",
	"FlightController", -- listens to CatchController
	"FlightCameraController", -- listens to FlightController
	"FlightSoundController", -- listens to FlightController
	"SoundscapeController", -- asks FlightController, CatchController and GroundController
	"MusicController",
	"RemoteRocketController",
	"HeldGearController", -- asks CatchController and State
	"BackpackController",
	"SuitController",
	"CompanionController",
	"GuideController",
	"SightingController", -- listens to CatchController
	"MeteorController",
	"HiddenSpotController",
	"NightGlowController",
	"SignStoneController",
	"TraceController", -- draws what GroundController knows
	"MoteController", -- the sign of all grounds, asks GroundController and GroundCoverController
	"ToyController", -- asks CatchController and TravelController
	"ShardController",
	"SpaceController", -- asks FlightController
	"SpaceSceneController", -- draws what SpaceController knows
	"ResidentController",
	"TownsfolkController",
	"WildlifeController",
	"SceneController", -- small groups of aliens, reads State.isNight
	"CritterController",
	"TrafficController", -- asks ToyController, CatchController and TravelController
	"ReactiveController", -- listens to LightingController
	"HazardController", -- asks LightingController for the light of a storm
	"HazardSoundController", -- listens to HazardController
}

local function load(module: Instance?, name: string): any
	if module == nil or not module:IsA("ModuleScript") then
		warn(`[StarPals] {name} is missing`)
		return nil
	end
	local good, result = pcall(function(): any
		return (require :: any)(module)
	end)
	if not good then
		warn(`[StarPals] {name} failed to load: {tostring(result)}`)
		return nil
	end
	return result
end

local function start(module: any, name: string)
	if type(module) ~= "table" or type(module.start) ~= "function" then
		return
	end
	local good, problem = pcall(module.start)
	if not good then
		warn(`[StarPals] {name}.start failed: {tostring(problem)}`)
	end
end

for _, name in ORDER do
	start(load(Controllers:WaitForChild(name, 10), name), name)
end

-- HOOK: the UI layer is a ModuleScript UI/App with start(). It is built later in Studio.
-- It starts before the profile is there and shows its own loading state (State.isReady()).
local ui = StarPals:FindFirstChild("UI")
local app = ui and ui:FindFirstChild("App")
if app then
	start(load(app, "UI/App"), "UI/App")
end

start(load(StarPals:WaitForChild("State", 10), "State"), "State")
