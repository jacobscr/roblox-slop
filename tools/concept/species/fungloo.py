from ink import *
from cold import *

INFO = dict(
    name="Fungloo", rarity="gewöhnlich", kind="Läufer, Zweibeiner mit Stützarmen",
    air=("#6f8f8c", "#3b5560", "#1a2733"),
    labels=dict(cap="Hut", skin="Haut", arm="Arme", gill="Lamellen (Signal)"),
    profile=["Ein Höhlentier, das mit einem Pilz zusammenlebt: Er wächst ihm aus dem Rücken und sitzt schief über dem Kopf, am Rand ein zweiter, kleiner.",
             "Es geht auf den Fingerknöcheln, die langen Arme tragen mehr Gewicht als die kurzen Beine.",
             "Es kratzt Moos von der Wand und füttert den Pilz damit, bevor es selbst frisst."],
    motion=[("Großer Hut am Nacken", "Wird bei Neugier mit einer Hand hochgeschoben, sinkt bei Scheu bis auf den Boden."),
            ("Arme: Schulter und Ellbogen", "Setzen die Knöchel auf und ziehen den Körper nach."),
            ("Lamellenbart", "Schwingt beim Gehen nach, zittert bei Warnung.")],
    fit=(1, 1.9), sizes=[("Rumpf mit Beinen", "body"), ("Großer Hut", "cap"), ("Kleiner Hut", "small"), ("Arm mit Hand", "arm1"), ("Bartlamelle", "beard")],
    catch=dict(cover="pilz", text="Ein Pilz zu viel im Pilzhain. Eine Hand schiebt den Hut hoch, und darunter schaut jemand heraus.", yaw=26, pitch=3, size=0.92, sink=0.34, edge=0.38, gap=0.5),
    hero=dict(yaw=32, pitch=4), headroom=430, floor=230)


def mushroom_cap(c, R, rx, rz, h, seed, a, group, gills=44, over=0.0):
    """Cracked, wavy cap with real lamellae underneath."""
    def rim_(t):
        return 1 + 0.05 * np.sin(3 * t + seed) + 0.035 * np.sin(7 * t + 2 * seed) + 0.02 * np.sin(13 * t)

    def top(u, v):
        t = u * 2 * np.pi
        q = np.sin(v * np.pi / 2) ** 0.92 * rim_(t) ** v
        y = h * (np.cos(v * np.pi / 2) ** 0.75) + 0.10 * h * np.sin(5 * t + seed) * np.sin(np.pi * v) * v - 0.10 * h * v ** 8
        return np.stack([np.sin(t) * q * rx, y, np.cos(t) * q * rz], -1) @ R.T + c

    def under(u, v):
        t = u * 2 * np.pi
        q = (0.01 + 0.985 * v) * rim_(t) ** v
        g = 0.5 + 0.5 * np.cos(t * gills)
        y = -0.10 * h * v ** 8 - 0.05 * h + (0.20 * h) * (1 - v) - 0.10 * h * g * np.sin(np.pi * np.clip(v * 1.02, 0, 1)) ** 0.5
        return np.stack([np.sin(t) * q * rx, y, np.cos(t) * q * rz], -1) @ R.T + c

    def crust(P):
        q = (P.p - c) @ R
        out = P.full("cap")
        f1, f2, k = cells(q * V(1, 0.6, 1), 3.2, seed)
        n = noise(q, 6, seed)
        P.pick(out, (f2 - f1 < 0.11 * (n - 0.38) / 0.3) & (P.v > 0.10) & (P.v < 0.90), "skin")
        g1, _, k = cells(q, 5.5, seed + 4)
        P.pick(out, (k > 0.70) & (g1 < 0.30) & (P.v < 0.9), "arm")
        return P.pick(out, P.v > 0.965, "arm")
    a.add(skin(top, 200, 60, closed=True), crust, group=group, rough=0.10, grain=(6, 6, 6))
    a.add(skin(under, gills * 10, 20, closed=True), lambda P: P.pick(P.pick(P.full("gill"), np.cos(P.u * 2 * np.pi * gills) < -0.25, "cap"), P.v > 0.97, "arm"), group=group, name=group)


def build(pose):
    a = Animal(dict(cap="#6A4238", skin="#B5AE9F", arm="#7C6A5C", gill="#45C9B8"))
    hero = pose == "hero"
    rng = np.random.default_rng(3)
    b = Blob(0.12)
    b.ell((0, 0.66, -0.06), (0.36, 0.42, 0.32))
    b.ell((0, 0.54, 0.02), (0.37, 0.30, 0.33))
    b.cone((0, 1.00, -0.06), 0.24, (0, 1.24, -0.20), 0.19)                    # the stem grows out of the back
    b.ell((0, 0.96, 0.22), (0.27, 0.23, 0.24), k=0.08)
    b.cone((0, 0.90, 0.36), 0.17, (0, 0.82, 0.56), 0.120, k=0.06)
    b.chain([(0.20, 1.06, 0.34), (0.08, 1.075, 0.43)], [0.060, 0.065], k=0.05, both=True)
    b.ell((0.24, 0.94, -0.02), (0.18, 0.16, 0.18), both=True)
    for s in (-1, 1):
        b.cone((s * 0.20, 0.40, -0.04), 0.19, (s * 0.25, 0.14, 0.0), 0.13, k=0.08)
        b.ell((s * 0.26, 0.075, 0.08), (0.145, 0.085, 0.20), k=0.05)
    b.ground()

    def hide(P):
        x, y, z = P.p.T
        n = noise(P.p, 7) - 0.5
        out = P.full("skin")
        P.pick(out, (y < 0.36 + 0.10 * n) | ((z < 0.02 + 0.2 * n) & (y < 1.02)), "arm")
        P.pick(out, (((np.abs(x) - 0.15) / 0.10) ** 2 + ((y - 0.965) / 0.085) ** 2 < 1 + 0.5 * n) & (z > 0.25), "arm")
        P.pick(out, (z > 0.53) & (y > 0.79), "arm")
        P.pick(out, (np.abs(np.abs(x) - 0.045) < 0.020) & (np.abs(y - 0.865) < 0.016) & (z > 0.55), "ink")
        return P.pick(out, (np.abs(y - 0.765 + 0.5 * x * x) < 0.010) & (np.abs(x) < 0.10) & (z > 0.3), "ink")
    a.add(b.mesh(0.022), hide, name="body", rough=0.08, grain=(9, 9, 9))
    for s in (-1, 1):
        c = V(s * 0.150, 0.975, 0.405)
        a.add(ball(c, 0.056, look((s * 0.45, 0.05, 1))), eye_bead)

    lift = 0.16 if hero else 0.0
    R = rot((0, 0, 1), -11) @ rot((1, 0, 0), -6 - 90 * lift * 0.9 if hero else 2)
    C = V(-0.04, 1.34 + lift * 0.35, -0.06)
    mushroom_cap(C, R, 0.97, 0.80, 0.54, 2.0, a, "cap")
    R2 = R @ rot((0, 0, 1), -26)
    c2 = C + R @ V(0.84, -0.14, 0.34)
    a.add(loft([C + R @ V(0.30, -0.16, 0.10), c2 + V(-0.10, -0.16, -0.02), c2 + V(0, 0.02, 0)], [0.07, 0.055, 0.06], n=14, m=12), "skin", group="stalk2")
    mushroom_cap(c2, R2, 0.33, 0.31, 0.24, 5.0, a, "small", gills=22)

    # Beard of lamellae: hangs around the face like hair.
    for ring, n in ((0, 19), (1, 15)):
        for i in range(n):
            t = lerp(-2.25, 2.25, i / (n - 1)) + rng.normal() * 0.03
            if abs(t) < 0.50 + 0.25 * (ring == 0):
                continue
            q = V(math.sin(t) * (0.42 - 0.07 * ring), 1.30 - 0.04 * ring, 0.14 + math.cos(t) * (0.34 - 0.06 * ring))
            L = (0.24 + 0.34 * min(1, abs(t) / 1.0)) * rng.uniform(0.85, 1.15) * (0.62 if abs(t) < 0.5 else 1)
            o = V(math.sin(t), 0, math.cos(t))
            m = loft([q, q + o * 0.07 + V(0, -L * 0.45, 0), q + o * 0.05 + V(0, -L, 0)], [0.030, 0.052, 0.0], [0.016, 0.016, 0], up=o, n=9, shape="blade", tip=False)
            a.add(m, "gill", name="beard" if (ring, i) == (0, 4) else None)

    # Long digging arms, resting on the knuckles.
    for s in (-1, 1):
        up = hero and s > 0
        sh, el, wr = V(s * 0.32, 0.92, 0.02), V(s * 0.74, 0.62, -0.02), V(s * 0.66, 0.24, 0.34)
        if up:
            el, wr = V(0.84, 0.86, 0.30), V(0.66, 1.26, 0.56)
        L = Blob(0.06).cone(sh, 0.155, el, 0.115).cone(el, 0.120, wr, 0.135)
        f = V(0, -0.02, 0.10) if not up else V(-0.04, 0.10, 0.02)
        L.ell(wr + f, (0.155, 0.115, 0.13), k=0.05)
        for j in range(3):
            x = (j - 1) * 0.10
            k0 = wr + f + V(x, 0.02, 0.10) if not up else wr + f + V(x, 0.06, 0.06)
            k1 = k0 + (V(0, -0.10, 0.07) if not up else V(0, 0.15, 0.03))
            k2 = k0 + (V(0, -0.20, -0.03) if not up else V(0, 0.24, -0.08))
            L.cone(k0, 0.068, k1, 0.068, k=0.025).cone(k1, 0.066, k2, 0.045, k=0.025)
        if not up:
            L.ground()
        a.add(L.mesh(0.020), lambda P, sh=sh: P.pick(P.full("arm"), np.linalg.norm(P.p - sh, axis=1) < 0.26 + 0.10 * noise(P.p, 9), "skin"), rough=0.14, grain=(7, 7, 7), group=f"arm{s}")
        for j in range(3):          # scraping claws
            q = wr + f + (V((j - 1) * 0.10, -0.16, 0.11) if not up else V((j - 1) * 0.10, 0.30, 0.00))
            d = V(0, -0.05, 0.06) if not up else V(0, 0.05, -0.05)
            a.add(loft([q, q + d, q + d * 1.9 + V(0, 0, -0.02)], [0.040, 0.034, 0.008], n=7, m=8), "cap", group=f"cw{s}{j}")
    return a
