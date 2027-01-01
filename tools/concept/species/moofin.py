from starsea_kit import *

INFO = dict(
    name="Moofin", rarity="gewöhnlich", kind="Schwimmer, Weltraum-Seekuh", dark=True,
    air=("#5f7f86", "#2b4353", "#0f1a2c"),
    labels=dict(skin="Haut", belly="Bauch, Lippe", fold="Falten", reef="Rückenflechten (Signal)"),
    profile=["Eine schwere Seekuh des Alls: Tonnenrumpf, zwei Paddel, runde Schwanzfläche und eine hängende Oberlippe voller Borsten.",
             "Mit der Lippe weidet sie Staub und Moos von treibenden Brocken, eine Gasblase im Rücken hält sie in der Schwebe.",
             "Auf dem Rücken wächst ein kleines Riff aus Flechten. Sie hat es nie eilig und stört sich an nichts."],
    motion=[("Oberlippe, links und rechts", "Tastet einzeln, schiebt sich bei Neugier nach vorn."),
            ("Schwanzfläche", "Ein langsamer Schlag, dann treibt sie und dreht sich um die eigene Achse."),
            ("Paddel", "Stützen und steuern. Bei Scheu dreht sie dir den Rücken zu und hält still.")],
    fit=(1, 1.9), sizes=[("Rumpf mit Kopf", "body"), ("Kopf", (0.9, 0.85, 0.8)), ("Lippe", "lip"), ("Paddel", "pad1"), ("Schwanzfläche", "tail"), ("Höchste Flechte", (0.3, 0.35, 0.3))],
    catch=dict(cover="insel", text="Ein Felsen treibt an einer Wurzelinsel entlang und rupft das Gras ab. Dann dreht er sich um und schnuppert.", yaw=38, pitch=5, size=0.9, sink=0.25, edge=0.46, gap=0.75),
    hero=dict(yaw=42, pitch=7, eye=12))


def build(pose):
    a = Animal(dict(skin="#8C7074", belly="#CDBBAE", fold="#5D4A50", reef="#57A08E"))
    hero = pose == "hero"
    rng = np.random.default_rng(12)
    H = V(0.10 if hero else 0, -0.58, 1.46)                # the head hangs below the belly line, or both melt into one lump from the front
    b = Blob(0.22)
    b.chain([(0, -0.02, -1.55), (0, 0.02, -1.05), (0, 0.06, -0.40), (0, 0.05, 0.30), (0, -0.02, 0.85)], [0.20, 0.48, 0.74, 0.77, 0.60])
    b.cone((0, -0.02, 0.85), 0.54, H, 0.42, k=0.16)
    b.ell(H + V(0, -0.14, 0.30), (0.40, 0.30, 0.26), k=0.12)               # muzzle
    b.ell(H + V(0.25, 0.12, 0.10), (0.16, 0.13, 0.18), k=0.10, both=True)
    b.ell((0, -0.50, 0.2), (0.55, 0.30, 0.9), k=0.25)
    folds = [(0.98, 0.030), (0.82, 0.040), (0.66, 0.030), (-0.95, 0.022), (-1.10, 0.026), (-1.24, 0.024)]

    def crease(p):
        z = p[..., 2] + 0.10 * p[..., 1] - 0.05 * np.cos(p[..., 0] * 4)
        return -sum(d * np.exp(-((z - c) / 0.026) ** 2) for c, d in folds) + 0.012 * np.sin(p[..., 2] * 9 + 2 * np.sin(p[..., 1] * 5))
    b.bump = crease

    def hide(P):
        x, y, z = P.rest.T
        n = noise(P.rest, 3.2, 4) - 0.5
        out = P.full("skin")
        P.pick(out, y < -0.36 + 0.20 * n - 0.52 * smooth(0.8, 1.4, z), "belly")
        q = z + 0.10 * y - 0.05 * np.cos(x * 4)
        for c, d in folds:
            P.pick(out, np.abs(q - c) < 0.016, "fold")
        scar = np.abs((z * 0.8 + y * 1.3 - 0.35)) < 0.014
        P.pick(out, scar & (x > 0.3) & (z > -0.55) & (z < 0.1), "belly")
        cr = noise(P.rest, 5, 7)
        P.pick(out, (y > 0.50 + 0.35 * (cr - 0.5) + 0.25 * np.abs(z + 0.25) ** 2) & (z < 0.75) & (z > -1.15), "reef")
        h = P.rest - H
        P.pick(out, (((np.abs(h[:, 0]) - 0.13) / 0.050) ** 2 + ((h[:, 1] - 0.055) / 0.032) ** 2 < 1) & (h[:, 2] > 0.3), "ink")
        for s in (-1, 1):
            d = np.linalg.norm(h - V(s * 0.385, 0.115, 0.175), axis=1)
            P.pick(out, (np.abs(d - 0.135) < 0.013) | (np.abs(d - 0.185) < 0.010), "fold")
        return out
    a.add(b.mesh(0.034), hide, name="body", rough=0.13, grain=(6, 6, 6), gloss=0.35)
    for s in (-1, 1):
        R = look((s * 0.86, 0.22, 0.45))
        c = H + V(s * 0.345, 0.115, 0.165)
        a.add(ball(c, 0.078, R), eye_bead)
        a.add(lid(c, 0.078, R, tilt=8, open_=0.42, thick=1.18), "skin")

    # Hanging lip in two halves, full of short bristles.
    lip = Blob(0.09)
    push = 0.07 if hero else 0
    for s in (-1, 1):
        lip.chain([H + V(s * 0.10, -0.12, 0.50), H + V(s * 0.25, -0.30, 0.46 + push), H + V(s * (0.27 + push * 0.5), -0.50, 0.38 + push)], [0.16, 0.175, 0.115])
    lm = lip.mesh(0.022)
    a.add(lm, lambda P: P.pick(P.full("belly"), (noise(P.rest, 13) > 0.74) | (np.abs(P.rest[:, 0] - H[0]) < 0.010), "fold"), name="lip", rough=0.10)
    p, nn = spread(lm, 90, lambda q: (q[:, 2] > 1.75) * (q[:, 1] < H[1] - 0.12) * 1.0, seed=2)
    for i in range(len(p)):
        d = unit(nn[i] + V(0, -0.5, 0.15))
        a.add(loft([p[i], p[i] + d * 0.06, p[i] + d * 0.11 + V(0, -0.02, 0)], [0.011, 0.009, 0.003], n=5, m=5), "fold", group="bri", line=False)

    # Paddles with blunt nails.
    for s in (-1, 1):
        up_ = 0.34 if hero and s > 0 else 0
        r0 = V(s * 0.52, -0.38, 0.72)
        pts = [r0, r0 + V(s * 0.30, -0.16 + up_ * 0.3, -0.08), r0 + V(s * 0.74, -0.24 + up_, -0.26), r0 + V(s * 1.00, -0.26 + up_ * 1.5, -0.50)]
        a.add(loft(pts, [0.17, 0.19, 0.245, 0.15], [0.15, 0.105, 0.075, 0.045], up=V(-s * 0.35, 1, 0.1), n=40, m=22, mod=lambda v, u: 1 + 0.05 * (np.abs(((v * 9) % 1) - 0.5) < 0.12) * (v < 0.55) * -1), lambda P: P.pick(P.pick(P.full("skin"), (np.abs((P.v * 9) % 1 - 0.5) < 0.07) & (P.v < 0.55), "fold"), P.v > 0.96, "fold"), rough=0.10, gloss=0.3, group=f"pad{s}", name=f"pad{s}")
        e, d = along(pts, 0.985)
        w = unit(np.cross(d, V(0, 1, 0)))
        for j in (-1, 0, 1):
            q = e + w * 0.085 * j - d * 0.02 * abs(j)
            a.add(loft([q, q + d * 0.06, q + d * 0.10], [0.038, 0.034, 0.010], [0.022, 0.020, 0.008], up=(0, 1, 0), n=6, m=8), "belly", group=f"nail{s}{j}")

    # Round tail, level like a whale's.
    beat = 0.42 if hero else 0.12
    def tail(u, v):
        t = (u - 0.5) * 2 * np.pi
        x, z = np.sin(t) * v * 0.60, np.cos(t) * v * (0.50 + 0.10 * np.cos(t))
        zz = 0.40 - z
        r = np.minimum(1, v)
        return np.stack([x, beat * (zz / 0.9) ** 2 * 0.8 - 0.05 * (x / 0.6) ** 2 + 0.018 * np.cos(t * 9) * v, -1.58 - zz], -1)
    top = skin(tail, 90, 20, closed=True)
    th = lambda u, v: 0.085 * np.sqrt(np.clip(1 - v ** 2, 0, 1)) + 0.012
    m1, m2 = top.move(), top.move()
    m1.v = top.v + V(0, 1, 0) * th(top.uv[:, 0], top.uv[:, 1])[:, None]
    m2.v = top.v - V(0, 1, 0) * th(top.uv[:, 0], top.uv[:, 1])[:, None]
    for m, c in ((m1, "skin"), (m2, "belly")):
        a.add(m, lambda P, c=c: P.pick(P.pick(P.full(c), (np.abs((P.u * 18) % 1 - 0.5) < 0.05) & (P.v > 0.45) & (P.v < 0.92), "fold"), P.v > 0.955, "fold"), group="tail", name="tail", rough=0.08)

    # The reef: shelves, cups and fingers, thickest behind the shoulder.
    surf = lambda x, z: V(x, 0.05 + math.sqrt(max(0.02, 0.77 ** 2 * (1 - (z + 0.15) ** 2 * 0.16) - x * x)) - 0.03, z)
    nrm = lambda x, z: unit(V(x, math.sqrt(max(0.05, 0.6 - x * x)), -0.10 + 0.08 * z))
    for i in range(34):
        z = rng.uniform(-1.0, 0.60)
        x = rng.normal() * 0.22
        p, d = surf(x, z), nrm(x, z)
        size = (1.0 - 0.55 * abs(z + 0.15)) * rng.uniform(0.7, 1.15)
        kind = i % 3
        if kind == 0:           # cup
            L, w = 0.26 * size, 0.095 * size
            d = unit(d + rng.normal(size=3) * 0.16)
            m = loft([p - d * 0.03, p + d * L * 0.5, p + d * L * 0.9, p + d * L, p + d * L * 0.86], [w * 0.55, w * 0.5, w * 1.25, w * 1.32, w * 0.8], n=26, m=14, mod=lambda v, u: 1 + 0.10 * np.cos(u * 2 * np.pi * 5) * v, tip=False)
            a.add(m, lambda P: P.pick(P.pick(P.full("reef"), P.v > 0.84, "fold"), (np.abs((P.u * 7) % 1 - 0.5) < 0.08) & (P.v < 0.6), "fold"), rough=0.10, group=f"cup{i}")
        elif kind == 1:         # finger bunch
            for j in range(4):
                e = unit(d + rng.normal(size=3) * 0.42)
                L = 0.25 * size * rng.uniform(0.7, 1.2)
                a.add(loft([p - d * 0.03, p + e * L * 0.6, p + e * L * 0.8 + d * L * 0.3], [0.040, 0.038, 0.030], n=10, m=8), lambda P: P.pick(P.full("reef"), P.v > 0.86, "belly"), group=f"fin{i}{j}")
        else:                   # shelf lichen
            s = math.copysign(1, x + 1e-3)
            out_ = unit(V(s, 0.30, rng.uniform(-0.5, 0.5)))
            w = 0.19 * size
            for j in range(2):
                q = p + V(0, 0.055 * j - 0.02, 0) - out_ * 0.03 * j
                side = unit(np.cross(out_, V(0, 1, 0)))
                def shelf(u, v, q=q, w=w * (1 - 0.25 * j), out_=out_, side=side):
                    t = (u - 0.5) * np.pi
                    r = v * w * (1 + 0.10 * np.cos(t * 7))
                    return q + out_ * (np.cos(t) * r)[:, None] + side * (np.sin(t) * r * 1.15)[:, None] + V(0, 1, 0) * (0.35 * w * v ** 2)[:, None]
                a.add(skin(shelf, 30, 8), lambda P: P.pick(P.pick(P.full("reef"), P.v > 0.86, "belly"), np.abs(P.v - 0.55) < 0.05, "fold"), group=f"sh{i}{j}")
    if hero:
        turn(a, rot((1, 0, 0), -6) @ rot((0, 0, 1), -7))
        for i in range(16):
            a.add(ball(V(rng.uniform(-0.6, 0.9), rng.uniform(-0.9, -0.2), rng.uniform(1.9, 2.5)), rng.uniform(0.010, 0.024), n=6), "reef", group=f"cr{i}", line=False)
    return settle(a)
