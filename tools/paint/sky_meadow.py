"""Paints the skies of Bubble Meadow (day, night, event) as six cube faces each, in plain numpy.

Every pixel is computed from the direction it shows, so the faces join without a seam. The clouds are a real layer of
density: marched through, lit from the sun of the site, flattened towards the horizon by perspective.

  python tools/paint/sky_meadow.py OUT                    all moods, 1024 x 1024 -> OUT/<mood>_<Face>.png
  python tools/paint/sky_meadow.py OUT day --size 256     a quick look
  python tools/paint/sky_meadow.py OUT --check            only measures the seams of the finished PNGs
  python tools/paint/sky_meadow.py OUT --views            only draws the view sheets of the finished PNGs

Uploading: tools/upload_paints.py sky OUT pompom_meadow.
"""

import argparse
import math
import tempfile
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

FACES = ("Front", "Left", "Back", "Right", "Up", "Down")
MOODS = ("day", "night", "event")
CACHE = Path(tempfile.gettempdir()) / "starpals_sky_noise_v2"


# Directions ------------------------------------------------------------------------------------------------------
# x, y, z as in Roblox: -z is north (Front), +x is east (face "Left"), y is up. "Down" was measured in Studio with the sky
# of space; SkyPainter.luau and the uploaded faces of the meadow still have it turned by 90 degrees (only clouds there).

def direction(face, u, v):
    """u right, v up in the image, both -1..1."""
    one = np.ones_like(u)
    x, y, z = {
        "Front": (u, v, -one), "Left": (one, v, u), "Back": (-u, v, one),
        "Right": (-one, v, -u), "Up": (v, one, -u), "Down": (-v, -one, -u),
    }[face]
    d = np.stack([x, y, z], -1)
    return d / np.linalg.norm(d, axis=-1, keepdims=True)


def project(d):
    """The inverse: face index, u, v."""
    x, y, z = d[..., 0], d[..., 1], d[..., 2]
    ax, ay, az = abs(x), abs(y), abs(z)
    face = np.where((az >= ax) & (az >= ay), np.where(z < 0, 0, 2), np.where(ax >= ay, np.where(x > 0, 1, 3), np.where(y > 0, 4, 5)))
    m = np.maximum(np.maximum(ax, ay), az)
    u = np.choose(face, [x, z, -x, -z, -z, -z]) / m
    v = np.choose(face, [y, y, y, y, x, -x]) / m
    return face, u, v


def at(azimuth, elevation):
    """Azimuth 0 = north (-z), 90 = east (+x)."""
    a, e = math.radians(azimuth), math.radians(elevation)
    return np.array([math.sin(a) * math.cos(e), math.sin(e), -math.cos(a) * math.cos(e)])


def sun_direction(clock, latitude):
    """Roblox turns the sun around z and tips it by 23.5 degrees minus GeographicLatitude."""
    hour, tip = math.radians(clock * 15), math.radians(23.5 - latitude)
    return np.array([math.sin(hour) * math.cos(tip), -math.cos(hour) * math.cos(tip), -math.sin(tip)])


SUN = sun_direction(15.9, 40)  # day and event; azimuth 251, 30 degrees high
NIGHT_LIGHT = sun_direction(15, 40)  # Sites.luau: paintedClockTime, the light that falls on the land at night

# The ringed neighbour stands over the northwestern mountains, left of the big tree when a player arrives.
GIANT, GIANT_RADIUS = at(-25, 17), math.radians(7.2)
SMALL, SMALL_RADIUS = at(-3, 31.5), math.radians(1.25)


# Colour ----------------------------------------------------------------------------------------------------------
# Everything is mixed in linear light.

def lin(r, g, b):
    c = np.array([r, g, b], np.float32) / 255
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4).astype(np.float32)


def encode(c):
    c = np.where(c > 0.6, 0.6 + 0.38 * (1 - np.exp(-np.maximum(c - 0.6, 0) / 0.38)), np.maximum(c, 0))  # soft shoulder
    return np.where(c <= 0.0031308, c * 12.92, 1.055 * np.maximum(c, 1e-9) ** (1 / 2.4) - 0.055)


def smooth(low, high, value):
    t = np.clip((value - low) / (high - low), 0, 1)
    return t * t * (3 - 2 * t)


def mix(a, b, t):
    return a + (b - a) * t


# Noise -----------------------------------------------------------------------------------------------------------

def perlin_volume(n, cells, rng):
    """Gradient noise that repeats after the volume."""
    g = rng.normal(size=(cells,) * 3 + (3,)).astype(np.float32)
    g /= np.linalg.norm(g, axis=-1, keepdims=True)
    p = np.arange(n, dtype=np.float32) * cells / n
    i, f = p.astype(int), (p % 1).astype(np.float32)
    s = f * f * f * (f * (f * 6 - 15) + 10)
    total = np.zeros((n,) * 3, np.float32)
    for a in (0, 1):
        for b in (0, 1):
            for c in (0, 1):
                near = g[np.ix_((i + a) % cells, (i + b) % cells, (i + c) % cells)]
                dot = near[..., 0] * (f - a)[:, None, None] + near[..., 1] * (f - b)[None, :, None] + near[..., 2] * (f - c)[None, None, :]
                w = [s if k else 1 - s for k in (a, b, c)]
                total += dot * w[0][:, None, None] * w[1][None, :, None] * w[2][None, None, :]
    return total


def worley_volume(n, cells, rng):
    """1 at scattered points, falling to 0 between them; repeats after the volume."""
    points = rng.random((cells,) * 3 + (3,)).astype(np.float32)
    p = np.arange(n, dtype=np.float32) * cells / n
    i, f = p.astype(int), (p % 1).astype(np.float32)
    best = np.full((n,) * 3, 9, np.float32)
    for a in (-1, 0, 1):
        for b in (-1, 0, 1):
            for c in (-1, 0, 1):
                q = points[np.ix_((i + a) % cells, (i + b) % cells, (i + c) % cells)]
                best = np.minimum(best, (q[..., 0] + a - f[:, None, None]) ** 2 + (q[..., 1] + b - f[None, :, None]) ** 2 + (q[..., 2] + c - f[None, None, :]) ** 2)
    return 1 - np.minimum(np.sqrt(best), 1)


def flatten(field):
    """Same order, but evenly spread over 0..1, so that a cover of 0.3 really covers 30 percent."""
    values = np.quantile(field[::2, ::2, ::2] if field.ndim == 3 else field, np.linspace(0, 1, 513))
    return np.interp(field, values, np.linspace(0, 1, 513)).astype(np.float32)


def make_noise():
    """Volumes for the clouds, made once and then read from the temp folder."""
    CACHE.mkdir(exist_ok=True)
    if (CACHE / "weather.npy").exists():
        return
    rng, n = np.random.default_rng(2027), 128
    perlin = sum(perlin_volume(n, c, rng) * w for c, w in ((3, 1), (6, 0.55), (12, 0.3), (24, 0.16)))
    worley = sum(worley_volume(n, c, rng) * w for c, w in ((5, 0.55), (10, 0.3), (20, 0.18), (36, 0.1)))
    np.save(CACHE / "base.npy", flatten(flatten(perlin) * 0.55 + flatten(worley) * 0.55))
    detail = sum(worley_volume(n, c, rng) * w for c, w in ((6, 0.5), (12, 0.3), (24, 0.2), (42, 0.12)))
    np.save(CACHE / "detail.npy", flatten(detail))
    # Where clouds stand at all: 1024 x 1024 points over 160 km, repeats too
    x, z = np.meshgrid(np.arange(1024) / 1024 * 21, np.arange(1024) / 1024 * 21, indexing="ij")
    weather = sum(noise2(x * 2 ** k, z * 2 ** k, 5 + k, 21 * 2 ** k) * 0.5 ** k for k in range(4))
    np.save(CACHE / "weather.npy", flatten(weather))


def noise2(x, y, seed, wrap=1 << 30):
    i, j = np.floor(x).astype(np.int64), np.floor(y).astype(np.int64)
    f, g = (x - i).astype(np.float32), (y - j).astype(np.float32)
    s, t = (v * v * v * (v * (v * 6 - 15) + 10) for v in (f, g))

    def corner(a, b):
        h = ((i + a) % wrap * 374761393 + (j + b) % wrap * 668265263 + seed * 1274126177) & 0xFFFFFFFF
        h = ((h ^ (h >> 13)) * 1274126177) & 0xFFFFFFFF
        angle = ((h ^ (h >> 16)) & 0xFFFF).astype(np.float32) * (2 * math.pi / 65536)
        return np.cos(angle) * (f - a) + np.sin(angle) * (g - b)

    return mix(mix(corner(0, 0), corner(1, 0), s), mix(corner(0, 1), corner(1, 1), s), t) * 1.5


def fbm2(x, y, seed, octaves, gain=0.5):
    total, weight = 0, 1
    for k in range(octaves):
        total = total + noise2(x * 2.03 ** k + k * 17.3, y * 2.03 ** k - k * 9.1, seed + k) * weight
        weight *= gain
    return total


def noise3(p, seed):
    """Gradient noise on directions, for the milky way and the giant; p: ... x 3."""
    i = np.floor(p).astype(np.int64)
    f = (p - i).astype(np.float32)
    s = f * f * f * (f * (f * 6 - 15) + 10)
    total = 0
    for a in (0, 1):
        for b in (0, 1):
            for c in (0, 1):
                h = ((i[..., 0] + a) * 374761393 + (i[..., 1] + b) * 668265263 + (i[..., 2] + c) * 2147483647 + seed * 1274126177) & 0xFFFFFFFF
                h = ((h ^ (h >> 13)) * 1274126177) & 0xFFFFFFFF
                h ^= h >> 16
                angle, up = (h & 0xFFFF) * (2 * math.pi / 65536), ((h >> 16) & 0xFFFF) / 32768 - 1
                flat = np.sqrt(1 - up * up)
                dot = np.cos(angle) * flat * (f[..., 0] - a) + np.sin(angle) * flat * (f[..., 1] - b) + up * (f[..., 2] - c)
                total = total + dot * (s[..., 0] if a else 1 - s[..., 0]) * (s[..., 1] if b else 1 - s[..., 1]) * (s[..., 2] if c else 1 - s[..., 2])
    return (total * 1.6).astype(np.float32)


def fbm3(p, seed, octaves, gain=0.5):
    return sum(noise3(p * 2.03 ** k + k * 11.7, seed + k) * gain ** k for k in range(octaves))


class Volume:
    def __init__(self, name):
        data = np.load(CACHE / f"{name}.npy")
        self.n, self.flat, self.dims = data.shape[0], data.ravel(), data.ndim

    def __call__(self, *axes):
        """Coordinates in cells; repeats."""
        n, index, parts = self.n, 0, []
        for a in axes:
            i = np.floor(a)
            parts.append((i.astype(np.int64) % n, (a - i).astype(np.float32)))
        def read(corner):
            index = 0
            for (i, _), c in zip(parts, corner):
                index = index * n + ((i + 1) % n if c else i)
            return self.flat.take(index)
        if self.dims == 2:
            (_, f), (_, g) = parts
            return mix(mix(read((0, 0)), read((1, 0)), f), mix(read((0, 1)), read((1, 1)), f), g)
        (_, f), (_, g), (_, h) = parts
        low = mix(mix(read((0, 0, 0)), read((1, 0, 0)), f), mix(read((0, 1, 0)), read((1, 1, 0)), f), g)
        high = mix(mix(read((0, 0, 1)), read((1, 0, 1)), f), mix(read((0, 1, 1)), read((1, 1, 1)), f), g)
        return mix(low, high, h)


# Recipes ---------------------------------------------------------------------------------------------------------
# air: how much blue each colour gathers per air mass; glow: what it gathers towards; haze: the bright veil at the horizon.
# Heights and lengths of the clouds in km.

MOOD = {
    "day": dict(
        light=SUN, glow=np.array([0.66, 0.78, 0.82]), air=np.array([0.024, 0.262, 0.56]),
        haze=lin(229, 232, 228), haze_sun=lin(255, 237, 212), veil=0.072, below=lin(214, 223, 227), sea=lin(191, 209, 220),
        aureole=lin(255, 238, 210) * 0.75,
        giant=1.0, giant_dark=0.0, stars=0.0,
        cirrus=0.34, cirrus_color=lin(253, 250, 242), sheet=0.0,
        base=2.4, thick=1.3, cover=0.345, density=34, curl=0.62, clear_giant=0.25, sun=lin(255, 240, 216) * 2.7, top=lin(160, 204, 222) * 0.80, bottom=lin(164, 192, 211) * 0.84, clear_sun=1, far=21,
    ),
    "night": dict(
        light=NIGHT_LIGHT, glow=np.array([0.030, 0.100, 0.200]), air=np.array([0.09, 0.14, 0.24]),
        haze=lin(70, 110, 146), haze_sun=lin(80, 120, 152), veil=0.085, below=lin(66, 98, 130), sea=lin(58, 86, 118),
        aureole=lin(0, 0, 0),
        giant=np.array([0.50, 0.54, 0.52]), giant_dark=0.004, stars=1.0,
        cirrus=0.06, cirrus_color=lin(96, 124, 156), sheet=0.0,
        base=2.7, thick=0.7, cover=0.21, density=9, curl=0.62, clear_giant=0.3, sun=lin(150, 184, 220) * 0.30, top=lin(56, 88, 128) * 0.6, bottom=lin(40, 66, 100) * 0.50, clear_sun=0, far=20,
    ),
    "event": dict(
        light=SUN, glow=np.array([0.62, 0.72, 0.78]), air=np.array([0.10, 0.30, 0.52]),
        haze=lin(206, 216, 222), haze_sun=lin(224, 228, 225), veil=0.10, below=lin(188, 200, 209), sea=lin(174, 188, 199),
        aureole=lin(238, 238, 232) * 0.5,
        giant=0.35, giant_dark=0.0, stars=0.0,
        cirrus=0.25, cirrus_color=lin(236, 241, 242), sheet=0.80,
        base=3.1, thick=0.85, cover=0.86, density=13, curl=0.52, clear_giant=0.0, sun=lin(236, 239, 238) * 1.7, top=lin(184, 201, 214) * 0.66, bottom=lin(124, 144, 163) * 0.70, clear_sun=0.12, far=24,
    ),
}


# Sky, moons, stars -----------------------------------------------------------------------------------------------

def air_mass(y):
    """Kasten and Young: 1 straight up, 38 at the horizon."""
    e = np.degrees(np.arcsin(np.clip(y, 0, 1)))
    return 1 / (np.sin(np.radians(e)) + 0.50572 * (e + 6.07995) ** -1.6364)


def phase(cosine, g):
    return (1 - g * g) / (1 + g * g - 2 * g * cosine) ** 1.5 / 4 / math.pi


def open_sky(m, d, thicker=0):
    """The air without clouds. Thicker: the milky air in front of far clouds."""
    y = d[..., 1]
    mass = air_mass(y)[..., None]
    toward = d @ m["light"]
    flat = (d[..., 0] * m["light"][0] + d[..., 2] * m["light"][2]) / np.maximum(np.hypot(d[..., 0], d[..., 2]), 1e-4) / math.hypot(m["light"][0], m["light"][2])
    blue = m["glow"] * (1 - np.exp(-m["air"] * mass ** 0.9)) * (0.90 + 0.16 * toward ** 2)[..., None]
    warm = smooth(-0.3, 1, flat)[..., None]
    veil = 1 - np.exp(-m["veil"] * np.maximum(mass - 1 + thicker, 0) ** 0.95)
    color = mix(blue, mix(m["haze"], m["haze_sun"], warm), veil * (0.88 + 0.12 * warm))
    ring = phase(toward, 0.86) * 0.10 + phase(toward, 0.55) * 0.24  # stray light around the sun
    color = color + m["aureole"] * ring[..., None]
    # under the horizon: soft into the colour of the cloud sea
    low = mix(m["below"], m["sea"], smooth(-0.08, -0.6, y)[..., None])
    return mix(low, color, smooth(-0.20, 0.0, y)[..., None]).astype(np.float32)


def frame(center):
    right = np.cross(center, [0, 1, 0])
    right /= np.linalg.norm(right)
    return right, np.cross(right, center)


def body_light(center, light):
    """Light as the moon sees it: right, up, towards us. Turned a little to our side, or too little of it would be lit."""
    right, up = frame(center)
    l = np.array([light @ right, light @ up, -(light @ center)])
    l[2] = max(l[2], 0.12)
    return l / np.linalg.norm(l)


RING_IN, RING_OUT = 1.36, 2.28


def ring_cover(rho):
    """Bands of dust and two gaps."""
    k = (rho - RING_IN) / (RING_OUT - RING_IN)
    bands = 0.62 + 0.30 * np.sin(k * 23 + 1.2) * np.sin(k * 9.1) + 0.16 * np.sin(k * 61 + 0.4)
    body = smooth(0, 0.16, k) * (1 - smooth(0.965, 1.0, k)) * (0.45 + 0.55 * smooth(0.1, 0.4, k))
    gaps = (1 - 0.93 * np.exp(-(((k - 0.66) / 0.028) ** 2))) * (1 - 0.5 * np.exp(-(((k - 0.33) / 0.016) ** 2)))
    return np.clip(body * bands * gaps, 0, 1)


def giant(d, pixel, light):
    """Light and cover of the ringed planet."""
    color, cover = np.zeros(d.shape, np.float32), np.zeros(d.shape[:-1], np.float32)
    near = d @ GIANT > math.cos(GIANT_RADIUS * 2.6)
    if not near.any():
        return color, cover
    right, up = frame(GIANT)
    p = d[near]
    scale = 1 / math.tan(GIANT_RADIUS) / (p @ GIANT)
    x0, y0 = (p @ right) * scale, (p @ up) * scale
    l = body_light(GIANT, light)
    roll, open_ = math.radians(24), math.radians(13)
    axis = np.array([-math.sin(roll) * math.cos(open_), math.cos(roll) * math.cos(open_), math.sin(open_)])
    got, hidden = np.zeros((len(p), 3), np.float32), np.zeros(len(p), np.float32)
    steps, blur = 5, pixel / GIANT_RADIUS
    for a in range(steps):
        for b in range(steps):
            x, y = x0 + ((a + 0.5) / steps - 0.5) * blur, y0 + ((b + 0.5) / steps - 0.5) * blur
            r2 = x * x + y * y
            disk = r2 < 1
            z = np.sqrt(np.maximum(1 - r2, 0))
            n = np.stack([x, y, z], -1)
            lit = n @ l
            latitude = n @ axis
            # cloud bands, bent by slow whirls
            whirl = fbm3(np.stack([x * 1.5, y * 1.5, z * 1.5], -1) + 3.1, 41, 2) if a == b == 0 else whirl
            band = np.sin(latitude * 11 + whirl * 1.1) * 0.5 + np.sin(latitude * 23 + 1.7 + whirl * 1.8) * 0.3 + np.sin(latitude * 41 + whirl * 2) * 0.12
            tone = mix(np.array([0.60, 0.49, 0.37]), np.array([0.93, 0.87, 0.76]), (0.55 + 0.5 * band)[:, None].clip(0, 1))
            tone = mix(tone, np.array([0.55, 0.60, 0.62]), smooth(0.6, 1, abs(latitude))[:, None] * 0.6)
            # shadow of the ring on the planet
            way = -(n @ axis) / (l @ axis)
            foot = n + way[:, None] * l
            shade = np.where(way > 0, 1 - 0.75 * ring_cover(np.linalg.norm(foot, axis=-1)), 1)
            glow = smooth(-0.10, 0.40, lit) * (0.16 + 0.90 * np.maximum(lit, 0)) * shade * (0.45 + 0.55 * z ** 0.6)
            sphere = tone * glow[:, None]
            # the ring itself, with the shadow of the planet
            depth = -(axis[0] * x + axis[1] * y) / axis[2]
            rho = np.sqrt(r2 + depth * depth)
            ring = ring_cover(rho) * (~disk | (depth > 0))
            q = np.stack([x, y, depth], -1)
            along = q @ l
            off = np.sqrt(np.maximum((q * q).sum(-1) - along ** 2, 0))
            dark = np.where(along < 0, smooth(0.96, 1.03, off), 1)
            k = ((rho - RING_IN) / (RING_OUT - RING_IN)).clip(0, 1)[:, None]
            dust = mix(np.array([0.62, 0.55, 0.46]), np.array([0.84, 0.80, 0.73]), k) * (0.66 * dark)[:, None]
            got += mix(sphere * disk[:, None], dust, ring[:, None])
            hidden += np.maximum(disk, ring)
    color[near], cover[near] = got / steps ** 2, hidden / steps ** 2
    return color, cover


def small_moon(d, pixel, light):
    color, cover = np.zeros(d.shape, np.float32), np.zeros(d.shape[:-1], np.float32)
    near = d @ SMALL > math.cos(SMALL_RADIUS * 1.5)
    if not near.any():
        return color, cover
    right, up = frame(SMALL)
    p = d[near]
    x, y = (p @ right) / math.sin(SMALL_RADIUS), (p @ up) / math.sin(SMALL_RADIUS)
    r = np.hypot(x, y)
    edge = 1 - smooth(1 - pixel / SMALL_RADIUS, 1 + pixel / SMALL_RADIUS * 0.5, r)
    n = np.stack([x, y, np.sqrt(np.maximum(1 - r * r, 0))], -1)
    spots = fbm3(n * 1.9 + 8, 77, 4, 0.6)
    tone = mix(np.array([0.50, 0.48, 0.46]), np.array([0.86, 0.83, 0.78]), smooth(-0.35, 0.3, spots)[:, None])
    lit = n @ body_light(SMALL, light) + spots * 0.05
    color[near], cover[near] = tone * (smooth(-0.04, 0.5, lit) * edge)[:, None], edge
    return color, cover


GALAXY = np.array([0.60, 0.42, 0.68]) / np.linalg.norm([0.60, 0.42, 0.68])  # normal of the milky way
GALAXY_HEART = np.cross(GALAXY, at(150, 0))
GALAXY_HEART /= np.linalg.norm(GALAXY_HEART)
if GALAXY_HEART[1] < 0:
    GALAXY_HEART = -GALAXY_HEART


def milky_way(d):
    """Glow of stars too small to see, split by lanes of dust."""
    across = d @ GALAXY + fbm3(d * 1.6, 11, 2) * 0.05
    heart = np.maximum(d @ GALAXY_HEART, 0)
    wide = 0.10 + 0.07 * heart ** 3
    clumps = fbm3(d * 5.5, 21, 5, 0.58)
    band = np.exp(-((across / wide) ** 2)) * (0.45 + 0.75 * heart ** 2)
    fine = np.exp(-((across / (wide * 2.6)) ** 2)) * 0.22
    lane = np.exp(-(((across + 0.012 + fbm3(d * 3.1, 31, 3) * 0.06) / (0.030 + 0.018 * heart)) ** 2))
    dust = np.clip(lane * (0.75 + 1.0 * fbm3(d * 7.5, 33, 4, 0.6)) + 0.35 * smooth(0.05, 0.5, fbm3(d * 4.2, 37, 4)), 0, 0.9)
    glow = (band * np.clip(0.75 + 0.9 * clumps, 0.12, 2) + fine) * (1 - dust)
    tint = mix(np.array([0.70, 0.86, 1.0]), np.array([1.0, 0.95, 0.87]), (heart ** 4 * np.exp(-((across / 0.1) ** 2)))[..., None] * 0.8)
    return glow[..., None] * tint * 0.085


def make_stars():
    """Directions, brightness and colours. Each step fainter has more stars, as in a real sky."""
    rng = np.random.default_rng(4711)
    p = rng.normal(size=(60000, 3))
    p /= np.linalg.norm(p, axis=1, keepdims=True)
    keep = rng.random(len(p)) < 0.26 + 0.74 * np.exp(-((p @ GALAXY / 0.20) ** 2))
    p = p[keep & (p[:, 1] > -0.02)]
    bright = 0.022 * rng.random(len(p)) ** (-1 / 1.25)  # power law
    bright = np.minimum(bright, 1.5)
    warmth = rng.random(len(p))[:, None]
    color = np.where(warmth < 0.55, mix(np.array([0.72, 0.84, 1.0]), np.array([1, 1, 1]), warmth / 0.55), mix(np.array([1, 1, 1]), np.array([1.0, 0.78, 0.55]), ((warmth - 0.55) / 0.45) ** 2))
    return p, bright, color


def star_light(face, size, rows, d):
    """Adds up small round spots, measured as angles, so a star on an edge fits together."""
    light = np.zeros(d.shape, np.float32)
    stars, bright, color = make_stars()
    which = {"Front": -stars[:, 2], "Left": stars[:, 0], "Back": stars[:, 2], "Right": -stars[:, 0], "Up": stars[:, 1], "Down": -stars[:, 1]}[face]
    x, y, z = stars.T
    ok = which > 0.3
    u = {"Front": x, "Left": z, "Back": -x, "Right": -z, "Up": -z, "Down": -z}[face][ok] / which[ok]
    v = {"Front": y, "Left": y, "Back": y, "Right": y, "Up": x, "Down": -x}[face][ok] / which[ok]
    sharp = 0.55 * 2 / 1024 * 0.78  # the same angle at every image size
    for s, b, c, px, py, grow in zip(stars[ok], bright[ok], color[ok], (u + 1) / 2 * size, (1 - v) / 2 * size, 1 + u * u + v * v):
        core = sharp * (1 + 0.55 * min(b, 1))
        reach = math.ceil((core * 3.2 + (0.006 if b > 0.5 else 0)) * size / 2 * grow) + 1
        r0, r1 = max(rows[0], int(py) - reach), min(rows[1], int(py) + reach + 1)
        c0, c1 = max(0, int(px) - reach), min(size, int(px) + reach + 1)
        if r0 >= r1 or c0 >= c1:
            continue
        away = ((d[r0 - rows[0]:r1 - rows[0], c0:c1] - s) ** 2).sum(-1)
        spot = np.exp(-away / (2 * core * core)) * b
        if b > 0.5:
            spot = spot + 0.035 * b * np.exp(-np.sqrt(away) / 0.0016)
        light[r0 - rows[0]:r1 - rows[0], c0:c1] += spot[..., None] * c
    return light


# Clouds ----------------------------------------------------------------------------------------------------------

EARTH = 1800.0  # km; small enough that the layer sinks to the horizon
BASE_TILE, WEATHER_TILE = 7.4, 160.0


def shell(y, height):
    """Way to the layer at this height, seen from the ground of a round world."""
    return np.sqrt((EARTH * y) ** 2 + 2 * EARTH * height + height * height) - EARTH * y


class Clouds:
    def __init__(self, mood):
        self.m = MOOD[mood]
        self.shift = {"day": (151, 17), "night": (51, 133), "event": (133, 82)}[mood]
        self.base, self.detail, self.weather = Volume("base"), Volume("detail"), Volume("weather")

    def cover(self, x, z, high):
        """How much of the sky is meant to be covered here."""
        m = self.m
        w = self.weather((x + self.shift[0]) * 1024 / WEATHER_TILE, (z + self.shift[1]) * 1024 / WEATHER_TILE)
        cover = np.clip(m["cover"] + (w - 0.5) * (0.62 if m["cover"] < 0.7 else 0.42), 0, 1)
        # room for the sun Roblox draws, and a better view of the giant
        away = np.sqrt(x * x + z * z + high * high)
        for at_, width, much in ((SUN, 0.030, 0.55 * m["clear_sun"]), (GIANT, 0.06, m["clear_giant"]), (SMALL, 0.008, m["clear_giant"])):
            c = (x * at_[0] + high * at_[1] + z * at_[2]) / away
            cover = cover - much * np.exp(-(1 - c) / width)
        return cover

    def density(self, x, high, z, cover, fine, far):
        """fine: 2 all curls, 1 only the big ones, 0 none."""
        m = self.m
        h = (high - m["base"]) / m["thick"]
        tall = np.clip(0.45 + cover * 0.9, 0.45, 1)  # thin cover stays flat
        shape = smooth(0, 0.07, h) * (1 - smooth(0.3, 1, h / tall))
        k = self.base.n / BASE_TILE
        raw = self.base((x + self.shift[0] * 1.37 + 0.35 * h) * k, high * 1.25 * k, (z + self.shift[1] * 1.37) * k) * (0.35 + 0.65 * shape) + 0.35 * (shape - 1)
        body = (raw - (1 - cover)) / np.maximum(cover, 0.05) - 0.3 * (1 - smooth(0.2, 0.55, cover))  # no lone balls
        body = np.where((h > 0) & (h < 1), body, 0)
        if fine:
            on = np.flatnonzero(body > 0)
            if len(on):
                x, y, z, h, rest = x[on], high[on], z[on], h[on], body[on]
                k = self.detail.n / 2.3
                curl = self.detail(x * k, y * k, z * k)
                if fine == 2:
                    k = self.detail.n / 0.61
                    curl = curl * 0.6 + 0.4 * mix(0.5, self.detail(z * k, x * k, y * k), np.exp(-far[on] / 14))
                curl = mix(curl, 1 - curl, np.clip(h * 5, 0, 1))  # wisps below, billows above
                bite = curl * (m["curl"] + 0.34 * (1 - smooth(0.12, 0.5, cover[on])))  # small clouds are torn, not round
                body[on] = (rest - bite) / (1 - bite)
        return np.clip(body, 0, 1) * (0.12 + 0.88 * smooth(0.08, 0.42, cover))  # lone scraps stay thin

    def march(self, d, rng, steps):
        """Light towards us (with the air in front of it) and how much of the sky behind stays visible."""
        m, l = self.m, self.m["light"]
        y = np.maximum(d[:, 1], 0)
        near, far = shell(y, m["base"]), shell(y, m["base"] + m["thick"])
        sky = open_sky(m, d, 11)
        got, clear = np.zeros(d.shape, np.float32), np.ones(len(d), np.float32)
        toward = d @ l
        # three rounds of scattering: each weaker, wider and deeper than the one before
        rounds = [(0.62 ** k, 0.42 ** k, 0.75 * phase(toward, 0.50 * 0.6 ** k) + 0.25 * phase(toward, -0.25 * 0.6 ** k)) for k in range(4)]
        width = (far - near) / steps
        start = rng.random(len(d)).astype(np.float32)
        for step in range(steps):
            alive = np.flatnonzero(clear > 0.012)
            if not len(alive):
                break
            way = near[alive] + (step + start[alive]) * width[alive]
            x, z = d[alive, 0] * way, d[alive, 2] * way
            up = d[alive, 1] * way
            high = up + (x * x + z * z) / (2 * EARTH)
            cover = self.cover(x, z, up)
            thick = self.density(x, high, z, cover, 2, way)
            on = np.flatnonzero(thick > 0.004)
            if not len(on):
                continue
            alive, way, x, z, high, cover, thick = alive[on], way[on], x[on], z[on], high[on], cover[on], thick[on]
            # shadow: how much cloud lies between here and the sun
            behind, last = np.zeros(len(on), np.float32), 0.0
            for step_, reach in enumerate((0.035, 0.09, 0.2, 0.42, 0.85, 1.6)):
                mid = (last + reach) / 2
                behind += self.density(x + l[0] * mid, high + l[1] * mid, z + l[2] * mid, cover, (2, 2, 1, 1, 0, 0)[step_], way) * (reach - last)
                last = reach
            behind *= m["density"]
            light = sum(a * np.exp(-b * behind) * p[alive] for a, b, p in rounds) * 4 * math.pi * 0.36
            light *= 1 - 0.45 * np.exp(-thick * 7)  # thin edges scatter less back
            h = np.clip((high - m["base"]) / m["thick"], 0, 1)[:, None]
            color = m["sun"] * light[:, None] + mix(m["bottom"], m["top"], h ** 0.6) * (0.55 + 0.45 * np.exp(-behind * 0.12))[:, None]
            air = np.exp(-way / m["far"])[:, None]
            color = color * air + sky[alive] * (1 - air)
            stop = 1 - np.exp(-thick * m["density"] * width[alive])
            got[alive] += color * (clear[alive] * stop)[:, None]
            clear[alive] *= 1 - stop
        fade = smooth(0.0, 0.035, d[:, 1])  # the last degree belongs to the haze
        return got * fade[:, None], 1 - (1 - clear) * fade


def cirrus(m, d):
    """High ice clouds: fine fibres, drawn out by the wind and hardly bent."""
    y = np.maximum(d[..., 1], 0.01)
    way = shell(y, 9.0)
    x, z = d[..., 0] * way, d[..., 2] * way
    a = math.radians(28)
    along, across = x * math.cos(a) + z * math.sin(a), -x * math.sin(a) + z * math.cos(a)
    across2 = across + fbm2(along / 30, across / 34, 60, 2) * 4.5 + fbm2(along / 7, across / 5, 65, 3) * 0.55
    fibre = fbm2(along / 11, across2 / 1.15, 80, 5, 0.62)
    soft = fbm2(along / 6, across2 / 3.2, 85, 4, 0.55)
    patch = smooth(0.0, 0.75, fbm2(along / 17 + 4.2, across2 / 9, 90, 4) + 0.05)
    cover = patch * np.clip(0.45 + 0.55 * fibre + 0.45 * soft, 0, 1) ** 1.3 * m["cirrus"] * 1.5
    cover = cover * np.exp(-way / 80) * smooth(0.02, 0.2, d[..., 1])
    if m["sheet"]:  # a milky layer over everything, a little uneven
        cover = 1 - (1 - cover.clip(0, 1)) * (1 - m["sheet"] * (0.9 + 0.35 * fbm2(x / 16, z / 16, 95, 4)).clip(0.4, 1.15) * smooth(0, 0.1, d[..., 1]))
    toward = d @ m["light"]
    return m["cirrus_color"] * (0.86 + 0.5 * phase(toward, 0.6))[..., None], cover.clip(0, 1)[..., None]


# One strip of one face -------------------------------------------------------------------------------------------

def paint_strip(job):
    mood, face, size, r0, r1, steps = job
    m = MOOD[mood]
    rng = np.random.default_rng([MOODS.index(mood), FACES.index(face), r0])
    g = (np.arange(size) + 0.5) / size * 2 - 1
    u, v = np.meshgrid(g, -g[r0:r1])
    d = direction(face, u, v)
    color = open_sky(m, d)
    pixel = 2 / size
    veil = np.exp(-0.055 * air_mass(d[..., 1]))[..., None]  # air in front of everything far away
    if d[..., 1].max() > 0:
        # By day the air is in front of the moons, so their light is added and their dark side stays sky.
        evening = at(247, -22) if mood == "night" else m["light"]
        for body in (giant, small_moon):
            light, cover = body(d, pixel, evening)
            if m["stars"]:
                color = color * (1 - 0.06 * cover[..., None])
                blocked = 1 - cover if body is giant else blocked * (1 - cover)
            color = color + (light * m["giant"] * 0.52 + m["giant_dark"] * cover[..., None]) * veil
        if m["stars"]:
            color = color + (star_light(face, size, (r0, r1), d) + milky_way(d)) * blocked[..., None] * veil ** 2.2
        tone, cover = cirrus(m, d)
        color = mix(color, tone, cover)
        flat = d.reshape(-1, 3)
        up = np.flatnonzero(flat[:, 1] > 0)
        light, clear = Clouds(mood).march(flat[up].astype(np.float32), rng, steps)
        out = color.reshape(-1, 3)
        out[up] = out[up] * clear[:, None] + light
        color = out.reshape(d.shape)
    assert np.isfinite(color).all(), (mood, face, r0)
    value = encode(color) * 255 + rng.random(d.shape) + rng.random(d.shape) - 1  # two dice against colour steps
    return r0, np.clip(np.round(value), 0, 255).astype(np.uint8)


def paint(out, moods, size, steps, workers):
    make_noise()
    with ProcessPoolExecutor(workers) as pool:
        for mood in moods:
            began = time.time()
            high = max(8, size // 16)
            jobs = [(mood, face, size, r, min(r + high, size), steps) for face in FACES for r in range(0, size, high)]
            images = {face: np.zeros((size, size, 3), np.uint8) for face in FACES}
            for job, (r0, strip) in zip(jobs, pool.map(paint_strip, jobs)):
                images[job[1]][r0:r0 + len(strip)] = strip
            for face, image in images.items():
                Image.fromarray(image).save(out / f"{mood}_{face}.png")
            print(f"{mood}: {time.time() - began:.0f} s", flush=True)


# Checks ----------------------------------------------------------------------------------------------------------

def load(out, mood):
    return np.stack([np.asarray(Image.open(out / f"{mood}_{face}.png").convert("RGB")) for face in FACES])


def check(out, mood):
    """Steps over each of the 12 edges against the steps between ordinary neighbours right beside the edge."""
    faces = load(out, mood).astype(float)
    n = faces.shape[1]
    g = (np.arange(n) + 0.5) / n * 2 - 1
    one = np.ones(n)
    seen, bad = set(), 0
    print(f"{mood}: edge, mean step over the edge, mean step beside it, shift of the mean colour over and beside it (of 255)")
    for index, face in enumerate(FACES):
        for side, (u, v) in {"top": (g, one), "bottom": (g, -one), "left": (-one, g), "right": (one, g)}.items():
            def strip(back):
                k = 1 - (2 * back + 1) / n
                a, b = (u, v * k) if side in ("top", "bottom") else (u * k, v)
                return faces[index, np.clip(((1 - b) / 2 * n).astype(int), 0, n - 1), np.clip(((a + 1) / 2 * n).astype(int), 0, n - 1)]
            k = 1 + 1 / n
            a, b = (u, v * k) if side in ("top", "bottom") else (u * k, v)
            other, uu, vv = project(direction(face, a, b))
            other = int(np.median(other))
            pair = tuple(sorted((index, other)))
            if pair in seen:
                continue
            seen.add(pair)
            row, column = np.clip(((1 - vv) / 2 * n).astype(int), 0, n - 1), np.clip(((uu + 1) / 2 * n).astype(int), 0, n - 1)
            assert min(np.ptp(row), np.ptp(column)) == 0, "the other side is not an edge"
            mine, beside, theirs = strip(0), strip(1), faces[other, row, column]
            usual = abs((mine - beside).mean(0)).max()
            over, inside = abs(mine - theirs).mean(), abs(mine - beside).mean()
            shift = abs((mine - theirs).mean(0)).max()
            fine = over < inside * 1.25 + 0.5 and shift < usual * 1.25 + 0.5
            bad += not fine
            print(f"  {face:5} {side:6} - {FACES[other]:5} {over:6.2f} {inside:6.2f} {shift:6.3f} {usual:6.3f}  {'ok' if fine else 'BAD'}")
    print(f"  {len(seen)} edges, {bad} bad")
    return len(seen) == 12 and not bad


def view(faces, azimuth, elevation, wide=960, high=640, fov=70):
    """What a camera sees (fov is vertical, as in Roblox)."""
    n = faces.shape[1]
    c = at(azimuth, elevation)
    right, up = frame(c)
    t = math.tan(math.radians(fov / 2))
    x, y = np.meshgrid(((np.arange(wide) + 0.5) / wide * 2 - 1) * t * wide / high, -((np.arange(high) + 0.5) / high * 2 - 1) * t)
    d = c + x[..., None] * right + y[..., None] * up
    face, u, v = project(d)
    px, py = np.clip((u + 1) / 2 * n - 0.5, 0, n - 1.001), np.clip((1 - v) / 2 * n - 0.5, 0, n - 1.001)
    i, j = px.astype(int), py.astype(int)
    f, g = (px - i)[..., None], (py - j)[..., None]
    read = lambda a, b: faces[face, a, b].astype(float)
    return np.round(mix(mix(read(j, i), read(j, i + 1), f), mix(read(j + 1, i), read(j + 1, i + 1), f), g)).astype(np.uint8)


def views(out, mood):
    faces = load(out, mood)
    sheet = Image.new("RGB", (1930, 1930))
    shots = (("arrival", 12, 12), ("east", 90, 12), ("south", 180, 12), ("west, towards the sun", 251, 18), ("northwest", -40, 16), ("up", 60, 62))
    for k, (name, azimuth, elevation) in enumerate(shots):
        picture = Image.fromarray(view(faces, azimuth, elevation))
        ImageDraw.Draw(picture).text((8, 6), f"{mood}: {name} (azimuth {azimuth}, {elevation} up)", fill=(255, 60, 30))
        picture.save(out / f"view_{mood}_{k + 1}.png")
        sheet.paste(picture, (k % 2 * 970, k // 2 * 645))
    sheet.save(out / f"views_{mood}.jpg", quality=92)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("out", type=Path)
    parser.add_argument("moods", nargs="*", default=[])
    parser.add_argument("--size", type=int, default=1024)
    parser.add_argument("--steps", type=int, default=128)
    parser.add_argument("--workers", type=int, default=12)
    parser.add_argument("--check", action="store_true")
    parser.add_argument("--views", action="store_true")
    o = parser.parse_args()
    moods = o.moods or list(MOODS)
    assert all(mood in MOODS for mood in moods), moods
    o.out.mkdir(parents=True, exist_ok=True)
    everything = not (o.check or o.views)
    if everything:
        print("sun", SUN.round(3), "azimuth %.1f, elevation %.1f" % (math.degrees(math.atan2(SUN[0], -SUN[2])) % 360, math.degrees(math.asin(SUN[1]))))
        paint(o.out, moods, o.size, o.steps, o.workers)
    good = True
    for mood in moods:
        if everything or o.views:
            views(o.out, mood)
        if everything or o.check:
            good = check(o.out, mood) and good
    raise SystemExit(0 if good else 1)


if __name__ == "__main__":
    main()
