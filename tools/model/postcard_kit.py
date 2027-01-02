"""Shared helpers for the place pictures of the star map (tools/model/postcards.py). Only pictures come out of this, no models for Studio.

Z up, the camera stands near the origin and looks along +Y. 1 unit = 1 stud. Runs with the `bpy` wheel: no Blender window needed.
"""

import math
import random

import bpy
import numpy as np
from mathutils import Matrix, Vector

A = np.array


def lin(text, k=1.0):
    """#RRGGBB as linear colour."""
    c = [int(text[i : i + 2], 16) / 255 for i in (1, 3, 5)]
    return tuple((x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4) * k for x in c) + (1.0,)


def smooth(a, b, v):
    t = np.clip((v - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


# Noise ------------------------------------------------------------------------------------------------------------------------


def _hash(i, j, seed):
    x = (i.astype(np.int64) * 374761393 + j.astype(np.int64) * 668265263 + seed * 1274126177) & 0xFFFFFFFF
    x = ((x ^ (x >> 13)) * 1274126177) & 0xFFFFFFFF
    return ((x ^ (x >> 16)) & 0xFFFFFF) / 0xFFFFFF


def noise(x, y, size, seed=0, octaves=4, ridged=False):
    """About -1..1, or 0..1 with sharp crests if `ridged`."""
    x, y = np.asarray(x, float) / size, np.asarray(y, float) / size
    total, power, out = 0.0, 1.0, 0.0
    for o in range(octaves):
        i, j = np.floor(x), np.floor(y)
        u, v = x - i, y - j
        u, v = u * u * (3 - 2 * u), v * v * (3 - 2 * v)
        a, b = _hash(i, j, seed + o), _hash(i + 1, j, seed + o)
        c, d = _hash(i, j + 1, seed + o), _hash(i + 1, j + 1, seed + o)
        n = (a + (b - a) * u) * (1 - v) + (c + (d - c) * u) * v
        out = out + ((1 - abs(n * 2 - 1)) ** 2 if ridged else n * 2 - 1) * power
        total += power
        power *= 0.5
        x, y = x * 2.03 + 11.7, y * 2.03 + 5.3
    return out / total


# Meshes -----------------------------------------------------------------------------------------------------------------------


def mesh(name, points, faces, material, flat=False, tone=None, bevel=0.0):
    data = bpy.data.meshes.new(name)
    data.from_pydata([tuple(map(float, p)) for p in points], [], [tuple(map(int, f)) for f in faces])
    data.update()
    if tone is not None:
        layer = data.attributes.new("tone", "FLOAT", "POINT")
        layer.data.foreach_set("value", np.asarray(tone, np.float32))
    ob = bpy.data.objects.new(name, data)
    bpy.context.collection.objects.link(ob)
    data.materials.append(material)
    data.polygons.foreach_set("use_smooth", [not flat] * len(data.polygons))
    if bevel:
        m = ob.modifiers.new("Bevel", "BEVEL")
        m.width, m.segments, m.limit_method, m.angle_limit = bevel, 1, "ANGLE", math.radians(35)
    return ob


class Heap:
    """Collects many closed pieces into one mesh."""

    def __init__(self):
        self.v, self.f, self.t = [], [], []

    def add(self, points, faces, tone=0.5):
        at = len(self.v)
        self.v.extend(points)
        self.f.extend([tuple(i + at for i in face) for face in faces])
        self.t.extend([tone] * len(points))

    def build(self, name, material, flat=True, bevel=0.0):
        return mesh(name, self.v, self.f, material, flat, self.t, bevel)


def ground(name, height, material, near=4.0, far=1500.0, wide=62, rows=420, cols=520, at=(0, 0)):
    """Landscape z = height(x, y) as a fan seen from `at`: fine close by, coarse far away."""
    r = near * (far / near) ** (np.linspace(0, 1, rows))
    a = np.radians(np.linspace(-wide, wide, cols))
    R, W = np.meshgrid(r, a, indexing="ij")
    x, y = at[0] + R * np.sin(W), at[1] + R * np.cos(W)
    z = height(x, y)
    i = np.arange(rows * cols).reshape(rows, cols)
    faces = np.stack([i[:-1, :-1], i[:-1, 1:], i[1:, 1:], i[1:, :-1]], -1).reshape(-1, 4)[:, ::-1]
    return mesh(name, np.stack([x, y, z], -1).reshape(-1, 3), faces, material)


def prism(foot, height, radius, sides=6, lean=(0, 0), tip=0.0, seed=0, taper=0.0, squash=0.25, sink=3.0, cut=0.0):
    """Column with uneven sides. `tip`: share of the height that runs into an off-centre point, `cut`: broken, slanted end instead."""
    rng = random.Random(seed)
    turn = rng.random() * math.tau
    angles = [turn + (k + rng.uniform(-0.28, 0.28)) / sides * math.tau for k in range(sides)]
    reach = [radius * rng.uniform(1 - squash, 1 + squash * 0.5) for _ in range(sides)]
    points, faces = [], []
    body = height * (1 - tip)
    for z, k in ((-sink, 1.0), (body, 1 - taper)):
        for a, r in zip(angles, reach):
            lift = 0.0
            if z > 0:
                lift = (rng.uniform(-0.5, 0.35) * radius if tip else cut * radius * math.cos(a - turn))
            points.append((math.cos(a) * r * k, math.sin(a) * r * k, z + lift))
    for k in range(sides):
        n = (k + 1) % sides
        faces.append((k, n, sides + n, sides + k))
    if tip:
        points.append((rng.uniform(-0.3, 0.3) * radius, rng.uniform(-0.3, 0.3) * radius, height))
        faces += [(sides + k, sides + (k + 1) % sides, 2 * sides) for k in range(sides)]
    else:
        faces.append(tuple(range(sides, 2 * sides)))
    faces.append(tuple(reversed(range(sides))))
    out = []
    for x, y, z in points:
        out.append((foot[0] + x + lean[0] * z, foot[1] + y + lean[1] * z, foot[2] + z))
    return out, faces


def block(at, size, turn=(0, 0, 0), seed=0, rough=0.16):
    """A broken stone: a box whose corners were knocked about. turn in degrees."""
    rng = random.Random(seed)
    m = Matrix.Rotation(math.radians(turn[2]), 3, "Z") @ Matrix.Rotation(math.radians(turn[1]), 3, "Y") @ Matrix.Rotation(math.radians(turn[0]), 3, "X")
    points = []
    for x in (-1, 1):
        for y in (-1, 1):
            for z in (-1, 1):
                p = Vector([s * (1 - rng.random() * rough * 2) * e / 2 for s, e in zip((x, y, z), size)])
                points.append(tuple(Vector(at) + m @ p))
    return points, [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]


def mesa(name, at, rx, ry, tall, material, seed=0, rows=90, cols=360, flare=0.35, steps=5, rough=1.0):
    """A stepped table mountain: hard beds stand out as ledges, gullies and buttresses cut the flanks, rubble slopes at the foot."""
    rng = np.random.default_rng(seed)
    a = np.linspace(0, math.tau, cols, endpoint=False)
    cx, cy = np.cos(a), np.sin(a)
    shape = 1 + 0.3 * noise(cx * 2 + 9, cy * 2, 1.0, seed, 3)
    gully = noise(cx * 7 + 30, cy * 7, 1.0, seed + 5, 2, ridged=True)
    crack = noise(cx * 26, cy * 26 + 7, 1.0, seed + 9, 2, ridged=True)
    crown = 1 + 0.16 * np.round(noise(cx * 3 + 4, cy * 3, 1.0, seed + 3, 2) * 3) / 3  # the top broke away in steps
    beds = np.sort(rng.uniform(0.1, 0.97, steps))
    drop = rng.uniform(0.02, 0.085, steps)
    points = []
    for k in range(rows):
        t = k / (rows - 1)
        slope = flare * (1 - smooth(0.0, 0.5, t)) ** 1.6
        ledge = sum(d * (1 - smooth(b - 0.008, b + 0.008, t)) for b, d in zip(beds, drop)) - drop.sum() * 0.6
        # soft beds are eaten back under the hard ones
        bite = -sum(0.03 * max(0.0, 1 - abs(t - b + 0.03) / 0.03) for b in beds)
        sway = 0.03 * noise(cx * 5, cy * 5 + t * 4, 1.0, seed + 20, 2)
        r = shape + slope + ledge + bite + sway - (gully * 0.2 * (1 - t * 0.35) + crack * 0.05 * smooth(0.2, 0.45, t)) * rough
        points.append(np.stack([at[0] + cx * r * rx, at[1] + cy * r * ry, at[2] + t * tall * (1 + (crown - 1) * t * t)], -1))
    top = points[-1]
    middle = top.mean(0)
    for s in (0.8, 0.45, 0.02):
        ring = middle + (top - middle) * s
        ring[:, 2] += tall * 0.02 * (1 - s) + noise(ring[:, 0], ring[:, 1], rx * 0.3, seed) * tall * 0.02
        points.append(ring)
    v = np.concatenate(points)
    n = len(points)
    i = np.arange(n * cols).reshape(n, cols)
    j = np.roll(i, -1, 1)
    faces = np.stack([i[:-1], j[:-1], j[1:], i[1:]], -1).reshape(-1, 4)
    return mesh(name, v, faces, material)


def tube(points, sides=8):
    """points: (x, y, z, radius)"""
    out, faces = [], []
    for k, p in enumerate(points):
        at = Vector(p[:3])
        way = (Vector(points[min(k + 1, len(points) - 1)][:3]) - Vector(points[max(k - 1, 0)][:3])).normalized()
        side = way.cross(Vector((0, 1, 0.01))).normalized()
        up = side.cross(way)
        out += [tuple(at + (side * math.cos(a) + up * math.sin(a)) * p[3]) for a in (math.tau * s / sides for s in range(sides))]
    for k in range(len(points) - 1):
        for s in range(sides):
            n = (s + 1) % sides
            faces.append((k * sides + s, k * sides + n, (k + 1) * sides + n, (k + 1) * sides + s))
    faces.append(tuple(range(sides))[::-1])
    faces.append(tuple((len(points) - 1) * sides + s for s in range(sides)))
    return out, faces


# Materials --------------------------------------------------------------------------------------------------------------------


class Paint:
    """Small builder for shader nodes: every method gives back a socket."""

    haze = None  # (colour low, start, length, strength): set once per picture, every material fades into it

    def __init__(self, name):
        self.material = bpy.data.materials.new(name)
        self.material.use_nodes = True
        self.tree = self.material.node_tree
        self.tree.nodes.clear()

    def node(self, kind, inputs=None, out=0, **values):
        n = self.tree.nodes.new("ShaderNode" + kind)
        for key, value in values.items():
            setattr(n, key, value)
        for key, value in (inputs or {}).items():
            self.plug(value, n.inputs[key])
        return n.outputs[out]

    def plug(self, value, socket):
        if isinstance(value, bpy.types.NodeSocket):
            self.tree.links.new(value, socket)
        elif value is not None:
            socket.default_value = value

    def math(self, op, a, b=None, clamp=False):
        return self.node("Math", {0: a, 1: b} if b is not None else {0: a}, operation=op, use_clamp=clamp)

    def mix(self, t, a, b, blend="MIX"):
        return self.node("Mix", {0: t, 6: a, 7: b}, out=2, data_type="RGBA", blend_type=blend)

    def step(self, low, high, value, smooth_=True):
        """0 below `low`, 1 above `high` (also the other way round)."""
        return self.node("MapRange", {0: value, 1: low, 2: high, 3: 0.0, 4: 1.0}, interpolation_type="SMOOTHSTEP" if smooth_ else "LINEAR")

    def ramp(self, t, stops, hard=False):
        n = self.tree.nodes.new("ShaderNodeValToRGB")
        ramp = n.color_ramp
        ramp.interpolation = "CONSTANT" if hard else "LINEAR"
        while len(ramp.elements) < len(stops):
            ramp.elements.new(0.5)
        for element, (place, color) in zip(ramp.elements, stops):
            element.position = place
        for element, (place, color) in zip(ramp.elements, stops):
            element.color = color
        self.plug(t, n.inputs[0])
        return n.outputs[0]

    def place(self):
        return self.node("NewGeometry", out=0)

    def xyz(self, vector=None):
        n = self.tree.nodes.new("ShaderNodeSeparateXYZ")
        self.plug(vector or self.place(), n.inputs[0])
        return n.outputs

    def stretch(self, scale, turn=(0, 0, 0), vector=None):
        return self.node("Mapping", {0: vector or self.place(), "Scale": scale, "Rotation": turn})

    def noise(self, scale, detail=4.0, vector=None, rough=0.55, twist=0.0):
        return self.node("TexNoise", {"Vector": vector or self.place(), "Scale": scale, "Detail": detail, "Roughness": rough, "Distortion": twist})

    def cells(self, scale, feature="F1", vector=None, out=0):
        return self.node("TexVoronoi", {"Vector": vector or self.place(), "Scale": scale}, out=out, feature=feature)

    def tone(self):
        return self.node("Attribute", out=2, attribute_name="tone")

    def up(self):
        """How much the real (bumped) surface looks up."""
        return self.xyz(self.node("NewGeometry", out=1))[2]

    def bump(self, height, strength=0.5, distance=1.0, below=None):
        return self.node("Bump", {"Height": height, "Strength": strength, "Distance": distance, "Normal": below})

    def done(self, color, rough=0.9, normal=None, glow=None, power=1.0, metal=0.0, clear=0.0, alpha=None, shine=0.3, haze=1.0):
        """Principled surface, glow on top, then the air between it and the eye."""
        inputs = {"Base Color": color, "Roughness": rough, "Metallic": metal, "Transmission Weight": clear, "Specular IOR Level": shine}
        if normal is not None:
            inputs["Normal"] = normal
        if glow is not None:
            inputs["Emission Color"] = glow
            inputs["Emission Strength"] = power
        if alpha is not None:
            inputs["Alpha"] = alpha
        surface = self.node("BsdfPrincipled", inputs)
        if Paint.haze and haze:
            color_, start, length, most = Paint.haze
            far = self.node("CameraData", out=2)
            amount = self.math("MULTIPLY", self.math("MAXIMUM", self.math("SUBTRACT", far, start), 0.0), -1 / length)
            amount = self.math("MULTIPLY", self.math("SUBTRACT", 1.0, self.math("EXPONENT", amount)), most * haze)
            seen = self.node("LightPath", out=0)
            air = self.node("Emission", {0: color_, 1: 1.0})
            surface = self.node("MixShader", {0: self.math("MULTIPLY", amount, seen), 1: surface, 2: air})
        self.tree.links.new(surface, self._end())
        return self.material

    def _end(self):
        return self.tree.nodes.new("ShaderNodeOutputMaterial").inputs[0]

    def light(self, color, power, alpha=None):
        """Only glows: lamps, aurora, painted sky things."""
        surface = self.node("Emission", {0: color, 1: power})
        if alpha is not None:
            surface = self.node("MixShader", {0: alpha, 1: self.node("BsdfTransparent"), 2: surface})
        self.tree.links.new(surface, self._end())
        return self.material


def plain(name, color, rough=0.8, glow=None, power=1.0, metal=0.0, haze=1.0):
    return Paint(name).done(lin(color) if isinstance(color, str) else color, rough, glow=glow, power=power, metal=metal, haze=haze)


# Sky, light, camera ------------------------------------------------------------------------------------------------------------


def sky(stops, power=1.0, clouds=None, stars=0.0, light=None, glow=None):
    """stops: (height of the view direction -0.1..1, colour). clouds: (colour, amount, seed). light: colour that lights the scene instead.
    glow: (direction, colour, sharpness), a brighter patch of sky."""
    world = bpy.data.worlds.new("Sky")
    bpy.context.scene.world = world
    world.use_nodes = True
    p = Paint.__new__(Paint)
    p.tree = world.node_tree
    p.tree.nodes.clear()
    way = p.node("TexCoord", out=0)
    x, y, z = p.xyz(way)
    color = p.ramp(z, stops)
    if glow:
        near = p.node("VectorMath", {0: way, 1: tuple(Vector(glow[0]).normalized())}, out=1, operation="DOT_PRODUCT")
        color = p.mix(p.math("POWER", p.math("MAXIMUM", near, 0.0), glow[2]), color, glow[1], "ADD")
    if stars:
        cell = p.node("TexVoronoi", {"Vector": way, "Scale": 115.0}, out=0, feature="F1")
        size = p.noise(23.0, 1.0, way)
        dot = p.step(0.16, 0.03, cell)
        keep = p.step(0.5, 0.72, size)
        color = p.mix(p.math("MULTIPLY", p.math("MULTIPLY", dot, keep), p.step(0.02, 0.25, z)), color, (stars, stars, stars * 1.08, 1), "ADD")
    if clouds:
        tint, amount, seed = clouds
        flat = p.node("CombineXYZ", {0: p.math("DIVIDE", x, p.math("ADD", z, 0.13)), 1: p.math("DIVIDE", y, p.math("ADD", z, 0.13)), 2: float(seed)})
        streak = p.noise(1.1, 7.0, p.stretch((0.45, 1.5, 1), (0, 0, 0.35), flat), 0.6, 0.6)
        cover = p.math("MULTIPLY", p.step(0.5, 0.74, streak), p.step(0.02, 0.16, z))
        color = p.mix(p.math("MULTIPLY", cover, amount), color, tint)
    shown = p.node("Background", {0: color, 1: power})
    if light:
        seen = p.node("LightPath", out=0)
        shown = p.node("MixShader", {0: seen, 1: p.node("Background", {0: light, 1: 1.0}), 2: shown})
    p.tree.links.new(shown, p.tree.nodes.new("ShaderNodeOutputWorld").inputs[0])


def sun(way, color, power, soft=1.5):
    """`way`: where the light comes from."""
    lamp = bpy.data.lights.new("Sun", "SUN")
    lamp.energy, lamp.color, lamp.angle = power, color[:3], math.radians(soft)
    ob = bpy.data.objects.new("Sun", lamp)
    ob.rotation_euler = Vector(way).to_track_quat("Z", "Y").to_euler()
    bpy.context.collection.objects.link(ob)


def lamp(at, color, power, size=1.0):
    light = bpy.data.lights.new("Lamp", "POINT")
    light.energy, light.color, light.shadow_soft_size = power, color[:3], size
    ob = bpy.data.objects.new("Lamp", light)
    ob.location = at
    ob.visible_glossy = False  # otherwise water and ice show a white ball
    bpy.context.collection.objects.link(ob)


def planet(way, far, radius, color, shade, ring=None, sun_way=(1, 0, 0), fade=0.5, tilt=(68, 18)):
    """A pale ringed world in the sky, as over Bubble Meadow."""
    at = Vector(way).normalized() * far
    p = Paint("Planet")
    normal = p.node("NewGeometry", out=1)
    lit = p.node("VectorMath", {0: normal, 1: tuple(Vector(sun_way).normalized())}, out=1, operation="DOT_PRODUCT")
    band = p.noise(3.0 / radius, 3.0, p.stretch((0.15, 0.15, 1.6), (0.3, 0.2, 0)))
    tint = p.mix(p.step(0.35, 0.65, band), color, shade)
    paint = p.light(tint, 1.0, p.math("MULTIPLY", p.step(-0.35, 0.55, lit), fade))
    bpy.ops.mesh.primitive_uv_sphere_add(segments=96, ring_count=48, radius=radius, location=at)
    ball = bpy.context.object
    ball.data.materials.append(paint)
    ball.data.polygons.foreach_set("use_smooth", [True] * len(ball.data.polygons))
    things = [ball]
    if ring:
        q = Paint("Ring")
        reach = q.node("VectorMath", {0: q.node("TexCoord", out=3)}, out=1, operation="LENGTH")
        line = q.noise(0.16 * 40 / radius * 2, 2.0, q.node("CombineXYZ", {0: reach}))
        edge = q.math("MULTIPLY", q.step(1.3 * radius, 1.45 * radius, reach), q.step(2.25 * radius, 1.95 * radius, reach))
        paint = q.light(ring, 1.0, q.math("MULTIPLY", q.math("MULTIPLY", edge, q.step(0.3, 0.6, line)), fade))
        bpy.ops.mesh.primitive_circle_add(vertices=8, radius=radius * 2.6, fill_type="NGON", location=at, rotation=(math.radians(tilt[0]), math.radians(tilt[1]), 0))
        bpy.context.object.data.materials.append(paint)
        things.append(bpy.context.object)
    for ob in things:
        ob.visible_shadow = ob.visible_diffuse = ob.visible_glossy = False


def camera(at, look, lens=30):
    eye = bpy.data.objects.new("Eye", bpy.data.cameras.new("Eye"))
    eye.data.lens, eye.data.clip_end = lens, 20000
    eye.location = at
    eye.rotation_euler = (Vector(look) - Vector(at)).to_track_quat("-Z", "Y").to_euler()
    bpy.context.collection.objects.link(eye)
    bpy.context.scene.camera = eye


def render(path, width, samples, exposure=0.0):
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    c = scene.cycles
    c.samples, c.use_denoising, c.max_bounces, c.diffuse_bounces, c.glossy_bounces = samples, True, 6, 3, 3
    c.transparent_max_bounces, c.sample_clamp_indirect, c.use_adaptive_sampling = 12, 4.0, True
    scene.view_settings.view_transform = "Standard"
    scene.view_settings.exposure = exposure
    scene.render.resolution_x, scene.render.resolution_y = width, width * 9 // 16
    scene.render.image_settings.file_format = "PNG"
    scene.render.filepath = str(path)
    bpy.ops.render.render(write_still=True)


def start():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    Paint.haze = None
