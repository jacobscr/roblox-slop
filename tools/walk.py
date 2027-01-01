"""Sends dummies along every path of Bubble Meadow and against its edge, in a playtest (tools/playtest/walk.luau).

  python tools/walk.py
  python tools/walk.py highland      every way, cave and the edge of the new Bubble Meadow
"""

import json
import sys
import time

from server_plan import play
from sync import ROOT, Studio, read


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    studio = Studio()
    code = read(ROOT / "tools" / "playtest" / ("walk_highland.luau" if sys.argv[1:] == ["highland"] else "walk.luau"))
    play(studio, True)
    try:
        print(studio.run(code, "Server"), flush=True)
        for _ in range(18):
            time.sleep(10)
            state = json.loads(studio.run(code, "Server"))
            if state["open"] == 0:
                break
        for item in sorted(state["results"], key=lambda entry: entry["name"]):
            print(json.dumps(item))
    finally:
        play(studio, False)
        studio.close()


if __name__ == "__main__":
    main()
