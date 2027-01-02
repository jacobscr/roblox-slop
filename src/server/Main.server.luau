--!strict
-- Starts the server. Order: ports, then init() of every service, then start() of every service.
-- A service that fails is reported and skipped; the others keep running.

local StarPals = script.Parent
local Ports = StarPals:WaitForChild("Ports")
local Services = StarPals:WaitForChild("Services")

local PORTS = { "DataPort", "NetPort" }

-- init() connects signals, start() opens remotes and loops. DataService is the last real one:
-- its start() lets players in, so everything else must be listening by then.
local SERVICES = {
	"ConditionService",
	"TravelService",
	"InventoryService",
	"GearService",
	"CatchService",
	"IndexService",
	"CompanionService",
	"AnnounceService",
	"OnboardingService",
	"QuestService",
	"GiftService",
	"ShardService",
	"ResidentService", -- listens to CatchService and ShardService
	"ToyService",
	"GroundService", -- traces and fresh grounds, rules for CatchService
	"SightingService", -- MeteorService asks it who is on a site
	"MeteorService",
	"HiddenSpotService",
	"SignStoneService", -- rule for CatchService
	"FlightService", -- after TravelService and CatchService, it hooks into both
	"SpaceService", -- after FlightService, ShardService and HiddenSpotService
	"HazardService", -- asks ConditionService, TravelService and FlightMode
	"DebugService", -- does nothing outside Studio
	"DataService",
}

local function load(folder: Instance, name: string): any
	local module = folder:FindFirstChild(name)
	if module == nil or not module:IsA("ModuleScript") then
		warn(`[StarPals] {name} is missing in {folder:GetFullName()}`)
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

-- Calls service[phase]() if it exists. Returns false after an error.
local function run(name: string, service: any, phase: string): boolean
	if type(service) ~= "table" or type(service[phase]) ~= "function" then
		return true
	end
	local good, problem = pcall(service[phase])
	if not good then
		warn(`[StarPals] {name}.{phase} failed: {tostring(problem)}`)
	end
	return good
end

for _, name in PORTS do
	local port = load(Ports, name)
	if port ~= nil and run(name, port, "init") and run(name, port, "start") then
		print(`[StarPals] {name} ready`)
	end
end

local running: { { name: string, service: any } } = {}
for _, name in SERVICES do
	local service = load(Services, name)
	if service ~= nil and run(name, service, "init") then
		table.insert(running, { name = name, service = service })
	end
end
for _, entry in running do
	if run(entry.name, entry.service, "start") then
		print(`[StarPals] {entry.name} started`)
	end
end
