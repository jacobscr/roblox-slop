"""The gamepad, button by button, with simulated presses: menus, lure and catch, cancel, board, fly, land.

    python tools/pad_keys.py [foot|flight]

Studio has no pad and simulated pad buttons never reach the game. So this fires every InputAction that is bound to the button and whose
context is on, which is what the engine does with a real press. The hardware itself, hints on screen and the sticks are not covered."""

import json
import sys
import time

from menu_input import LOOK
from server_plan import CLEAN, HELPERS, PROFILE, warnings
from shots import EVENT_LIB
from sync import Studio, push

LIB = EVENT_LIB + """
local pad = RS:WaitForChild("DevClient", 10)
local fired = {}
local function button(code, down) -- what a press does: every action bound to it, in contexts that are on
	local hit = 0
	for _, root in { game:GetService("ReplicatedStorage"), me } do
		for _, binding in root:GetDescendants() do
			if binding:IsA("InputBinding") and binding.KeyCode == Enum.KeyCode[code] then
				local action = binding.Parent
				local context = action:FindFirstAncestorWhichIsA("InputContext")
				if action.Enabled and context and context.Enabled and action.Type == Enum.InputActionType.Bool then
					action:Fire(down)
					hit += 1
				end
			end
		end
	end
	return hit
end
local function flight(name, ...) return pad:Invoke("call", "Controllers/FlightController", name, ...) end
"""


def main() -> None:
    part = sys.argv[1] if len(sys.argv) > 1 else "all"
    studio = Studio()
    run = lambda code: studio.run(LIB + code, "Client", 60)
    opened = lambda: json.loads(studio.run(LOOK, "Client", 30))["open"]
    phase = lambda: run('return pad:Invoke("phase")')

    def keys(*actions):
        steps = "".join(f"task.wait({a / 1000}) " if not isinstance(a, tuple) else
                        f'hit = button("{a[1]}", true) task.wait(0.08) button("{a[1]}", false) ' if a[0] == "keyPress" else
                        f'hit = button("{a[1]}", {"true" if a[0] == "keyDown" else "false"}) ' for a in actions)
        return run(f"local hit = 0 {steps} return hit")

    press = lambda code, after=600: keys(("keyPress", code), after)

    def check(name, good, detail=""):
        print("PASS" if good else "FAIL", name, detail, flush=True)

    try:
        push(studio, HELPERS, [])
        studio.run(f'game.ServerStorage:SetAttribute("TestProfileKey", "{PROFILE}")')
        studio.call("start_stop_play", {"is_start": True, "studio_id": studio.studio_id})
        time.sleep(11)
        run('debug("sky", 300) call("Controllers/GuideController", "skip") debug("set", "tutorial", 6) go(Vector3.new(-51, -4, 85), 2) return 1')

        if part != "flight":
            for button, name in {"DPadUp": "Book", "DPadLeft": "Backpack", "DPadDown": "Tasks", "DPadRight": "Settings"}.items():
                press(button)
                now = opened()
                press("ButtonB")
                check(f"{button} opens {name}, B closes", now == name and opened() == "-", now)

            press("ButtonR2", 900)
            now = phase()
            check("R2 lures", now in ("Throwing", "Luring", "Greeting"), now)
            press("ButtonB", 900)
            now = phase()
            check("B ends the catch", now == "Idle", now)
            time.sleep(1)
            # The whole catch: hold R2 while the animal is curious, let go while it is shy. No pilot.
            press("ButtonR2", 300)
            seen, until, down = [], time.time() + 45, False
            while time.time() < until:
                now, mood = run('local p = pad:Invoke("phase") return p .. " " .. tostring((call("Controllers/CatchController", "getInfo") or {}).mood)').split(" ", 1)
                if not seen or seen[-1] != now:
                    seen.append(now)
                want = now in ("Greeting", "Beaming") and mood in ("curious", "nil")
                if want != down:
                    keys(("keyDown" if want else "keyUp", "ButtonR2"))
                    down = want
                if now in ("Result", "Idle") and len(seen) > 1:
                    break
            if down:
                keys(("keyUp", "ButtonR2"))
            check("R2 held beams", "Beaming" in seen, " > ".join(seen))
            press("ButtonA", 1200)
            check("A goes on after the catch", phase() == "Idle", phase())

        if part == "foot":
            return
        run('local p for _, i in game.CollectionService:GetTagged("LandingPad") do if i:GetAttribute("PadId") == "LandingPad" then p = i end end go(p:GetPivot().Position + Vector3.new(9, 5, 4), 2) return 1')
        flag = lambda: run('return tostring(flight("getState"))')
        found = run("""local best, d = nil, 30
for _, p in workspace:GetDescendants() do
	if p:IsA("ProximityPrompt") and p.Enabled and p.Parent and p.GamepadKeyCode == Enum.KeyCode.ButtonL1 then
		local at = if p.Parent:IsA("Attachment") then p.Parent.WorldPosition else p.Parent.Position
		local far = (at - me.Character:GetPivot().Position).Magnitude
		if far < d then best, d = p, far end
	end
end
if not best then return "none" end
best:InputHoldBegin() task.wait(best.HoldDuration + 0.1) best:InputHoldEnd()
return best.GamepadKeyCode.Name .. " " .. best.ActionText""")
        check("the boarding prompt listens to L1", found.startswith("ButtonL1"), found)
        time.sleep(3.5)
        check("L1 boards", flag() == "SiteFlight", flag())
        where = lambda: [float(x) for x in run('local p = workspace.StarPalsFlights["Rocket_" .. me.UserId].Hull.Position return p.X .. " " .. p.Y .. " " .. p.Z').split()]
        before = where()
        keys(("keyDown", "ButtonA"), 1500, ("keyDown", "ButtonR1"), 1500)
        speed = run('return tostring(flight("getSpeed"))')
        keys(("keyUp", "ButtonR1"), ("keyUp", "ButtonA"), ("keyDown", "ButtonL2"), 2000, ("keyUp", "ButtonL2"))
        slow = run('return tostring(flight("getSpeed"))')
        check("A flies, R1 boosts", float(speed) > 25, f"speed {speed}, moved {sum((a - b) ** 2 for a, b in zip(where(), before)) ** 0.5:.0f}")
        check("L2 brakes", float(slow) < float(speed) / 2, slow)
        press("ButtonX", 400)
        until = time.time() + 30
        while flag() not in ("OnFoot", "Landed") and time.time() < until:
            time.sleep(1)
        time.sleep(1.5)
        check("X lands", flag() in ("OnFoot", "Landed"), flag())
        for line in warnings(studio):
            if "has no place" not in line:
                print("log:", line[:200])
    finally:
        studio.call("start_stop_play", {"is_start": False, "studio_id": studio.studio_id})
        time.sleep(1)
        print(studio.run(CLEAN))
        studio.close()


if __name__ == "__main__":
    main()
