"""Pushes the world modules layout.py needs (Models, ModelFacts out of world/anchors/*.json) into ServerStorage.StarPalsWorld."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))
from build_world import model_facts  # noqa: E402
from sync import ROOT, Studio, push, read  # noqa: E402

studio = Studio()
try:
    push(studio, [{"path": ["ServerStorage", "StarPalsWorld", name], "class": "ModuleScript", "source": model_facts() if name == "ModelFacts" else read(ROOT / "world" / f"{name}.luau")} for name in ("Models", "ModelFacts")], [])
finally:
    studio.close()
