"""hero_shots.py OUT_DIR species ground_id: own playtest, one animal at the edge of its catch ground as a player sees it. Changes nothing in the place.
Pictures: day 10 studs (rest, curious), day 60 studs, night 10 studs, and day side by side: shiny, weather, unknown (black)."""
import json
import sys
import time
from pathlib import Path

from cover_shots import PLACE_
from server_plan import CLEAN, HELPERS
from shots import EVENT_LIB, Camera
from sync import Studio, push

MAKE = EVENT_LIB + """
local P = game.Players.LocalPlayer.PlayerScripts
local AM = require(P:FindFirstChild("AlienModels", true))
local Aliens = require(game.ReplicatedStorage.StarPals.Shared.Config.Aliens)
local p = game.HttpService:JSONDecode([==[%s]==])
local options = game.HttpService:JSONDecode([==[%s]==])
local old = workspace:FindFirstChild("Hero") if old then old:Destroy() end
local folder = Instance.new("Folder") folder.Name = "Hero" folder.Parent = workspace
local way = Vector3.new(p.wx, 0, p.wz)
local params = RaycastParams.new() params.FilterType = Enum.RaycastFilterType.Include params.FilterDescendantsInstances = { workspace.Terrain }
local out = {}
for i, one in options do
	local at = Vector3.new(p.x, p.y, p.z) + way * (p.edge + 1.5) + way:Cross(Vector3.yAxis) * (i - (#options + 1) / 2) * 4.5
	local hit = workspace:Raycast(at + Vector3.new(0, 20, 0), Vector3.new(0, -60, 0), params)
	local b = AM.build(Aliens.byId["%s"].look, one)
	b.model:SetAttribute("Mood", one.mood)
	b.model.Parent = folder
	b.model:PivotTo(CFrame.lookAt(hit.Position, hit.Position + way) * CFrame.Angles(0, math.rad(-58), 0) + Vector3.new(0, b.lift, 0))
	out = { hit.Position.X, hit.Position.Y, hit.Position.Z }
end
me.Character:PivotTo(CFrame.new(p.x - way.X * 25, p.y + 4, p.z - way.Z * 25))
me.Character.PrimaryPart.Anchored = true
task.wait(1.6)
return table.concat(out, ",")
"""


def main() -> None:
    folder, species, ground = Path(sys.argv[1]), sys.argv[2], sys.argv[3]
    folder.mkdir(parents=True, exist_ok=True)
    studio = Studio()
    camera = Camera(studio, folder, species)
    try:
        push(studio, HELPERS, [])
        studio.call("start_stop_play", {"is_start": True, "studio_id": studio.studio_id})
        time.sleep(11)
        sky = lambda time_: studio.run(EVENT_LIB + f'debug("sky", {time_}) call("Controllers/GuideController", "skip") task.wait(2) return 1', "Client")
        sky(300)
        p = json.loads(studio.run(PLACE_.replace("CEILING", "200").replace("ID", ground), "Client", 60))
        side = (-p["wz"], p["wx"])

        def make(*options):
            return [float(c) for c in studio.run(MAKE % (json.dumps(p), json.dumps(options), species), "Client", 40).split(",")]

        def view(at, r, up, turn=0.35):
            return ([at[0] + p["wx"] * r + side[0] * r * turn, at[1] + up, at[2] + p["wz"] * r + side[1] * r * turn], [at[0], at[1] + 0.9, at[2]])

        for mood in ("rest", "curious"):
            at = make({"mood": mood})
            camera.shoot(f"day_{mood}", view(at, 6, 2.6))
        camera.shoot("day_60", view(at, 56, 9, 0))
        at = make({"shiny": True}, {"weatherVariant": "bubble_rain"}, {"silhouette": True})
        camera.shoot("kinds", view(at, 11, 4))
        at = make({"mood": "rest"})
        sky(1500)
        time.sleep(14)
        camera.shoot("night", view(at, 6, 2.6))
        camera.shoot("night_60", view(at, 56, 9, 0))
    finally:
        studio.call("start_stop_play", {"is_start": False, "studio_id": studio.studio_id})
        time.sleep(1)
        print(studio.run(CLEAN))
        studio.close()


if __name__ == "__main__":
    main()
