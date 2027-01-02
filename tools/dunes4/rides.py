"""Rides of Pink Dunes with a figure in the running game: where it goes, where it ends, one picture on the way.

  python tools/dunes4/rides.py OUT_DIR [--slow] [KiteLine SaltLine LongRun BowlRun SailCar HumDraft CanyonDraft]
--slow: for pictures of the rider, the rides creep.
"""
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))
from edit_shots import capture  # noqa: E402
from server_plan import CLEAN, HELPERS, PROFILE  # noqa: E402
from shots import EVENT_LIB  # noqa: E402
from sync import Studio, push  # noqa: E402

ALL = ["KiteLine", "SaltLine", "LongRun", "BowlRun", "SailCar", "HumDraft", "CanyonDraft"]
RIDE = """
local toy = workspace.World.pompom_dunes.Toys.%s
local pad = toy.PrimaryPart
local root = me.Character.HumanoidRootPart
local human = me.Character.Humanoid
local slide = toy:HasTag("Slide")
local down = if slide then pad.CFrame.LookVector else Vector3.zero
local at = pad.Position + Vector3.new(0, 4, 0)
if SLOW then toy:SetAttribute("MaxSpeed", if slide then 20 else 12) end
shared.ride = { done = false, track = {} }
root.Anchored = true root.CFrame = CFrame.lookAlong(at, if slide then Vector3.new(down.X, 0, down.Z) else Vector3.zAxis)
task.spawn(function()
	for _ = 1, 40 do if workspace:Raycast(at, Vector3.new(0, -12, 0)) then break end task.wait(0.1) end
	task.wait(1.5) root.Anchored = false
	local since, still, riding = os.clock(), 0, false
	while os.clock() - since < 24 do
		local on = root:FindFirstChild("StarPalsRide") ~= nil
		if on and not riding then riding = true table.insert(shared.ride.track, "START") end
		if riding and not on then
			table.insert(shared.ride.track, "END " .. tostring(human:GetState().Name))
			for _ = 1, 12 do task.wait(0.25) local p = root.Position - Vector3.new(3000, 0, 0) table.insert(shared.ride.track, string.format("%%.0f,%%.1f,%%.0f", p.X, p.Y, p.Z)) end
			break
		end
		local p = root.Position - Vector3.new(3000, 0, 0)
		table.insert(shared.ride.track, string.format("%%.0f,%%.1f,%%.0f", p.X, p.Y, p.Z))
		task.wait(0.4)
	end
	table.insert(shared.ride.track, string.format("%%.1f s, health %%d, floor %%s", os.clock() - since, human.Health, human.FloorMaterial.Name))
	shared.ride.done = true
end) return 1"""
WHERE = """local r = me.Character.HumanoidRootPart local v = r.AssemblyLinearVelocity return string.format("%.1f,%.1f,%.1f,%.1f,%.1f,%.1f", r.Position.X, r.Position.Y, r.Position.Z, v.X, v.Y, v.Z)"""


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    folder = Path(sys.argv[1]); folder.mkdir(parents=True, exist_ok=True)
    slow = "--slow" in sys.argv
    names = [name for name in sys.argv[2:] if name != "--slow"] or ALL
    studio = Studio()
    try:
        push(studio, HELPERS, [])
        studio.run(f'game.ServerStorage:SetAttribute("TestProfileKey", "{PROFILE}")')
        studio.call("start_stop_play", {"is_start": True, "studio_id": studio.studio_id})
        time.sleep(11)
        studio.run(EVENT_LIB + """debug("set", "tutorial", 6) debug("gear", "rocket", 1) debug("set", "site", "pompom_dunes") debug("place", Vector3.new(3006, 8, 62)) task.wait(4) call("Controllers/GuideController", "skip")
for _, gui in me.PlayerGui:GetChildren() do if gui:IsA("ScreenGui") then gui.Enabled = false end end debug("sky", 170) return 1""", "Client", 60)
        for name in names:
            studio.run(EVENT_LIB + f"local SLOW = {str(slow).lower()}\n" + RIDE % name, "Client", 60)
            time.sleep(3.6)
            for number in range(3):
                answer = studio.run(EVENT_LIB + WHERE, "Client", 20)
                x, y, z, vx, vy, vz = [float(v) for v in str(answer).strip().strip('"').split(",")]
                long = max((vx * vx + vz * vz) ** 0.5, 0.01)
                fx, fz = (vx / long, vz / long) if long > 3 else (0.7, 0.7)
                eye = [x + vx * 0.7 - fx * 2 - fz * 13, y + vy * 0.7 + 4, z + vz * 0.7 - fz * 2 + fx * 13]
                (folder / f"{name}_{number}.jpg").write_bytes(capture(studio, name, eye, [x + vx * 0.7, y + vy * 0.7, z + vz * 0.7], "Client"))
            for _ in range(30):
                if "true" in str(studio.run("return tostring(shared.ride.done)", "Client", 20)):
                    break
                time.sleep(1)
            print(name, studio.run('return table.concat(shared.ride.track, "  ")', "Client", 20))
    finally:
        errors = studio.call("get_console_output", {"studio_id": studio.studio_id})
        (folder / "console.txt").write_text(str(errors), encoding="utf-8")
        studio.call("start_stop_play", {"is_start": False, "studio_id": studio.studio_id})
        time.sleep(1)
        print(studio.run(CLEAN))
        studio.close()


if __name__ == "__main__":
    main()
