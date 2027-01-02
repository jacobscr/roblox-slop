# Ten animals of Pink Dunes as hero pieces (shared brief)

The drawings are approved and are the template: `docs/konzept-art/<id>.png`, as shapes in `tools/concept/species/<id>.py`, seven moods and names in `tools/concept/species.py`. Build exactly these animals, no new ideas.
Read first, nothing else: this file, `docs/stil/heldenstuecke.md` sections 3, 4 and **all of 6** (list of faults), head and functions of `tools/model/hero_drawn.py`, and `tools/model/hero_wadlo.py` as the pattern (built with the same tool from its drawing, accepted). For an animal with a glowing part also the glow part of `tools/model/hero_noctulip.py`.

Package A: `sandoo`, `pebbo`, `breezlo` (common), `palmoo` (uncommon), `fennip` (rare).
Package B: `boldozy` (uncommon), `kitelo` (rare), `melodune`, `duskaboo` (epic), `mirajoo` (legendary, seen only in golden light).

Rules
- One file per animal: `tools/model/hero_<id>.py`. Command: `"/c/Program Files/Blender Foundation/Blender 4.3/blender.exe" -b --factory-startup --python tools/model/hero_<id>.py -- OUT WORD` (words in `hero_drawn.py`). OUT = the folder named in your task, one subfolder per animal.
- **One mesh with bones per animal, one painted texture 1024.** Glowing parts only if the drawing has them: one more small mesh without texture. Nothing else, uploads are limited.
- Triangles: common and uncommon 3,000 to 5,000, rare and epic to 8,000, mirajoo to 14,000.
- Poses `rest`, `curious`, `shy`, `step`, and `blink`, written to `world/rigs/<id>.json` in the same form as `world/rigs/wadlo.json`. Moods must differ in the whole outline, not only in the lids. Feet stay on the ground in every pose (flyers: same height).
- No candy, no pink faces, no human smile. Believable animals of a dry planet. Eyes stay readable from 10 studs.
- Order per animal: `ref`, `form` (black outline from three sides laid over the drawing, at least 0.85 shared from the front and the side), then `paint`, `rig`, `moods`. Look at the pictures of each step once, fix what is wrong, go on. **No beautifying rounds.** One Blender process at a time.
- No git, no Studio, no uploads, no network, no sub-agents. Do not edit files of others, delete nothing.
- Hand over in OUT/done: `<name>.json` and `<name>.png` with the names `hero` files of wadlo use (`<id>_skin`, glowing part `<id>_glow`), one sheet `OUT/sheet.jpg` with one row per animal (front, slant, side, back, black outline, curious, shy), and per animal one line: triangles, height in studs, bones, shared outline, what is weak.
