# Shared brief for everybody who models for Bubble Meadow (stage 5)

Read first: `docs/STIL.md` (binding), `docs/recherche/optik-und-ki-optik.md`, `docs/stil/welten.md` sections 1 and 2, `tools/model/STILPROBE.md` (palette, technique).
Look at `docs/bilder/stilprobe-B-1.jpg` and `-B-2.jpg`: that is the level and the world your models will stand in. Better than that is welcome, below is not.

The owner's own words: "es soll kein niedlichkeits slop werden", "die ganzen assets sind nicht gut. mach sie besser", "bei den assets selber modellieren und mühe geben".

## Rules
- Own modules only: `tools/model/<yours>.py`. Import `kit`, `geology`, `outpost`, `trees`, `flora2`, `species` for their helpers (read them, they are good), never edit them.
- Blender 4.3.1, headless: `"/c/Program Files/Blender Foundation/Blender 4.3/blender.exe" -b --factory-startup --python FILE -- ARGS`. At most TWO Blender processes of yours at a
  time, other people model on the same machine. Python scripts inside Bash need Windows paths (`D:/...`).
- No git, no Roblox Studio, no uploads, no network, no sub-agents. Write only your modules, your anchor file and pictures into your scratch folder. Never delete files you did not make.
- 1 unit = 1 stud, Z up, front is -Y in Blender (= -Z in Roblox; Roblox = (-x, z, y) of Blender, that is what kit.export writes; anchors and colliders must use it too). A player is 5 studs tall, a door 7 to 8, a step at most 1.5, a walkable
  slope at most 40 degrees, a walkway at least 6 wide with a rail where one could fall more than 8 studs.
- One mesh = one Roblox material, at most 20,000 triangles each (hard limit) and better below 10,000. Names `<model>_wood`, `_stone`, `_metal`, `_fabric`, `_leaves`, `_glow` ...
  All pieces of a model share one origin: ground, middle. Glow pieces tiny.
- Rock is painted in the amber palette of the kit and named `_rock` or `_stone`; Studio tints it to dark slate. Do not paint slate yourself.
- Everything answers: who uses it, what happens there, what lights it, where does the power come from. Researchers' things: metal frames, panels, canvas, cables, bone white, dark grey,
  sparse worn orange. Residents' things: local wood, stone, fibre, woven, bent, grown, handles worn smooth.
- No faces, hearts, stars, bows, candy stripes. No visible ball, cylinder or box as the shape of a thing. Asymmetry, weathering, one story detail per model.
- Silhouette first: a landmark has to be recognised as a black shape from 250 studs.

## What to hand over
- `BUILD = { "<model>": (function returning {material: object}, [materials]) }` like `outpost.py`, so that `blender ... --python tools/model/<yours>.py -- OUT_DIR [names]` exports
  every piece as JSON (kit.export) and renders pictures (clay and colour, player height and from afar, with a 5 stud dummy).
- `world/anchors/<yours>.json`: per model, in Roblox axes relative to its origin: `size`, `anchors` (named points: door, deck, nest, lift, sign, lamp ... as [x, y, z] and yaw if it has a
  front) and `colliders` (list of boxes `{"at": [x,y,z], "size": [x,y,z], "turn": [rx,ry,rz] degrees, "walk": true|false}`; the visual meshes will not collide, so walls, decks, stairs (as ramps),
  rails and trunks must be covered, at most 60 boxes per landmark).
- `<model>_far`: one mesh with at most 700 triangles and vertex colours that carries the silhouette from 250 studs away, for every model taller than 25 studs.

## How to work
1. Look at the reference pictures, write down in three sentences what the thing is and what its silhouette does.
2. Grey blockout, render from player height and from 250 studs. Fix proportions before any detail.
3. Detail in three sizes: large, medium, small. Then colour, wear, contact shade.
4. Render, look at EVERY picture yourself and ask: candy land? baby toy? cheap AI (lumps, melted joints, noise instead of design)? visible primitives? floating parts? Fix the worst
   thing first. At least three such rounds. Do not hand over with a known ugly spot, name what is still weak.
5. Final answer, short: files, triangles per piece, what is good, what is weak, paths of the two best pictures. No praise.
