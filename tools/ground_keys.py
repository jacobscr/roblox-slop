"""Keys in a catch ground, pressed like a player: space jumps and does not lure, a click lures, walking away ends the catch.

    python tools/ground_keys.py
"""

import time

from server_plan import CLEAN, HELPERS, PROFILE, warnings
from shots import EVENT_LIB
from sync import Studio, push

LIB = EVENT_LIB + 'local pad = RS:WaitForChild("DevClient", 10)\n'


def main() -> None:
    studio = Studio()
    run = lambda code: studio.run(LIB + code, "Client", 60)

    def keys(*actions):
        studio.call("user_keyboard_input", {"studio_id": studio.studio_id, "datamodel_type": "Client", "actions": list(actions)})

    def check(name, good, detail=""):
        print("PASS" if good else "FAIL", name, detail, flush=True)

    try:
        push(studio, HELPERS, [])
        studio.run(f'game.ServerStorage:SetAttribute("TestProfileKey", "{PROFILE}")')
        studio.call("start_stop_play", {"is_start": True, "studio_id": studio.studio_id})
        time.sleep(12)
        run('debug("sky", 300) call("Controllers/GuideController", "skip") debug("set", "tutorial", 6) go(Vector3.new(-51, -4, 85), 2) return 1')
        run("""
me:SetAttribute("Jumps", 0)
local h = me.Character.Humanoid
h.StateChanged:Connect(function(_, new) if new == Enum.HumanoidStateType.Jumping then me:SetAttribute("Jumps", me:GetAttribute("Jumps") + 1) end end)
return 1""")
        here = run('return tostring(call("Controllers/SpotController", "getCurrent")) .. " " .. tostring(me.Character:GetPivot().Position)')
        check("ready in the ground", here.startswith("meadow_"), here)
        press = {"action": "keyPress", "key_code": "Space"}
        wait = {"action": "wait", "wait_time_ms": 1200}
        keys(press, wait, press, wait)
        jumps, phase = run('return me:GetAttribute("Jumps") .. " " .. pad:Invoke("phase")').split()
        check("space jumps", int(jumps) >= 2, f"{jumps} jumps")
        check("space does not lure", phase == "Idle", phase)
        time.sleep(1.5)
        check("the jump key is not stuck", run('return me:GetAttribute("Jumps") .. " " .. tostring(me.Character.Humanoid.Jump)') == f"{jumps} false")
        size = run('local v = workspace.CurrentCamera.ViewportSize return v.X .. " " .. v.Y').split()
        studio.call("user_mouse_input", {"studio_id": studio.studio_id, "datamodel_type": "Client", "actions": [
            {"action": "moveTo", "x": int(float(size[0]) * 0.6), "y": int(float(size[1]) * 0.55)}, {"action": "mouseButtonClick", "mouse_button": "left"}]})
        time.sleep(1)
        phase = run('return pad:Invoke("phase")')
        check("a click lures", phase in ("Throwing", "Luring", "Greeting"), phase)
        run('go(Vector3.new(36, 9, 62), 2.5) return 1')
        check("walking away ends it", run('return pad:Invoke("phase")') == "Idle", run('return pad:Invoke("phase")'))
        check("grey button shows the way", run('return tostring(call("Controllers/GroundController", "getSeek") ~= nil)') == "true")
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
