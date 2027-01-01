from ink import *

INFO = dict(
    name="Fennip", rarity="selten", kind="Hüpfer, Springmaus-Typ mit zwei Beinen",
    air=("#f0d3b0", "#c98f6e", "#6e4a44"),
    labels=dict(fur="Fell", belly="Bauch, Haarsohlen", dark="Quaste, Füße", ear="Ohrinnenseite (Signal)"),
    profile=["Ein leichter Wüstenhüpfer, der aufrecht auf den Zehen steht und zwei Ohrsegel trägt, die größer sind als sein Körper.",
             "Die Springbeine liegen dreifach gefaltet am Rumpf, die langen Füße haben Haarsohlen gegen heißen Sand, die Vorderpfoten sind winzig.",
             "Ein Ohr hört dir zu, das andere sucht schon den nächsten Snack."],
    mark="Zwei Ohrsegel aus je drei Falten, innen rot geädert, drehen sich einzeln und zeigen, was es gerade denkt.",
    motion=[("Zwei Ohrsegel am Kopf", "Drehen sich einzeln, bei Neugier beide nach vorn, bei Scheu zu Röhren gerollt."),
            ("Springbeine in drei Gliedern", "Federn aus dem Stand, drei schnelle Haken, dann steht es wieder still."),
            ("Schwanz mit Quaste", "Schwingt gegen jeden Haken aus und stützt im Stand wie ein drittes Bein.")],
    fit=(1, 2.2), sizes=[("Rumpf", "trunk"), ("Kopf", "head"), ("Ohrsegel", "ear1"), ("Vorderpfote", "arm1"), ("Springbein mit Fuß", "leg1"), ("Schwanz mit Quaste", "tail")],
    catch=dict(cover="trockengras", text="Über dem trockenen Gras stehen zwei rote Segel. Eines dreht sich zu dir, dann heben sich dunkle Augen über die Halme.", yaw=26, pitch=4, size=1.0, sink=0.40, edge=0.36, gap=0.55),
    hero=dict(yaw=34, pitch=7), headroom=300, floor=200)


def seg(p, a, b):
    """Distance of points p to the stretch a-b, and where along it (0..1)."""
    ab = b - a
    t = np.clip(((p - a) @ ab) / (ab @ ab), 0, 1)
    return np.linalg.norm(p - a - t[:, None] * ab, axis=1), t


def build(pose):
    a = Animal(dict(fur="#D9B27C", belly="#EAD5B4", dark="#5A3B30", ear="#B2463A"))
    hero = pose == "hero"
    rng = np.random.default_rng(11)
    HIP = V(0, 0.80, -0.12)
    RB = rot((0, 0, 1), -5) @ rot((1, 0, 0), 13) @ rot((0, 1, 0), 8) if hero else np.eye(3)
    up = lambda m: [q.move(r=RB, about=HIP) for q in m] if isinstance(m, list) else m.move(r=RB, about=HIP)
    back = lambda p: (p - HIP) @ RB + HIP            # world -> upright body
    W = lambda p: HIP + RB @ (np.asarray(p, float) - HIP)

    # Trunk: a light egg, upright, chest narrower than the haunch.
    b = Blob(0.13)
    b.ell((0, 0.86, -0.12), (0.29, 0.31, 0.35))
    b.ell((0, 1.07, 0.06), (0.225, 0.25, 0.25))
    b.cone((0, 1.17, 0.12), 0.165, (0, 1.34, 0.22), 0.13)
    trunk = b.mesh(0.024)

    def coat(P):
        q = back(P.p)
        n = noise(q, 9) - 0.5
        out = P.full("fur")
        return P.pick(out, (q[:, 2] > 0.075 + 0.05 * n + 0.32 * np.abs(q[:, 0])) | (q[:, 1] < 0.62 + 0.04 * n), "belly")
    a.add(up(trunk), coat, name="trunk", rough=0.10, grain=(14, 5, 14))
    p, nn = spread(trunk, 70, lambda q: ((q[:, 2] > 0.12) & (q[:, 1] > 0.92) & (q[:, 1] < 1.24)) * 1.0, seed=2)
    a.add(up(tufts(p, nn, V(0, -1, 0.15), 0.13, 0.034, lift=0.32, seed=3)), "belly", rough=0.04, name="ruff")
    p, nn = spread(trunk, 60, lambda q: ((q[:, 2] < -0.18) & (q[:, 1] < 1.0) & (q[:, 1] > 0.62)) * 1.0, seed=4)
    a.add(up(tufts(p, nn, V(0, -0.8, -0.6), 0.12, 0.036, lift=0.28, seed=5)), "fur", rough=0.04, name="ruff")

    # Head: round skull, short pointed muzzle.
    H = V(0, 1.45, 0.27)
    T = rot((0, 1, 0), 24) @ rot((0, 0, 1), -7) @ rot((1, 0, 0), -4) if hero else rot((0, 1, 0), -4) @ rot((1, 0, 0), 3)
    h = lambda x, y, z: H + T @ V(x, y, z)
    k = Blob(0.07)
    k.ell(h(0, 0, 0), (0.225, 0.205, 0.245), R=T)
    k.cone(h(0, -0.045, 0.14), 0.135, h(0, -0.105, 0.385), 0.062)
    k.ell(h(0.125, -0.085, 0.12), (0.10, 0.085, 0.12), R=T).ell(h(-0.125, -0.085, 0.12), (0.10, 0.085, 0.12), R=T)
    k.ell(h(0.17, 0.075, 0.10), (0.075, 0.06, 0.09), R=T, k=0.04).ell(h(-0.17, 0.075, 0.10), (0.075, 0.06, 0.09), R=T, k=0.04)
    head = k.mesh(0.018)

    def face(P):
        q = (back(P.p) - H) @ T
        n = noise(q, 12) - 0.5
        out = P.full("fur")
        P.pick(out, (q[:, 1] < -0.075 + 0.03 * n - 0.10 * smooth(0.18, 0.40, q[:, 2])) & (q[:, 2] > -0.12), "belly")
        P.pick(out, (np.abs(q[:, 0]) < 0.016 * smooth(-0.04, 0.06, q[:, 2])) & (q[:, 1] > 0.05) & (q[:, 2] < 0.17) & (q[:, 2] > -0.04), "dark")   # thin line over the brow
        return out
    a.add(up(head), face, name="head", rough=0.08, grain=(16, 6, 16))
    nose = h(0, -0.095, 0.425)
    a.add(up(ball(nose, (0.046, 0.036, 0.034), T, n=16)), "dark", gloss=1.2, group="nose", name="head")
    for s in (-1, 1):
        R = T @ look((s * 0.80, 0.16, 0.58))
        c = h(s * 0.185, 0.055, 0.125)
        a.add(up(ball(c, 0.070, R)), eye_bead, gloss=1.4, group=f"eye{s}")
        a.add(up(lid(c, 0.070, R, tilt=24, open_=0.46)), "fur", group=f"lid{s}")
        for j in range(3):                    # whiskers
            w0 = h(s * 0.085, -0.065 - 0.014 * j, 0.31 - 0.02 * j)
            dr = T @ unit(V(s * 1.0, 0.34 - 0.24 * j, 0.10 - 0.16 * j))
            L = 0.27 - 0.03 * abs(j - 1)
            a.add(up(loft([w0, w0 + dr * L * 0.5 + V(0, 0.01, 0), w0 + dr * L + V(0, -0.03, 0)], [0.0045, 0.0035, 0.001], n=10, m=5)), "dark", group=f"wh{s}", line=False, name="whisker")
        pc, nc = spread(head, 9, lambda q, s=s: ((((q - h(s * 0.20, -0.09, 0.02)) ** 2).sum(1) < 0.012)) * 1.0, seed=6 + s)
        a.add(up(tufts(pc, nc, T @ V(s * 0.8, -0.5, -0.5), 0.12, 0.032, lift=0.3, seed=8)), "belly", rough=0.04, name="head")

    # Ear sails: a bowl of three folds on a rolled base, each turned on its own.
    spec = {1: (V(0.50, 1.0, -0.08), V(-0.10, 0.10, 1.0), 1.06), -1: (V(-0.66, 1.0, -0.12), V(-0.80, 0.05, 0.46), 1.00)}
    if hero:
        spec = {1: (V(0.40, 1.0, -0.02), V(0.10, 0.12, 1.0), 1.06), -1: (V(-0.50, 1.0, -0.20), V(-0.70, 0.10, 0.62), 1.00)}
    for s in (-1, 1):
        d, nr, L = spec[s]
        d = T @ unit(d)
        e = unit(np.cross(d, T @ nr))
        nr = np.cross(e, d)
        p0 = h(s * 0.125, 0.145, -0.075)
        Wd = 0.315

        def sail(u, v, d=d, e=e, nr=nr, p0=p0, L=L, s=s):
            x = u * 2 - 1
            w = Wd * np.sin(np.pi * np.clip(0.055 + 0.925 * v ** 0.82, 0, 1)) ** 0.72
            if s < 0:                          # an old nick in the rim
                w = np.where(x * s < 0, w * (1 - 0.30 * np.exp(-((v - 0.66) / 0.035) ** 2) * smooth(0.55, 0.95, np.abs(x))), w)
            cup = lerp(1.25, 0.42, smooth(0.0, 0.38, v)) * x * x * w
            fold = 0.046 * np.cos(3 * np.pi * x) * smooth(0.06, 0.30, v) * (1 - 0.55 * v)
            roll = 0.030 * smooth(0.82, 1.0, np.abs(x)) * smooth(0.2, 0.5, v)
            return p0 + d * (v * L)[:, None] + e * (x * w * (1 - 0.06 * np.abs(x)) + 0.05 * s * v ** 2)[:, None] + nr * (cup + fold - roll - 0.17 * v ** 2.2)[:, None]
        m = skin(sail, 49, 80)
        mid = m.n[24 * 80 + 40] @ nr > 0

        def redside(P, mid=mid):
            x, v = P.u * 2 - 1, P.v
            ax = np.abs(x)
            inside = ~P.back if mid else P.back
            out = P.full("fur")
            rim = (ax > 0.84 - 0.05 * np.sin(v * 40)) | (v < 0.10) | (v > 0.975)
            P.pick(out, inside & ~rim, "ear")
            vein = (ax < 0.022 * (1.5 - v)) | (np.abs(ax - 0.36 - 0.12 * v) < 0.014 * (1.3 - v))
            twig = (np.abs((v * 6.5 - ax * 1.7) % 1 - 0.5) < 0.035) & (ax > 0.03) & (ax < 0.80) & (v > 0.14)
            P.pick(out, inside & ~rim & (vein | twig) & (v < 0.93), "dark")
            P.pick(out, ~inside & (np.abs(ax - 0.36) < 0.02) & (v > 0.12) & (v < 0.85), "belly")      # the folds show on the back
            return P.pick(out, v > 0.935 - 0.03 * np.cos(x * 3), "dark")
        a.add(up(m), redside, group=f"ear{s}", name=f"ear{s}", gloss=0.4)
        pe, ne = spread(head, 8, lambda q, p0=p0: (((q - p0) ** 2).sum(1) < 0.014) * 1.0, seed=3 + s)
        a.add(up(tufts(pe, ne, d, 0.09, 0.030, lift=0.35, seed=9)), "belly", rough=0.04, name="head")

    # Tiny front paws, held under the chin.
    for s in (-1, 1):
        sh, el = V(s * 0.19, 1.13, 0.13), V(s * 0.285, 0.95, 0.20)
        wr = V(s * 0.17, 0.93 + (0.05 if hero and s > 0 else 0), 0.40)
        arm = Blob(0.03).cone(sh, 0.075, el, 0.052).cone(el, 0.05, wr, 0.036).ell(wr + V(0, -0.01, 0.03), (0.042, 0.032, 0.05))
        for j in (-1, 0, 1):
            arm.cone(wr + V(j * 0.022, -0.015, 0.05), 0.016, wr + V(j * 0.036, -0.075, 0.10), 0.009, k=0.012)
        a.add(up(arm.mesh(0.012)), lambda P, wr=wr: P.pick(P.full("fur"), np.linalg.norm(back(P.p) - wr - V(0, -0.03, 0.05), axis=1) < 0.085, "dark"), group=f"arm{s}", name=f"arm{s}", rough=0.06)

    # Jumping legs folded in a Z: thigh forward, thin shin back, long foot forward, only the toes on the sand.
    for s in (-1, 1):
        hip, knee = V(s * 0.20, 0.84, -0.14), V(s * 0.415, 0.72, 0.26)
        ank, toe = V(s * 0.37, 0.39, -0.33), V(s * 0.33, 0.055, 0.25)
        if hero and s > 0:                      # pushing off
            knee, ank, toe = V(s * 0.45, 0.70, 0.22), V(s * 0.42, 0.40, -0.40), V(s * 0.40, 0.055, 0.14)
        if hero and s < 0:                      # pulled up for the next hook
            hip, knee, ank, toe = W(hip), V(s * 0.40, 0.98, 0.34), V(s * 0.40, 0.64, -0.10), V(s * 0.38, 0.30, 0.42)
        ft = unit((toe - ank) * V(1, 0, 1))
        flat = toe[1] < 0.1
        tips = []
        leg = Blob(0.045).cone(hip, 0.205, lerp(hip, knee, 0.55), 0.165).cone(lerp(hip, knee, 0.55), 0.165, knee, 0.095)
        leg.cone(knee, 0.085, ank, 0.046, k=0.03).ell(ank, 0.062, k=0.03).cone(ank, 0.050, toe, 0.052, k=0.025)
        for j in (-1, 0, 1):
            side = np.cross(V(0, 1, 0), ft)
            tp = toe + ft * (0.20 - 0.03 * abs(j)) + side * j * 0.075 + V(0, -0.02 if flat else -0.10, 0)
            leg.cone(toe + side * j * 0.02, 0.038, tp, 0.028, k=0.02)
            tips.append(tp)
        if flat:
            leg.ground()

        def sock(P, knee=knee, ank=ank, toe=toe, hip=hip):
            n = noise(P.p, 12) - 0.5
            out = P.full("fur")
            d1, t1 = seg(P.p, knee, ank)
            P.pick(out, (d1 < 0.095) & (t1 > 0.30 + 0.2 * n), "belly")
            d2, t2 = seg(P.p, ank, toe + unit(toe - ank) * 0.3)
            return P.pick(out, d2 < 0.070 + 0.012 * n, "dark")
        a.add(leg.mesh(0.018), sock, group=f"leg{s}", name=f"leg{s}", rough=0.10, grain=(14, 6, 14))
        for tp in tips:                          # short blunt claws
            a.add(loft([tp, tp + ft * 0.04 + V(0, -0.005, 0), tp + ft * 0.075 + V(0, -0.02, 0)], [0.018, 0.013, 0.003], n=6, m=6), "belly", group=f"leg{s}", line=False, name=f"leg{s}")
        # Hair soles: a fringe under the whole foot.
        ax = unit(toe - ank)
        side = unit(np.cross(V(0, 1, 0), ax))
        dn = unit(V(0, -1, 0) - ax * (V(0, -1, 0) @ ax))
        for f in np.linspace(0.20, 1.22, 11):
            q = lerp(ank, toe, f) if f <= 1 else toe + ft * 0.22 * (f - 1) / 0.22
            for j in (-1, 1):
                g = unit(side * j * 0.45 + dn * 0.55 - ax * 0.80 + rng.normal(size=3) * 0.14)
                if flat and f > 0.86:
                    g = unit(side * j + V(0, -0.15, 0) - ft * 0.3)
                Lh = 0.125 * rng.uniform(0.7, 1.25)
                a.add(loft([q + side * j * 0.03, q + g * Lh * 0.55, q + g * Lh + V(0, -0.012, 0)], [0.024, 0.034, 0.0], [0.009, 0.009, 0.0], up=ax, n=6, shape="blade", tip=False), "belly", group=f"sole{s}{j}", line=int(f * 100) % 2 == 0, name=f"leg{s}")
        # Fur on the haunch.
        pm = Blob(0.045).cone(hip, 0.205, lerp(hip, knee, 0.55), 0.165).cone(lerp(hip, knee, 0.55), 0.165, knee, 0.095).mesh(0.04)
        ph, nh = spread(pm, 26, lambda q, s=s, hip=hip, knee=knee: ((q[:, 0] * s > hip[0] * s + 0.06) & (q[:, 1] < lerp(hip, knee, 0.5)[1] + 0.02)) * 1.0, seed=12 + s)
        a.add(tufts(ph, nh, unit(hip - knee) + V(0, -0.8, 0), 0.11, 0.034, lift=0.28, seed=13), "fur", rough=0.04, name=f"leg{s}")

    # Thin tail: props the stance, then swings out sideways so the tuft shows from the front.
    if hero:
        tl = [W((0, 0.74, -0.44)), V(-0.06, 0.48, -0.88), V(0.16, 0.36, -1.30), V(0.62, 0.52, -1.52), V(0.98, 0.92, -1.44), V(1.12, 1.34, -1.22)]
    else:
        tl = [V(0, 0.74, -0.44), V(0.02, 0.42, -0.90), V(0.12, 0.14, -1.36), V(0.46, 0.09, -1.72), V(0.80, 0.28, -1.74), V(0.98, 0.66, -1.58)]
    a.add(loft(tl, [0.060, 0.040, 0.030, 0.026, 0.024, 0.020], n=60, m=10), lambda P: P.pick(P.pick(P.full("fur"), np.sin(2 * np.pi * P.u + 1.2) < -0.55, "belly"), P.v > 0.80, "belly"), group="tail", name="tail")
    cc = spline(tl, 80)
    for i in range(58, 80):                  # the tuft: a flat flag in two rows, pale at the root, dark to the tip
        dd = unit(cc[i] - cc[i - 1])
        f = (i - 58) / 21
        g0 = unit(np.cross(dd, V(0.45, 0, 1)))
        for j in (-1, 1):
            g = rot(dd, rng.uniform(-9, 9)) @ g0 * j
            Lt = 0.23 * math.sin(math.pi * (0.10 + 0.62 * f)) ** 0.8 * rng.uniform(0.9, 1.1) + 0.03
            tip = cc[i] + unit(g * (1 - 0.75 * f) + dd * (0.7 + 1.2 * f)) * Lt
            a.add(loft([cc[i], lerp(cc[i], tip, 0.5) + g * 0.015, tip], [0.016, 0.030, 0.0], [0.010, 0.012, 0.0], up=np.cross(dd, g), n=7, shape="blade", tip=False),
                  "dark" if f > 0.20 else "belly", group=f"tuft{j}{i % 2}", name="tail", line=True)
    return a
