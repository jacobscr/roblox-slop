"""Flies the rocket in a playtest: runs playtest scripts in the client and films what the player sees.

  python tools/flight_test.py OUT_DIR flight_f [flight_x ...]     needs tools/flight_grey.luau in Edit first
"""

import base64
import sys
import threading
import time
from pathlib import Path

from server_plan import CLEAN, HELPERS, PROFILE, warnings
from sync import ROOT, Studio, push

PLAY = ROOT / "tools" / "playtest"


def film(folder: Path, name: str, done: threading.Event) -> None:
    studio = Studio()
    began, number = time.time(), 0
    try:
        while not done.is_set():
            result = studio._request("tools/call", {"name": "screen_capture", "arguments": {"studio_id": studio.studio_id, "datamodel_type": "Client", "capture_id": f"fly_{number}"}})
            for part in result.get("content", []):
                if part.get("type") == "image":
                    (folder / f"{name}_{number:03d}_{time.time() - began:05.1f}s.jpg").write_bytes(base64.b64decode(part["data"]))
            number += 1
            done.wait(0.2 if name == "beam" else 1.2)
    except (Exception, SystemExit) as problem:
        print("film stopped:", str(problem)[:200])
    finally:
        studio.close()


KEYS = [  # seconds, keys held meanwhile
    (3, ["W", "Space"]), (4, ["W"]), (2.5, []), (2, ["W"]), (3, ["W", "D"]), (2, ["W", "A"]), (3, ["W", "LeftShift"]), (2.5, ["S"]), (2, ["W", "D"]),
]


def press() -> None:
    """Real key presses while flight_keys.luau writes down what the ship does."""
    studio = Studio()
    try:
        studio.run('while not RS_ready do RS_ready = game.ReplicatedStorage:GetAttribute("FlightKeysReady") task.wait(0.05) end return 1', "Client", 60)
        actions = []
        for seconds, keys in KEYS:
            actions += [{"action": "keyDown", "key_code": k} for k in keys]
            actions += [{"action": "wait", "wait_time_ms": round(seconds * 1000)}]
            actions += [{"action": "keyUp", "key_code": k} for k in keys]
        studio.call("user_keyboard_input", {"studio_id": studio.studio_id, "datamodel_type": "Client", "actions": actions})
    except (Exception, SystemExit) as problem:
        print("keys stopped:", str(problem)[:300])
    finally:
        studio.close()


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    if len(sys.argv) < 3 or sys.argv[1].startswith("-"):
        raise SystemExit(__doc__)
    folder = Path(sys.argv[1])
    folder.mkdir(parents=True, exist_ok=True)
    head = (PLAY / "lib.luau").read_text(encoding="utf-8")
    studio = Studio()
    try:
        push(studio, HELPERS, [])
        studio.run(f'game.ServerStorage:SetAttribute("TestProfileKey", "{PROFILE}")')
        studio.call("start_stop_play", {"is_start": True, "studio_id": studio.studio_id})
        time.sleep(9)
        print(studio.run(head + 'debug("reset") debug("set", "tutorial", 6) RS.DevClient:Invoke("call", "Controllers/GuideController", "skip") return "ready"', "Client", 60))
        for name in sys.argv[2:]:
            done = threading.Event()
            camera = threading.Thread(target=film, args=(folder, name, done))
            camera.start()
            try:
                hands = threading.Thread(target=press) if name == "flight_keys" else None
                if hands:
                    hands.start()
                extra = (PLAY / "space_lib.luau").read_text(encoding="utf-8") if name.startswith("space_") else ""
                body = (PLAY / f"{name}.luau").read_text(encoding="utf-8")
                if not body.rstrip().splitlines()[-1].startswith("return"):
                    body += '\nreturn table.concat(lines, "\\n")'
                print(studio.run(head + extra + body, "Client", 290), flush=True)
            except (Exception, SystemExit) as problem:
                print("BROKE", name, str(problem)[:900])
            finally:
                done.set()
                camera.join()
        warnings(studio)  # prints FAIL for errors of our own scripts
        print(str(studio.call("get_console_output", {"studio_id": studio.studio_id}))[-3500:])
    finally:
        studio.call("start_stop_play", {"is_start": False, "studio_id": studio.studio_id})
        time.sleep(1)
        print(studio.run(CLEAN))
        studio.close()


if __name__ == "__main__":
    main()
