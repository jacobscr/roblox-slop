from ink import *

INFO = dict(
    name="Hummbo", rarity="selten", kind="Flieger, Schwirrer mit Trommelbauch", float=0.9,
    air=("#dcc692", "#a68d5c", "#57492f"),
    labels=dict(ring="Panzerringe", dark="Kopf, Beine", shoulder="Schulter, Flügel", wing="Flügelhaut", glow="Trommelhaut (Signal)"),
    profile=["Ein schwerer Käferverwandter mit vier schmalen Flügeln und sechs Beinen, die er im Flug einfach hängen lässt.",
             "Unter dem kleinen Kopf hängt ein hohler Trommelbauch, zwischen den Panzerringen spannt sich Haut, die beim Summen schwingt.",
             "Er sackt nach jedem Ton etwas ab, fliegt in Bögen von Blüte zu Blüte und singt immer einen Ton daneben."],
    mark="Der Bauch ist eine echte Trommel: Vorn spannt sich ein großes rundes Fell, das im Takt des Summens aufglüht.",
    motion=[("Trommelfell und Spalten", "Glühen und wölben sich im Takt, bei Scheu dunkel und still."),
            ("Trommelbauch am Brustgelenk", "Schwingt beim Fliegen nach, kippt beim Landen nach vorn."),
            ("Vier Flügel", "Schlagen paarweise versetzt, ein Drittel schlagen, zwei Drittel gleiten.")],
    fit=(1, 2.2), sizes=[("Trommelbauch", "drum"), ("Trommelfell", "drumskin"), ("Ring ums Fell", "rim"), ("Brust", "chest"), ("Kopf", "head"), ("Flügel, vorn", "w10"), ("Bein", "leg11")],
    catch=dict(cover="bluete", text="Die Blüten zittern im Takt. Dann hebt sich ein kleiner Kopf heraus, und unten glimmt die Trommel zwischen den Stielen.", yaw=28, pitch=4, size=1.0, sink=0.42, edge=0.36, gap=0.55),
    hero=dict(yaw=34, pitch=-2), headroom=360, floor=170)


def build(pose):
    a = Animal(dict(ring="#B87F2C", dark="#3A2A20", shoulder="#7F5A2A", wing="#D9C48E"), glow="#E8743A")
    a.cast, a.hot, a.hotc = "#E8743A", 0.60, "#FFD27A"
    hero = pose == "hero"
    rng = np.random.default_rng(4)
    swing = rot((0, 0, 1), 7 if hero else 0) @ rot((1, 0, 0), -12)
    top = V(0, 1.34, -0.06)

    # Drum: hard rings that overlap like roof tiles, glowing skin in the gaps.
    n = 6
    def barrel(u, v):
        t = u * 2 * np.pi
        k = np.clip(v, 0, 1) * n
        f = k % 1
        body = 0.64 * np.sin(np.pi * np.clip(0.10 + 0.86 * v, 0, 1)) ** 0.62
        r = body * (1 + 0.070 * smooth(0.10, 0.55, f) - 0.075 * smooth(0.84, 0.95, f)) * (1 + 0.012 * np.sin(5 * t + 9 * np.floor(k)))
        p = np.stack([np.sin(t) * r, -v * 1.36, np.cos(t) * r * 0.97], -1)
        return p @ swing.T + top

    def rings(P):
        f = (P.v * n) % 1
        out = P.full("ring")
        P.pick(out, (f > 0.89) | (f < 0.05), "glow")
        P.pick(out, (f > 0.70) & (f <= 0.89), "shoulder")
        nick = noise(P.p, (26, 5, 26), 3)
        P.pick(out, (nick > 0.73) & (f > 0.30) & (f < 0.86), "shoulder")
        P.pick(out, (P.v > 0.93) | (P.v < 0.06), "dark")
        return out
    a.add(skin(barrel, 120, 150, closed=True), rings, gloss=1.0, rough=0.05, group="drum")

    # Drum skin in front, laced into a hard rim.
    c = V(0, -0.64, 0.605) @ swing.T + top
    F = swing @ rot((1, 0, 0), 3)
    def rim(u, v):
        t, q = u * 2 * np.pi, v * 2 * np.pi
        r = 0.455 + 0.062 * np.cos(q) * (1 + 0.10 * np.cos(t * 11))
        return np.stack([np.sin(t) * r, np.cos(t) * r * 1.02, 0.02 + 0.085 * np.sin(q) - 0.16 * (np.sin(t) * 0.455) ** 2 / 0.2], -1) @ F.T + c
    a.add(skin(rim, 120, 16, closed=True), lambda P: P.pick(P.full("dark"), np.cos(P.u * 2 * np.pi * 11) > 0.72, "ring"), gloss=0.8, group="rim")
    def head_skin(u, v):
        t = u * 2 * np.pi
        r = v * 0.43
        return np.stack([np.sin(t) * r, np.cos(t) * r * 1.02, 0.075 + 0.07 * (1 - v ** 2) + 0.010 * np.cos(v * 20) * (1 - v) - 0.16 * (np.sin(t) * r) ** 2 / 0.2], -1) @ F.T + c
    def drum(P):
        t = P.u * 2 * np.pi
        out = P.full("glow")
        lace = (np.abs((P.u * 22 + 0.25 * np.sin(P.v * 7)) % 1 - 0.5) < 0.055 + 0.05 * P.v) & (P.v > 0.56)
        P.pick(out, lace | (np.abs(P.v - 0.56) < 0.016) | (np.abs(P.v - 0.30 - 0.01 * np.sin(5 * t)) < 0.012), "shoulder")
        return P.pick(out, P.v > 0.955, "dark")
    a.add(skin(head_skin, 90, 40), drum, group="drumskin")

    # Chest, neck collar and small head.
    b = Blob(0.10)
    b.ell((0, 1.52, 0.02), (0.37, 0.27, 0.36))
    b.ell((0, 1.38, -0.04), (0.25, 0.18, 0.24))
    b.ell((0.22, 1.64, -0.04), (0.17, 0.13, 0.20), both=True)
    chest = b.mesh(0.03)
    a.add(chest, "shoulder", name="chest", rough=0.12, grain=(12, 5, 12))
    H = V(0.03 if hero else 0, 1.60, 0.46)
    h = Blob(0.06)
    h.ell(H, (0.205, 0.165, 0.175))
    h.cone(H + V(0, -0.06, 0.08), 0.11, H + V(0, -0.14, 0.16), 0.06)
    h.chain([H + V(0.08, -0.12, 0.13), H + V(0.12, -0.20, 0.19), H + V(0.05, -0.27, 0.21)], [0.045, 0.035, 0.014], k=0.03, both=True)
    h.ell(H + V(0.125, 0.045, 0.085), (0.095, 0.085, 0.085), k=0.04, both=True)
    a.add(h.mesh(0.018), "dark", name="head", gloss=1.1)
    for s in (-1, 1):       # two fields of five light points
        for dx, dy, r in ((0, 0, 0.040), (0.062, 0.042, 0.030), (-0.055, 0.050, 0.028), (0.070, -0.036, 0.027), (0.002, -0.066, 0.025)):
            q = V(dx, dy, 0)
            base = H + V(s * 0.145, 0.055, 0.155)
            R = look((s * 0.55, 0.2, 1))
            z = 0.02 - 0.9 * (dx * dx + dy * dy) / 0.095
            a.add(ball(base + R @ V(s * dx, dy, z), r), "glow" if r == 0.040 else "wing", gloss=2, group=f"eye{s}{dx}")
        # Feelers, combed like a moth's.
        p = [H + V(s * 0.07, 0.13, 0.08), H + V(s * 0.20, 0.36, 0.16), H + V(s * 0.42, 0.46, 0.14), H + V(s * 0.60, 0.40, 0.16)]
        a.add(loft(p, [0.026, 0.020, 0.018, 0.010], n=24, m=8), "dark", group=f"fe{s}")
        cc = spline(p, 16)
        for i in range(6, 15):
            d = unit(cc[i] - cc[i - 1])
            g = unit(np.cross(d, V(0, 0, 1)) * s * 1.0 + d * 0.5)
            L = 0.15 * math.sin(math.pi * (i - 4) / 12)
            a.add(loft([cc[i], cc[i] + g * L * 0.5, cc[i] + g * L], [0.016, 0.016, 0.004], n=5, m=6), "dark", group=f"fe{s}", line=False)
    # Thick collar of bristles.
    p, nn = spread(chest, 190, lambda q: (q[:, 1] > 1.47) * 1.0, seed=3)
    a.add(tufts(p, nn, lambda q, m: V(q[0] * 0.9, 0.05, -0.75 if q[2] < 0.22 else 0.35), 0.25, 0.034, lift=0.42, seed=4), lambda P: P.pick(P.full("shoulder"), P.v > 0.80, "ring"), rough=0.05)

    # Wings: long, narrow, stiff leading edge, painted cells.
    up = (52, 12) if hero else (20, -12)
    for s in (-1, 1):
        for k, (ang, L, w, z, back) in enumerate(((up[0], 1.30, 0.185, 0.05, 0.10), (up[1], 1.08, 0.175, -0.18, 0.40))):
            g = math.radians(ang + (6 if s > 0 else 0))
            d = unit(V(s * math.cos(g), math.sin(g), -back))
            e = unit(V(0, 0, -0.62) + np.cross(d, V(0, 0, 1)) * -s * 0.78)
            e = unit(e - d * (e @ d))
            r0 = V(s * 0.24, 1.66, z)

            def blade_(u, v, d=d, e=e, r0=r0, L=L, w=w, s=s):
                x = u * 2 - 1
                wid = w * (np.sin(np.pi * np.clip(0.04 + 0.90 * v, 0, 1)) ** 0.55) * (0.55 + 0.62 * v)
                nrm = np.cross(d, e)
                return r0 + d * (v * L)[:, None] + e * (x * wid + 0.05 * v)[:, None] + nrm * (0.05 * np.sin(np.pi * v) * (1 - x * x) + 0.016 * np.sin(x * 9) * v)[:, None] + V(0, -0.10, 0) * (v ** 2)[:, None]

            def paint(P):
                x, v = P.u * 2 - 1, P.v
                out = P.full("wing")
                f1, f2, _ = cells(np.stack([x * 1.5, v * 6.5, np.zeros_like(v)], -1))
                P.pick(out, f2 - f1 < 0.055, "shoulder")
                P.pick(out, (np.abs(x + 0.15) < 0.04 * (1.1 - v)) | (np.abs(x - 0.45 + 0.3 * v) < 0.03), "dark")
                P.pick(out, (x < -0.86 + 0.06 * np.cos(v * 20)) | (v > 0.96) | (x > 0.95), "dark")
                P.pick(out, v < 0.12, "dark")
                if k == 1 and s > 0:
                    pass
                return P.pick(out, (v > 0.80 + 0.06 * np.cos(x * 7)) & (v < 0.90), "ring")
            a.add(skin(blade_, 26, 60), paint, gloss=0.7, group=f"w{s}{k}")

    # Six legs that simply hang.
    for s in (-1, 1):
        for i, (z, out, fwd, L) in enumerate(((0.24, 0.20, 0.34, 0.95), (0.06, 0.36, 0.12, 1.12), (-0.14, 0.34, -0.26, 1.02))):
            w = rng.uniform(-0.05, 0.05)
            p0 = V(s * 0.24, 1.40, z)
            p1 = p0 + V(s * (out + 0.16), 0.02, fwd * 0.9)
            p2 = p1 + V(s * 0.10 + w, -L * 0.52, fwd * 0.10)
            p3 = p2 + V(-s * 0.05 + w, -L * 0.30, -0.06)
            p4 = p3 + V(s * 0.02, -0.12, 0.08)
            leg = Blob(0.02).cone(p0, 0.060, p1, 0.046).cone(p1, 0.050, p2, 0.032).cone(p2, 0.036, p3, 0.024).cone(p3, 0.024, p4, 0.012)
            a.add(leg.mesh(0.015), lambda P, k=p1: P.pick(P.full("dark"), np.abs(np.linalg.norm(P.p - k, axis=1) - 0.10) < 0.022, "ring"), gloss=0.7, group=f"leg{s}{i}")
            for j in range(3):
                q = lerp(p1, p2, 0.35 + 0.22 * j)
                a.add(loft([q, q + V(s * 0.045, -0.03, -0.035), q + V(s * 0.07, -0.075, -0.05)], [0.014, 0.011, 0.002], n=5, m=6), "dark", group=f"leg{s}{i}", line=False)
    a.lamp(c + F @ V(0, 0, 0.35), 0.70, 0.34)
    return a
