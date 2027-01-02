"""catch_feel.py OUT_DIR [DEVICE] [parts]: the catch system as a player meets it, in one playtest, with a picture of each moment.
parts: click, easy, hard, peek, stones, sound (all of them without a word). DEVICE: default or iphone_14."""
import json
import sys
import time
from pathlib import Path

from catch_shots import GO
from cover_shots import PLACE_
from server_plan import CLEAN, HELPERS, PROFILE, warnings
from shots import DEVICE, EVENT_LIB, Camera
from sync import Studio, push

LIB = EVENT_LIB + '''
local Input = { pressPrimary = function(on) call("Controllers/InputController", "pressPrimary", on) end } -- a require here would be a second copy
local function phase() return client:Invoke("phase") end
local function until_(name, seconds) local t = os.clock() while phase() ~= name and os.clock() - t < seconds do task.wait() end return phase() == name end
local function log() return client:Invoke("log") end
local function bag() return #debug("get").backpack end
'''


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    out = Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True)
    device = sys.argv[2] if len(sys.argv) > 2 else "default"
    parts = sys.argv[3].split(",") if len(sys.argv) > 3 else ["click", "easy", "hard", "peek", "stones", "sound"]
    studio = Studio()

    def run(code, wait=60):
        return studio.run(LIB + code, "Client", wait)

    def mouse(*actions):
        studio.call("user_mouse_input", {"studio_id": studio.studio_id, "datamodel_type": "Client", "actions": list(actions)})

    def ground(name, species=None):
        studio.run(GO % studio.run(PLACE_.replace("CEILING", "200").replace("ID", name), "Client", 60), "Client", 40)
        if species:
            run(f'debug("next", "{species}") return 1')

    camera = Camera(studio, out, device)
    try:
        studio.run(DEVICE % (device, device))
        push(studio, HELPERS, [])
        studio.run(f'game.ServerStorage:SetAttribute("TestProfileKey", "{PROFILE}")')
        studio.call("start_stop_play", {"is_start": True, "studio_id": studio.studio_id})
        time.sleep(12)
        run('debug("sky", 300) call("Controllers/GuideController", "skip") debug("set", "tutorial", 6) task.wait(1) return 1')
        ground("west_fields")
        if "click" in parts:
            run("log() return 1"); camera.shoot("0_ready")
            size = json.loads(run('local v = workspace.CurrentCamera.ViewportSize return game.HttpService:JSONEncode({v.X, v.Y})'))
            at = {"x": int(size[0] * 0.55), "y": int(size[1] * 0.5)}
            quick = [{"action": "moveTo", **at}]
            for _ in range(10):
                quick += [{"action": "mouseButtonClick", "mouse_button": "left"}, {"action": "wait", "wait_time_ms": 120}]
            mouse(*quick); time.sleep(0.5)
            print("ten clicks:", run("return phase()"), "|", run("return log()").replace("\n", " / "))
            # the real mouse: only it aims, the button on the screen throws at once
            mouse({"action": "moveTo", **at}, {"action": "mouseButtonDown", "mouse_button": "left"}); time.sleep(0.5); camera.shoot("1_aim")
            run('debug("next", "noctulip") return 1')  # a picture takes up to two seconds, so a slow species poses for them
            mouse({"action": "moveTo", **at}, {"action": "mouseButtonUp", "mouse_button": "left"})
            if device != "default":
                run('client:Invoke("lure") return 1')
            print("luring", run('return tostring(until_("Luring", 6))')); camera.shoot("3_lure")
            print("beam", run('until_("Greeting", 40) Input.pressPrimary(true) return tostring(until_("Beaming", 5))')); camera.shoot("5_beam")
            run('until_("Idle", 50) Input.pressPrimary(false) debug("next", "tuftle") client:Invoke("lure") until_("Greeting", 40) Input.pressPrimary(true) until_("Result", 40) Input.pressPrimary(false) task.wait(0.8) return 1', 140); camera.shoot("6_card")
            print(run('until_("Idle", 12) return log()'))
        hold = '''
local before, t0 = bag(), os.clock()
client:Invoke("lure") until_("Greeting", 40) local lured = os.clock() - t0 Input.pressPrimary(true)
local t = os.clock() while phase() ~= "Result" and phase() ~= "Fled" and phase() ~= "Idle" and os.clock() - t < 45 do task.wait() end
local how = phase() SNAP Input.pressPrimary(false) until_("Idle", 15)
return string.format("%s lured %.1f s, beam %.1f s, in the bag %d", how, lured, os.clock() - t, bag() - before)'''.replace("SNAP", "task.wait(0.5)")
        if "easy" in parts:
            ground("west_fields")
            for turn in range(3):
                run('debug("next", "tuftle") log() return 1'); print("tuftle, lamp 0, only held:", run(hold, 100))
        if "hard" in parts:
            ground("west_fields")
            run('debug("next", "noctulip") log() return 1'); print("noctulip, lamp 0, only held:", run(hold, 100)); camera.shoot("7_fled"); print(run("return log()"))
            for level in (2, 4):
                ground("west_fields")  # walking helpers push whoever stands on their way
                run(f'debug("gear", "beamer", {level}) client:Invoke("pilot", "perfect") return 1')
                if level == 4:
                    run('debug("next", "noctulip") return 1')
                print(f"again with lamp {level}, well played:", run('local b = bag() client:Invoke("lure") until_("Greeting", 40) until_("Beaming", 5) local t = os.clock() while phase() == "Beaming" and os.clock() - t < 45 do task.wait() end local how = phase() task.wait(3) until_("Idle", 12) return how .. string.format(" %.1f s, in the bag %d", os.clock() - t, bag() - b)', 110)); print(run("return log()"))
            run('client:Invoke("pilot", "off") return 1')
        if "peek" in parts:
            ground("west_fields")
            run('debug("gear", "beamer", 1) debug("next", "glubbin") log() client:Invoke("pilot", "perfect") return 1'); print("glubbin:", run('local b = bag() client:Invoke("lure") until_("Result", 80) task.wait(1) until_("Idle", 12) return bag() - b', 100)); print(run('client:Invoke("pilot", "off") return log()'))
        if "stones" in parts:
            for number, kinds in ((1, "tuftle blibbo wadlo"), (3, "glubbin noctulip pearlo")):
                at = studio.run(f'for _, p in game.CollectionService:GetTagged("SignStone") do if p:GetAttribute("StoneId") == "meadow_{number}" then local a = (p.CFrame * CFrame.new(1, 0, -7)).Position return game.HttpService:JSONEncode({{a.X, a.Y, a.Z, p.Position.X, p.Position.Y, p.Position.Z}}) end end return "no"', "Server")
                a = json.loads(at)
                run(f'debug("set", "index", {{}}) debug("set", "stones", {{}}) go(Vector3.new({a[0]},{a[1]},{a[2]}), 1) local r = me.Character.PrimaryPart r.CFrame = CFrame.lookAt(r.Position, Vector3.new({a[3]}, r.Position.Y, {a[5]})) workspace.CurrentCamera.CFrame = CFrame.lookAt(r.Position - r.CFrame.LookVector * 8 + Vector3.new(0, 4, 0), Vector3.new({a[3]},{a[4]},{a[5]})) task.wait(1) return 1')
                camera.shoot(f"8_stone{number}_closed")
                print(f"stone {number} without the species:", run('return game.HttpService:JSONEncode(debug("get").stones)'))
                run('local index = debug("get").index for _, k in string.split("%s", " ") do index[k] = { n = 1, best = "normal" } end debug("set", "index", index) task.wait(1.4) return 1' % kinds)
                camera.shoot(f"8_stone{number}_read")
                print(f"stone {number} with them:", run('return game.HttpService:JSONEncode(debug("get").stones) .. " | " .. log()'))
            ground("drill_scree")
            print("solmellow in the scree:", run('debug("gear", "beamer", 5) client:Invoke("pilot", "perfect") client:Invoke("lure") until_("Result", 90) task.wait(1) local p = debug("get").backpack client:Invoke("pilot", "off") return p[#p] and p[#p].a or "-"', 120)); camera.shoot("9_solmellow")
        if "sound" in parts:
            for name, where in (("village", (0, 6, 60)), ("great fall", (200, 0, -150)), ("river", (-111, -6, 10)), ("glow cave", (-62, 8, -236))):
                print(name, run(f'go(Vector3.new{where}, 4) local place, levels = call("Controllers/SoundscapeController", "getLevels") local o = {{}} for k, v in levels do if v > 0.01 then table.insert(o, k .. string.format("=%.2f", v)) end end table.sort(o) return tostring(place) .. ": " .. table.concat(o, " ")'))
            print("music", run('local s = call("Controllers/MusicController", "getState") return if type(s) == "table" then game.HttpService:JSONEncode(s) else tostring(s)'))
        for line in warnings(studio):
            print("log:", line[:240])
    finally:
        studio.call("start_stop_play", {"is_start": False, "studio_id": studio.studio_id})
        time.sleep(1)
        studio.run(DEVICE % ("default", "default"))
        print(studio.run(CLEAN))
        studio.close()


if __name__ == "__main__":
    main()
