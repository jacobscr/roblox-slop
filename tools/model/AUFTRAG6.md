# Stage 6: groups with a reason (shared brief)

Read `tools/model/AUFTRAG.md` first (rules, technique, hand-over), then `docs/STIL.md` (section "Platzierung") and `docs/recherche/vorbilder-aussenposten.md`.
The owner's words: "Objekte, die platziert werden, sollen Sinn ergeben, wo sie stehen", "lieber mehr verschiedene Objekte und jedes seltener", "nichts auf Wegen, nichts im Gelände".
So each model here is ONE small place where somebody does something: one large part, one or two medium ones, a few small ones, all for the same work. It stands once on the whole map.

Differences to AUFTRAG.md:
- The ground under the model is level (I flatten it). Origin = ground level, middle of the footprint. Everything that touches the ground goes 0.6 to 1 stud BELOW zero (posts, stones, skids), nothing hovers.
  Stay inside the footprint given. Front (where people come from) is -Y in Blender = -Z in Roblox.
- As few pieces as possible: at most 3 materials per model (pieces `_metal`, `_wood`, `_fabric`, `_stone`, `_leaves`, `_glow`); use one piece for small mixed things. `_glow` only if it really has a lamp.
- 1,500 to 7,000 triangles in total per model.
- No `_far` copy unless taller than 25 studs.
- No written words or digits except where asked. Same look as shelter, mast, workbench, crate_case, landing_field in `outpost.py` (researchers) and market_stall, pod_house in `quarter_village.py` (residents). Reuse those helpers.
- Colliders in the anchor file: solid boxes for what one bumps into, walk boxes for what one stands on. At most 20 per model.
- Pictures: clay and colour from player height and from above 30 degrees, with the 5 stud dummy. Save them in your scratch folder.
- ONE Blender process at a time per person. No git, no Studio, no uploads, no network, no sub-agents. Never edit files of others, never delete anything.
