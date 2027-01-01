"""Ink: draws concept art as SVG from a rough description of an animal.

An animal is described once as soft shapes, blades, plates and skins. This module looks at it from any side,
finds light, shade, cast shadow and contour lines, and traces them as flat vector shapes, like an inked drawing.
Axes: x sideways, y up, z forward (the animal looks along +z). 1 unit = 1 stud, the ground is y = 0.
"""
import math
import cv2
import numpy as np
from numba import njit
from skimage import measure

V = lambda *a: np.array(a, float)


def unit(v):
    v = np.asarray(v, float)
    return v / (np.linalg.norm(v, axis=-1, keepdims=True) + 1e-12)


def lerp(a, b, t):
    return a + (b - a) * t


def smooth(a, b, x):
    t = np.clip((x - a) / (b - a + 1e-12), 0, 1)
    return t * t * (3 - 2 * t)


def mirror(p):
    p = np.array(p, float)
    p[..., 0] *= -1
    return p


def rot(axis, deg):
    a = math.radians(deg)
    x, y, z = unit(axis)
    c, s, C = math.cos(a), math.sin(a), 1 - math.cos(a)
    return np.array([[c + x * x * C, x * y * C - z * s, x * z * C + y * s],
                     [y * x * C + z * s, c + y * y * C, y * z * C - x * s],
                     [z * x * C - y * s, z * y * C + x * s, c + z * z * C]])


# Noise ---------------------------------------------------------------------
@njit(cache=True)
def _h(i, j, k):
    n = (i * 374761393 + j * 668265263 + k * 2147483647) & 0xFFFFFFFF
    n = ((n ^ (n >> 13)) * 1274126177) & 0xFFFFFFFF
    return ((n ^ (n >> 16)) & 0xFFFF) / 65535.0


@njit(cache=True)
def _noise(p):
    out = np.empty(len(p))
    for q in range(len(p)):
        x, y, z = p[q]
        i, j, k = int(np.floor(x)), int(np.floor(y)), int(np.floor(z))
        u, v, w = x - i, y - j, z - k
        u, v, w = u * u * (3 - 2 * u), v * v * (3 - 2 * v), w * w * (3 - 2 * w)
        s = 0.0
        for a in range(2):
            for b in range(2):
                for c in range(2):
                    s += _h(i + a, j + b, k + c) * (u if a else 1 - u) * (v if b else 1 - v) * (w if c else 1 - w)
        out[q] = s
    return out


def noise(p, scale=1.0, seed=0):
    """Soft noise 0..1. scale may be a 3-vector to stretch it."""
    p = np.asarray(p, float).reshape(-1, 3) * np.asarray(scale, float) + seed * 17.31 + 400
    return _noise(p)


@njit(cache=True)
def _cells(p):
    """Distance to the nearest and second nearest cell point, and the cell's own number."""
    n = len(p)
    f1, f2, idn = np.empty(n), np.empty(n), np.empty(n)
    for q in range(n):
        x, y, z = p[q]
        i, j, k = int(np.floor(x)), int(np.floor(y)), int(np.floor(z))
        a1, a2, best = 9.0, 9.0, 0.0
        for a in range(-1, 2):
            for b in range(-1, 2):
                for c in range(-1, 2):
                    I, J, K = i + a, j + b, k + c
                    dx = I + 0.1 + 0.8 * _h(I, J, K) - x
                    dy = J + 0.1 + 0.8 * _h(J + 91, K, I) - y
                    dz = K + 0.1 + 0.8 * _h(K + 37, I, J) - z
                    d = (dx * dx + dy * dy + dz * dz) ** 0.5
                    if d < a1:
                        a2, a1, best = a1, d, _h(I + 7, J + 3, K + 5)
                    elif d < a2:
                        a2 = d
        f1[q], f2[q], idn[q] = a1, a2, best
    return f1, f2, idn


def cells(p, scale=1.0, seed=0):
    return _cells(np.asarray(p, float).reshape(-1, 3) * np.asarray(scale, float) + seed * 11.7 + 300)


# Shapes --------------------------------------------------------------------
class Mesh:
    def __init__(self, v, f, n=None, uv=None, tag=None):
        self.v, self.f = np.asarray(v, float), np.asarray(f, int)
        self.uv = np.zeros((len(self.v), 2)) if uv is None else np.asarray(uv, float)
        self.tag = np.zeros(len(self.v)) if tag is None else np.asarray(tag, float)
        self.n = self.normals() if n is None else np.asarray(n, float)
        self.rest = self.v.copy()

    def normals(self):
        a, b, c = self.v[self.f[:, 0]], self.v[self.f[:, 1]], self.v[self.f[:, 2]]
        fn = np.cross(b - a, c - a)
        n = np.zeros_like(self.v)
        for i in range(3):
            np.add.at(n, self.f[:, i], fn)
        return unit(n)

    def flat(self):
        v = self.v[self.f].reshape(-1, 3)
        m = Mesh(v, np.arange(len(v)).reshape(-1, 3), uv=self.uv[self.f].reshape(-1, 2), tag=self.tag[self.f].reshape(-1))
        m.rest = self.rest[self.f].reshape(-1, 3)
        return m

    def move(self, t=(0, 0, 0), r=None, about=(0, 0, 0), s=1.0):
        about = np.asarray(about, float)
        p = (self.v - about) * s
        n = self.n
        if r is not None:
            p, n = p @ r.T, n @ r.T
        m = Mesh(p + about + np.asarray(t, float), self.f, n, self.uv, self.tag)
        m.rest = self.rest
        return m

    def mirrored(self):
        m = Mesh(mirror(self.v), self.f[:, ::-1], mirror(self.n), self.uv, self.tag)
        m.rest = self.rest
        return m


def join(meshes):
    vs, fs, ns, us, ts, rs, o = [], [], [], [], [], [], 0
    for m in meshes:
        vs.append(m.v); fs.append(m.f + o); ns.append(m.n); us.append(m.uv); ts.append(m.tag); rs.append(m.rest)
        o += len(m.v)
    r = Mesh(np.concatenate(vs), np.concatenate(fs), np.concatenate(ns), np.concatenate(us), np.concatenate(ts))
    r.rest = np.concatenate(rs)
    return r


class Blob:
    """Soft body: round cones and ellipsoids that melt into each other."""

    def __init__(self, k=0.12):
        self.k, self.ops, self.lo, self.hi, self.bump = k, [], V(9e9, 9e9, 9e9), V(-9e9, -9e9, -9e9), None

    def _grow(self, p, r):
        self.lo, self.hi = np.minimum(self.lo, np.asarray(p) - r), np.maximum(self.hi, np.asarray(p) + r)

    def cone(self, a, ra, b, rb, k=None, both=False, cut=False):
        a, b = V(*a), V(*b)
        for m in ((0, 1) if both else (0,)):
            A, B = (mirror(a), mirror(b)) if m else (a, b)
            if not cut:
                self._grow(A, ra); self._grow(B, rb)
            ab = B - A
            L = ab @ ab + 1e-12

            def f(p, A=A, ab=ab, L=L):
                d = p - A
                t = np.clip((d @ ab) / L, 0, 1)
                return np.linalg.norm(d - t[..., None] * ab, axis=-1) - (ra + (rb - ra) * t)
            self.ops.append((f, self.k if k is None else k, cut))
        return self

    def chain(self, pts, radii, k=None, both=False):
        for i in range(len(pts) - 1):
            self.cone(pts[i], radii[i], pts[i + 1], radii[i + 1], k, both)
        return self

    def ell(self, c, r, R=None, k=None, both=False, cut=False):
        c, r = V(*c), V(*(r if np.ndim(r) else (r, r, r)))
        for m in ((0, 1) if both else (0,)):
            C = mirror(c) if m else c
            Q = np.eye(3) if R is None else R
            if m:
                S = np.diag([-1.0, 1, 1])
                Q = S @ Q @ S
            if not cut:
                self._grow(C, r.max())

            def f(p, C=C, Q=Q):
                q = (p - C) @ Q
                k0 = np.linalg.norm(q / r, axis=-1)
                k1 = np.linalg.norm(q / (r * r), axis=-1)
                return k0 * (k0 - 1) / (k1 + 1e-9)
            self.ops.append((f, self.k if k is None else k, cut))
        return self

    def ground(self, y=0.0, k=0.03):
        """Flat underside where the shape meets the ground."""
        self.ops.append((lambda p: p[..., 1] - y, k, True))
        return self

    def d(self, p):
        out = None
        for f, k, cut in self.ops:
            e = f(p)
            if out is None:
                out = e
            elif cut:
                h = np.clip(0.5 - 0.5 * (out + e) / k, 0, 1)
                out = out * (1 - h) - e * h + k * h * (1 - h)
            else:
                h = np.clip(0.5 + 0.5 * (out - e) / k, 0, 1)
                out = out * (1 - h) + e * h - k * h * (1 - h)
        if self.bump is not None:
            out = out - self.bump(p)
        return out

    def mesh(self, h=0.035):
        lo, hi = self.lo - 0.15, self.hi + 0.15
        n = np.ceil((hi - lo) / h).astype(int) + 1
        ax = [lo[i] + np.arange(n[i]) * h for i in range(3)]
        g = np.stack(np.meshgrid(*ax, indexing="ij"), -1)
        d = np.stack([self.d(s) for s in g]) if self.bump is None else np.stack([self.d(s.reshape(-1, 3)).reshape(s.shape[:2]) for s in g])
        v, f, nn, _ = measure.marching_cubes(d, 0.0, spacing=(h, h, h))
        m = Mesh(v + lo, f)
        # Normals straight from the soft shape.
        e = h * 0.6
        q = m.v
        m.n = unit(np.stack([self.d(q + V(*(e * np.eye(3)[i]))) - self.d(q - V(*(e * np.eye(3)[i]))) for i in range(3)], -1))
        return m


def spline(pts, n):
    """Curve through the points. Works for any number of columns."""
    p = np.asarray(pts, float)
    if p.ndim == 1:
        p = p[:, None]
    if len(p) == 1:
        return np.repeat(p, n, 0)
    q = np.concatenate([[2 * p[0] - p[1]], p, [2 * p[-1] - p[-2]]])
    t = np.linspace(0, len(p) - 1, n)
    i = np.minimum(t.astype(int), len(p) - 2)
    u = (t - i)[:, None]
    a, b, c, d = q[i], q[i + 1], q[i + 2], q[i + 3]
    return 0.5 * (2 * b + (c - a) * u + (2 * a - 5 * b + 4 * c - d) * u ** 2 + (3 * b - a - 3 * c + d) * u ** 3)


def frames(c, up):
    t = unit(np.gradient(c, axis=0))
    up = np.asarray(up, float)
    side, top = np.empty_like(c), np.empty_like(c)
    u = up - (up @ t[0]) * t[0]
    if np.linalg.norm(u) < 1e-3:
        u = np.cross(t[0], V(1, 0, 0.01))
    u = unit(u)
    for i in range(len(c)):
        u = unit(u - (u @ t[i]) * t[i])
        top[i], side[i] = u, np.cross(t[i], u)
    return t, side, top


SECTION = {
    "blade": V(1, 0, 0.25, 0.9, -0.25, 0.9, -1, 0, 0, -0.5).reshape(-1, 2),
    "ridge": V(1, 0, 0, 1, -1, 0, 0, -1).reshape(-1, 2),
}


def loft(pts, rx, ry=None, up=(0, 1, 0), n=24, m=16, shape="round", twist=0.0, mod=None, tip=True):
    """Shape drawn along a curve. rx = half width, ry = half thickness (lists follow the curve)."""
    c = spline(pts, n)
    rx = np.maximum(spline(rx, n)[:, 0], 0.0)
    ry = rx if ry is None else np.maximum(spline(ry, n)[:, 0], 0.0)
    t, side, top = frames(c, up)
    if shape == "round":
        a = np.linspace(0, 2 * np.pi, m, endpoint=False)
        sec = np.stack([np.cos(a), np.sin(a)], -1)
    else:
        sec = SECTION[shape]
        m = len(sec)
    tw = np.radians(np.linspace(0, twist, n))
    v, uv = [], []
    for i in range(n):
        s = side[i] * math.cos(tw[i]) + top[i] * math.sin(tw[i])
        o = top[i] * math.cos(tw[i]) - side[i] * math.sin(tw[i])
        k = np.ones(m) if mod is None else mod(i / (n - 1), np.arange(m) / m)
        v.append(c[i] + (sec[:, :1] * rx[i] * s + sec[:, 1:] * ry[i] * o) * np.reshape(k, (-1, 1)))
        uv.append(np.stack([np.arange(m) / m, np.full(m, i / (n - 1))], -1))
    v, uv = np.concatenate(v), np.concatenate(uv)
    f = []
    for i in range(n - 1):
        for j in range(m):
            a0, a1, b0, b1 = i * m + j, i * m + (j + 1) % m, (i + 1) * m + j, (i + 1) * m + (j + 1) % m
            f += [(a0, a1, b1), (a0, b1, b0)]
    ends = np.stack([c[0] - t[0] * (rx[0] * 0.35 if tip else 0), c[-1] + t[-1] * (rx[-1] * 0.35 if tip else 0)])
    v, uv = np.concatenate([v, ends]), np.concatenate([uv, [[0, 0], [0, 1]]])
    for j in range(m):
        f += [(n * m, (j + 1) % m, j), (n * m + 1, (n - 1) * m + j, (n - 1) * m + (j + 1) % m)]
    me = Mesh(v, f, uv=uv)
    return me if shape == "round" else me.flat()


def skin(fn, nu=40, nv=24, closed=False):
    """Thin skin from fn(u, v) -> points, u and v are 0..1 arrays."""
    u, v = np.meshgrid(np.linspace(0, 1, nu), np.linspace(0, 1, nv), indexing="ij")
    p = np.asarray(fn(u.ravel(), v.ravel()), float)
    i, j = np.meshgrid(np.arange(nu - 1), np.arange(nv - 1), indexing="ij")
    a = (i * nv + j).ravel()
    f = np.concatenate([np.stack([a, a + nv, a + nv + 1], -1), np.stack([a, a + nv + 1, a + 1], -1)])
    m = Mesh(p, f, uv=np.stack([u.ravel(), v.ravel()], -1))
    if closed:
        n = m.n.reshape(nu, nv, 3)
        s = unit(n[0] + n[-1])
        n[0], n[-1] = s, s
    return m


def ball(c, r, R=None, n=28):
    r = V(*(r if np.ndim(r) else (r, r, r)))

    def fn(u, v):
        a, b = u * 2 * np.pi, v * np.pi
        return np.stack([np.sin(b) * np.sin(a), np.cos(b), np.sin(b) * np.cos(a)], -1)
    m = skin(fn, n * 2, n)
    d = m.v
    m.n = unit(d / r)
    m.v = d * r
    m.rest = d.copy()
    if R is not None:
        m.v, m.n = m.v @ R.T, m.n @ R.T
    m.v = m.v + V(*c)
    return m


def prism(base, top, r, sides=6, spin=0.0, cap=0.0, taper=1.0, seed=0):
    """Broken column: straight edges, slanted top."""
    base, top = V(*base), V(*top)
    t = unit(top - base)
    s = unit(np.cross(t, V(0.3, 0.1, 1.0)))
    o = np.cross(s, t)
    rng = np.random.default_rng(seed)
    a = np.linspace(0, 2 * np.pi, sides, endpoint=False) + spin
    ring = np.cos(a)[:, None] * s + np.sin(a)[:, None] * o
    tilt = rng.uniform(0, 2 * np.pi)
    lo = base + ring * r
    hi = top + ring * r * taper + t * (cap * np.cos(a - tilt))[:, None]
    v = np.concatenate([lo, hi, [hi.mean(0) + t * cap * 0.15]])
    f = []
    for i in range(sides):
        j = (i + 1) % sides
        f += [(i, j, sides + j), (i, sides + j, sides + i), (2 * sides, sides + i, sides + j)]
    uv = np.concatenate([np.stack([np.arange(sides) / sides, np.zeros(sides)], -1), np.stack([np.arange(sides) / sides, np.ones(sides)], -1), [[0.5, 1.2]]])
    return Mesh(v, f, uv=uv).flat()


def look(d, up=(0, 1, 0)):
    """Rotation that turns +z to the direction d."""
    z = unit(d)
    x = np.cross(up, z)
    x = unit(x) if np.linalg.norm(x) > 1e-4 else V(1, 0, 0)
    return np.stack([x, np.cross(z, x), z], -1)


def spread(mesh, count, keep=None, seed=0, relax=12):
    """Evenly spread points on a mesh: positions and normals."""
    rng = np.random.default_rng(seed)
    a, b, c = (mesh.v[mesh.f[:, i]] for i in range(3))
    w = np.linalg.norm(np.cross(b - a, c - a), axis=1)
    mid = (a + b + c) / 3
    if keep is not None:
        w = w * keep(mid)
    i = rng.choice(len(w), count * relax, p=w / w.sum())
    r = np.sort(rng.random((len(i), 2)), 1)
    bar = np.stack([r[:, 0], r[:, 1] - r[:, 0], 1 - r[:, 1]], -1)
    p = (mesh.v[mesh.f[i]] * bar[..., None]).sum(1)
    n = unit((mesh.n[mesh.f[i]] * bar[..., None]).sum(1))
    got, d = [0], np.linalg.norm(p - p[0], axis=1)
    for _ in range(count - 1):
        j = int(np.argmax(d))
        got.append(j)
        d = np.minimum(d, np.linalg.norm(p - p[j], axis=1))
    return p[got], n[got]


def tufts(p, n, flow, length, width, lift=0.35, droop=0.0, thick=0.25, seed=0, steps=6, kink=0.15, shape="blade"):
    """Layered blades of fur, bristles or feathers growing from points."""
    rng = np.random.default_rng(seed)
    out = []
    for i in range(len(p)):
        g = np.asarray(flow(p[i], n[i]) if callable(flow) else flow, float)
        g = unit(g - (g @ n[i]) * n[i] * 0.9)
        g = unit(g + kink * rng.normal(size=3))
        L = (length(p[i]) if callable(length) else length) * rng.uniform(0.78, 1.2)
        W = (width(p[i]) if callable(width) else width) * rng.uniform(0.85, 1.15)
        d = unit(g + n[i] * lift)
        a = p[i] - n[i] * W * 0.35
        b = a + d * L * 0.5
        e = a + d * L * 0.72 + g * L * 0.28 - n[i] * L * lift * 0.25 + V(0, -droop * L, 0)
        m = loft([a, b, e], [W * 0.55, W, 0.0], [W * thick, W * thick, 0.0], up=n[i], n=steps, shape=shape, tip=False)
        m.tag = np.full(len(m.v), rng.random())
        out.append(m)
    return out


def lid(c, r, R, tilt=35, open_=0.35, thick=1.13):
    """Skin over the top of an eyeball. open_ = height of the edge (-1..1 of the radius), tilt in degrees forward."""
    Q = R @ rot((1, 0, 0), -tilt)

    def fn(u, v):
        a, b = u * 2 * np.pi, v * math.acos(open_)
        return np.stack([np.sin(b) * np.sin(a), np.cos(b), np.sin(b) * np.cos(a)], -1) * r * thick
    m = skin(fn, 40, 12, closed=True)
    m.v = m.v @ Q.T + np.asarray(c)
    m.n = unit(m.v - np.asarray(c))
    return m


def eye_level(name="eye", size=0.26, rim=0.30):
    """Calm grazer: coloured iris, level rounded pupil."""
    def f(P):
        out = P.full(name)
        x, y, z = P.rest.T
        P.pick(out, z < rim, "ink")
        P.pick(out, (np.abs(x) / 0.66) ** 3 + (np.abs(y + 0.04) / size) ** 2.4 < 1, "ink")
        return P.pick(out, (x + 0.30) ** 2 + (y - 0.40) ** 2 < 0.016, "shine")
    return f


def eye_bead(P):
    """Dark wet bead with one dull light edge."""
    x, y, z = P.rest.T
    return P.pick(P.full("ink"), (x + 0.30) ** 2 / 2 + (y - 0.26) ** 2 < 0.020, "shine")


# The animal ----------------------------------------------------------------
class Animal:
    def __init__(self, palette, glow=None):
        self.palette = palette  # name -> hex, at most five
        self.glow = glow        # hex or None
        self.names = list(palette) + (["glow"] if glow else []) + ["ink", "shine"]
        self.parts, self.lamps, self.motes = [], [], []

    def i(self, name):
        return self.names.index(name)

    def add(self, mesh, paint, group=None, rough=0.0, gloss=0.0, grain=(6, 6, 6), line=True, name=None):
        """paint: colour name, or a function(P) -> array of names/indices. P has .p .rest .n .u .v .tag .back"""
        ms = mesh if isinstance(mesh, list) else [mesh]
        for k, m in enumerate(ms):
            g = len(self.parts) if group is None else group
            self.parts.append(dict(name=name or str(group), mesh=m, paint=paint, group=(hash(g) & 0xFFFFF) + 1, rough=rough, gloss=gloss, grain=grain, line=line))
        return self

    def both(self, mesh, paint, **k):
        for m in (mesh if isinstance(mesh, list) else [mesh]):
            self.add(m, paint, **k)
            self.add(m.mirrored(), paint, **k)
        return self

    def lamp(self, p, reach, power=1.0):
        self.lamps.append((V(*p), reach, power))
        return self

    def size(self, name):
        """Width, height, length of everything drawn under one name."""
        pre = {"bud": "lobe", "collar": "ray", "crown": "col"}.get(name)
        v = np.concatenate([q["mesh"].v for q in self.parts if (q["name"].startswith(pre) if pre else q["name"] == name)])
        return v.max(0) - v.min(0)

    def scaled(self, k):
        for q in self.parts:
            q["mesh"].v = q["mesh"].v * k
        self.lamps = [(p * k, r * k, w) for p, r, w in self.lamps]
        self.motes = [(p * k, r * k) for p, r in self.motes]
        self.k = getattr(self, "k", 1.0) * k
        return self

    def bounds(self):
        v = np.concatenate([q["mesh"].v for q in self.parts])
        return v.min(0), v.max(0)


class Px:
    """What a paint function may ask about the pixels of its part."""

    def __init__(s, a, **k):
        s.a = a
        s.__dict__.update(k)

    def full(s, name):
        return np.full(len(s.p), s.a.i(name))

    def pick(s, out, mask, name):
        out[mask] = s.a.i(name)
        return out


# Looking at it --------------------------------------------------------------
@njit(cache=True)
def _raster(sx, sy, sz, f, w, h, zb, ib, ba, bb):
    for t in range(len(f)):
        a, b, c = f[t]
        x0, y0, x1, y1, x2, y2 = sx[a], sy[a], sx[b], sy[b], sx[c], sy[c]
        ar = (x1 - x0) * (y2 - y0) - (x2 - x0) * (y1 - y0)
        if abs(ar) < 1e-9:
            continue
        lx, hx = int(max(0, np.floor(min(x0, x1, x2)))), int(min(w - 1, np.ceil(max(x0, x1, x2))))
        ly, hy = int(max(0, np.floor(min(y0, y1, y2)))), int(min(h - 1, np.ceil(max(y0, y1, y2))))
        for y in range(ly, hy + 1):
            for x in range(lx, hx + 1):
                u = ((x - x0) * (y2 - y0) - (x2 - x0) * (y - y0)) / ar
                v = ((x1 - x0) * (y - y0) - (x - x0) * (y1 - y0)) / ar
                if u >= -1e-6 and v >= -1e-6 and u + v <= 1 + 1e-6:
                    z = sz[a] + u * (sz[b] - sz[a]) + v * (sz[c] - sz[a])
                    if z > zb[y, x]:
                        zb[y, x], ib[y, x], ba[y, x], bb[y, x] = z, t, u, v


def oklab(rgb):
    c = np.asarray(rgb, float)
    c = np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
    l = np.cbrt(c @ np.array([[0.4122214708, 0.2119034982, 0.0883024619], [0.5363325363, 0.6806995451, 0.2817188376], [0.0514459929, 0.1073969566, 0.6299787005]]))
    return l @ np.array([[0.2104542553, 1.9779984951, 0.0259040371], [0.7936177850, -2.4285922050, 0.7827717662], [-0.0040720468, 0.4505937099, -0.8086757660]])


def unlab(lab):
    l = (np.asarray(lab, float) @ np.array([[1, 1, 1], [0.3963377774, -0.1055613458, -0.0894841775], [0.2158037573, -0.0638541728, -1.2914855480]])) ** 3
    c = l @ np.array([[4.0767416621, -1.2684380046, -0.0041960863], [-3.3077115913, 2.6097574011, -0.7034186147], [0.2309699292, -0.3413193965, 1.7076147010]])
    c = np.clip(c, 0, 1)
    return np.clip(np.where(c <= 0.0031308, 12.92 * c, 1.055 * c ** (1 / 2.4) - 0.055), 0, 1)


def rgb(h):
    h = h.lstrip("#")
    return np.array([int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)])


def hexa(c):
    return "#%02x%02x%02x" % tuple(int(round(x * 255)) for x in np.clip(c, 0, 1))


TONES = [(-0.185, 0.85), (-0.13, 0.92), (-0.07, 0.98), (0.0, 1.0), (0.055, 0.98), (0.11, 0.90)]  # light shift, colour strength
SHADE_TO, LIGHT_TO = oklab(rgb("#26305a")), oklab(rgb("#fff0c8"))


def tone(c, k, glow=None, g=0.0, night=0.0):
    """Shade a base colour: shadows lean to blue, light leans to warm."""
    lab = oklab(c)
    dl, cs = TONES[k]
    out = np.array([lab[0] + dl * (0.55 + 0.6 * lab[0]), lab[1] * cs, lab[2] * cs])
    if k < 3:
        out = lerp(out, np.array([out[0], SHADE_TO[1], SHADE_TO[2]]), 0.11 * (3 - k))
    elif k > 3:
        out = lerp(out, np.array([out[0], LIGHT_TO[1], LIGHT_TO[2]]), 0.12 * (k - 3))
    if night:
        out = np.array([out[0] * (1 - 0.24 * night), out[1] * 0.9, out[2] * 0.9 - 0.012 * night])
    if g > 0 and glow is not None:
        gl = oklab(glow)
        out = lerp(out, np.array([min(0.95, out[0] + 0.25), lerp(out[1], gl[1], 0.8), lerp(out[2], gl[2], 0.8)]), g)
    return unlab(out)


def trace(mask, eps=0.75, small=14):
    cs, _ = cv2.findContours(mask.astype(np.uint8), cv2.RETR_CCOMP, cv2.CHAIN_APPROX_NONE)
    d = []
    for c in cs:
        if len(c) < 5 or abs(cv2.contourArea(c)) < small:
            continue
        q = cv2.approxPolyDP(c, eps, True)[:, 0]
        if len(q) < 3:
            continue
        r = np.diff(q, axis=0)
        d.append("M%d %dl" % tuple(q[0]) + " ".join("%d %d" % tuple(e) for e in r).replace(" -", "-") + "z")
    return "".join(d)


class Drawing:
    """One view of an animal as vector shapes. size = pixels per stud, ss = finer grid used for tracing."""

    def __init__(self, a, yaw=0, pitch=0, scale=300, ss=3, eye=None, night=0.0, light=(-0.55, 0.78, 0.62), line=1.0, centre=None, rim=0.0):
        self.a, self.ss = a, ss
        S = scale * ss
        cy, sy, cp, sp = math.cos(math.radians(yaw)), math.sin(math.radians(yaw)), math.cos(math.radians(pitch)), math.sin(math.radians(pitch))
        back = V(sy * cp, sp, cy * cp)
        right = V(cy, 0, -sy)
        R = np.stack([right, np.cross(back, right), back])
        v = np.concatenate([p["mesh"].v for p in a.parts])
        lo, hi = a.bounds()
        mid = (lo + hi) / 2 if centre is None else V(*centre)
        self.mid, self.R, self.eye = mid, R, eye
        q = (v - mid) @ R.T
        if eye:
            q = np.column_stack([q[:, :2] * (eye / (eye - q[:, 2]))[:, None], q[:, 2]])
        pad = 26 * ss
        x0, y1 = q[:, 0].min() * S - pad, q[:, 1].max() * S + pad
        w, h = int(q[:, 0].max() * S + pad - x0) + 1, int(y1 - q[:, 1].min() * S + pad) + 1
        self.w, self.h, self.ox, self.oy, self.S = w, h, x0, y1, S
        sx, syy = q[:, 0] * S - x0, y1 - q[:, 1] * S
        f, part, o = [], [], 0
        for i, p in enumerate(a.parts):
            f.append(p["mesh"].f + o); part.append(np.full(len(p["mesh"].f), i)); o += len(p["mesh"].v)
        f, part = np.concatenate(f), np.concatenate(part)
        zb, ib = np.full((h, w), -1e9), np.full((h, w), -1, np.int64)
        ba, bb = np.zeros((h, w)), np.zeros((h, w))
        _raster(sx, syy, q[:, 2], f, w, h, zb, ib, ba, bb)
        m = ib >= 0
        self.mask = m
        t = f[ib[m]]
        u, vv = ba[m], bb[m]
        bar = np.stack([1 - u - vv, u, vv], -1)[..., None]
        at = lambda arr: (arr[t] * bar).sum(1)
        P = at(v)
        N = unit(at(np.concatenate([p["mesh"].n for p in a.parts])))
        rest = at(np.concatenate([p["mesh"].rest for p in a.parts]))
        uv = at(np.concatenate([p["mesh"].uv for p in a.parts]))
        tag = at(np.concatenate([p["mesh"].tag for p in a.parts])[:, None])[:, 0]
        pid = part[ib[m]]
        vd = unit(mid + back * eye - P) if eye else np.broadcast_to(back, P.shape)
        flip = (N * vd).sum(1) < 0
        N[flip] *= -1
        # Light comes from the upper left of the picture.
        L = unit(V(*light) @ R)
        ndl = N @ L
        lit = self.sun(v, f, P, N, L)
        ao = self.corners(zb, m, S)
        col = np.zeros(len(P), int)
        rough, gloss = np.zeros(len(P)), np.zeros(len(P))
        for i in np.unique(pid):
            p = a.parts[i]
            s = pid == i
            pf = p["paint"]
            if callable(pf):
                px = Px(a, p=P[s] / getattr(a, "k", 1.0), rest=rest[s], n=N[s], u=uv[s, 0], v=uv[s, 1], tag=tag[s], back=flip[s])
                col[s] = pf(px)
            else:
                col[s] = a.i(pf)
            if p["rough"]:
                rough[s] = p["rough"] * (noise(P[s], p["grain"]) - 0.5)
            gloss[s] = p["gloss"]
        val = 0.5 + 0.5 * ndl
        val = np.where(lit, val, np.minimum(val * 0.62, 0.40)) - 0.36 * ao + 0.05 * N[:, 1] + rough
        k = np.digitize(val, [0.20, 0.36, 0.56, 0.80, 0.935])
        H = unit(L + vd)
        spec = (gloss > 0) & lit & ((N * H).sum(1) > 1 - 0.035 * gloss)
        k[spec] = 5
        if rim:
            fr = 1 - (N * vd).sum(1)
            k[(fr > 0.62) & (N @ R[0] > 0.25) & (N[:, 1] > -0.35)] = np.maximum(k, 4)[(fr > 0.62) & (N @ R[0] > 0.25) & (N[:, 1] > -0.35)]
        gl = np.zeros(len(P))
        for lp, reach, power in a.lamps:
            d = lp - P
            r = np.linalg.norm(d, axis=1)
            gl += power * np.clip(1 - r / reach, 0, 1) ** 1.5 * np.clip(0.3 + 0.7 * (N * d).sum(1) / (r + 1e-9), 0, 1)
        g = np.digitize(gl, [0.14, 0.3, 0.5])
        flatcol = np.isin(col, [a.i("ink"), a.i("shine")] + ([a.i("glow")] if a.glow else []))
        k[flatcol], g[flatcol] = 3, 0
        key = np.full((h, w), -1)
        key[m] = col * 100 + k * 10 + g
        cimg = np.full((h, w), -1)
        cimg[m] = col
        self.key, self.col = key, cimg
        gid = np.zeros((h, w), np.int64)
        gid[m] = np.array([p["group"] for p in a.parts])[pid]
        ln = np.ones((h, w), bool)
        ln[m] = np.array([p["line"] for p in a.parts])[pid]
        self.ink(zb, gid, ln, m, S, line)
        self.night = night

    def sun(self, v, f, P, N, L):
        s = unit(np.cross(V(0, 1, 0.01), L))
        o = np.cross(L, s)
        q = np.stack([v @ s, v @ o, v @ L], -1)
        lo = q.min(0)
        res = 900 / max(1e-6, (q.max(0) - lo)[:2].max())
        w, h = (np.ceil((q.max(0) - lo)[:2] * res).astype(int) + 3)
        zb, ib = np.full((h, w), -1e9), np.full((h, w), -1, np.int64)
        _raster((q[:, 0] - lo[0]) * res, (q[:, 1] - lo[1]) * res, q[:, 2], f, w, h, zb, ib, np.zeros((h, w)), np.zeros((h, w)))
        P = P + N * 0.035
        x = np.clip(((P @ s - lo[0]) * res), 0, w - 1).astype(np.float32)
        y = np.clip(((P @ o - lo[1]) * res), 0, h - 1).astype(np.float32)
        z = P @ L
        hit = np.zeros(len(P))
        for dx, dy in ((0, 0), (1.2, 0), (-1.2, 0), (0, 1.2), (0, -1.2)):
            xi, yi = np.clip(np.round(x + dx).astype(int), 0, w - 1), np.clip(np.round(y + dy).astype(int), 0, h - 1)
            hit += zb[yi, xi] > z + 0.03
        return hit < 3

    def corners(self, zb, m, S):
        """Darker where something close stands in front."""
        z = np.where(m, zb, np.nan)
        out = np.zeros(zb.shape, np.float32)
        base = np.where(m, zb, zb[m].min() if m.any() else 0).astype(np.float32)
        mm = m.astype(np.float32)
        for r in (0.05, 0.14, 0.3):
            k = max(3, int(r * S) | 1)
            b = cv2.blur(base * mm, (k, k)) / np.maximum(cv2.blur(mm, (k, k)), 1e-4)
            out += np.clip((b - base) / r - 0.08, 0, 1)
        return out[m] / 1.6

    def ink(self, zb, gid, ln, m, S, line):
        ss = self.ss
        disc = lambda r: cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r + 1, 2 * r + 1))
        z = np.where(m, zb, -1e3).astype(np.float32)
        r = ss
        near = cv2.dilate(z, disc(1)) - z
        edge = (near > 0.045) & (near < 500) & m
        other = (cv2.dilate(gid.astype(np.float32), disc(1)) != gid) | (cv2.erode(gid.astype(np.float32), disc(1)) != gid)
        seam = (edge & (near > 0.16)) | (edge & other & ln) | (other & ln & m & (near > 0.012))
        big = (near > 0.38) & (near < 500) & m
        w1 = max(1, int(round(0.75 * ss * line)))
        w2 = max(1, int(round(1.35 * ss * line)))
        inner = cv2.dilate(seam.astype(np.uint8), disc(w1)) | cv2.dilate(big.astype(np.uint8), disc(w2))
        mm = m.astype(np.uint8)
        outer = cv2.dilate(mm, disc(int(round(2.0 * ss * line))))
        sh = np.float32([[1, 0, 1.0 * ss * line], [0, 1, 1.5 * ss * line]])
        outer |= cv2.warpAffine(outer, sh, (self.w, self.h))  # heavier line on the shadow side
        rim = outer.astype(bool) & ~cv2.erode(mm, disc(max(1, int(0.8 * ss)))).astype(bool)
        self.outline, self.inner = rim, (inner.astype(bool) & m)
        self.hull = outer.astype(bool)

    def place(self, p):
        """Where a point of the animal lands in the picture (in traced units)."""
        q = (V(*p) - self.mid) @ self.R.T
        if self.eye:
            q[:2] *= self.eye / (self.eye - q[2])
        return q[0] * self.S - self.ox, self.oy - q[1] * self.S

    def svg(self, ident, ink="#1b1a20", halo=True):
        a = self.a
        glow = rgb(a.glow) if a.glow else None
        base = {n: rgb(c) for n, c in a.palette.items()}
        if a.glow:
            base["glow"] = glow
        base["ink"], base["shine"] = rgb(ink), rgb("#f4f1e6")
        out = []
        sw = 'stroke-width="2" stroke-linejoin="round"'
        for c in np.unique(self.col[self.mask]):
            nm = a.names[c]
            h = hexa(base[nm]) if nm in ("ink", "shine", "glow") else hexa(tone(base[nm], 2, glow, 0, self.night))
            out.append(f'<path fill="{h}" stroke="{h}" {sw} d="{trace(self.col == c)}"/>')
        keys, cnt = np.unique(self.key[self.mask], return_counts=True)
        for ky in keys[np.argsort(-cnt)]:
            c, k, g = ky // 100, ky // 10 % 10, ky % 10
            nm = a.names[c]
            if nm in ("ink", "shine", "glow"):
                continue
            h = hexa(tone(base[nm], k, rgb(a.cast) if getattr(a, 'cast', None) else glow, [0, 0.28, 0.52, 0.78][g], self.night))
            d = trace(self.key == ky, small=22)
            if d:
                out.append(f'<path fill="{h}" stroke="{h}" {sw} d="{d}"/>')
        out.append(f'<path fill="{ink}" opacity=".88" fill-rule="evenodd" d="{trace(self.inner)}"/>')
        if a.glow:
            g = self.col == a.i("glow")
            if g.any():
                d = trace(g & ~self.inner)
                hot = cv2.erode(g.astype(np.uint8), np.ones((3, 3), np.uint8), iterations=2 * self.ss).astype(bool)
                if halo:
                    out.append(f'<path fill="{a.glow}" opacity=".55" filter="url(#glowbig)" d="{d}"/><path fill="{a.glow}" opacity=".8" filter="url(#glowsmall)" d="{d}"/>')
                out.append(f'<path fill="{a.glow}" d="{d}"/><path fill="{hexa(lerp(glow, rgb(getattr(a, "hotc", "#fffaf0")), getattr(a, "hot", .62)))}" d="{trace(hot & ~self.inner)}"/>')
        out.append(f'<path fill="{ink}" fill-rule="evenodd" d="{trace(self.outline)}"/>')
        return f'<g id="{ident}">' + "".join(out).replace('<path fill=', '<path fill-rule="evenodd" fill=').replace('fill-rule="evenodd" d=', 'd=') + "</g>"

    def black(self, fill="#111114"):
        return f'<path fill="{fill}" fill-rule="evenodd" d="{trace(self.mask, eps=1.2)}"/>'
