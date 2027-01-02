--!strict
-- Flying to another landing site, seen from the client: fade out, ask the server, wait for arrival and
-- streaming, point the camera at the landmark, fade in. The server alone moves the character.
-- The UI supplies the fades through setFadeHandlers; without them travel still works.

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Shared = ReplicatedStorage.StarPals.Shared
local Signal = require(Shared.Signal)
local Sites = require(Shared.Config.Sites)
local ShipFit = require(Shared.Logic.ShipFit)
local SiteAccess = require(Shared.Logic.SiteAccess)

local State = require(script.Parent.Parent.State)
local Request = require(script.Parent.Parent.Util.Request)

export type TravelInfo = { from: string, to: string }
export type TravelResult = { from: string, to: string, ok: boolean, error: string? }
export type FadeHandler = (info: TravelInfo) -> ()

local REQUEST_TIMEOUT = 20 -- the server streams the target in before it answers
local FADE_TIMEOUT = 4 -- a fade (with launch sequence) may take this long
local ARRIVE_TIMEOUT = 8
local STREAM_TIMEOUT = 6
local SPAWN_TIMEOUT = 5
local ARRIVE_RADIUS = 470 -- studs around the site origin; sites are 3000 apart
local CAMERA_DISTANCE = 12.5
local CAMERA_PITCH = math.rad(-5) -- docs/welt/README.md, section 9

local localPlayer = Players.LocalPlayer :: Player

local TravelController = {}

TravelController.travelStarted = Signal.new() :: Signal.Signal<TravelInfo>
TravelController.travelEnded = Signal.new() :: Signal.Signal<TravelResult>

local started = false
local travelling = false
local fadeOut: FadeHandler? = nil
local fadeIn: FadeHandler? = nil

local function runFade(handler: FadeHandler?, info: TravelInfo)
	if handler == nil then
		return
	end
	local done = false
	task.spawn(function()
		local good, problem = pcall(handler, info)
		if not good then
			warn(`[StarPals] fade handler failed: {tostring(problem)}`)
		end
		done = true
	end)
	local deadline = os.clock() + FADE_TIMEOUT
	while not done and os.clock() < deadline do
		task.wait()
	end
end

local function getRoot(): BasePart?
	local character = localPlayer.Character
	local root = character and character:FindFirstChild("HumanoidRootPart")
	return if root and root:IsA("BasePart") then root else nil
end

local function waitUntil(timeout: number, condition: () -> boolean): boolean
	local deadline = os.clock() + timeout
	while not condition() do
		if os.clock() >= deadline then
			return false
		end
		task.wait(0.1)
	end
	return true
end

local function isAtSite(siteId: string): boolean
	local root = getRoot()
	local site = Sites.byId[siteId]
	if root == nil or site == nil then
		return false
	end
	local delta = root.Position - site.origin
	return math.sqrt(delta.X * delta.X + delta.Z * delta.Z) <= ARRIVE_RADIUS
end

local function siteFolder(siteId: string): Instance?
	local world = workspace:FindFirstChild("World")
	return world and world:FindFirstChild(siteId)
end

-- Ground below the feet and the landing pad are enough to lift the curtain.
local function isStreamedIn(siteId: string): boolean
	local root = getRoot()
	local folder = siteFolder(siteId)
	if root == nil or folder == nil then
		return false
	end
	local params = RaycastParams.new()
	params.FilterType = Enum.RaycastFilterType.Exclude
	if localPlayer.Character then
		params.FilterDescendantsInstances = { localPlayer.Character }
	end
	local ground = workspace:Raycast(root.Position, Vector3.new(0, -60, 0), params)
	local pad = folder:FindFirstChild("LandingPad")
	return ground ~= nil and pad ~= nil and pad:FindFirstChildWhichIsA("BasePart", true) ~= nil
end

local function landmarkPosition(siteId: string): Vector3
	local folder = siteFolder(siteId)
	local landmark = folder and folder:FindFirstChild("Landmark")
	if landmark and landmark:IsA("PVInstance") and landmark:FindFirstChildWhichIsA("BasePart", true) then
		return landmark:GetPivot().Position
	end
	return Sites.byId[siteId].origin
end

-- Puts the camera behind the player, looking at the landmark with a slight downward tilt.
-- The default camera scripts keep the direction and take over from there.
function TravelController.aimCamera(siteId: string)
	local camera = workspace.CurrentCamera
	local root = getRoot()
	if camera == nil or root == nil or Sites.byId[siteId] == nil then
		return
	end
	local target = landmarkPosition(siteId)
	local flat = Vector3.new(target.X - root.Position.X, 0, target.Z - root.Position.Z)
	if flat.Magnitude < 1 then
		return
	end
	local head = root.Position + Vector3.new(0, 1.5, 0)
	local look = CFrame.lookAt(head, head + flat) * CFrame.Angles(CAMERA_PITCH, 0, 0)
	camera.CFrame = look * CFrame.new(0, 0, CAMERA_DISTANCE)
end

function TravelController.isTravelling(): boolean
	return travelling
end

-- Both handlers may yield until their animation is done (4 s at most). `out` may include the launch sequence.
function TravelController.setFadeHandlers(out: FadeHandler?, back: FadeHandler?)
	fadeOut = out
	fadeIn = back
end

local function fly(info: TravelInfo): (boolean, string?)
	runFade(fadeOut, info)
	local reply = Request.callWithTimeout(REQUEST_TIMEOUT, "Travel.Go", info.to)
	-- After a lost reply the server may still have moved us, so look before giving up.
	if not reply.ok and not (reply.timedOut and isAtSite(info.to)) then
		return false, reply.error or "invalid"
	end
	if not waitUntil(ARRIVE_TIMEOUT, function(): boolean
		return isAtSite(info.to)
	end) then
		return false, "invalid"
	end
	State.setSite(info.to) -- lighting and backdrops switch behind the curtain
	waitUntil(STREAM_TIMEOUT, function(): boolean
		return isStreamedIn(info.to)
	end)
	TravelController.aimCamera(info.to)
	return true, nil
end

-- Yields until the flight is over. Returns ok, error code. Errors are also shown as a toast.
function TravelController.go(siteId: string): (boolean, string?)
	local site = Sites.byId[siteId]
	if travelling then
		return false, "busy"
	end
	if site == nil or siteId == State.getSite() then
		return false, if site == nil then "invalid" else "here"
	end
	if not SiteAccess.isOpen(siteId) then
		State.showError("closed")
		return false, "closed"
	end
	if ShipFit.missing(State.getStats().rocketTier, siteId) > 0 then
		State.showError("ship")
		return false, "ship"
	end

	travelling = true
	local info: TravelInfo = { from = State.getSite(), to = siteId }
	TravelController.travelStarted:Fire(info)

	local ran, ok, code = pcall(fly, info)
	if not ran then
		warn(`[StarPals] travel failed: {tostring(ok)}`)
		ok, code = false, "invalid"
	end
	runFade(fadeIn, info) -- always, otherwise the screen would stay black
	travelling = false
	if not ok then
		State.showError(code)
	end
	TravelController.travelEnded:Fire({ from = info.from, to = info.to, ok = ok, error = code })
	return ok, code
end

function TravelController.start()
	if started then
		return
	end
	started = true
	local function onCharacter(character: Model)
		character:WaitForChild("HumanoidRootPart", 10)
		task.wait(0.1) -- the camera scripts reset their view on spawn
		-- The server moves the character to its saved site shortly after spawning.
		local placed = waitUntil(SPAWN_TIMEOUT, function(): boolean
			return localPlayer.Character ~= character or (State.isReady() and isAtSite(State.getSite()))
		end)
		if placed and localPlayer.Character == character and not travelling then
			TravelController.aimCamera(State.getSite())
		end
	end
	localPlayer.CharacterAdded:Connect(onCharacter)
	if localPlayer.Character then
		task.spawn(onCharacter, localPlayer.Character)
	end
end

return TravelController
