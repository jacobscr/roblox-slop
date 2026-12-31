"""Screenshots of the running game. Starts and stops the playtest itself, with a fresh test profile.

  python tools/shots.py OUT_DIR DEVICE ui      every UI preview           (DEVICE: default or a simulator id such as iphone_14)
  python tools/shots.py OUT_DIR DEVICE menu[:a,b]   the menus with a well-filled test profile
  python tools/shots.py OUT_DIR DEVICE event[:a,b] the displays of world events, residents, capsules and secret spots, all
                                               set off by the real server
  python tools/shots.py OUT_DIR DEVICE world   the check shots of docs/welt/pompom_meadow.md
  python tools/shots.py OUT_DIR DEVICE world:night   the same at night (day, night, event)
"""

import base64
import sys
import time
from pathlib import Path

from server_plan import CLEAN, HELPERS, PROFILE
from sync import Studio, push

UI = ["touch", "ready", "full", "curious", "warning", "shy", "line", "new", "legendary", "sell", "upgrade", "odds", "treats", "toasts", "announce"]
MENU = ["hud", "announce", "companion", "book", "pack", "map", "tasks", "settings", "party", "travel", "travelGlimmer"]
WINDOWS = {"sell": "Kiosk", "upgrade": "Kiosk", "odds": "Odds", "book": "Book", "pack": "Backpack", "map": "StarMap", "tasks": "Tasks", "settings": "Settings"}
# A player after about an hour: many species, sizes and variants, one spot complete, one task done, a rare companion.
SEED = """
local dev = game.ReplicatedStorage:WaitForChild("DevBridge", 10)
local Shared = game.ReplicatedStorage.StarPals.Shared
local Aliens = require(Shared.Config.Aliens)
local random = Random.new(5)
local backpack, index = {}, {}
local sizes = { "normal", "normal", "normal", "big", "tiny", "normal", "giant" }
for number, alien in Aliens.list do
	local first = alien.site == "pompom_meadow"
	if (first and alien.rarity ~= "legendary" and alien.rarity ~= "mythic") or (alien.site == "pompom_dunes" and number % 2 == 0) then
		index[alien.id] = { n = random:NextInteger(1, 14), best = sizes[number % 7 + 1], sh = number % 5 == 0 or nil, wv = number % 4 == 0 or nil }
		for copy = 1, 2 do
			table.insert(backpack, { u = "seed" .. #backpack, a = alien.id, z = sizes[(number * copy) % 7 + 1], sh = (number + copy) % 7 == 0 or nil, wv = (number + copy) % 6 == 0 or nil, t = 1000 + #backpack })
		end
	end
end
dev:InvokeServer("standAt", "meadow_flowers")
dev:InvokeServer("gear", "pack", 3) dev:InvokeServer("gear", "rocket", 1) dev:InvokeServer("gear", "beamer", 2)
dev:InvokeServer("set", "backpack", backpack) dev:InvokeServer("set", "index", index)
dev:InvokeServer("set", "stardust", 4370) dev:InvokeServer("set", "treats", { star_candy = 3 }) dev:InvokeServer("set", "tutorial", 6)
dev:InvokeServer("set", "stats", { catches = 17, flees = 2, playtime = 1000, sold = 9 })
dev:InvokeServer("set", "gift", { nextAt = 1000 + 263, day = 0, count = 1 })
local day = math.floor(workspace:GetServerTimeNow() / 86400)
dev:InvokeServer("set", "quests", { day = day, list = { { id = "catch_20", progress = 17, claimed = false }, { id = "rare_3", progress = 3, claimed = false }, { id = "sell_20", progress = 20, claimed = true } } })
return "seeded " .. #backpack
"""
# Each one is run on the client; the sentence it returns is printed. `press` uses the button a player would use.
EVENT_LIB = """
local RS = game.ReplicatedStorage
local dev, client = RS:WaitForChild("DevBridge", 10), RS:WaitForChild("DevClient", 10)
local me = game.Players.LocalPlayer
local function debug(...) return dev:InvokeServer(...) end
local function call(...) return client:Invoke("call", ...) end
local function go(position, seconds)
	me:RequestStreamAroundAsync(position, 3)
	debug("place", position) task.wait(seconds or 1.5)
end
local function beside(id)
	for _, item in debug("tagged", "Resident", "ResidentId") do
		if item.value == id then go(item.position + Vector3.new(5, 2, 0), 2) return end
	end
	error("no resident " .. id)
end
-- The pill itself is not in the pictures: screen_capture leaves out billboards that are always on top.
local function press()
	for _, prompt in workspace:GetDescendants() do
		if prompt:IsA("ProximityPrompt") and prompt.Name == "Talk" and prompt.Parent:IsA("Attachment")
			and (prompt.Parent.WorldPosition - me.Character:GetPivot().Position).Magnitude < 9 then
			prompt:InputHoldBegin() task.wait(0.1) prompt:InputHoldEnd() task.wait(0.8)
			return
		end
	end
	error("nobody to talk to")
end
"""
EVENTS = {
    "meteor": 'go(Vector3.new(0, 5, 78)) debug("meteor") task.wait(1.2) local v = call("Controllers/MeteorController", "getView") return v and v.phase or "NO SHOWER"',
    "falling": 'task.wait(20) local v = call("Controllers/MeteorController", "getView") return v and v.phase or "NO SHOWER"',
    "sighting": 'go(Vector3.new(0, 5, 78)) debug("sighting", "hummbo") task.wait(1.2) local v = call("Controllers/SightingController", "getActive") return v and v.district or "NO SIGHTING"',
    "offer": 'debug("set", "residents", {}) beside("sprinkles") press() return "offer"',
    "accepted": 'local gui = me.PlayerGui.StarPals_Dialogue call("UI/Dialogue", "confirm") task.wait(1.5) return "open " .. tostring(gui.Enabled)',
    "running": 'press() return "running"',
    "ready": 'call("UI/Dialogue", "close") task.wait(0.4) local r = debug("get").residents r.sprinkles.progress = 3 debug("set", "residents", r) task.wait(0.6) press() return "ready"',
    "claimed": 'call("UI/Dialogue", "confirm") task.wait(1.5) return "claimed " .. tostring(debug("get").residents.sprinkles.claimed)',
    "pip": 'beside("captain_gill") press() return "captain"',
    "capsule": 'call("UI/Dialogue", "close") local list require(me.PlayerScripts.StarPals.Net).on("Shard.Sync", function(_, _, open) list = open end) debug("resync") task.wait(1) go(list[1].position + Vector3.new(0, 3, 0), 1.3) return #list .. " capsules"',
    "secret": 'task.wait(2) debug("set", "stamps", {}) debug("standAt", "meadow_grotto") task.wait(1.6) return tostring(debug("get").stamps.meadow_grotto)',
}
CAMERAS = {
    "arrival": ([-1.5, 9.5, 91.9], [8, 14, 0]),
    "pond": ([29, 8, -13], [66, 2, -23]),
    "overview": ([0, 125, 165], [0, 0, -10]),
    "flowers": ([-2, 7, 62], [-13, 3, 36]),
    "kiosk": ([8, 7, 62], [30, 5, 46]),
    "tree": ([12, 9, -18], [16, 24, -66]),
    "hideout": ([-40, 11, -28], [-64, 7, -44]),
    "west": ([-10, 9, 20], [-90, 8, 20]),
}
SKY = {"day": 300, "night": 1500, "event": 60}
DEVICE = """
local simulator = game:GetService("StudioDeviceSimulatorService")
if "%s" == "default" then
	if simulator:GetDeviceAsync() ~= "default" then simulator:StopSimulationAsync() end
else
	simulator:SetDeviceAsync("%s") task.wait(0.3)
	pcall(function() simulator:SetOrientationAsync(Enum.ScreenOrientation.LandscapeRight) end) -- desktops have none
end
task.wait(0.3)
return simulator:GetDeviceAsync()
"""


class Camera:
    def __init__(self, studio: Studio, folder: Path, prefix: str) -> None:
        self.studio, self.folder, self.prefix = studio, folder, prefix

    def shoot(self, name: str, place=None) -> None:
        arguments = {"studio_id": self.studio.studio_id, "datamodel_type": "Client", "capture_id": f"shot_{name}"}
        if place:
            arguments |= {"camera_position": place[0], "look_at_position": place[1]}
        result = self.studio._request("tools/call", {"name": "screen_capture", "arguments": arguments})
        for part in result["content"]:
            if part.get("type") == "image":
                (self.folder / f"{self.prefix}_{name}.jpg").write_bytes(base64.b64decode(part["data"]))
                return
        print("no image for", name, str(result)[:300])


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    folder, device, (kind, _, option) = Path(sys.argv[1]), sys.argv[2], sys.argv[3].partition(":")
    folder.mkdir(parents=True, exist_ok=True)
    studio = Studio()
    camera = Camera(studio, folder, f"{kind}{option if kind == 'world' else ''}_{device}")
    client = lambda code: studio.run(code, "Client", 60)
    try:
        push(studio, HELPERS, [])
        studio.run(f'game.ServerStorage:SetAttribute("TestProfileKey", "{PROFILE}")')
        print(studio.run(DEVICE % (device, device)))
        studio.call("start_stop_play", {"is_start": True, "studio_id": studio.studio_id})
        time.sleep(9)
        bridge = 'local dev = game.ReplicatedStorage:WaitForChild("DevBridge", 10) '
        if kind == "menu":
            print(client(SEED))
            time.sleep(1.5)
            if device != "default":
                client(bridge + 'dev:InvokeServer("sky", 60)')  # weather makes the HUD row longest
                time.sleep(2)
            for name in option.split(",") if option else MENU:
                if name == "companion":
                    client('game.ReplicatedStorage:WaitForChild("DevClient"):Invoke("call", "Net", "fire", "Companion.Set", "seed7") task.wait(2)')
                elif name != "hud":
                    client(f'game.Players.LocalPlayer.PlayerGui:SetAttribute("StarPalsPreview", "{name}")')
                time.sleep(0.9 if name in ("party", "travel", "travelGlimmer") else 1.6)
                camera.shoot(name)
                if name in WINDOWS:
                    client(f'game.ReplicatedStorage:WaitForChild("DevClient"):Invoke("call", "UI/Windows", "close", "{WINDOWS[name]}")')
                time.sleep(2.6 if name in ("party", "travel", "travelGlimmer") else 0.5)
        elif kind == "ui":
            camera.shoot("start")
            client(bridge + 'dev:InvokeServer("standAt", "meadow_flowers") dev:InvokeServer("fill", 5) dev:InvokeServer("fill", 2, "noctulip") dev:InvokeServer("set", "stardust", 740) dev:InvokeServer("set", "treats", { star_candy = 3 }) dev:InvokeServer("set", "tutorial", 6)')
            time.sleep(1.5)
            for name in option.split(",") if option else UI:
                client(f'local gui = game.Players.LocalPlayer.PlayerGui gui:SetAttribute("StarPalsPreview", "{name}")')
                time.sleep(3.4 if name in ("new", "legendary") else 1.3)
                camera.shoot(name)
                client('game.Players.LocalPlayer.PlayerGui:SetAttribute("StarPalsPreview", "off")')
                if name in WINDOWS:
                    client(f'game.ReplicatedStorage:WaitForChild("DevClient"):Invoke("call", "UI/Windows", "close", "{WINDOWS[name]}")')
                time.sleep(0.6 if name not in ("new", "legendary") else 2.5)
        elif kind == "event":
            client(EVENT_LIB + 'call("Controllers/GuideController", "skip") task.wait(1) debug("set", "stardust", 740) debug("set", "stats", { catches = 17, flees = 2, playtime = 1000, sold = 9 })')
            time.sleep(1)
            for name in option.split(",") if option else EVENTS:
                print(name, "->", client(EVENT_LIB + EVENTS[name]))
                camera.shoot(name)
        else:
            client(bridge + f'dev:InvokeServer("sky", {SKY[option or "day"]})')
            time.sleep(12 if option in ("night", "event") else 5)
            for name, place in CAMERAS.items():
                camera.shoot(name, place)
        text = studio.call("get_console_output", {"studio_id": studio.studio_id})
        for line in text.splitlines():
            if line.strip() and not line.endswith(("ready", "started")):
                print("console:", line)
    finally:
        studio.call("start_stop_play", {"is_start": False, "studio_id": studio.studio_id})
        time.sleep(1)
        studio.run(DEVICE % ("default", "default"))
        print(studio.run(CLEAN))
        studio.close()


if __name__ == "__main__":
    main()
