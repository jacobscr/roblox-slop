"""Catch grounds ("cover is our water", docs/KONZEPT.md section 14): plans their areas from the ground itself and checks them.

    python tools/placement.py export            first: the ground, the ways and everything that stands there
    python tools/grounds.py fields OUT          the fields the plan is made from (walkable, damp, shade, under rock), as pictures
    python tools/grounds.py plan [PICTURE]      grows every ground of SEEDS, prints its numbers and draws the map
    python tools/grounds.py write               the same, and writes world/MeadowGrounds.luau
    python tools/grounds.py add [ID ...]        keeps the areas of the file, grows only the seeds that are missing there and these IDs, writes
    python tools/grounds.py check               number, share, longest way without one, nothing on ways, buildings, landing fields

One cell = 2 studs. A ground starts at its seed and takes the cheapest neighbours first: cheap is what fits its cover (tall grass in
the damp hollow, fern in the shade, loose stones under a rock face). So the outline comes from the land and no two are alike.
"""

import heapq
import re
import sys

import numpy as np

import placement as P

CELL = 2
N = 2 * P.HALF // CELL
AXIS = (np.arange(N) + 0.5) * CELL - P.HALF


def blur(a, r):
    """Mean over a square of 2r+1 cells, twice: nearly round."""
    for _ in range(2):
        for axis in (0, 1):
            pad = [(0, 0), (0, 0)]
            pad[axis] = (r + 1, r)
            c = np.cumsum(np.pad(a, pad, mode="edge"), axis)
            a = (np.take(c, range(2 * r + 1, c.shape[axis]), axis) - np.take(c, range(0, c.shape[axis] - 2 * r - 1), axis)) / (2 * r + 1)
    return a


def grow(mask, r):
    """Mask made wider by r cells, round."""
    out = mask.copy()
    for dx in range(-r, r + 1):
        for dz in range(-r, r + 1):
            if dx * dx + dz * dz <= r * r + 0.5:
                out |= np.roll(np.roll(mask, dx, 0), dz, 1)
    return out


def disc(x, z, r):
    gx, gz = np.meshgrid(AXIS, AXIS, indexing="ij")
    return (gx - x) ** 2 + (gz - z) ** 2 <= r * r


BUILT_FREE = re.compile(  # may stand in a ground or beside it: nature, far things, whatever hangs in the air
    r"^(water|cloud|far|ways|ground|grass|steam_launcher|bridge_long|rope_bridge|zip_|flume|isle|flower|fern|bush|boulder|rubble|tree|reeds|shore|lily|driftwood|cliff|outcrop|slab|mycel|ring_|log|giant|cave|grotto|root|bubble|sinter|elder|canopy|leaning|hollow|falls|moss|glow|slab|puff|canopy)"
)


def hull(points):
    """Convex hull, a stud wider, without needless corners."""
    p = np.unique(np.round(points, 1), axis=0)

    def half(q):
        out = []
        for r in q:
            while len(out) > 1 and (out[-1][0] - out[-2][0]) * (r[1] - out[-2][1]) - (out[-1][1] - out[-2][1]) * (r[0] - out[-2][0]) <= 0.6:
                out.pop()
            out.append(r)
        return out[:-1]

    h = np.array(half(p) + half(p[::-1]))
    middle = h.mean(0)
    away = h - middle
    return h + away / np.maximum(np.hypot(*away.T), 0.1)[:, None]


class Land:
    def __init__(self):
        g = self.ground = P.Ground()
        gx, gz = np.meshgrid(AXIS, AXIS, indexing="ij")
        self.h = g.top(gx.ravel(), gz.ravel()).reshape(N, N)
        dx, dz = np.gradient(self.h, CELL)
        self.slope = np.hypot(dx, dz)
        level = g.water
        top = np.where(level.max(1) > 0.3, P.BOTTOM + P.VOXEL * (level.shape[1] - np.argmax(level[:, ::-1] > 0.3, 1)), -999.0)
        i = ((AXIS + P.HALF) // P.VOXEL).astype(int)
        self.surface = top[np.ix_(i, i)] - 1.2
        self.depth = np.maximum(self.surface - self.h, 0)
        self.depth[self.depth > 90] = 0  # water of a cave below
        self.wet = self.depth > 0.3
        self.land = self.h > -60
        self.units, _ = P.load()
        self.lines = P.ways()
        self.way = np.zeros((N, N), bool)  # with one stud beside it
        self.way_points = np.concatenate([p for _, _, p in self.lines])
        for _, half, p in self.lines:
            for q in p[::2]:
                self.way |= disc(q[0], q[2], half + 1)
        # Walkable: reached from the ways without a climb steeper than 45 degrees, no deep water.
        open_ = self.land & (self.slope < 1.05) & (self.depth < 2.5)
        reach = self.way & self.land
        while True:
            wide = reach | (open_ & (np.roll(reach, 1, 0) | np.roll(reach, -1, 0) | np.roll(reach, 1, 1) | np.roll(reach, -1, 1)))
            if (wide == reach).all():
                break
            reach = wide
        self.walk = reach
        self.built = np.zeros((N, N), bool)
        self.shade = np.zeros((N, N))
        for u in self.units:
            if u.pivot[1] > 300:
                continue
            x1, z1, x2, z2 = u.low[0], u.low[2], u.high[0], u.high[2]
            if re.search("^(tree|canopy_tree|giant|leaning|elder|hollow_stump|mycel_(giant|tall))", u.name):
                self.shade += disc((x1 + x2) / 2, (z1 + z2) / 2, max(x2 - x1, z2 - z1) / 2 + 6)
            if not BUILT_FREE.search(u.name) and u.low[1] - g.top(np.array([u.pivot[0]]), np.array([u.pivot[2]]))[0] < 6:
                a, b = (np.clip(np.array([x1 - 3, x2 + 3]) + P.HALF, 0, 719) // CELL).astype(int), (np.clip(np.array([z1 - 3, z2 + 3]) + P.HALF, 0, 719) // CELL).astype(int)
                self.built[a[0] : a[1] + 1, b[0] : b[1] + 1] = True
        # What hangs or stands over the water: no bait is thrown there. One hull per piece, a stud wider than the piece.
        self.over = []
        for u in self.units:
            if re.search("^(bridge|rope_bridge$|footbridge|boardwalk|lake_platform|stilt_house|landing|boat_repair|sea_arch)", u.name) and u.pivot[1] < 100:
                self.over.append(hull(u.points[:, [0, 2]]))
        self.damp = np.clip((blur(self.h, 9) - self.h) / 4 + 0.35, 0, 1)  # lower than the land around it
        cliff = (self.slope > 1.4) & self.land
        high = np.where(cliff, self.h, -999)
        rim = np.zeros((N, N), bool)  # foot of a face: a steep place higher than here within 14 studs
        for r in (2, 4, 7):
            for ax, az in ((r, 0), (-r, 0), (0, r), (0, -r), (r, r), (-r, r), (r, -r), (-r, -r)):
                rim |= np.roll(np.roll(high, ax, 0), az, 1) > self.h + 3
        self.foot = blur(rim.astype(float), 2)
        self.shore = blur(grow(self.wet, 5).astype(float), 1)


def picture(land, path, layers=(), scale=2, text=()):
    from PIL import Image, ImageDraw

    light = np.clip(0.8 - 0.25 * np.gradient(land.h, CELL)[0] - 0.25 * np.gradient(land.h, CELL)[1], 0.35, 1.2)[..., None]
    c = np.full((N, N, 3), (150, 140, 128.0))
    c[land.walk] = (196, 200, 172)
    c[~land.land] = (224, 230, 236)
    c = np.where(land.land[..., None], c * light, c)
    c[land.wet] = (120, 168, 200)
    for mask, colour, strength in layers:
        c[mask] = c[mask] * (1 - strength) + np.array(colour) * strength
    c[land.way & land.land] = (246, 232, 196)
    image = Image.fromarray(np.clip(c, 0, 255).astype(np.uint8).transpose(1, 0, 2)).resize((N * CELL * scale, N * CELL * scale), 0)
    return image, ImageDraw.Draw(image)


# id, name, habitat, cover, (x, z) where it begins, square studs, why it lies there (German: it goes into the map for Jacob)
SEEDS = [
    ("terrace_grass", "Terrace Grass", "meadow", "grass", (-70, 74), 2700, "Südspitze der Landeterrasse, niemand mäht dort"),
    ("lower_brook", "Lower Brook", "brook", "reed", (-30, 50), 2400, "Schilf im Bachtal, 25 Studs vom Startplatz"),
    ("upper_brook", "Upper Brook", "brook", "reed", (72, -42), 2200, "Ufer des oberen Bachs bis zum Teich"),
    ("cliff_meadow", "Cliff Meadow", "fields", "heath", (116, 12), 1900, "Wiese auf der Klippe über dem See"),
    ("tower_ditch", "Tower Ditch", "meadow", "grass", (-66, -92), 3300, "nasser Graben hinter dem Signalturm"),
    ("canopy_litter", "Canopy Litter", "canopy", "leaf", (-46, -148), 5400, "Laub unter Baumdorf und großem Baum"),
    ("north_road", "North Road Ferns", "forest", "fern", (34, -158), 3400, "Farn unter den Bäumen am Weg zur Schlucht"),
    ("little_falls", "Little Falls", "brook", "fern", (106, -196), 3400, "Farn im Spritzwasser der kleinen Fälle"),
    ("titan_ferns", "Titan Ferns", "forest", "fern", (-112, -286), 7000, "Waldschatten um den umgestürzten Riesen"),
    ("outer_woods", "Outer Woods", "forest", "fern", (-292, -196), 4600, "Unterholz am Westrand des Walds"),
    ("wet_hollow", "Wet Hollow", "meadow", "grass", (-226, -118), 6600, "größte nasse Senke, zwischen Wald und Pilzberg"),
    ("summit_ring", "Summit Ring", "forest", "fern", (-222, -24), 2000, "Schatten des großen Pilzes auf dem Gipfel"),
    ("spiral_ledge", "Spiral Ledge", "forest", "fern", (-188, -30), 1100, "schattiger Absatz auf halber Höhe des Pilzbergs"),
    ("south_hollow", "South Hollow", "meadow", "grass", (-200, 74), 5600, "Senke am Fuß des Pilzbergs, Wasser sammelt sich"),
    ("west_fields", "West Fields", "fields", "heath", (-238, 158), 6600, "brachliegende Felder am Westrand"),
    ("kite_terrace", "Kite Terrace", "fields", "grass", (-178, 196), 4200, "wilde Terrasse unter dem Wetterdrachen"),
    ("mill_strip", "Mill Strip", "fields", "heath", (-52, 216), 2400, "Feldrand zwischen Mühle und Serpentine"),
    ("maze_grass", "Old Maze", "fields", "grass", (112, 232), 4800, "zugewachsenes Labyrinth im Kessel"),
    ("drill_scree", "Drill Scree", "scree", "scree", (206, 196), 3600, "Abraum unter der Wand bei der Bohrung"),
    ("sunrise_heath", "Sunrise Heath", "fields", "heath", (232, 134), 6400, "Blütenheide in der langen Senke im Südosten"),
    ("crest_wood", "Crest Wood", "forest", "fern", (-112, 276), 5000, "Schatten der Bäume auf dem Feldkamm"),
    ("south_crest", "South Crest", "fields", "heath", (150, 282), 5200, "Windheide auf dem südlichen Kamm"),
    ("spring_heath", "Spring Heath", "fields", "heath", (164, -286), 2600, "Hochheide zwischen Quelle und Abbruch"),
    ("cliff_road", "Cliff Road Scree", "scree", "scree", (276, -128), 3200, "Steinschlag am Hang über der Klippenstraße"),
    ("grove_litter", "Grove Litter", "canopy", "leaf", (10, -67), 4800, "Laub unter den Bäumen zwischen Dorf und Baumdorf"),
    ("loop_scree", "Loop Scree", "scree", "scree", (-172, -208), 4600, "Steinschlag zwischen den Felswänden in der Schleife der Waldstraße"),
    ("mill_hollow", "Mill Hollow", "meadow", "grass", (36, 222), 4000, "Senke zwischen Mühlenweg und altem Labyrinth, niemand mäht dort"),
    ("road_end_ferns", "Road End Ferns", "forest", "fern", (45, -268), 4200, "Waldschatten hinter dem Ende der Nordstraße"),
    ("corner_heath", "Corner Heath", "fields", "heath", (-225, 272), 5200, "Brache in der Südwestecke hinter der Serpentine"),
    ("plateau_grass", "Plateau Grass", "meadow", "grass", (196, -246), 3000, "feuchte Hochwiese beim Quellsee"),
]
# In the water one throws the bait in from the bank, a bridge or a boat. Extra, not in the share. All water inside the box
# (x1, z1, x2, z2) up to so many square studs, nearest to the seed first; not below bridges, boardwalks, the landing terrace.
WATER_SEEDS = [
    ("lake_west", "Reed Bay", "lake", "reed", (134, -20), 4200, "flaches Westufer am Steg, seltene Arten", (100, -110, 190, 110)),
    ("lake_north", "Lily Bay", "lake", "lily", (244, -78), 3600, "stille Nordbucht mit Seerosen, seltene Arten", (190, -110, 300, 0)),
    ("open_lake", "Open Lake", "lake", "water", (206, 20), 99999, "der ganze übrige See", (105, -160, 320, 110)),
    ("river_north", "Gorge Water", "brook", "water", (0, -215), 99999, "Fluss in der Schlucht unter den Hängebrücken", (-96, -262, 125, -180)),
    ("river_west", "West River", "brook", "water", (-118, 0), 99999, "Fluss im Westen des Dorfs", (-160, -200, -84, 128)),
    ("river_south", "South River", "brook", "water", (-20, 145), 99999, "Fluss im Süden, unter Markt und Startplatz", (-110, 90, 140, 175)),
    ("pond", "Still Pond Water", "brook", "water", (56, -16), 99999, "der obere Teich und sein Abfluss", (-24, -50, 84, 20)),
]
# Below the earth: circles on the floor of a cave. x, z, radius, floor
CAVE_SEEDS = [
    ("spore_cave", "Spore Cave", "cave", "fungus", (-220, -18, 22, 16), "Pilze und Sporenkristalle auf dem Höhlenboden"),
    ("glow_cave", "Glow Cave", "cave", "fungus", (-66, -248, 20, 3), "Leuchtpilze unter dem hohlen Stumpf"),
]
WATER = {row[0] for row in WATER_SEEDS}
COLOURS = {"meadow": (110, 170, 60), "fields": (214, 168, 60), "forest": (30, 110, 74), "canopy": (160, 104, 56), "lake": (40, 92, 190), "brook": (30, 150, 170), "scree": (132, 122, 122), "cave": (120, 80, 170)}
GERMAN = {"meadow": "Wiese", "fields": "Felder", "forest": "Waldboden", "canopy": "Baumkronen", "lake": "See und Ufer", "brook": "Bach und Fälle", "scree": "Geröll und Höhe", "cave": "Höhle (unter der Erde)"}


def cost(land, cover):
    """Price of a cell for a cover, at least 1: what does not suit is dear, a wavy noise frays the outline."""
    rng = np.random.default_rng(len(cover) * 7 + 3)
    noise = blur(rng.random((N, N)), 3)
    noise = (noise - noise.min()) / (noise.max() - noise.min())
    steep = np.clip(land.slope / 0.9, 0, 1.3)
    shade = np.clip(land.shade, 0, 1)
    if cover == "grass":
        price = 1 + 2.5 * (1 - land.damp) + 2.5 * steep
    elif cover == "heath":
        price = 1 + 1.2 * land.damp + 2 * steep + shade
    elif cover == "fern":
        price = 1 + 3 * (1 - shade) + 1.5 * steep
    elif cover == "leaf":
        price = 1 + 5 * (1 - shade) + 2.5 * steep
    elif cover == "scree":
        price = 1 + 3.5 * (1 - np.clip(land.foot * 1.5, 0, 1)) + 0.5 * steep
    else:
        price = 1 + 4 * (1 - np.clip(land.shore * 1.6, 0, 1)) + 1.5 * steep
    return price * (0.45 + 1.5 * noise)


def component(mask, i, k):
    seen = np.zeros_like(mask)
    seen[i, k] = mask[i, k]
    while True:
        wide = mask & (seen | np.roll(seen, 1, 0) | np.roll(seen, -1, 0) | np.roll(seen, 1, 1) | np.roll(seen, -1, 1))
        if (wide == seen).all():
            return seen
        seen = wide


def spread(price, free, at, area):
    i, k = int((at[0] + P.HALF) // CELL), int((at[1] + P.HALF) // CELL)
    for room in (free & (blur(free.astype(float), 3) > 0.75), free & (blur(free.astype(float), 1) > 0.9), free):  # rather not in a narrow gap
        near = np.argwhere(room)
        nearest = near[((near - (i, k)) ** 2).sum(1).argmin()]
        if np.hypot(*(nearest - (i, k))) * CELL < 14:
            break
    else:
        return np.zeros((N, N), bool)
    i, k = nearest
    mask, want, queue = np.zeros((N, N), bool), area / CELL**2, [(0.0, int(i), int(k))]
    while queue and want > 0:
        so_far, a, b = heapq.heappop(queue)
        if mask[a, b]:
            continue
        mask[a, b] = True
        want -= 1
        for x, z, far in ((a + 1, b, 1), (a - 1, b, 1), (a, b + 1, 1), (a, b - 1, 1), (a + 1, b + 1, 1.41), (a - 1, b + 1, 1.41), (a + 1, b - 1, 1.41), (a - 1, b - 1, 1.41)):
            if free[x, z] and not mask[x, z]:
                heapq.heappush(queue, (so_far + price[x, z] * far, x, z))
    mask = (blur(mask.astype(float), 1) > 0.45) & free  # no single cells, no thin arms
    mask = (blur(mask.astype(float), 1) > 0.5) & free
    inner = np.argwhere(mask)
    if len(inner) == 0:
        return mask
    i, k = inner[((inner - (i, k)) ** 2).sum(1).argmin()]
    return component(mask, i, k)


def outline(mask, hard):
    """Corners of the outer border as (x, z), clockwise; a hole is cut open first so that one line is enough."""
    mask = mask.copy()
    while True:
        outside = component(~mask, 0, 0)
        holes = ~mask & ~outside
        if not holes.any():
            break
        i, k = np.argwhere(holes)[0]
        hole = component(holes, i, k)
        if hole.sum() <= 40 and not (hole & hard).any():  # a rock or a bump: the rule goes over it, the cover leaves it out
            mask |= hole
            continue
        # shortest straight cut from the hole to the outside, two cells wide
        best = None
        for a, b in np.argwhere(hole):
            for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                x, z, n = a, b, 0
                while mask[x, z] or hole[x, z]:
                    x, z, n = x + dx, z + dz, n + 1
                if best is None or n < best[0]:
                    best = (n, a, b, dx, dz)
        n, a, b, dx, dz = best
        for step in range(n + 1):
            mask[a + dx * step, b + dz * step] = False
            mask[a + dx * step + abs(dz), b + dz * step + abs(dx)] = False
    follow = {}
    for a, b in np.argwhere(mask):  # edges with the inside on the right hand
        for (da, db), one, two in (((0, -1), (0, 0), (1, 0)), ((1, 0), (1, 0), (1, 1)), ((0, 1), (1, 1), (0, 1)), ((-1, 0), (0, 1), (0, 0))):
            if not mask[a + da, b + db]:
                follow.setdefault((a + one[0], b + one[1]), []).append((a + two[0], b + two[1]))
    loops = []
    while follow:
        start = at = next(iter(follow))
        loop = []
        while True:
            loop.append(at)
            ahead = follow[at].pop()
            if not follow[at]:
                del follow[at]
            at = ahead
            if at == start:
                break
        loops.append(loop)
    p = np.array(max(loops, key=len), float) * CELL - P.HALF
    for _ in range(2):  # the steps of the cells become slopes
        p = (np.roll(p, 1, 0) + 2 * p + np.roll(p, -1, 0)) / 4

    def thin(q, tolerance):
        if len(q) < 3:
            return q
        line = q[-1] - q[0]
        size = np.hypot(*line)
        away = np.abs(line[0] * (q[:, 1] - q[0, 1]) - line[1] * (q[:, 0] - q[0, 0])) / size if size > 0.01 else np.hypot(*(q - q[0]).T)
        i = int(away.argmax())
        if away[i] < tolerance:
            return np.array([q[0], q[-1]])
        return np.concatenate([thin(q[: i + 1], tolerance)[:-1], thin(q[i:], tolerance)])

    half = len(p) // 2
    return np.concatenate([thin(p[: half + 1], 0.9)[:-1], thin(np.concatenate([p[half:], p[:1]]), 0.9)[:-1]])


def fill(points):
    """Cells inside a polygon, the same test as the game uses (even-odd rule)."""
    gx, gz = np.meshgrid(AXIS, AXIS, indexing="ij")
    inside = np.zeros((N, N), bool)
    for (x1, z1), (x2, z2) in zip(points, np.roll(points, -1, 0)):
        if z1 != z2:
            inside ^= ((z1 > gz) != (z2 > gz)) & (gx < (x2 - x1) * (gz - z1) / (z2 - z1) + x1)
    return inside


def plan(land, keep=None):
    """id -> (row of the table, outline, lowest, highest)"""
    taken = grow(land.way, 1) | land.built
    for line in (P.CACHE / "marks.txt").read_text(encoding="utf-8").splitlines():
        kind, _, at = line.split(";")
        x, _, z = map(float, at.split(","))
        r = {"LandingPad": 24, "CatchSpot": 15, "Kiosk": 10, "BubbleLift": 9, "Slide": 9, "Resident": 11, "prompt": 6}.get(kind, 0)
        if r and not (kind == "CatchSpot" and abs(x - 205) < 3) and not (kind == "CatchSpot" and abs(x - 16) < 3):
            taken |= disc(x, z, r)
    gx, gz = np.meshgrid(AXIS, AXIS, indexing="ij")
    taken |= ((gx - 36) / 62) ** 2 + ((gz - 70) / 36) ** 2 < 1  # the middle of the village stays open ground
    taken |= (np.hypot(gx, gz - 64) < 22)
    water_taken = grow(land.way, 1)
    out = {}
    for name, (row, _, _, _, mask) in (keep or {}).items():
        water_taken |= mask
        if name not in WATER and row[2] != "cave":
            taken |= grow(mask, 4)
    for water in (False, True):
        for row in WATER_SEEDS if water else SEEDS:
            name, _, _, cover, at, area, _ = row[:7]
            if keep and name in keep:
                out[name] = keep[name]
                continue
            if water:
                x1, z1, x2, z2 = row[7]
                inside = (gx > x1) & (gx < x2) & (gz > z1) & (gz < z2)
                free = land.wet & inside & ~water_taken & ((land.h < -20) | (row[2] != "lake"))
                price = np.ones((N, N))
                if cover != "water":  # the bays follow the bank
                    price = 1 + 4 * (1 - np.clip(blur(grow(~land.wet & land.land, 6).astype(float), 1), 0, 1)) + 1.0 * blur(np.random.default_rng(5).random((N, N)), 3)
            else:
                free = land.walk & ~taken & (land.slope < 1.0) & ((land.depth < 1.6) | (cover == "reed"))
                if cover == "scree":  # one cannot walk on the steep part, but the bait flies there
                    free = land.land & ~taken & (land.slope < 1.7) & (blur(land.walk.astype(float), 8) > 0.12) & (land.depth < 0.5)
                price = cost(land, cover)
            mask = spread(price, free, at, area * 1.12)  # smoothing takes some away
            if mask.sum() < 60:
                print('!! no room for', name, int(mask.sum()))
                continue
            points = outline(mask, land.way | land.built)
            mask = fill(points)
            if not water:
                water_taken |= mask
                taken |= grow(mask, 4)
            else:
                water_taken |= mask
            low, high = float(land.h[mask].min()), float(land.h[mask].max())
            if water:  # the height counts where the bait lands: from the bed to the surface
                real = mask & land.wet
                low, high = float(np.percentile(land.h[real], 1)), float(np.percentile(land.surface[real], 99)) + 0.5
            out[name] = (row, points, low, high, mask)
    for row in CAVE_SEEDS:
        name, _, _, _, (x, z, r, floor), _ = row
        if keep and name in keep:
            out[name] = keep[name]
            continue
        rng = np.random.default_rng(int(abs(x)) + 5)
        angle = np.arange(0, 2 * np.pi, np.pi / 9)
        wide = r * (0.86 + 0.14 * np.sin(angle * 2 + rng.random() * 6) * rng.random() + 0.05 * rng.standard_normal(len(angle)))
        points = np.stack([x + np.cos(angle) * wide, z + np.sin(angle) * wide], 1)
        out[name] = (row, points, floor - 2.0, floor + 5.0, fill(points))
    return out


def holes(land, out):
    """id -> hulls of the bridges and boardwalks over that water"""
    found = {name: [] for name in WATER}
    for h in land.over:
        cells = fill(h)
        for name in WATER:
            if name in out and (cells & out[name][4]).sum() > 3:
                found[name].append(h)
    return found


def measure(land, out):
    rows, words = [], []
    on_land = np.zeros((N, N), bool)
    for name, (row, points, low, high, mask) in out.items():
        if row[2] != "cave" and name not in WATER:
            on_land |= mask & land.walk
        x1, z1 = points.min(0)
        x2, z2 = points.max(0)
        rows.append((name, row[2], row[3], int(mask.sum() * CELL**2), int(x2 - x1), int(z2 - z1), round(low), round(high), len(points)))
    share = on_land.sum() / land.walk.sum()
    cells = np.argwhere(np.any([m for r, _, _, _, m in out.values() if r[2] != "cave"], axis=0))
    spots = np.column_stack([cells * CELL + CELL / 2 - P.HALF, land.h[cells[:, 0], cells[:, 1]]])
    far = []
    for q in land.way_points[::4]:
        level = spots[np.abs(spots[:, 2] - q[1]) < 30]  # the lake below the cliff is not near
        far.append((float(np.hypot(level[:, 0] - q[0], level[:, 1] - q[2]).min()), float(q[0]), float(q[2])))
    far.sort(reverse=True)
    words.append("water: " + ", ".join(f"{name} {len(h)} bridges or boardwalks left out" for name, h in holes(land, out).items()))
    words.append(f"grounds {len(out)}, land share {share:.1%} of {land.walk.sum() * 4} walkable square studs (ways {(land.way & land.walk).sum() * 4})")
    if "--far" in sys.argv:
        words += [f"  {f[0]:.0f} at ({f[1]:.0f}, {f[2]:.0f})" for f in far[:: 6] if f[0] > 60]
    words.append(f"longest from a way to a ground {far[0][0]:.0f} studs at ({far[0][1]:.0f}, {far[0][2]:.0f}); middle {far[len(far) // 2][0]:.0f}; over 60: {sum(f[0] > 60 for f in far)} of {len(far)}")
    for name, (row, _, _, _, mask) in out.items():
        if row[2] == "cave":
            continue
        for what, other in (("way", land.way), ("building", land.built)):
            n = int((mask & other).sum())
            if n > 4 and not (name in WATER and what == "building"):
                words.append(f"!! {name} lies on a {what}: {n * 4} square studs")
        if mask.sum() * 4 < 400:
            words.append(f"!! {name} is smaller than 20 x 20")
    return rows, words, far


def draw(land, out, path):
    from PIL import ImageFont

    layers = [(mask, COLOURS[row[2]], 0.78) for row, _, _, _, mask in out.values()]
    image, pen = picture(land, path, layers)
    font, big = ImageFont.truetype("arial.ttf", 19), ImageFont.truetype("arialbd.ttf", 22)
    for number, (row, points, _, _, _) in enumerate(out.values(), 1):
        q = [((x + P.HALF) * 2, (z + P.HALF) * 2) for x, z in points]
        pen.line(q + q[:1], fill=tuple(c // 2 for c in COLOURS[row[2]]), width=3)
        mx, mz = np.mean(q, 0)
        pen.ellipse([mx - 15, mz - 15, mx + 15, mz + 15], fill=(255, 255, 255), outline=(40, 40, 40), width=2)
        pen.text((mx, mz), str(number), fill=(20, 20, 20), font=font, anchor="mm")
    for list_ in holes(land, out).values():
        for h in list_:
            pen.polygon([((x + P.HALF) * 2, (z + P.HALF) * 2) for x, z in h], fill=(196, 178, 150), outline=(120, 100, 80))
    from PIL import Image, ImageDraw

    sheet = Image.new("RGB", (image.width + 760, image.height), (250, 248, 242))
    sheet.paste(image, (0, 0))
    pen = ImageDraw.Draw(sheet)
    y = 26
    pen.text((image.width + 24, y), f"Bubble Meadow: {len(out)} Fanggründe (Plan)", fill=(20, 20, 20), font=big)
    y += 42
    for number, (row, _, _, _, mask) in enumerate(out.values(), 1):
        pen.rectangle([image.width + 24, y + 2, image.width + 44, y + 20], fill=COLOURS[row[2]])
        pen.text((image.width + 54, y), f"{number}  {row[1]}", fill=(20, 20, 20), font=font)
        pen.text((image.width + 262, y), row[6] if len(row) > 6 else row[-1], fill=(70, 70, 70), font=ImageFont.truetype("arial.ttf", 16))
        y += 32
    y += 12
    for key, word in GERMAN.items():
        pen.rectangle([image.width + 24, y + 2, image.width + 44, y + 20], fill=COLOURS[key])
        pen.text((image.width + 54, y), word, fill=(20, 20, 20), font=font)
        y += 28
    sheet.save(path, quality=88)


PRIORITY = {"lake_west": 2, "lake_north": 2}  # the bays before the open lake


def write(out):
    """world/MeadowGrounds.luau: the areas in coordinates of the site. Rule, growth and check all read this one file."""
    lines = [
        "--!strict",
        "-- Written by tools/grounds.py write. Do not edit by hand: change the seeds there.",
        "-- Catch grounds of Bubble Meadow (docs/KONZEPT.md, section 14). outline = x, z, x, z ... in studs from the middle of the site.",
        "",
        "export type Area = { id: string, title: string, habitat: string, cover: string, low: number, high: number, priority: number, outline: { number } }",
        "",
        "return {",
    ]
    for name, (row, points, low, high, _) in out.items():
        corners = ", ".join(f"{v:g}" for v in np.round(points, 1).ravel())
        lines.append(f'\t{{ id = "{name}", title = "{row[1]}", habitat = "{row[2]}", cover = "{row[3]}", low = {low:.1f}, high = {high:.1f}, priority = {PRIORITY.get(name, 0)}, outline = {{ {corners} }} }},')
    lines.append("} :: { Area }")
    P.Path(__file__).resolve().parent.parent.joinpath("world", "MeadowGrounds.luau").write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")


def read():
    """The same table back from the file, so that the check measures what the game really uses."""
    text = P.Path(__file__).resolve().parent.parent.joinpath("world", "MeadowGrounds.luau").read_text(encoding="utf-8")
    out = {}
    for m in re.finditer(r'id = "(\w+)", title = "([^"]+)", habitat = "(\w+)", cover = "(\w+)", low = ([-\d.]+), high = ([-\d.]+), priority = \d+, outline = \{ ([^}]+) \}', text):
        points = np.array([float(v) for v in m[7].split(",")]).reshape(-1, 2)
        out[m[1]] = ((m[1], m[2], m[3], m[4]), points, float(m[5]), float(m[6]), fill(points))
    return out


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    land = Land()
    if sys.argv[1] == "fields":
        dry = land.walk & ~land.way & ~land.built
        print("land", land.land.sum() * 4, "walkable", land.walk.sum() * 4, "of it ways", (land.way & land.walk).sum() * 4, "built", (land.built & land.walk).sum() * 4, "free", dry.sum() * 4)
        for name, mask, colour in (("damp", dry & (land.damp > 0.55), (60, 120, 60)), ("shade", dry & (land.shade > 0), (30, 90, 90)), ("foot", dry & (land.foot > 0.4), (160, 80, 40)), ("built", land.built, (60, 60, 60))):
            image, _ = picture(land, None, [(mask, colour, 0.8)], 1)
            image.save(f"{sys.argv[2]}/field_{name}.png")

    if sys.argv[1] in ("plan", "write", "check", "add"):
        if sys.argv[1] == "add":
            again, sys.argv[2:] = sys.argv[2:], []
            out = plan(land, {name: one for name, one in read().items() if name not in again})
        else:
            out = read() if sys.argv[1] == "check" else plan(land)
        if sys.argv[1] in ("write", "add"):
            write(out)
        rows, words, _ = measure(land, out)
        for row in rows:
            print("{:16} {:7} {:6} {:6} sq  {:3} x {:3}  y {} to {}  {} corners".format(*row))
        print("\n".join(words))
        if len(sys.argv) > 2:
            draw(land, out, [a for a in sys.argv[2:] if a[:2] != "--"][0])


if __name__ == "__main__":
    main()
