"""walk_film.py OUT_DIR [level ...]: films the lamp in the hand in an own playtest: standing, walking, running, jumping, from the side, front and back.
Writes one video per level (path printed) and OUT_DIR/times_LEVEL.json. Changes nothing in the place."""
import json
import sys
import time
from pathlib import Path

from server_plan import CLEAN, HELPERS, PROFILE
from shots import EVENT_LIB
from sync import Studio, push

# One view takes 6 seconds: 1 s standing, 2 s walking, 2 s running, 1 s with a jump.
# The way is a circle on open flat ground: (-86, 262) was found by raycasts, nothing stands within 14 studs.
FILM = EVENT_LIB + """
local middle = Vector3.new(-86, 0, 262)
for _, gui in me.PlayerGui:GetChildren() do if gui:IsA("ScreenGui") then gui.Enabled = false end end
local root, human = me.Character.PrimaryPart, me.Character.Humanoid
local camera = workspace.CurrentCamera
camera.CameraType = Enum.CameraType.Scriptable
local views = { Vector3.new(7, 0.8, -0.5), Vector3.new(-1.5, 1, -7), Vector3.new(2.5, 2.2, 7.5) }
-- plants and butterflies between camera and body would hide the arm: unseen for the film, only on this client
-- (the cover answers no spatial query, so every part is looked at once)
for _, part in workspace:GetDescendants() do
	if part:IsA("BasePart") and part ~= workspace.Terrain and not part:IsDescendantOf(me.Character) and (part.Position - Vector3.new(-86, 50, 262)).Magnitude < 27 then
		part.LocalTransparencyModifier = 1
	end
end
local began = os.clock()
workspace:SetAttribute("Film", true)
local jumped = 0
local loop
loop = game:GetService("RunService").RenderStepped:Connect(function()
	local now = os.clock() - began
	local view = math.floor(now / 6) + 1
	if view > #views or human.Parent == nil then
		loop:Disconnect() workspace:SetAttribute("Film", nil) return
	end
	local t = now % 6
	local speed = if t < 1 then 0 elseif t < 3 then 8 else 16
	human.WalkSpeed = math.max(speed, 1)
	local out = (root.Position - middle) * Vector3.new(1, 0, 1)
	local along = Vector3.new(-out.Z, 0, out.X).Unit
	human:Move(if speed == 0 then Vector3.zero else (along + out.Unit * math.clamp((9 - out.Magnitude) * 0.25, -0.6, 0.6)).Unit)
	if t > 5 and jumped < view then jumped = view human.Jump = true end
	local at = CFrame.new(root.Position) * root.CFrame.Rotation
	camera.CFrame = CFrame.lookAt(at * views[view], at * Vector3.new(0.3, 0.1, -0.3))
	camera.FieldOfView = 45
end)
return 1
"""


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    out, levels = Path(sys.argv[1]), sys.argv[2:] or ["0", "5"]
    out.mkdir(parents=True, exist_ok=True)
    studio = Studio()
    try:
        push(studio, HELPERS, [])
        studio.run(f'game.ServerStorage:SetAttribute("TestProfileKey", "{PROFILE}")')
        studio.call("start_stop_play", {"is_start": True, "studio_id": studio.studio_id})
        time.sleep(11)
        studio.run(EVENT_LIB + 'debug("sky", 300) call("Controllers/GuideController", "skip") debug("set", "tutorial", 6) return 1', "Client")
        for level in levels:
            studio.run(EVENT_LIB + f'debug("gear", "beamer", {level}) return 1', "Client")
            studio.run(f'game.Players:GetPlayers()[1]:SetAttribute("BeamerLevel", {level}) return 1', "Server")
            time.sleep(1.5)
            begin = {"is_start": True, "datamodel_type": "Client", "studio_id": studio.studio_id}
            studio.run(EVENT_LIB + "me:RequestStreamAroundAsync(Vector3.new(-77, 48, 262), 3) debug('place', Vector3.new(-77, 51, 262)) task.wait(1.5) return 1", "Client", 20)
            print(str(studio.call("video_capture", begin))[:200])
            studio.run(FILM, "Client")
            time.sleep(18.3)
            done = studio.call("video_capture", {**begin, "is_start": False})
            print(level, done)
            (out / f"film_{level}.json").write_text(json.dumps(done), encoding="utf-8")
    finally:
        studio.call("start_stop_play", {"is_start": False, "studio_id": studio.studio_id})
        time.sleep(1)
        print(studio.run(CLEAN))
        studio.close()


if __name__ == "__main__":
    main()
