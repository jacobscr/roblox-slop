from starsea_kit import *

INFO = dict(
    name="Saturnip", rarity="episch", kind="Schweber, Kreisel mit Ring", dark=True, ship=True,
    air=("#3f6a7a", "#1c2f4a", "#090d1c"),
    labels=dict(body="Körper", band="Querbänder", ring="Ringschuppen", root="Wurzelfäden", glow="Bandglut (Signal)"),
    profile=["Ein rübenförmiger Schweber, der sich langsam dreht und sich nach unten zu einem Bündel Wurzelfäden verjüngt.",
             "Seine Haut liegt in Querbändern aus groben Schuppen, und was er davon abstößt, hält er mit Magnetfeldern als Ring um sich fest.",
             "Die zwei Kegelaugen über dem Ring drehen sich einzeln, eines schaut zu dir und eines prüft, ob der Ring noch sitzt."],
    mark="Er trägt einen schiefen, breiten Ring aus eigenen Schuppen und Staub. Der Ring hat eine Lücke und wird von innen von einem Glutband beleuchtet.",
    motion=[("Ring auf eigener, gekippter Achse", "Dreht schneller als der Körper und gegenläufig, schwappt beim Anhalten nach. Bei Scheu eng am Körper."),
            ("Zwei Kegelaugen", "Drehen sich einzeln. Bei Neugier kippt er den Ring wie einen Hut."),
            ("Fünf Wurzelfäden", "Hängen nach und verdrehen sich mit der Drehung des Körpers.")],
    fit=(0, 5.5), sizes=[("Körper", "body"), ("Ring", "ring"), ("Ringschuppe, außen", (0.55, 0.06, 0.36)), ("Lücke im Ring", (1.1, 0.1, 1.2)), ("Kegelauge", "cone1"), ("Wurzelfäden", "roots"), ("Glutband", (2.0, 0.75, 2.0))],
    catch=dict(cover="brocken", text="Zwischen den Brocken dreht sich eine helle Scheibe, die zu ordentlich ist für Geröll. Dann schaut über ihr ein Kegelauge hervor, und das zweite sucht dich noch.", yaw=30, pitch=10, size=1.0, sink=0.50, edge=0.40, gap=0.5, seed=7),
    hero=dict(yaw=32, pitch=14, eye=15))

YP = [0.55, 0.80, 1.10, 1.45, 1.80, 2.10, 2.38, 2.60, 2.76, 2.84]
RP = [0.07, 0.22, 0.47, 0.70, 0.83, 0.88, 0.80, 0.60, 0.32, 0.0]
NB = 10


def prof(y):
    c = spline(np.stack([YP, RP], -1), 300)
    return np.interp(y, c[:, 0], c[:, 1])


def build(pose):
    a = Animal(dict(body="#B9833B", band="#7D5129", ring="#DCC69A", root="#9A5380"), glow="#F08CC8")
    a.cast, a.hot, a.hotc = "#E77FBE", 0.45, "#FFE3F2"
    hero = pose == "hero"
    rng = np.random.default_rng(11)
    C = V(0, 1.50, 0)                                                        # where the ring plane crosses the body axis
    RR = (rot((0, 0, 1), 4) @ rot((1, 0, 0), 15)) if hero else (rot((0, 0, 1), 9) @ rot((1, 0, 0), 16))
    nrm = RR @ V(0, 1, 0)

    # Body: a turnip in skirts of coarse scales, each band overlaps the next one down.
    def surf(u, v):
        y = YP[0] + (YP[-1] - YP[0]) * v
        f = ((1 - v) * NB) % 1
        row = np.floor((1 - v) * NB)
        r = prof(y) * (1 + 0.075 * smooth(0.12, 0.80, f) - 0.085 * smooth(0.86, 0.97, f)) + 0.016 * np.cos(u * 2 * np.pi * 13 + np.pi * row) * smooth(0.45, 0.85, f) * (v > 0.12) * (v < 0.93)
        t = u * 2 * np.pi
        return np.stack([np.sin(t) * r, y, np.cos(t) * r], -1)

    def bands(P):
        f = ((1 - P.v) * NB) % 1
        row = np.floor((1 - P.v) * NB)
        out = P.full("body")
        P.pick(out, f > 0.80, "band")
        lap = np.abs((P.u * 13 + 0.5 * row) % 1 - 0.5)
        P.pick(out, (lap < 0.035) & (f > 0.42) & (P.v > 0.12) & (P.v < 0.93), "band")                 # slits between the scales of a skirt
        loose = noise(np.stack([np.floor(P.u * 13 + 0.5 * row), row, row * 0], -1), 1.9, 4)
        P.pick(out, (loose > 0.66) & (f > 0.30) & (f < 0.80) & (lap > 0.06) & (P.v > 0.2) & (P.v < 0.9), "ring")   # pale scales, about to come off
        d = (P.rest - C) @ nrm
        P.pick(out, np.abs(d) < 0.135, "band")
        P.pick(out, np.abs(d) < 0.085, "glow")
        P.pick(out, P.v > 0.955, "band")
        return out
    a.add(skin(surf, 150, 170, closed=True), bands, name="body", group="body", rough=0.08, grain=(8, 3, 8), gloss=0.5)
    for i in range(10):
        t = 2 * np.pi * i / 10
        p = C + RR @ V(math.sin(t), 0, math.cos(t)) * 1.02
        a.lamp(p, 1.0, 0.8)

    # Crown: blunt stubs like the cut top of a root.
    for i in range(8):
        t, r = (2 * np.pi * i / 7, 0.21) if i < 7 else (0, 0)
        p = V(math.sin(t) * r, 2.76 - 0.08 * (r > 0), math.cos(t) * r)
        d = unit(V(math.sin(t) * 0.55 * (r > 0), 1, math.cos(t) * 0.55 * (r > 0)))
        L = (0.26 if r == 0 else 0.15 + 0.05 * math.sin(i * 2.2))
        a.add(prism(p - d * 0.06, p + d * L, 0.085 if r else 0.10, sides=7, spin=i, cap=0.03, taper=0.8, seed=i), lambda P: P.pick(P.full("band"), P.v > 0.999, "ring"), group=f"crown{i}", name="crownstub")

    # Two cone eyes above the ring, each turning on its own.
    aims = ((V(0.55, -0.05, 0.85), V(-0.30, 0.75, 0.35)) if hero else (V(0.42, 0.12, 0.9), V(-0.42, 0.12, 0.9)))
    for s, aim in zip((1, -1), aims):
        t = s * 0.66
        y = 2.30
        base = V(math.sin(t) * prof(y), y, math.cos(t) * prof(y)) * V(0.93, 1, 0.93)
        d = unit(aim)
        tipc = base + d * 0.40
        a.add(loft([base - d * 0.10, base + d * 0.10, base + d * 0.30, tipc], [0.30, 0.25, 0.17, 0.115], n=40, m=24, mod=rings(6, depth=0.14), tip=False),
              lambda P: P.pick(P.pick(P.full("body"), (P.v * 6) % 1 > 0.80, "band"), P.v > 0.965, "band"), name=f"cone{s}", group=f"cone{s}", gloss=0.4)
        a.add(ball(tipc - d * 0.035, 0.105, look(d)), eye_ring("root", pupil=0.50, rim=0.10), gloss=2.0, name=f"cone{s}", group=f"eye{s}")

    # The ring: rows of shed scales and dust on a tilted plane of its own, with one gap.
    gap = math.radians(100 if hero else 112)
    def scale(pos, ang, L, W, tilt, roll, tag):
        def fn(u, v):
            t = u * 2 * np.pi
            rr = v * (1 + 0.22 * np.cos(t) + 0.06 * np.cos(3 * t))
            return np.stack([np.cos(t) * rr * L, 0.16 * W * (1 - v ** 2), np.sin(t) * rr * W], -1)
        m = skin(fn, 14, 5)
        Q = rot((0, 1, 0), -math.degrees(ang)) @ rot((0, 0, 1), tilt) @ rot((1, 0, 0), roll)
        m.v, m.n = m.v @ Q.T + pos, m.n @ Q.T
        m.v, m.n = m.v @ RR.T + C, m.n @ RR.T
        m.tag[:] = tag
        return m

    def flake(P):
        out = P.full("ring")
        P.pick(out, P.tag > 0.80, "body")                                   # fresh ones still have the colour of the skin
        t = np.cos(P.u * 2 * np.pi)
        P.pick(out, (t < -0.55) & (P.v > 0.45), "band")                     # root end
        P.pick(out, (np.abs(np.sin(P.u * 2 * np.pi)) < 0.10) & (P.v > 0.25) & (t > -0.5), "band")    # keel
        return out
    n = 0
    for row, (r0, L, W) in enumerate(((1.42, 0.17, 0.11), (1.63, 0.19, 0.125), (1.86, 0.21, 0.14), (2.10, 0.23, 0.15))):
        cnt = int(2 * np.pi * r0 / (L * 1.25))
        for j in range(cnt):
            ang = 2 * np.pi * (j + 0.5 * (row % 2) + rng.uniform(-0.12, 0.12)) / cnt
            off = (ang - gap + np.pi) % (2 * np.pi) - np.pi
            lim = 0.27 - 0.03 * row + 0.05 * rng.random()
            if abs(off) < lim or abs(((ang * 5 / (2 * np.pi)) % 1) - 0.5) > 0.485:
                continue
            r = r0 + rng.uniform(-0.03, 0.03)
            stray = abs(off) < lim + 0.16
            pos = V(math.sin(ang) * r, rng.uniform(-0.03, 0.03) + (rng.uniform(-0.10, 0.10) if stray else 0), math.cos(ang) * r)
            m = scale(pos, ang, L * rng.uniform(0.85, 1.1), W * rng.uniform(0.85, 1.1), rng.uniform(-7, 9) + (rng.uniform(-40, 40) if stray else 0), rng.uniform(-10, 10) - 8, rng.random())
            a.add(m, flake, group=f"sc{int(ang * 5 / (2 * np.pi))}", name="ring", gloss=0.5, line=False)
            n += 1
    for j in range(150):                                                       # dust between the scales, a little of it drifting into the gap
        ang = rng.uniform(0, 2 * np.pi)
        off = (ang - gap + np.pi) % (2 * np.pi) - np.pi
        if abs(off) < 0.25 and rng.random() < 0.8:
            continue
        r = rng.uniform(1.25, 2.25)
        p = C + RR @ V(math.sin(ang) * r, rng.uniform(-0.05, 0.07), math.cos(ang) * r)
        a.add(ball(p, rng.uniform(0.012, 0.030), n=5), "ring" if rng.random() < 0.8 else "body", group="dust", name="ring", line=False)

    # Root threads: five, twisted by the slow spin.
    tw = 1.0 if hero else 0.35
    for i in range(5):
        t = 2 * np.pi * i / 5 + 0.4
        L = (1.25, 0.85, 1.05, 0.70, 0.95)[i]
        pts = [V(math.sin(t) * 0.05, 0.66, math.cos(t) * 0.05)]
        for k in range(1, 6):
            tt = t + tw * 0.55 * k
            rad = 0.05 + 0.10 * k - 0.006 * k * k + (0.05 * k * tw if hero else 0)
            pts.append(V(math.sin(tt) * rad + (0.06 * k * k * 0.25 if hero else 0), 0.66 - L * k / 5, math.cos(tt) * rad))
        a.add(loft(pts, [0.060, 0.048, 0.038, 0.030, 0.022, 0.010], n=40, m=10, mod=rings(9, depth=0.10)),
              lambda P: P.pick(P.pick(P.full("root"), (P.v * 9) % 1 > 0.86, "band"), P.v > 0.90, "glow"), name="roots", group=f"root{i}", gloss=0.4)
        a.lamp(pts[-1], 0.35, 0.5)
    a.add(loft([V(0, 0.80, 0), V(0, 0.66, 0), V(0, 0.58, 0)], [0.17, 0.12, 0.05], n=10, m=14), "band", group="neck", name="roots")

    if hero:
        turn(a, rot((0, 0, 1), -7) @ rot((1, 0, 0), 5), about=(0, 1.5, 0))
        dust(a, rng, 26, (-2.6, 0.0, -2.0), (2.6, 3.2, 2.4))
    return settle(a)
