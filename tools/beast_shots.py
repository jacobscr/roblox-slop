"""beast_shots.py OUT_DIR ["name name"]: own playtest, all animals with bones side by side: at rest, curious, shy and walking. Changes nothing in the place."""
import sys
import time
from pathlib import Path

from server_plan import CLEAN, HELPERS
from shots import EVENT_LIB, Camera
from sync import Studio, push

NAMES = (sys.argv[2:3] or ["tuftle blibbo wadlo blumsy lillop hummbo glubbin noctulip pearlo solmellow"])[0].split()
MAKE = """
debug("sky", 300) call("Controllers/GuideController", "skip")
go(Vector3.new(-4, 7, 69), 6)
local P = game.Players.LocalPlayer.PlayerScripts
local AM = require(P:FindFirstChild("AlienModels", true))
local Aliens = require(game.ReplicatedStorage.StarPals.Shared.Config.Aliens)
local folder = Instance.new("Folder") folder.Name = "Zoo" folder.Parent = workspace
local base = Vector3.new(0, 60, 40)
local floor = Instance.new("Part") floor.Anchored = true floor.Size = Vector3.new(60, 1, 30) floor.Position = base - Vector3.new(0, 0.5, 0) floor.Color = Color3.fromRGB(96, 110, 70) floor.Material = Enum.Material.Grass floor.Parent = folder
for i, n in string.split("%s", " ") do
	local b = AM.build(Aliens.byId[n].look, {}) b.model.Name = n b.model.Parent = folder
	b.model:PivotTo(CFrame.new(base + Vector3.new(((i - 1) %% 5 - 2) * 5, b.lift, if i > 5 then 5 else -1)) * CFrame.Angles(0, math.rad(200), 0))
end
return "made"
"""
MOOD = """for _, m in workspace.Zoo:GetChildren() do if m:IsA("Model") then m:SetAttribute("Mood", "%s") end end task.wait(1.2) return 1"""
WALK = """task.spawn(function() local from = os.clock() local at = {} for _, m in workspace.Zoo:GetChildren() do if m:IsA("Model") then at[m] = m:GetPivot() end end
while os.clock() - from < 20 do local d = game:GetService("RunService").Heartbeat:Wait() for m, c in at do at[m] = c * CFrame.new(0, 0, -math.cos((os.clock() - from) * 2) * 3 * d) m:PivotTo(at[m]) end end end) task.wait(0.4) return 1"""


def main() -> None:
    folder = Path(sys.argv[1])
    folder.mkdir(parents=True, exist_ok=True)
    studio = Studio()
    camera = Camera(studio, folder, "zoo")
    try:
        push(studio, HELPERS, [])
        studio.call("start_stop_play", {"is_start": True, "studio_id": studio.studio_id})
        time.sleep(9)
        print(studio.run(EVENT_LIB + MAKE % " ".join(NAMES), "Client", 60))
        view = ([0, 67, 58], [0, 61, 40]) if len(NAMES) > 1 else ([-8, 62.6, 47.5], [-10, 60.9, 39])
        for mood in ("", "curious", "shy"):
            studio.run(MOOD % mood, "Client")
            camera.shoot(mood or "rest", view)
        studio.run(MOOD % "", "Client")
        studio.run(WALK, "Client")
        camera.shoot("walk", view)
        print(studio.call("get_console_output", {"studio_id": studio.studio_id})[-1500:] if False else "")
    finally:
        studio.call("start_stop_play", {"is_start": False, "studio_id": studio.studio_id})
        time.sleep(1)
        print(studio.run(CLEAN))
        studio.close()


if __name__ == "__main__":
    main()
