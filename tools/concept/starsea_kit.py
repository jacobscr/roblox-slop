"""Small helpers for the animals of the Starsea. Paint functions of soft bodies use P.rest, it stays put when the animal is turned or set down."""
from ink import *


def turn(a, R, about=(0, 0, 0)):
    """Tilts the whole animal: nothing in space is upright."""
    c = V(*about)
    for q in a.parts:
        m = q["mesh"]
        m.v, m.n = (m.v - c) @ R.T + c, m.n @ R.T
    a.lamps = [((p - c) @ R.T + c, r, w) for p, r, w in a.lamps]
    a.motes = [((p - c) @ R.T + c, r) for p, r in a.motes]
    return a


def settle(a):
    """Lowest point at 0, so that the sheet can measure it."""
    s = V(0, -a.bounds()[0][1], 0)
    for q in a.parts:
        q["mesh"].v = q["mesh"].v + s
    a.lamps = [(p + s, r, w) for p, r, w in a.lamps]
    a.motes = [(p + s, r) for p, r in a.motes]
    return a


def cut(blob, n, d, k=0.02):
    """Flat broken face: keeps what lies below the plane n·p = d."""
    n = unit(V(*n))
    blob.ops.append((lambda p: d - p @ n, k, True))
    return blob


def rings(count, depth=0.14, sharp=0.75):
    """Vertebrae for loft(mod=...)."""
    def f(v, u):
        x = (v * count) % 1
        return np.full(len(u), 1 + depth * (np.sin(np.pi * min(1, x / sharp)) - 0.5))
    return f


def along(pts, t):
    """Point and direction at 0..1 on the curve through pts."""
    c = spline(pts, 200)
    i = int(np.clip(t * 199, 0, 198))
    return c[i], unit(c[i + 1] - c[i])


def dust(a, rng, n, lo, hi, r=(0.008, 0.022)):
    for _ in range(n):
        a.motes.append((V(*[rng.uniform(p, q) for p, q in zip(lo, hi)]), rng.uniform(*r)))


def eye_slit(name="eye", wide=0.16, high=0.62, rim=0.30, lie=False):
    """Coloured iris, narrow pupil. lie = the slit is level."""
    def f(P):
        x, y, z = P.rest.T
        if lie:
            x, y = y, x
        out = P.full(name)
        P.pick(out, z < rim, "ink")
        P.pick(out, (np.abs(x) / wide) ** 1.6 + (np.abs(y) / high) ** 2 < 1, "ink")
        q = P.rest
        return P.pick(out, (q[:, 0] + 0.34) ** 2 + (q[:, 1] - 0.40) ** 2 < 0.016, "shine")
    return f


def eye_ring(name="eye", pupil=0.46, rim=0.22):
    """Broad coloured ring, round pupil."""
    def f(P):
        r = np.hypot(P.rest[:, 0], P.rest[:, 1])
        out = P.full(name)
        P.pick(out, (r < pupil) | (P.rest[:, 2] < rim), "ink")
        return P.pick(out, (P.rest[:, 0] + 0.24) ** 2 + (P.rest[:, 1] - 0.32) ** 2 < 0.020, "shine")
    return f
