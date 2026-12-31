"""Exports models without rendering: blender -b --factory-startup --python tools/model/export.py -- FILE OUT_DIR [names]
FILE is trees, plants, village, aliens or landmarks."""
import importlib
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).parent))
import kit

arguments = sys.argv[sys.argv.index("--") + 1 :]
models = importlib.import_module(arguments[0]).MODELS
folder = Path(arguments[1])
folder.mkdir(parents=True, exist_ok=True)
for name in arguments[2:] or models:
    kit.reset()
    ob = models[name]()
    ob.name = name
    kit.export(ob, folder / f"{name}.json")
