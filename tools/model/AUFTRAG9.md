# Ten animals of Crystal Hollow as hero pieces (shared brief)

Same way as the ten of Pink Dunes. All rules of `tools/model/AUFTRAG8.md` hold, except what stands here.
The drawings are approved and are the template: `docs/konzept-art/<id>.png`, as shapes in `tools/concept/species/<id>.py`, moods and names in `tools/concept/species.py`. Build exactly these animals, no new ideas.
Read first, nothing else: this file, `AUFTRAG8.md`, `docs/stil/heldenstuecke.md` sections 3, 4 and **all of 6** (list of faults), `tools/model/hero_port.py` (takes shapes and paint straight out of the drawing code: use it for every animal), head and functions of `tools/model/hero_drawn.py`,
and as the pattern `tools/model/hero_boldozy.py` (walker, no glow) or `hero_mirajoo.py` (with a glow mesh) or `hero_kitelo.py` (flyer, `hover=True`).

Package A: `prizzle`, `glintle`, `fungloo` (common), `chimbo`, `flapsi` (uncommon). None of them has a glow mesh.
Package B: `opalou`, `lumello` (rare), `quartzel`, `starloom` (epic, the latter only at night), `kaleidoo` (legendary, the showpiece of the place). Glow mesh only for `lumello` (belly lanterns), `quartzel` (light inside horns and plates), `starloom` (threads and web sail), `kaleidoo` (hem of the wings, seams). `opalou`: the glow of the opal is painted in the texture, no glow mesh.

Rules that differ
- One mesh with bones and one painted texture 1024 per animal, plus at most the one glow mesh named above.
- Triangles: common and uncommon 3,000 to 5,000, rare and epic to 8,000, kaleidoo to 14,000.
- They live in dark places: cave, slate and night. Outline and eyes must stand out before dark blue-grey rock. Where the drawing is very dark, lift the skin a little (note it). No pink, no candy.
- Threads, feelers, wing skins are thin: two-sided and at least 0.03 studs thick, never single faces.
- Starloom and Kaleidoo shall look mighty and slightly eerie, never like a hostile monster.
- Order per animal: `ref`, `form` (outline at least 0.85 shared from front and side), `paint`, `rig`, `moods`. Look at each step once (one small picture per step with `hero_dunes_a.py OUT ID form|done|moods`), fix real faults, go on. No beautifying rounds. One Blender process at a time per helper.
- No git, no Studio, no uploads, no network, no sub-agents. Do not edit files of others, delete nothing.
- Hand over in OUT/done: `<id>_skin.json`, `<id>_skin.png`, where named `<id>_glow_skin.json`, `OUT/sheet.jpg` with one row per animal (front, slant, side, back, black outline, curious, shy), `world/rigs/<id>.json`, and per animal one line: triangles, height in studs, bones, shared outline, what is weak.
