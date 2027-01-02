"""Second version of the rope ways: a start nobody can fall off and an end with free ground (docs/STIL.md, "Seilrutschen und andere Fahrten").

Not run by itself: toys.py takes the functions into its table, `toys.py -- OUT_DIR zip_deck zip_tank zip_rail zip_rail_open zip_step zip_bar zip_portal`.
Front is -Y = -Z in Roblox: at the start the way of the rope, at the end the side the rider comes from.

Sizes that the world builder and the client rely on: deck 9 x 9 with its floor at FLOOR, rope at HIGH over the ground, rails stand on the
edge of the deck. One rail module is turned to every closed side, the one with the opening to the front and to the side of the way in.
"""
import math
import random

import kit as k
import outpost as o
from outpost import C, FABRIC, METAL, box, cloth, mat, rod
from quarter_hill import UP, V, mix, shaded
from quarter_village import anchor, collider
import toys2
from toys2 import CHROME, DARK, FADED, GREY, ORANGE, RUST, SOOT, STEEL, WHITE, dial, flange, nut, pipe, tank, wheel

HALF, FLOOR, HIGH = 4.5, 0.9, 9.0
RAIL = 3.5  # of the hand rail over the floor
GAP = 2.7  # half of the opening
ANCHORS = {}
WALL = 7.5  # invisible wall over the floor: higher than anybody jumps


def turned(profile, p, way, color, sides=8, colors=None):
    """toys2.turned wants a colour for every point of the profile; the last one is repeated."""
    return toys2.turned(profile, p, way, color, sides, colors and (colors + [colors[-1]] * len(profile))[:len(profile)])


def truss(a, b, wide, cells, color, rng, chord=0.11):
    """Three bars with a zigzag between them and a collar at both ends."""
    a, b = V(a), V(b)
    way = (b - a).normalized()
    side = way.cross(UP).normalized()
    out = side.cross(way)
    corner = [side * math.cos(t) * wide + out * math.sin(t) * wide for t in (math.radians(90), math.radians(210), math.radians(330))]
    parts = [pipe(a + c, b + c * 0.7, chord, color, 5) for c in corner]
    thin = mix(color, STEEL, 0.55)
    at = lambda i, t: a.lerp(b, t) + corner[i % 3] * (1 - 0.3 * t)
    for n in range(cells):
        t0, t1 = (n + 0.06) / cells, (n + 0.94) / cells
        for i in range(3):
            parts.append(rod(at(i + n % 2, t0), at(i + 1 - n % 2, t1), 0.055, thin, 4))
    for t, c in ((0.02, DARK), (0.5, ORANGE), (0.98, DARK)):
        parts.append(turned([(wide * 1.25 * (1 - 0.3 * t), -0.16), (wide * 1.25 * (1 - 0.3 * t), 0.16)], a.lerp(b, t), way, c, 6, [o.worn(c), c]))
    return parts


def foot(x, y, deep=3.4):
    """Telescopic leg with a round pad; deep ground hides it, where the land falls away it is seen standing."""
    return [pipe((x, y, FLOOR - 0.15), (x, y, -0.9), 0.3, WHITE, 7), pipe((x, y, -0.8), (x, y, -deep), 0.2, CHROME, 6),
            turned([(0.38, -0.12), (0.38, 0.12)], (x, y, -0.95), UP, ORANGE, 7, [RUST, ORANGE]), turned([(0.75, 0), (0.75, 0.16), (0.3, 0.42)], (x, y, -deep), UP, GREY, 8, [DARK, GREY, DARK])]


def sheave_block(p, rng):
    """Wheel for the rope between two orange cheeks."""
    p = V(p)
    parts = [turned([(0, -0.16), (0.8, -0.16), (0.62, 0), (0.8, 0.16), (0, 0.16)], p, (1, 0, 0), STEEL, 10, [STEEL, CHROME, STEEL, CHROME, STEEL])]
    for s in (-1, 1):
        parts.append(box(p + V((s * 0.3, 0, 0.35)), (0.12, 1.5, 1.7), ORANGE, bevel=0.05))
        parts.append(nut(p + V((s * 0.36, 0, 0)), (s, 0, 0), 0.24, STEEL, 0.14, 6))
    return parts


def zip_deck():
    """Deck on four legs, a tower of two trusses leans over it. One walks in from behind, between the feet of the tower, and out at the front."""
    rng = random.Random(41)
    metal, soft = [], []
    # frame and nine floor plates with joints between them
    for s in (-1, 1):
        metal += [box((s * (HALF - 0.15), 0, FLOOR - 0.35), (0.3, 2 * HALF, 0.5), WHITE, bevel=0.05), box((0, s * (HALF - 0.15), FLOOR - 0.35), (2 * HALF, 0.3, 0.5), WHITE, bevel=0.05)]
        metal += foot(s * 3.7, -3.7) + foot(s * 3.7, 3.7)
        metal.append(rod((s * 3.7, -3.7, -0.7), (s * 3.7, 3.7, FLOOR - 0.5), 0.08, STEEL, 4))
    metal.append(box((0, 0, FLOOR - 0.32), (8.5, 8.5, 0.3), DARK, bevel=0))
    for i in (-1, 0, 1):
        for j in (-1, 0, 1):
            tone = mix(GREY, (WHITE, STEEL, WHITE, GREY)[(i * 3 + j) % 4], 0.45)
            metal.append(box((i * 2.9, j * 2.9, FLOOR - 0.09), (2.78, 2.78, 0.18), mix(tone, SOOT, rng.uniform(0.04, 0.2)), bevel=0.05, edge=True))
    for i in range(3):  # soles worn into the plates: this way
        y = 0.9 - i * 1.5
        for s in (-1, 1):
            metal.append(box((s * 0.55, y, FLOOR + 0.012), (1.35, 0.4, 0.03), FADED if i < 2 else ORANGE, (0, 0, s * 32), bevel=0))
    # tower: two legs from the back corners; between them and the way in stand short rails
    head = V((0, 0.9, HIGH + 1.5))
    for s in (-1, 1):
        metal += truss((s * 4.0, 4.2, FLOOR), head + V((s * 0.45, 0.2, 0)), 0.42, 7, WHITE, rng)
        metal.append(box((s * 4.0, 4.15, FLOOR + 0.12), (1.0, 0.9, 0.26), DARK, bevel=0.04))
        x0, x1, y = s * 2.75, s * 3.75, HALF - 0.14
        metal += [rod((x0, y, FLOOR - 0.5), (x0, y, FLOOR + RAIL), 0.12, WHITE, 6), rod((x0, y, FLOOR + RAIL), (s * 3.2, 3.6, FLOOR + RAIL), 0.17, ORANGE, 6), rod((x0, y, FLOOR + RAIL * 0.5), (s * 3.55, 3.85, FLOOR + RAIL * 0.5), 0.085, GREY, 5)]
    metal += [box(head + V((0, 0.1, 0)), (1.7, 1.5, 0.9), GREY, bevel=0.12, edge=True)]
    metal += [nut(head + V((s * 0.55, -0.66, 0.2 * t)), (0, -1, 0), 0.1, DARK) for s in (-1, 1) for t in (-1, 1)]
    metal += sheave_block((0, 0.9, HIGH - 0.8), rng)
    # drum of the rope on a beam between the trusses, high enough to walk under
    drum = V((0, 2.45, FLOOR + 6.9))
    metal += [rod((-1.55, 2.0, FLOOR + 6.9), (1.55, 2.0, FLOOR + 6.9), 0.13, STEEL, 6), box((-0.95, 2.2, FLOOR + 6.9), (0.14, 0.8, 0.5), DARK, bevel=0.03), box((0.95, 2.2, FLOOR + 6.9), (0.14, 0.8, 0.5), DARK, bevel=0.03)]
    metal.append(turned([(0, -0.75), (0.55, -0.75), (0.32, -0.6), (0.32, 0.6), (0.55, 0.75), (0, 0.75)], drum, (1, 0, 0), GREY, 8, [DARK, ORANGE, C["rope"], C["rope"], ORANGE, DARK]))
    soft.append(k.tube([(0, 0.3, HIGH, 0.1), (0, 1.1, HIGH - 0.05, 0.1), (0, 1.9, HIGH - 0.45, 0.1), (*(drum + V((0, 0.3, 0.1))), 0.1)], C["rope"], sides=5, steps=3))
    # strip of cloth shows the wind before one jumps
    tip = head + V((-0.5, 0.2, 2.6))
    metal.append(rod(head + V((-0.5, 0.2, 0.3)), tip + UP * 0.45, 0.07, STEEL, 5))
    rows = [[tip + V((0, 2.9 * t, -0.9 * t * t + 0.14 * math.sin(t * 7))) + V((0.22 * math.sin(t * 6), 0, (0.4 - 0.24 * t) * q)) for q in (-1, 1)] for t in (0, 0.25, 0.5, 0.75, 1)]
    soft.append(cloth(rows, 0.05, ORANGE, lambda t, q: mix(ORANGE, C["canvas"], 0.1 + 0.5 * t)))
    ANCHORS["zip_deck"] = {
        "anchors": {"rope": anchor((0, 0.3, HIGH), (0, -1, 0)), "pad": anchor((0, -0.4, FLOOR), (0, -1, 0)), "floor": anchor((0, 0, FLOOR), (0, -1, 0)), "lamp": anchor((0, 0.4, HIGH + 0.6))},
        "colliders": [collider((0, 0, FLOOR - 0.5), (9, 9, 1.0), walk=True)]
        + [collider((s * 3.6, 4.2, FLOOR + WALL / 2), (1.8, 0.7, WALL)) for s in (-1, 1)],
        "note": "Origin = ground in the middle of the deck, the rope leaves to -Z, 9 over the ground. The way in is at the back, 5.4 wide: zip_step turned by 180. The sides need zip_rail."}
    return shaded(mat(METAL, metal) + mat(FABRIC, soft), reach=2.2, shade=0.5, ground=0.03, smooth=34)


def zip_tank():
    """Water tank as counterweight; lies along a side with zip_rail, a pipe with a valve fills it."""
    y = 3.35
    metal = tank((-2.3, y, FLOOR + 1.2), (2.3, y, FLOOR + 1.2), 0.75, 8)
    for s in (-1, 1):
        metal.append(box((s * 1.5, y, FLOOR + 0.3), (0.45, 1.25, 0.6), DARK, bevel=0.05))
    metal += [pipe((1.0, y - 0.65, FLOOR + 1.7), (1.0, y - 0.9, FLOOR + 2.5), 0.13, STEEL)] + flange((1.0, y - 0.78, FLOOR + 2.1), (0, -0.3, 0.9), 0.13) + wheel((1.0, y - 0.95, FLOOR + 2.55), (0, -1, 0.3), 0.38) + dial((-0.9, y - 0.75, FLOOR + 1.7), (0, -1, 0.25), 0.38)
    ANCHORS["zip_tank"] = {"anchors": {}, "colliders": [collider((0, y, FLOOR + 1.1), (5.6, 1.6, 2.2))], "note": "Same origin as zip_deck, lies at its back (+Z); turn it by 90 to a side with zip_rail."}
    return shaded(mat(METAL, metal), reach=1.4, shade=0.45, ground=FLOOR, smooth=34)


def _rail(spans):
    metal = []
    edge = -HALF + 0.14
    for x0, x1 in spans:
        posts = [x0 + 0.12, x1 - 0.12] if x1 - x0 < 4 else [x0 + 0.12 + i * (x1 - x0 - 0.24) / 4 for i in range(5)]
        for x in posts:
            metal += [rod((x, edge, FLOOR - 0.5), (x, edge, FLOOR + RAIL), 0.12, WHITE, 6), box((x, edge - 0.16, FLOOR - 0.35), (0.42, 0.2, 0.46), DARK, bevel=0.03), nut((x, edge - 0.25, FLOOR - 0.35), (0, -1, 0), 0.09, STEEL)]
        metal.append(rod((x0 - 0.02, edge, FLOOR + RAIL), (x1 + 0.02, edge, FLOOR + RAIL), 0.17, ORANGE, 6))
        for h in (0.38, 0.72):
            metal.append(rod((x0 + 0.1, edge, FLOOR + RAIL * h), (x1 - 0.1, edge, FLOOR + RAIL * h), 0.085, GREY, 5))
        metal.append(box(((x0 + x1) / 2, edge, FLOOR + 0.3), (x1 - x0 - 0.1, 0.1, 0.5), mix(WHITE, GREY, 0.3), bevel=0.03))
        for x in posts:
            metal.append(turned([(0.19, -0.1), (0.19, 0.1)], (x, edge, FLOOR + RAIL * 0.72), (0, 0, 1), DARK, 6, [STEEL, DARK]))
    return metal


def _walls(spans):
    return [collider(((x0 + x1) / 2, -HALF + 0.2, FLOOR + WALL / 2), (x1 - x0, 0.5, WALL)) for x0, x1 in spans]


def zip_rail():
    spans = [(-HALF, HALF)]
    ANCHORS["zip_rail"] = {"anchors": {}, "colliders": _walls(spans), "note": "Same origin as zip_deck, closes its front; turn it for the sides. The box is higher than the rail on purpose."}
    return shaded(mat(METAL, _rail(spans)), reach=1.2, shade=0.4, ground=0.0, smooth=34)


def zip_rail_open():
    spans = [(-HALF, -GAP), (GAP, HALF)]
    ANCHORS["zip_rail_open"] = {"anchors": {"gap": anchor((0, -HALF + 0.2, FLOOR), (0, -1, 0))}, "colliders": _walls(spans), "note": "Like zip_rail with an opening of 5.4 in the middle."}
    return shaded(mat(METAL, _rail(spans)), reach=1.2, shade=0.4, ground=0.0, smooth=34)


def zip_step():
    """Short gangway from the ground to the opening: the walkway of a ship, hinged at the deck."""
    metal = []
    y0, y1, low = -HALF, -HALF - 4.2, -0.35
    fall = (FLOOR - low) / 4.2
    for s in (-1, 1):
        metal.append(rod((s * 2.45, y0 - 0.05, FLOOR - 0.12), (s * 2.45, y1, low), 0.14, WHITE, 5))
    for i in range(7):
        y = y0 - 0.35 - i * 0.58
        metal.append(box((0, y, FLOOR - 0.03 - fall * (y0 - y)), (4.9, 0.5, 0.12), mix(GREY, WHITE, 0.3 * (i % 2)), (math.degrees(math.atan(fall)), 0, 0), bevel=0.03))
    metal.append(rod((-2.5, y0, FLOOR - 0.12), (2.5, y0, FLOOR - 0.12), 0.16, DARK, 6))
    tilt = math.degrees(math.atan(fall))
    ANCHORS["zip_step"] = {"anchors": {}, "colliders": [{"at": [0.0, round((FLOOR + low) / 2 - 0.24, 2), round((y0 + y1) / 2, 2)], "size": [5.0, 0.5, 4.5], "turn": [-round(tilt, 1), 0.0, 0.0], "walk": True}],
                           "note": "Same origin as zip_deck, in front of it; turn it with zip_rail_open to the side of the way in."}
    return shaded(mat(METAL, metal), reach=1.2, shade=0.4, ground=0.0, smooth=34)


def zip_bar():
    """Barrier over the front opening. Origin on its hinge; it points to -X in Roblox and swings up when somebody leaves."""
    metal = [turned([(0, -0.3), (0.3, -0.3), (0.3, 0.3), (0, 0.3)], (0, 0, 0), (0, 1, 0), DARK, 8, [DARK, STEEL, DARK])]
    long = 2 * GAP - 0.25
    for i in range(6):
        c = (ORANGE, WHITE)[i % 2]
        metal.append(pipe((0.2 + i * (long - 0.2) / 6, 0, 0), (0.2 + (i + 1) * (long - 0.2) / 6, 0, 0), 0.13, c, 6))
    metal += [turned([(0, 0), (0.17, 0), (0.17, 0.12), (0, 0.16)], (long, 0, 0), (1, 0, 0), DARK, 6), box((-0.55, 0, 0), (0.8, 0.42, 0.5), GREY, bevel=0.05)]
    ANCHORS["zip_bar"] = {"anchors": {}, "colliders": [], "note": "Hinge at the post of zip_rail_open, 5.1 long. ToyController swings it up."}
    return shaded(mat(METAL, metal), reach=0.8, shade=0.3, ground=0.0, smooth=34)


def zip_portal():
    """Gate at the end: two trusses stand beside the way, the rope ends under their beam in a spring brake. Nothing stands in front of the rider."""
    rng = random.Random(43)
    metal, soft = [], []
    top = HIGH + 1.1
    for s in (-1, 1):
        metal += truss((s * 6.6, 0, -0.2), (s * 5.7, 0, top), 0.45, 6, WHITE, rng)
        metal += [turned([(1.15, -1.6), (1.15, 0.12), (0.75, 0.42), (0, 0.42)], (s * 6.6, 0, 0), UP, GREY, 8, [DARK, STEEL, GREY, DARK])]
        metal += [nut((s * 6.6 + 0.92 * math.cos(t), 0.92 * math.sin(t), 0.2), UP, 0.11, DARK) for t in (0.4, 1.97, 3.54, 5.11)]
        # stays lead back and outwards, away from the way one walks on
        stay = V((s * 8.4, 5.6, 0))
        metal += [rod((s * 5.8, 0.1, top - 0.1), stay + UP * 0.3, 0.075, STEEL, 4), turned([(0.6, -1.4), (0.6, 0.15), (0.2, 0.5), (0, 0.5)], stay, UP, GREY, 7, [DARK, GREY, ORANGE, ORANGE]),
                  rod(V((s * 5.8, 0.1, top - 0.1)).lerp(stay, 0.72), V((s * 5.8, 0.1, top - 0.1)).lerp(stay, 0.86), 0.17, ORANGE, 6)]
    metal += truss((-5.9, 0, top), (5.9, 0, top), 0.5, 9, WHITE, rng)
    # spring brake under the beam: the trolley runs into the long coil and is pushed to a stop
    p = V((0, 0, HIGH))
    metal += [box((0, 0.15, HIGH + 0.75), (1.5, 1.6, 0.5), GREY, bevel=0.08, edge=True), turned([(0, 0), (0.62, 0), (0.62, 1.5), (0.5, 1.7), (0, 1.7)], p + V((0, -0.7, 0)), (0, 1, 0), ORANGE, 9, [DARK, ORANGE, ORANGE, DARK, DARK])]
    coil = [(0.4 * math.cos(t * math.tau * 6), -0.7 - 2.4 * t, HIGH + 0.4 * math.sin(t * math.tau * 6), 0.075) for t in [i / 48 for i in range(49)]]
    metal += [k.tube(coil, CHROME, sides=4, steps=1), turned([(0.14, -0.1), (0.55, -0.1), (0.55, 0.1), (0.14, 0.1)], p + V((0, -3.15, 0)), (0, 1, 0), C["rubber"], 9)]
    metal += dial((1.0, -0.2, HIGH + 0.75), (0, -1, 0), 0.34)
    soft.append(k.tube([(0, 0.3, HIGH, 0.1), (0, -1.5, HIGH, 0.1), (0, -3.3, HIGH, 0.1)], C["rope"], sides=5, steps=1))
    for s in (-1, 1):  # pennants on both ends of the beam, seen from the start
        base = V((s * 5.7, 0, top + 0.5))
        metal.append(rod(base, base + UP * 2.2, 0.07, STEEL, 5))
        rows = [[base + UP * 1.75 + V((0.1 * math.sin(t * 6), 1.9 * t, -0.3 * t)) + UP * (0.42 - 0.34 * t) * q for q in (-1, 1)] for t in (0, 0.33, 0.66, 1)]
        soft.append(cloth(rows, 0.05, ORANGE, lambda t, q: mix(ORANGE, C["canvas"], 0.1 + 0.4 * t)))
    ANCHORS["zip_portal"] = {
        "anchors": {"rope": anchor((0, -3.2, HIGH), (0, -1, 0)), "stop": anchor((0, -4.4, 0), (0, 1, 0)), "lamp": anchor((0, -0.4, HIGH - 0.3))},
        "colliders": [collider((s * 6.3, 0, 4.9), (1.5, 1.4, 10.4)) for s in (-1, 1)] + [collider((0, 0, top), (12, 1.0, 1.2))],
        "note": "Front (-Z) looks against the arriving rope, which ends 3.2 in front of it, 9 over the ground. 11 wide and 9.5 high are free to walk through; keep 10 studs free behind it."}
    return shaded(mat(METAL, metal) + mat(FABRIC, soft), reach=2.2, shade=0.5, ground=0.03, smooth=34)


def zip_start():
    """All parts of a start together, only to look at: way in from behind."""
    pieces = [zip_deck(), o.put(list(zip_rail_open().values())), o.put(list(zip_rail().values()), yaw=90), o.put(list(zip_rail().values()), yaw=-90), o.put(list(zip_tank().values()), yaw=90), o.put(list(zip_step().values()), yaw=180), o.put(list(zip_bar().values()), at=(-GAP + 0.15, -HALF - 0.1, FLOOR + 2.4))]
    out = dict(pieces[0])
    ANCHORS["zip_start"] = {"anchors": {}, "colliders": []}
    for more in pieces[1:]:
        k._select([out["metal"], *more])
        k.bpy.context.view_layer.objects.active = out["metal"]
        k.bpy.ops.object.join()
    return out


ALL = {"zip_start": (zip_start, ["metal", "fabric"]), "zip_deck": (zip_deck, ["metal", "fabric"]), "zip_tank": (zip_tank, ["metal"]), "zip_rail": (zip_rail, ["metal"]), "zip_rail_open": (zip_rail_open, ["metal"]), "zip_step": (zip_step, ["metal"]),
       "zip_bar": (zip_bar, ["metal"]), "zip_portal": (zip_portal, ["metal", "fabric"])}
