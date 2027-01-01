from starsea_kit import *

INFO = dict(
    name="Shelluna", rarity="selten", kind="Schwimmer, Mondschildkröte", dark=True, ship=True,
    air=("#3f7f78", "#1d3f4c", "#0a1424"),
    labels=dict(shell="Panzer", crater="Krater, Bauch", skin="Haut", dust="Auswurf, Ränder", glow="Kratermoos (Signal)"),
    profile=["Eine Meeresschildkröte des Alls mit einem halbkugeligen Panzer, auf dem sich über Jahrhunderte Mondstaub und Einschläge gesammelt haben.",
             "Die Vorderflossen sind lang wie Flügel, der kleine Kopf mit Schnabel hängt an einem faltigen Hals tief vor dem Panzer.",
             "Sie macht einen Flossenschlag und gleitet dann lange, weicht jedem aus und nickt, bevor sie weiterschwimmt."],
    mark="Ihr Panzer ist ein kleiner Mond: echte Krater mit hellen Auswurfstrahlen, und nur auf den Kraterböden glimmt Moos.",
    motion=[("Vorderflossen, innen und außen", "Ein langer Schlag wie ein Flügel, dann lange gleiten. Bei Scheu unter den Panzer gelegt."),
            ("Kopf am faltigen Hals", "Neigt sich zur Seite, um dich mit einem Auge anzusehen. Nickt vor dem Weiterschwimmen."),
            ("Hinterflossen", "Steuern wie Ruder, stehen beim Gleiten still.")],
    fit=(0, 6.0), sizes=[("Panzer", "shell"), ("Bauchplatte", "plate"), ("Kopf mit Hals", "head"), ("Vorderflosse", "fl1"), ("Hinterflosse", "hf1"), ("Großer Krater", (1.0, 0.15, 1.0))],
    catch=dict(cover="mond", text="Am Kraterrand liegt ein runder Hügel mehr als gestern. Dann schiebt sich unten ein Kopf heraus, und der Hügel hebt eine Flosse.", yaw=30, pitch=8, size=1.0, sink=0.50, edge=0.40, gap=0.5, seed=5),
    hero=dict(yaw=36, pitch=12, eye=17))

RS = V(1.08, 0.98, 1.22)        # half axes of the shell dome
#           direction on the dome      radius  depth  moss  rays
CRATERS = [((-0.42, 0.80, 0.30), 0.44, 0.30, 1, 11),
           ((0.55, 0.62, -0.38), 0.25, 0.32, 1, 7),
           ((0.30, 0.55, 0.78), 0.19, 0.34, 1, 0),
           ((0.78, 0.45, 0.35), 0.15, 0.34, 0, 0),
           ((-0.30, 0.50, -0.80), 0.22, 0.32, 0, 6),
           ((-0.85, 0.42, -0.22), 0.16, 0.34, 0, 0),
           ((0.05, 0.93, -0.35), 0.11, 0.36, 0, 0),
           ((0.20, 0.96, 0.22), 0.075, 0.38, 0, 0),
           ((-0.72, 0.40, 0.62), 0.10, 0.36, 0, 0),
           ((0.85, 0.35, -0.42), 0.085, 0.36, 0, 0),
           ((-0.10, 0.45, 0.93), 0.085, 0.36, 0, 0),
           ((0.48, 0.40, -0.85), 0.10, 0.36, 0, 0),
           ((-0.62, 0.62, -0.50), 0.07, 0.38, 0, 0),
           ((0.62, 0.78, 0.12), 0.06, 0.38, 0, 0),
           ((-0.05, 0.75, 0.68), 0.055, 0.38, 0, 0)]
CR = [(unit(V(*d)), r, dp, moss, rays) for d, r, dp, moss, rays in CRATERS]


def crat(q):
    """For points on the dome: nearest crater, t = distance / radius, and the angle around its centre."""
    n = unit(q / RS)
    best = np.full(len(q), 9.0)
    idx = np.zeros(len(q), int)
    ang = np.zeros(len(q))
    for i, (c, r, dp, moss, rays) in enumerate(CR):
        d = np.arccos(np.clip(n @ c, -1, 1)) / r
        e1 = unit(np.cross(c, V(0.2, 1, 0.1)))
        e2 = np.cross(c, e1)
        m = d < best
        best[m], idx[m] = d[m], i
        ang[m] = np.arctan2(n[m] @ e2, n[m] @ e1)
    return best, idx, ang


def relief(p):
    q = p.reshape(-1, 3)
    out = np.zeros(len(q))
    n = unit(q / RS)
    for i, (c, r, dp, moss, rays) in enumerate(CR):
        t = np.arccos(np.clip(n @ c, -1, 1)) / r
        bowl = -dp * r * smooth(1.0, 0.62, t)
        rim = 0.42 * dp * r * np.exp(-((t - 1.06) / 0.17) ** 2)
        peak = 0.45 * dp * r * np.exp(-(t / 0.16) ** 2) if r > 0.4 else 0
        out += bowl + rim + peak
    out += 0.012 * (noise(q, 7, 3) - 0.5)
    return out.reshape(p.shape[:-1])


def build(pose):
    a = Animal(dict(shell="#9FA3A6", crater="#6E7277", skin="#3F5C54", dust="#D3D6D2"), glow="#7CCFB0")
    a.hot, a.hotc = 0.35, "#E9FFF2"
    hero = pose == "hero"
    rng = np.random.default_rng(7)

    # Shell: a dome with a thick lip, craters pressed in, no scutes.
    b = Blob(0.10)
    b.ell((0, 0, 0), RS)
    b.ell((0, -0.02, 0.0), (1.22, 0.16, 1.36), k=0.10)
    cut(b, (0, -1, 0), 0.12, k=0.03)
    b.bump = relief

    def moon(P):
        q = P.rest
        t, i, ang = crat(q)
        out = P.full("shell")
        mare = noise(q, 1.5, 4)
        P.pick(out, (mare > 0.60) & (q[:, 1] > 0.12), "crater")             # old dark plains
        rays = np.array([c[4] for c in CR])[i]
        moss = np.array([c[3] for c in CR])[i]
        k = np.maximum(rays, 1)
        seedy = noise(np.stack([np.round(ang * k / (2 * np.pi)), i * 3.0, i * 0.0], -1), 1.7, 2)
        ray = (np.abs(((ang * k / (2 * np.pi)) % 1) - 0.5) < 0.16 / np.maximum(t, 1)) & (t < 1.5 + 2.2 * seedy) & (rays > 0)
        P.pick(out, ray & (t > 1.1) & (q[:, 1] > 0.0), "dust")
        P.pick(out, (np.abs(t - 1.04) < 0.05 + 0.07 * (np.cos(ang - 2.2) > -0.2)), "dust")                     # raised rim
        P.pick(out, t < 0.90, "crater")
        P.pick(out, (t < 0.13) & (np.array([c[1] for c in CR])[i] > 0.4), "dust")
        m = noise(q, 9, 6) + 0.25 * (0.7 - t)
        P.pick(out, (t < 0.68) & (moss > 0) & (m > 0.44), "glow")
        P.pick(out, q[:, 1] < -0.02 + 0.03 * np.sin(np.arctan2(q[:, 0], q[:, 2]) * 24), "crater")   # worn lip
        return out
    a.add(b.mesh(0.026), moon, name="shell", rough=0.10, grain=(5, 5, 5))

    # Moss stands in short tufts on the three mossy floors.
    for i, (c, r, dp, moss, rays) in enumerate(CR):
        if not moss:
            continue
        e1 = unit(np.cross(c, V(0.2, 1, 0.1)))
        e2 = np.cross(c, e1)
        for j in range(int(60 * r / 0.44) + 6):
            tt, aa = 0.62 * math.sqrt(rng.random()), rng.uniform(0, 2 * np.pi)
            if r > 0.4 and tt < 0.2:
                continue
            n = unit(c + (e1 * math.cos(aa) + e2 * math.sin(aa)) * math.tan(tt * r))
            p = n * RS / np.linalg.norm(n / RS * RS / RS) * 1.0
            p = n / np.linalg.norm(n / RS)
            p = p - n * (dp * r * 0.98)
            L = rng.uniform(0.035, 0.075)
            d = unit(n + rng.normal(size=3) * 0.35)
            a.add(loft([p, p + d * L * 0.6, p + d * L], [0.016, 0.018, 0.004], n=5, m=5), "glow", group=f"moss{i}", line=False)
        top = c / np.linalg.norm(c / RS)
        a.lamp(top + c * 0.10, r * 1.9, 0.55)

    # Belly plate.
    pl = Blob(0.08).ell((0, -0.22, 0.0), (0.98, 0.22, 1.10))
    pl.bump = lambda p: -0.018 * (np.exp(-(p[..., 0] / 0.03) ** 2) + np.exp(-((np.abs(p[..., 2]) - 0.45) / 0.03) ** 2))
    a.add(pl.mesh(0.03), lambda P: P.pick(P.full("crater"), (np.abs(P.rest[:, 0]) < 0.02) | (np.abs(np.abs(P.rest[:, 2]) - 0.45) < 0.02), "skin"), name="plate", rough=0.08)

    # Head: small, beaked, on a long wrinkled neck that dips below the shell.
    look_ = 1.0 if hero else 0.0
    H = V(0.26 * look_, -0.60 + 0.08 * look_, 1.86)
    T = rot((0, 0, 1), 34 * look_) @ rot((0, 1, 0), 26 * look_) @ rot((1, 0, 0), 3)
    h = lambda x, y, z: H + T @ V(x, y, z)
    neck = [V(0, -0.20, 0.80), V(0.02 * look_, -0.42, 1.14), V(0.10 * look_, -0.62, 1.44), h(0, -0.03, -0.20)]
    k = Blob(0.07)
    k.chain(neck, [0.30, 0.24, 0.20, 0.19])
    k.ell(h(0, 0.02, 0.0), (0.25, 0.215, 0.28), R=T)
    k.cone(h(0, 0.0, 0.16), 0.17, h(0, -0.04, 0.38), 0.095, k=0.05)            # upper beak
    k.cone(h(0, -0.04, 0.38), 0.080, h(0, -0.165, 0.43), 0.028, k=0.03)        # hook
    k.cone(h(0, -0.15, 0.02), 0.12, h(0, -0.155, 0.30), 0.055, k=0.035)        # lower jaw
    nc = spline(neck, 60)

    def along_neck(q):
        d = np.linalg.norm(q[:, None, :] - nc[None, ::3, :], axis=2)
        return d.argmin(1) * 3 / 59.0, d.min(1)

    def wr(p):
        q = p.reshape(-1, 3)
        j, d = along_neck(q)
        on = (d < 0.36) * smooth(0.97, 0.86, j)
        return (on * 0.030 * (np.abs(np.sin(j * 30 + 1.5 * np.sin(q[:, 0] * 8))) - 0.6)).reshape(p.shape[:-1])
    k.bump = wr

    def face(P):
        q = (P.rest - H) @ T
        out = P.full("skin")
        j, d = along_neck(P.rest)
        P.pick(out, (np.abs(np.sin(j * 30 + 1.5 * np.sin(P.rest[:, 0] * 8))) < 0.085) & (j > 0.12) & (j < 0.86) & (q[:, 2] < -0.2), "ink")
        P.pick(out, (q[:, 2] > 0.33 - 0.45 * q[:, 1]) | ((q[:, 1] < -0.125) & (q[:, 2] > 0.04)), "crater")   # horn of the beak
        P.pick(out, (np.abs(q[:, 1] + 0.118 - 0.12 * np.maximum(0, q[:, 2] - 0.28)) < 0.009) & (q[:, 2] > 0.0) & (q[:, 2] < 0.40), "ink")   # mouth line, level
        return out
    a.add(k.mesh(0.018), face, name="head", rough=0.10, grain=(9, 9, 9), gloss=0.3)
    for s in (-1, 1):
        R = T @ look((s * 0.80, 0.10, 0.60))
        c = h(s * 0.185, 0.060, 0.105)
        a.add(ball(c, 0.088, R), eye_level("crater", size=0.30), gloss=2.0, group=f"eye{s}")
        a.add(lid(c, 0.088, R, tilt=-8, open_=0.45, thick=1.14), "skin", group=f"lid{s}")
        a.add(ball(h(s * 0.05, 0.085, 0.36), 0.008, n=8), "ink", group=f"nose{s}", line=False)

    # Front flippers: long wings in two parts, stiff leading edge, soft trailing edge.
    def flipper(up=0.0, fwd=0.0, fold=0.0):
        r0 = V(0.80, -0.20, 0.72)
        e = r0 + V(0.70, -0.16 + 0.50 * up, 0.26 + 0.25 * fwd)
        w = e + V(0.78, 0.10 + 0.75 * up - 0.10 * fold, -0.22 + 0.20 * fwd)
        t = w + V(0.50, 0.30 + 0.42 * up - 0.22 * fold, -0.86 + 0.15 * fwd)
        pts = [r0 - V(0.25, 0, 0.05), r0, e, w, t]
        m = loft(pts, [0.17, 0.22, 0.36, 0.44, 0.04], [0.12, 0.13, 0.10, 0.060, 0.014], up=V(-0.45 * up, 1, 0), n=60, m=26,
                 mod=lambda v, u: 1 + 0.045 * np.cos(v * 58) * (np.cos(2 * np.pi * u) < -0.2) * (v > 0.3))

        def paint(P):
            x = np.cos(2 * np.pi * P.u)            # +1 leading edge, -1 trailing edge
            out = P.full("skin")
            f1, f2, cid = cells(np.stack([P.v * 9.0, x * 1.6, np.sin(2 * np.pi * P.u) * 0.4], -1), 1.0, 3)
            lead = x > 0.30 - 0.25 * P.v
            P.pick(out, lead & (P.v > 0.16), "crater")
            P.pick(out, lead & (f2 - f1 < 0.09) & (P.v > 0.16), "skin")
            P.pick(out, (x > 0.93) & (P.v > 0.30), "shell")                        # moon dust settles on the leading edge
            P.pick(out, (x < -0.2) & (np.cos(P.v * 58) < -0.86) & (P.v > 0.3), "ink")
            P.pick(out, (np.abs(P.v - 0.50) < 0.006) & (x > -0.6), "ink")          # joint between inner and outer part
            return out
        return m, paint
    for s in (-1, 1):
        if hero:
            m, paint = flipper(up=0.75, fwd=0.4) if s > 0 else flipper(up=-0.28, fwd=-0.1, fold=0.3)
        else:
            m, paint = flipper(up=-0.10)
        a.add(m if s > 0 else m.mirrored(), paint, name=f"fl{s}", group=f"fl{s}", rough=0.10, gloss=0.25)

    # Hind flippers: short rudders.
    for s in (-1, 1):
        sw = (0.25 if s > 0 else -0.15) if hero else 0
        r0 = V(0.62, -0.22, -0.82)
        pts = [r0 - V(0.2, 0, -0.15), r0, r0 + V(0.34 + sw * 0.4, -0.06, -0.38), r0 + V(0.52 + sw, -0.04 + 0.1 * sw, -0.86)]
        m = loft(pts, [0.13, 0.16, 0.24, 0.04], [0.10, 0.10, 0.06, 0.015], up=(0, 1, 0), n=36, m=20, mod=lambda v, u: 1 + 0.05 * np.cos(v * 40) * (v > 0.35))
        pf = lambda P: P.pick(P.pick(P.full("skin"), (np.cos(P.v * 40) < -0.88) & (P.v > 0.35), "ink"), (np.cos(2 * np.pi * P.u) < -0.35) & (P.v > 0.45) & (noise(np.stack([P.v * 7, P.u * 3, P.u * 0], -1), 1.0, 5) > 0.5), "crater")
        a.add(m if s > 0 else m.mirrored(), pf, name=f"hf{s}", group=f"hf{s}", rough=0.10)
    # Stub tail.
    a.add(loft([V(0, -0.20, -1.0), V(0, -0.24, -1.32), V(0.05 if hero else 0, -0.22, -1.52)], [0.12, 0.08, 0.01], [0.10, 0.06, 0.01], n=14, m=12), "skin", name="tail", group="tail")

    if hero:
        turn(a, rot((0, 0, 1), -14) @ rot((1, 0, 0), -8))
        dust(a, rng, 26, (-2.6, -0.6, -1.8), (2.6, 1.8, 1.0))
    return settle(a)
