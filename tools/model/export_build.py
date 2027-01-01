"""One model of a quarter file without pictures: blender -b --factory-startup --python tools/model/export_build.py -- quarter_falls OUT_DIR name..."""
import importlib
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).parent))
import kit
import outpost

arguments = sys.argv[sys.argv.index("--") + 1 :]
module, folder = importlib.import_module(arguments[0]), Path(arguments[1])
folder.mkdir(parents=True, exist_ok=True)
for name in arguments[2:]:
    kit.reset()
    for m, ob in module.BUILD[name][0]().items():
        ob.name = f"{name}_{m}"
        kit.export(ob, folder / f"{name}_{m}.json", {"material": getattr(module, "ROBLOX", outpost.ROBLOX)[m]})
