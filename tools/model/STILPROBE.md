# Style sample: shared brief for all modellers (docs/STIL.md, version 2, is binding)

Goal: one 150 x 150 stud piece of a **believable alien highland one wants to explore**. Stylised like a Fisch island or the first step on a No Man's Sky
planet. Not cute, not candy, not a toy. The owner rejected everything soft-pastel and everything made from visible balls and cylinders.

## Palette A "natural wilderness" (sRGB; version B is a recolour done in Studio, do not model it)
| Key | RGB | Use |
|---|---|---|
| rock_light | 186 158 122 | amber sandstone, sunlit strata |
| rock | 146 120 94 | main rock |
| rock_dark | 88 78 74 | slate bands, cracks, overhang |
| earth | 104 82 62 | soil, dry roots |
| grass | 100 124 70 | meadow |
| grass_dry | 156 148 92 | tips, seed heads |
| moss | 72 98 60 | moss, shade |
| teal | 50 108 100 | main alien foliage |
| teal_deep | 30 70 74 | inner foliage |
| olive | 122 130 68 | lighter foliage |
| rust_leaf | 172 94 52 | one tree species only |
| bark | 98 80 66 | wood |
| bark_dark | 58 48 46 | wood in shade |
| metal | 188 184 172 | worn off-white panels |
| metal_dark | 66 70 74 | frames, struts |
| paint | 200 106 52 | outpost and rocket colour, sparse |
| canvas | 172 152 114 | cloth, tarps |
| glow | 96 240 220 | spores, eyes, crystals: tiny areas |
| lamp | 255 190 112 | lamps and windows |

70 % natural base, 20 % teal as the planet's own colour, 10 % glow. Never pink, lilac or mint as a base. No faces on plants, rocks, buildings. No hearts, stars, bows, stripes.

## Technique
- tools/model/kit.py as before (do not edit it). Painted light stays subtle: contact shade yes, no bright painted top light that fights the sun (`finish(light=0.05)`).
  Shade colour neutral-cool (about 0.45, 0.42, 0.5), not violet. Two or three planned values per form, edges a little lighter, worn.
- One mesh = one Roblox material. Split where the material changes and say which one: name them `<model>_wood`, `<model>_leaves`, `<model>_metal`, `<model>_glow` ...
  All pieces of a model share the same origin. Materials to choose from: SmoothPlastic, Rock, Slate, Sandstone, Basalt, Wood, Metal, Fabric, Neon (only glow pieces, tiny).
- Foliage: real leaf shapes, 2 to 6 triangles each, two-sided, arranged along branches in layered clumps with gaps; normals pointing outwards from the clump centre
  (custom normals, `mesh.normals_split_custom_set`; `kit.export` keeps them) so that the crown shades softly instead of flickering. Never blobs or clouds.
- Budgets in triangles: tree 3,500 in all, giant 6,000, bush 700, grass or ground clump 60 to 250, rock 300 to 1,200, outpost pieces 300 to 3,000, rocket 6,000, alien 4,000.
- Judge renders in clay and colour from player height (5 studs), next to a 5 stud dummy. Ask: does it look like candy land, a baby toy or cheap AI? Where? Fix that first.
- Export through your MODELS dict; pictures into your scratch folder. Aim for a first complete version within 25 minutes, then hand back. No git, no Studio, no uploads.
