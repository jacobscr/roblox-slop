# Pink Dunes, the whole place (shared brief)

The owner saw the style sample (`docs/bilder/dunes-probe-tag.jpg`, `-gold.jpg`) and wants the whole place "in this style". Match it exactly: same colours, same rock, same degree of detail.
Read first, nothing else: this file, `docs/STIL.md` only the sections "Technik" and "Platzierung", and the heads plus one or two functions of `tools/model/dunes_rock.py` and `tools/model/dunes_life.py`. Reuse their helpers (sandstone field, basalt prisms, finish, logs, cloth, metal, sheet pictures), do not rewrite them.

Rules
- Command: `"/c/Program Files/Blender Foundation/Blender 4.3/blender.exe" -b --factory-startup --python tools/model/FILE.py -- OUT [names]`. 1 unit = 1 stud. Front is −Y, **world east is −X in Blender**, origin = ground, middle of the foot; what touches the ground goes 1 stud deeper (giants 4).
- Wind from the WEST: plants lean east, sand lies on the east side, doors open to the east.
- One mesh = one material: `<model>_rock _wood _metal _fabric _leaves _glow` (or only `<model>` for bare rock). All names start with `dn_`. At most 3 pieces per model, giants may be cut into 2 or 3 stacked parts.
- **No single mesh over 10,000 triangles.** Giants 14,000 in all, small things 300 to 3,000, groups where somebody works 3,000 to 6,000. Uploads are limited: no extra variants.
- The uploaded mesh of rock, wood and metal is solid itself. Where people walk or climb (decks, stairs, bridges, floors inside) write boxes instead: `world/anchors/dunes.json` (package A writes `dunes_a.json`, package B `dunes_b.json`), same form as `world/anchors/village.json` (`colliders` with `at`, `size`, `turn` or `yaw`, `walk: true` for what one stands on; `anchors` for named points). A model that has colliders gets only them. Stairs: a ramp as `walk` box, at most 32 degrees. Doors at least 7 high and 5 wide, ways at least 6 wide.
- Technology: white and grey plates, ribs, struts, bolts, a little orange, sand in the corners. Houses: clay, sandstone, cloth in rust and cream. No faces, no candy, no pink, no text.
- Alien, but believable: everything has a reason from wind, water, heat or work.
- Work: silhouette in black first, then colour. Look at each from the front, the back, and from a player's eye (5 studs), once per model, fix what is wrong, go on. No beautifying rounds. One Blender process at a time.
- No git, no Studio, no uploads, no network, no sub-agents. Do not edit files of others, delete nothing.
- Hand over: JSONs in OUT, one sheet per package as `OUT/sheet.jpg` with the 5 stud figure, and a list "name, size, triangles, what it is, what faces which way, where it must stand" of at most one line per model.

## Package A: nature. `tools/model/dunes_giants.py`
| Model | Size | What |
|---|---|---|
| `dn_organ` | 74 high, 34 wide, 20 deep | The Dune Organ on the crest of the great dune: a bundle of uneven basalt pipes the wind has hollowed out, with slits and round mouths to the west, two fallen pipes, sand heaped up in the west and a tail to the east |
| `dn_rose_spires` | 72 high, 46 wide | Seven slender quartz needles, milky dusky rose at the foot and clear at the tips, out of a dark basalt socket, two broken off; the pieces lie beside. Like a real druse, not sugar |
| `dn_longneck` | 80 high, 60 long | A true fossil: the neck vertebrae of a huge animal rise out of banded rock in one S-curve to a narrow skull, a few ribs as arches one can walk under (12 free), bone in cream and brown, half stone |
| `dn_sentinel_old` | 88 high | Ancient column plant: ribbed, woody hollow foot with a door-high opening to the east (inside 9 wide, 9 high, colliders so that one can enter), two unequal arms, flowers on the west side only |
| `dn_sentinel_a`, `dn_sentinel_b` | 46 and 30 high | Younger ones, one with an arm, one forked; a shed arm on the ground |
| `dn_ball_plant`, `dn_disc_plant` | 7 and 5 high | Undergrowth of the fog side: ribbed balls in a group of three, stacked discs leaning east, rows of thorns |
| `dn_cave_mouth_a`, `dn_cave_mouth_b` | opening 13 wide, 12 high; frame 26 wide, 20 high, 9 deep | Thick rock frame at a cave mouth, sandstone (a) and basalt columns (b), reaches 6 studs into the ground around it at the sides and the back, irregular, no ring |
| `dn_quartz_a`, `dn_quartz_b` | 9 and 4 high | Crystals for the walls of the geode, growing from a dark crust; b lies flat. Small `_glow` tips in turquoise |
| `dn_hanging` | 9 long, 7 wide | Hanging plant for wet cracks in the canyon, grows from its upper end at the back wall (−Y looks out) |
| `dn_canyon_fern` | 4 high | Fern tuft of the shady canyon floor |
| `dn_salt_crust`, `dn_salt_ridge` | 12 wide flat; 14 long, 2 high | Polygon plates with raised edges; pressure ridge of broken plates |
| `dn_ember_heads` | 9 wide, 15 high | Group of basalt columns with flat tops at one height, 5 to 6 wide to stand on, glowing cracks (small `_glow`, deep orange) in the lowest 3 studs. Stepping stones through lava |

## Package B: people and machines. `tools/model/dunes_works.py`
| Model | Size | What |
|---|---|---|
| `dn_hull` | 76 high, about 70 long | The Fallen Hull: fat hull of an old research ship, tilted 14 degrees, half sunk in the salt; exhaust pipe, broken ring beam, hatch. Inside one room one can enter from ground level on the west side (the **Engine Room**, 24 wide, 14 high, warm lamps, boiler and pipes along the walls, floor as `walk` boxes), and a ramp to an open deck at 20 high. Cut into 3 parts |
| `dn_bridge` | 62 long, 8 wide | Suspension bridge along Y: two stone and timber portals, rope, planks, slight sag; deck as `walk` boxes that touch each other; both ends level |
| `dn_rock_house` | 22 wide, 16 high | Front of a house built into a cliff (back closed, goes 6 into the rock): sandstone blocks, bands of quartz as windows, stair, awning. Nobody goes in |
| `dn_salt_pier` | 34 long, 7 wide | Pier of the salt gatherers over shallow water, roof of cloth over the end (shade), baskets, rakes |
| `dn_salt_pans` | 22 × 16 | Low clay walls with pools at different stages and heaps of salt |
| `dn_sail_car` | 13 long, mast 15 | Land sailer: three wide wheels, seat for one, rust-red sail as its own `_fabric`. Front −Y |
| `dn_crane` | 24 high | Salvage crane at the hull with a lifted plate, winch, crates |
| `dn_board_shack` | 14 × 12 | Open hut of the board maker on the dune: sand boards in the rack, one on the trestle, roof against the sun (shade) |
| `dn_board` | 7 long | One sand board |
| `dn_wind_mast` | 26 high | Wind measuring mast, guyed, cups, vane, small instrument box |
| `dn_dig` | 20 × 14 | Dig site: string grid, half freed vertebra, sieve, ladder, tent roof |
| `dn_grinder` | 12 × 9 | Stone grinder driven by a small water wheel, bowls, rough and polished stones |
| `dn_gauge` | 12 high | Water gauge of the canyon: staff, float, cabinet |
| `dn_kite_post` | 30 high | Arrival and start of rope slides: mast of timber on a stone foot, platform 10 wide at 12 high with stair as ramp boxes, pulley (anchors `rope` at the pulley, `stand`) |
| `dn_lantern` | 5 high | Pierced clay lantern on a stone foot, `_glow` inside |
| `dn_pad` | 34 across, towers 16 high | Landing field: round stone and metal deck 1.2 high with ramp to the north, three unequal towers with fuel tank, lamps and wind sock standing OUTSIDE the circle, so that it reads from far. Free landing circle of 24, deck as `walk` boxes |
