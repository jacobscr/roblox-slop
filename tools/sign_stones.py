"""The three sign stones of the meadow (docs/integration/lichtzeichen.md): puts them into Workspace.World.pompom_meadow.SignStones, Edit only.

  python tools/sign_stones.py        puts them up anew; also after every tools/build_world.py pompom_meadow, which clears the whole place

Model sign_stone (tools/concept/extras.mjs, tools/model/from_concept.py). An invisible plate in front of its three bowls shows the signs.
Places tested with: python tools/placement.py fit sign_stone X Z YAW
"""
import json

from model_preview import STOCK
from sync import Studio
from upload_models import IDS, take

STONES = [  # id, x, z, yaw (0 = its face looks to -Z), why there
    ["meadow_1", 27, 17, 150],  # at the fork to the lake, beside the lamp (not behind it), seen from the start between signpost and shop
    ["meadow_2", 157, 137, 98],  # in the fork between the fields and the road to the lake, face to the bridge
    ["meadow_3", 201, 169, 12],  # where the climb to the Drill Scree leaves the road, face to the road
]
BUILD = """
if game.PlaceId ~= 87060657048024 or game:GetService("RunService"):IsRunning() then error("wrong place or playing") end
local site = workspace.World.pompom_meadow
local old = site:FindFirstChild("SignStones") if old then old:Destroy() end
local folder = Instance.new("Folder") folder.Name = "SignStones" folder.Parent = site
local params = RaycastParams.new() params.FilterType = Enum.RaycastFilterType.Include params.FilterDescendantsInstances = { workspace.Terrain }
local out = {}
for _, one in game:GetService("HttpService"):JSONDecode([==[%s]==]) do
	local id, x, z, yaw = table.unpack(one)
	local turn, low, high = CFrame.new(x, 0, z) * CFrame.Angles(0, math.rad(yaw), 0), math.huge, -math.huge
	for _, p in { { 0, 0 }, { 2, 0.8 }, { -2, 0.8 }, { 2, -0.8 }, { -2, -0.8 } } do
		local hit = workspace:Raycast((turn * CFrame.new(p[1], 0, p[2])).Position + Vector3.yAxis * 120, -Vector3.yAxis * 400, params)
		low, high = math.min(low, hit.Position.Y), math.max(high, hit.Position.Y)
	end
	local at = turn + Vector3.yAxis * (low + 0.15)
	local model = Instance.new("Model") model.Name = "sign_stone"
	local stone = game.ServerStorage.StarPalsModels.sign_stone:Clone()
	stone.Anchored, stone.CanTouch, stone.Material = true, false, Enum.Material.SmoothPlastic
	stone:PivotTo(at) stone.Parent = model
	local plate = Instance.new("Part") -- bowls at 1.95, 3.7 and 5.45 above the ground, 0.05 in front of their floor
	plate.Name, plate.Size, plate.CFrame = "Signs", Vector3.new(1.75, 5.25, 0.1), at * CFrame.new(0, 3.7, -0.52)
	plate.Anchored, plate.Transparency, plate.CastShadow = true, 1, false
	plate.CanCollide, plate.CanTouch, plate.CanQuery = false, false, false
	plate:SetAttribute("StoneId", id) plate:AddTag("SignStone") plate.Parent = model
	model.PrimaryPart = stone model.Parent = folder
	table.insert(out, ("%%s at %%d %%.1f %%d, ground %%.1f to %%.1f"):format(id, x, at.Y, z, low, high))
end
return table.concat(out, "\\n")
"""

if __name__ == "__main__":
    studio = Studio()
    try:
        studio.run(STOCK % json.dumps(["sign_stone"]))
        studio.run(take("sign_stone", json.loads(IDS.read_text())["sign_stone"]))
        print(studio.run(BUILD % json.dumps(STONES)))
    finally:
        studio.close()
