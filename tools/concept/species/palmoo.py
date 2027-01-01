from ink import *

INFO = dict(
    name="Palmoo", rarity="ungewöhnlich", kind="Läufer, Höckertier mit vier Beinen",
    air=("#efd6b2", "#cfa27a", "#7e5845"),
    labels=dict(fur="Fell", pale="Höcker, Bauch", dark="Beine, Schnauze", frond="Junge Wedel (Signal)"),
    profile=["Ein schweres Höckertier mit gesenktem Kopf, in dessen Nackenhöcker Wasser liegt, und darin wurzeln sechs Wedel.",
             "Es greift mit einer rüsselartigen Oberlippe, hat breite Sohlen und dicke Knie, in der Mittagshitze klappt es die Wedel über den Rücken.",
             "Es stellt sich immer so, dass sein Schatten auch auf dich fällt."],
    motion=[("Sechs Wedel am Höcker", "Wippen nach, bei Scheu fallen sie als Vorhang vor das Gesicht."),
            ("Beine im Passgang", "Erst links beide, dann rechts beide, der Rumpf schaukelt leicht."),
            ("Hals und Oberlippe", "Der Kopf hebt sich bei Neugier, die Lippe tastet allein.")],
    fit=(1, 2.3), sizes=[("Rumpf mit Höcker", "trunk"), ("Hals mit Kopf", "neck"), ("Wedel, lang", "fr2"), ("Bein, vorn", "leg10"), ("Bein, hinten", "leg11"), ("Schwanz", "tail")],
    catch=dict(cover="trockengras", text="Im trockenen Gras steht ein grüner Fächer, der kein Strauch ist. Ein Wedel biegt sich zur Seite, dahinter schaut ein Auge.", yaw=34, pitch=5, size=0.84, sink=0.29, edge=0.32, gap=0.55),
    hero=dict(yaw=40, pitch=6), headroom=300, floor=210)


def build(pose):
    a = Animal(dict(fur="#AE744D", pale="#D8B68C", dark="#6B4532", frond="#8FA657"))
    hero = pose == "hero"
    rng = np.random.default_rng(17)
    HP = V(0, 1.52, 0.20)                      # top of the hump
    b = Blob(0.20)
    b.ell((0, 1.13, -0.42), (0.47, 0.39, 0.66))
    b.ell((0, 1.14, 0.22), (0.50, 0.40, 0.52))
    b.ell((0, 1.34, 0.16), (0.36, 0.36, 0.42))
    b.ell((0, 1.06, -0.86), (0.40, 0.37, 0.36))
    b.cone((0, 1.14, 0.45), 0.36, (0, 1.08, 0.78), 0.26)

    def coat(P):
        x, y, z = P.p.T
        n = noise(P.p, (7, 7, 7)) - 0.5
        out = P.full("fur")
        P.pick(out, (y < 0.90 + 0.14 * n), "pale")
        hump = ((z - 0.16) / 0.50) ** 2 + ((y - 1.64) / 0.34) ** 2 < 1 + 0.5 * n
        P.pick(out, hump, "pale")
        f1, f2, _ = cells(P.p, (5, 5, 5), 3)
        return P.pick(out, hump & (f2 - f1 < 0.07), "fur")
    trunk = b.mesh(0.032)
    a.add(trunk, coat, name="trunk", rough=0.14, grain=(16, 5, 16))

    # Neck sinks deep into the chest, the head hangs low and free between the front legs.
    if hero:
        N = [V(0, 1.12, 0.66), V(0.05, 1.03, 1.02), V(0.12, 1.00, 1.26)]
        H, T = V(0.16, 1.00, 1.40), rot((0, 1, 0), 16) @ rot((1, 0, 0), 26)
    else:
        N = [V(0.04, 1.12, 0.62), V(0.42, 1.14, 0.98), V(0.84, 1.08, 1.12)]
        H, T = V(0.94, 1.08, 1.22), rot((0, 1, 0), 22) @ rot((1, 0, 0), 24)
    h = lambda x, y, z: H + T @ V(x, y, z)
    k = Blob(0.09).chain(N, [0.27, 0.185, 0.165])
    k.ell(h(0, 0.02, 0.0), (0.195, 0.185, 0.24), R=T)
    k.cone(h(0, -0.02, 0.16), 0.145, h(0, -0.05, 0.40), 0.120)
    k.ell(h(0, -0.055, 0.44), (0.150, 0.115, 0.11), R=T, k=0.05)
    for s in (-1, 1):
        k.ell(h(s * 0.135, 0.105, 0.05), (0.062, 0.05, 0.085), k=0.05)
    drop = [h(0, -0.05, 0.48), h(0.01, -0.15, 0.60), h(0.02, -0.28, 0.62), h(0.03, -0.37, 0.56)]
    k.chain(drop, [0.105, 0.088, 0.070, 0.050], k=0.05)
    k.cone(h(0, -0.15, 0.20), 0.075, h(0, -0.17, 0.40), 0.065, k=0.05)

    def face(P):
        q = (P.p - H) @ T
        n = noise(P.p, 10) - 0.5
        out = P.full("fur")
        P.pick(out, (q[:, 2] > 0.20 + 0.10 * n), "dark")
        P.pick(out, (q[:, 2] > 0.36) & (np.abs((q[:, 1] * 16 + 0.3 * np.sin(q[:, 0] * 30)) % 1 - 0.5) < 0.08) & (q[:, 1] < -0.10), "fur")
        P.pick(out, (((np.abs(q[:, 0]) - 0.075) / 0.024) ** 2 + ((q[:, 1] + 0.005) / 0.032) ** 2 < 1) & (q[:, 2] > 0.42), "ink")
        return P.pick(out, (q[:, 2] < 0.16) & (q[:, 1] < -0.10 + 0.05 * n), "pale")
    a.add(k.mesh(0.021), face, name="neck", rough=0.12, grain=(15, 6, 15))
    for s in (-1, 1):
        R = T @ rot((1, 0, 0), -26) @ look((s * 0.86, 0.10, 0.50))
        c = h(s * 0.165, 0.055, 0.090)
        a.add(ball(c, 0.062, R), eye_level("pale", size=0.24), gloss=0.8)
        a.add(lid(c, 0.062, R, tilt=18, open_=0.42), "dark")
        for j in range(3):                 # sandy folds under the eye
            r = 0.085 + 0.026 * j
            a.add(loft([c + R @ V(-r * 0.9, -r * 0.35, -0.01), c + R @ V(0, -r, 0.022), c + R @ V(r * 0.9, -r * 0.35, -0.01)], [0.006, 0.014, 0.006], n=12, m=8), "pale" if j % 2 == 0 else "fur", group=f"fo{s}{j}")
        # Long ears stand off sideways.
        e0 = h(s * 0.13, 0.12, -0.10)
        dr = V(s * 0.52, 0.09 if hero else 0.06, -0.06)
        a.add(loft([e0, e0 + dr * 0.35 + V(0, 0.03, 0), e0 + dr * 0.78 + V(0, -0.05, 0), e0 + dr * 1.08 + V(0, -0.22, 0)], [0.045, 0.085, 0.100, 0.0], [0.035, 0.030, 0.022, 0.0], up=V(0, 0.45, 1), n=18, m=18), lambda P: P.pick(P.pick(P.full("fur"), (np.sin(2 * np.pi * P.u) > 0.0) & (np.abs(np.cos(2 * np.pi * P.u)) < 0.50) & (P.v > 0.15) & (P.v < 0.78), "pale"), P.v > 0.90, "dark"), group=f"ear{s}")

    # Shaggy beard under the neck and around the hump.
    p, nn = spread(k.mesh(0.05), 46, lambda q: ((q[:, 2] < H[2] - 0.02) & (q[:, 2] > 0.70) & (q[:, 1] < np.interp(q[:, 2], [0.6, 1.2], [1.05, 0.80]))) * 1.0, seed=2)
    a.add(tufts(p, nn, V(0, -1, -0.1), 0.20, 0.040, lift=0.25, seed=5), lambda P: P.pick(P.full("fur"), P.v > 0.72, "dark"), rough=0.05)
    p, nn = spread(trunk, 84, lambda q: (np.abs(((q[:, 2] - 0.16) / 0.52) ** 2 + ((q[:, 1] - 1.62) / 0.40) ** 2 - 1) < 0.25) * 1.0, seed=7)
    a.add(tufts(p, nn, lambda q, m: unit(q - HP) + V(0, -0.35, 0), 0.17, 0.042, lift=0.30, seed=8), lambda P: P.pick(P.full("fur"), P.v > 0.74, "dark"), rough=0.05)

    # Six fronds rooted in the hump: rolled rim, a strong rib, two slits each.
    specs = [(-80, 1.00, 0.10), (-50, 1.16, -0.20), (-20, 1.16, 0.22), (13, 1.20, -0.22), (45, 1.16, 0.16), (78, 0.96, -0.12)]
    for i, (ang, L, fz) in enumerate(specs):
        g = math.radians(ang)
        side = V(math.sin(g), 0, fz * 1.3)
        up = math.cos(g * 0.84) * 1.12
        if hero and i == 4:
            side = side + V(0.10, 0, 0.35)
        p0 = HP + V(math.sin(g) * 0.16, -0.06, fz * 0.5)
        pts = [p0, p0 + side * L * 0.24 + V(0, 0.34 * L * up + 0.06, 0), p0 + side * L * 0.56 + V(0, 0.52 * L * up + 0.06, 0), p0 + side * L * 0.86 + V(0, 0.44 * L * up, 0), p0 + side * L * 1.04 + V(0, 0.20 * L * up - 0.05, 0)]
        cen = spline(pts, 40)
        t_, sd, tp = frames(cen, V(-math.sin(g) * 0.45, 0.8, 0.95))
        # The blade faces the front a little so that the fan reads from there too.
        cut = [(1, 0.50 + 0.05 * (i % 3)), (-1, 0.72 - 0.06 * (i % 2))]

        def leaf(u, v, cen=cen, sd=sd, tp=tp, cut=cut, L=L):
            x = u * 2 - 1
            kk = (0.13 + 0.87 * v) * 39
            j = np.clip(kk.astype(int), 0, 38)
            f = (kk - j)[:, None]
            c, s_, n_ = lerp(cen[j], cen[j + 1], f), lerp(sd[j], sd[j + 1], f), lerp(tp[j], tp[j + 1], f)
            w = 0.142 * L * np.sin(np.pi * np.clip(0.02 + 0.97 * v ** 0.85, 0, 1)) ** 0.62
            for sg, at in cut:
                w = np.where(np.sign(x) == sg, w * (1 - 0.75 * np.exp(-((v - at - 0.10 * (1 - np.abs(x))) / 0.018) ** 2) * smooth(0.25, 0.45, np.abs(x))), w)
            ax = np.abs(x)
            roll = smooth(0.80, 1.0, ax)
            return c + s_ * (x * w * (1 - 0.10 * roll))[:, None] + n_ * (-0.16 * ax ** 2 * w * 1.6 + 0.035 * roll)[:, None]

        def green(P):
            ax = np.abs(P.u * 2 - 1)
            out = P.full("frond")
            P.pick(out, ax < 0.055 * (1.3 - P.v), "pale")
            return P.pick(out, (ax > 0.92) & (P.v > 0.35) | (P.v > 0.965), "pale")
        a.add(loft(pts[:2] + [pts[2]], [0.060, 0.040, 0.020], n=20, m=10), lambda P: P.pick(P.full("pale"), P.v < 0.25, "dark"), group=f"st{i}", name=f"fr{i}")
        a.add(skin(leaf, 61, 120), green, rough=0.10, grain=(4, 12, 4), group=f"lf{i}", name=f"fr{i}", gloss=0.5)

    # Legs wide apart, thick knees, broad soles.
    for s in (-1, 1):
        for i, (z, dz) in enumerate(((0.34, 0.0), (-0.78, 0.0))):
            st = (0.20 if s > 0 else -0.14) if hero else 0
            x = 0.55
            hip, knee, ank = V(s * (x - 0.19), 1.04, z), V(s * x, 0.56, z + 0.07 * (1 if i == 0 else 1.3) + st * 0.6), V(s * (x + 0.02), 0.16, z - 0.03 + st)
            leg = Blob(0.05).cone(hip, 0.235, knee, 0.118).cone(knee, 0.112, ank, 0.088)
            leg.ell(knee + V(0, 0, 0.03), (0.125, 0.115, 0.115), k=0.04)
            leg.ell(ank + V(0, -0.085, 0.05), (0.165, 0.095, 0.185), k=0.05)
            leg.ground()
            a.add(leg.mesh(0.022), lambda P, kn=knee: P.pick(P.pick(P.full("fur"), P.p[:, 1] < kn[1] + 0.02 + 0.10 * (noise(P.p, 11) - 0.5), "dark"), (np.abs(P.p[:, 1] - kn[1]) < 0.055) & (P.p[:, 2] > kn[2] + 0.085), "pale"), group=f"leg{s}{i}", rough=0.12, grain=(14, 6, 14))
            for j in (-1, 1):
                q = ank + V(j * 0.075, -0.10, 0.20)
                a.add(ball(q, (0.050, 0.042, 0.050), n=14), "pale", group=f"toe{s}{i}{j}")
    # Tail.
    sw = V(0.20, 0, 0) if hero else V(-0.95, 0.34, 0)        # at rest it swings out past the leg, so it reads from the front
    tl = [V(0, 1.16, -1.16), V(0.06, 1.02, -1.38) + sw * 0.35, V(0.10, 0.72, -1.44) + sw * 0.8, V(0.10, 0.50, -1.42) + sw]
    a.add(loft(tl, [0.070, 0.042, 0.032, 0.026], n=24, m=10), "fur", name="tail")
    for j in range(9):
        d = unit(V(rng.normal() * 0.30 - 0.5 * (not hero), -1, rng.normal() * 0.30))
        a.add(loft([tl[3], tl[3] + d * 0.13, tl[3] + d * 0.28], [0.02, 0.040, 0.0], [0.012, 0.020, 0.0], n=7, shape="blade", tip=False), "dark", group=f"tt{j}", name="tail")
    return a
