"""rocket_stock.py: the four ships of the player, from the uploaded meshes into ServerStorage.StarPalsRockets (contract: docs/integration/flight.md)
and, without flames, into ReplicatedStorage.StarPals.Assets.Ships for the one that stands on the first pad.

  python tools/rocket_stock.py            all four, a ship that is not uploaded yet stays the Scout

world/ships/<ship>.json holds the places (written by tools/model/rockets.py): seat, beam, nozzles with flames, wheel and dish.
"""
import json

from model_preview import STOCK
from sync import ROOT, Studio
from upload_models import IDS, take

SHIPS = ("hopper_ship", "glider", "ranger_ship", "ring_ship")
SHIPS_DIR = ROOT / "world" / "ships"
FLAMES = {"outer": [[255, 150, 70], 0.35], "core": [[255, 226, 170], 0]}
# What reaches far over the 6 x 5 x 12 hull gets its own invisible solid part, so that no wing goes through a tree: [middle, size, round].
BUMPERS = {
    "ranger_ship": [[[0, 1.2, 2.4], [13.4, 1.6, 6], False], [[0, -0.3, -7.6], [2, 1.4, 3.2], False]],
    "ring_ship": [[[0, 0.15, -1.5], [12.2, 1.6, 4.6], False], [[0, 1.6, 8], [4.4, 4.4, 4], False], [[0, 1.4, 4.9], [1.3, 9, 9], True]],
}
# The parts a ship brings along (tools/concept/extras.mjs): Scout heat shield, Ranger also hull plating, Ring Cruiser also the engine heater.
PARTS = {"glider": {"scout_parts": "metal"}, "ranger_ship": {"ranger_parts": "metal"}, "ring_ship": {"ring_parts": "metal", "ring_parts_glow": "glow"}}
WHEEL_SPEED, DISH_SPEED = 14, 22  # degrees per second

BUILD = """
local plans = game:GetService("HttpService"):JSONDecode([==[%s]==])
local stock = game.ServerStorage.StarPalsModels
local function fresh(parent, name)
	local folder = parent:FindFirstChild(name) or Instance.new("Folder")
	folder.Name, folder.Parent = name, parent
	folder:ClearAllChildren()
	return folder
end
local assets = game.ReplicatedStorage.StarPals:FindFirstChild("Assets") or Instance.new("Folder")
assets.Name, assets.Parent = "Assets", game.ReplicatedStorage.StarPals
local flying, standing = fresh(game.ServerStorage, "StarPalsRockets"), fresh(assets, "Ships")
local function V(list) return Vector3.new(list[1], list[2], list[3]) end
local out = {}
for _, plan in plans do
	local model = Instance.new("Model")
	model.Name = "Ship_" .. plan.tier
	model:SetAttribute("Tier", plan.tier)
	local hull = Instance.new("Part") -- the only solid part; upright, front -Z
	hull.Name, hull.Size, hull.CFrame, hull.Transparency, hull.CastShadow, hull.Parent = "Hull", Vector3.new(6, 5, 12), CFrame.identity, 1, false, model
	local legs = Instance.new("Model")
	legs.Name, legs.Parent = "Legs", model
	for _, piece in plan.pieces do
		local part = stock[piece.mesh]:Clone()
		part.Anchored, part.CanCollide, part.CanTouch, part.CanQuery, part.Massless = false, false, false, false, true
		part:PivotTo(CFrame.identity)
		if piece.kind == "glass" then
			part.Material, part.Transparency, part.Color = Enum.Material.Glass, 0.55, Color3.fromRGB(190, 222, 232)
		elseif piece.kind == "metal" then
			part.Material = Enum.Material.SmoothPlastic
		end
		if piece.turns then
			local joint = Instance.new("Weld") -- the client turns C0
			joint.Name, joint.Part0, joint.Part1 = "Turner", hull, part
			joint.C0 = CFrame.new(V(piece.turns.at))
			joint.C1 = part.CFrame:ToObjectSpace(hull.CFrame * joint.C0)
			joint:SetAttribute("TurnAxis", V(piece.turns.axis))
			joint:SetAttribute("TurnSpeed", piece.turns.speed)
			joint.Parent = part
		end
		part.Parent = if piece.kind == "legs" then legs else model
	end
	for _, one in plan.bumpers do
		local solid = Instance.new("Part") -- a round one is a cylinder around the long axis of the ship
		solid.Name, solid.Size, solid.Transparency, solid.CastShadow, solid.Massless = "Bumper", V(one[2]), 1, false, true
		solid.CFrame = CFrame.new(V(one[1])) * (if one[3] then CFrame.Angles(0, math.pi / 2, 0) else CFrame.identity)
		solid.Shape = if one[3] then Enum.PartType.Cylinder else Enum.PartType.Block
		solid.CanTouch, solid.CanQuery, solid.Parent = false, false, model
	end
	for _, one in { { "SeatPoint", plan.seat }, { "BeamMount", plan.beam } } do
		local point = Instance.new("Attachment")
		point.Name, point.Position, point.Parent = one[1], V(one[2]), hull
	end
	model.PrimaryPart = hull
	model:Clone().Parent = standing
	for _, look in plan.flames do
		local flame = Instance.new("Part")
		flame.Name, flame.Size, flame.CFrame = "Flame", V(look.size), CFrame.new(V(look.at))
		flame.Color, flame.Transparency, flame.Material = Color3.fromRGB(table.unpack(look.color)), look.clear, Enum.Material.Neon
		flame.CanCollide, flame.CanTouch, flame.CanQuery, flame.CastShadow, flame.Massless = false, false, false, false, true
		flame:SetAttribute("Thrust", 1)
		if look.booster then flame:SetAttribute("Booster", true) end
		if look.trail then flame:SetAttribute("Trail", true) end
		local egg = Instance.new("SpecialMesh") egg.MeshType = Enum.MeshType.Sphere egg.Parent = flame
		flame.Parent = model
	end
	model.Parent = flying
	table.insert(out, model.Name .. " " .. plan.ship .. " " .. #model:GetDescendants())
end
return table.concat(out, "\\n")
"""


def scout() -> dict:
    flames = []
    for side in (-1, 1):
        for kind, size in (("outer", [1.15, 1.15, 6]), ("core", [0.65, 0.65, 4])):
            flames.append({"size": size, "at": [1.78 * side, 0.1, 6.6], "color": FLAMES[kind][0], "clear": FLAMES[kind][1], "trail": kind == "outer"})
    pieces = [{"mesh": f"glider_{name}", "kind": kind} for name, kind in (("metal", "metal"), ("legs_metal", "legs"), ("glow", "glow"), ("glass", "glass"))]
    return {"ship": "glider", "seat": [0, 1.1, 0.5], "beam": [0, -0.4, -6.8], "pieces": pieces, "flames": flames}


def plan(ship: str, ids: dict) -> dict:
    path = SHIPS_DIR / f"{ship}.json"
    if ship == "glider" or not path.exists() or f"{ship}_metal" not in ids:
        return scout()
    points = json.loads(path.read_text())
    pieces = [{"mesh": f"{ship}_{name}", "kind": kind} for name, kind in (("metal", "metal"), ("legs_metal", "legs"), ("glow", "glow"), ("glass", "glass"))]
    for key, at, speed in (("Wheel", "axisPoint", WHEEL_SPEED), ("Dish", "pivot", DISH_SPEED)):
        if key in points:
            axis = points[key].get("axisDirection") or points[key]["bearingAxis"]
            pieces += [{"mesh": name, "kind": "glow" if name.endswith("glow") else "metal", "turns": {"at": points[key][at], "axis": axis, "speed": speed}} for name in points[key]["pieces"]]
    flames = []
    for nozzle in points["Nozzles"]:
        for one in nozzle["flames"]:
            color, clear = FLAMES[one["part"]]
            main = nozzle["kind"] == "main" and "Top" not in nozzle["name"]
            flames.append({"size": one["size"], "at": one["position"], "color": color, "clear": clear, "booster": nozzle["kind"] == "booster", "trail": main and one["part"] == "outer"})
    return {"ship": ship, "seat": points["SeatPoint"], "beam": points["BeamMount"], "pieces": pieces, "flames": flames}


if __name__ == "__main__":
    ids = json.loads(IDS.read_text())
    plans = [dict(plan(ship, ids), tier=tier, bumpers=BUMPERS.get(ship, [])) for tier, ship in enumerate(SHIPS)]
    for one in plans:
        one["pieces"] += [{"mesh": mesh, "kind": kind} for mesh, kind in PARTS.get(one["ship"], {}).items() if mesh in ids]
    meshes = sorted({piece["mesh"] for one in plans for piece in one["pieces"]})
    studio = Studio()
    try:
        studio.run(STOCK % json.dumps(meshes))
        for name in meshes:
            studio.run(take(name, ids[name]))
        print(studio.run(BUILD % json.dumps(plans)))
    finally:
        studio.close()
