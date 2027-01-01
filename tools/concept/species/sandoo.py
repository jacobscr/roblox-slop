from ink import *

INFO = dict(
    name="Sandoo", rarity="gewöhnlich", kind="Gräber, Sandwurm, steht senkrecht",
    air=("#ecd3b4", "#d3a07c", "#87594a"),
    labels=dict(skin="Haut", ring="Ringe", shovel="Schaufel, Bauch", flap="Halslappen (Signal)"),
    profile=["Ein Sandwurm, von dem man immer nur das vordere Drittel sieht: ein gebogenes Rohr aus festen Hautringen, oben ein flacher Schaufelkopf.",
             "Die Unterseite des Kopfes ist hart und schiebt den Sand, zwei kleine Grabflossen am Hals helfen beim Abtauchen.",
             "Er taucht ruckartig auf, oft mit dem Blick in die falsche Richtung, und dreht sich dann um."],
    motion=[("Rohr in vier Gliedern", "Welle von vorn nach hinten, bei Neugier wächst es höher und biegt sich zu dir."),
            ("Halslappen", "Spreizen sich beim Auftauchen, liegen beim Graben flach an."),
            ("Kopf", "Kippt beim Abtauchen nach unten und stößt die Schaufel in den Sand.")],
    fit=(1, 1.8), sizes=[("Kopf", "head"), ("Schaufel", "shovel"), ("Rohr", "tube"), ("Halslappen", "flap1"), ("Grabflosse", "fin1"), ("Sandkranz", "sand")],
    catch=dict(cover="sand", text="Ein kleiner Hügel wandert durch den Sand und hält an. Dann schiebt sich der Schaufelkopf heraus und schaut in die falsche Richtung.", yaw=-38, pitch=6, size=0.90, sink=0.20, edge=0.34, gap=0.5, seed=5),
    hero=dict(yaw=34, pitch=8), headroom=420, floor=230)


def build(pose):
    a = Animal(dict(skin="#C48C62", ring="#98603F", shovel="#E2BC92", flap="#D4533A"))
    hero = pose == "hero"
    rng = np.random.default_rng(6)
    if hero:
        pts = [V(-0.10, -0.10, -0.10), V(-0.16, 0.45, -0.34), V(-0.06, 0.98, -0.40), V(0.06, 1.34, -0.12), V(0.12, 1.45, 0.14)]
        H, T = V(0.14, 1.47, 0.24), rot((0, 1, 0), 10) @ rot((0, 0, 1), -7) @ rot((1, 0, 0), 12)
    else:
        pts = [V(0.03, -0.10, -0.06), V(0.07, 0.45, -0.28), V(0.02, 0.98, -0.34), V(0, 1.34, -0.10), V(0, 1.45, 0.14)]
        H, T = V(0, 1.47, 0.24), rot((1, 0, 0), 8)
    h = lambda x, y, z: H + T @ V(x, y, z)

    # Tube of firm rings, the front side paler.
    n = 15
    saw = lambda f: smooth(0.0, 0.25, f) * (1 - smooth(0.80, 1.0, f))
    tube = loft(pts, [0.315, 0.285, 0.245, 0.205, 0.20], n=150, m=48, up=(0, 0, 1), mod=lambda v, u: np.full(len(u), 0.90 + 0.13 * saw((v * n) % 1)) * (1 + 0.02 * np.sin(u * 50 + np.floor(v * n) * 2)))
    tube.v[:, 1] = np.maximum(tube.v[:, 1], 0)
    a.add(tube, lambda P: P.pick(P.pick(P.pick(P.full("skin"), (P.n[:, 2] > 0.42 + 0.16 * (noise(P.p, 9) - 0.5)), "shovel"), ((P.v * n) % 1 > 0.86) | ((P.v * n) % 1 < 0.10), "ring"),
                           (noise(P.p, (16, 16, 16), 4) > 0.78) & (P.n[:, 2] < 0.3), "ring"), name="tube", rough=0.10, grain=(14, 5, 14), gloss=0.3)
    c = spline(pts, 40)

    # Head: low skull over a hard shovel.
    b = Blob(0.08)
    b.ell(h(0, 0.03, 0.02), (0.30, 0.165, 0.27), R=T)
    b.ell(h(0, 0.00, 0.22), (0.27, 0.095, 0.20), R=T)
    b.cone(h(0, 0.0, -0.06), 0.20, c[36], 0.19)
    for s in (-1, 1):
        b.ell(h(s * 0.185, 0.145, 0.045), 0.088, k=0.06)
    b.chain([h(0, 0.17, -0.16), h(0, 0.175, 0.02), h(0, 0.10, 0.24)], [0.03, 0.045, 0.02], k=0.06)

    def scalp(P):
        q = (P.p - H) @ T
        out = P.full("skin")
        f1, f2, k = cells(q, (7, 7, 5), 3)
        P.pick(out, (f2 - f1 < 0.07) & (q[:, 1] > 0.05) & (q[:, 2] < 0.16), "ring")
        P.pick(out, ((np.abs(q[:, 0]) - 0.075) / 0.020) ** 2 + ((q[:, 2] - 0.335) / 0.030) ** 2 < 1, "ink")
        return P.pick(out, q[:, 1] < -0.055, "ring")
    a.add(b.mesh(0.020), scalp, name="head", rough=0.08, grain=(12, 12, 12), gloss=0.5)

    def plate(u, v):
        x = u * 2 - 1
        up = np.where(v < 0.5, v * 2, 2 - v * 2)              # out on the lower side, back on the upper
        low = v < 0.5
        L = -0.24 + up * (0.24 + 0.47 * (1 - 0.34 * np.abs(x) ** 2.4))
        w = 0.25 + 0.20 * np.sin(np.pi * np.clip(up * 0.72 + 0.06, 0, 1))
        y = -0.085 - 0.095 * (1 - x * x) * np.sin(np.pi * np.clip(up, 0, 1) ** 0.8) * low + 0.085 * up ** 3 - 0.012 * ~low - 0.03 * np.abs(x) ** 2
        return np.stack([x * w, y + np.where(low, -0.022, 0.010), L], -1) @ T.T + H
    def horn(P):
        q = (P.p - H) @ T
        out = P.full("shovel")
        rim = q[:, 2] - 0.47 * (1 - 0.34 * np.abs(P.u * 2 - 1) ** 2.4)
        P.pick(out, (rim > -0.030 + 0.03 * noise(P.p, 24)), "skin")
        return P.pick(out, (np.abs((q[:, 0] * 13 + 0.5 * np.sin(q[:, 2] * 9)) % 1 - 0.5) < 0.07) & (q[:, 2] > 0.10) & (rim < -0.05), "skin")
    a.add(skin(plate, 44, 48, closed=False), horn, name="shovel", gloss=0.6, rough=0.05)
    for s in (-1, 1):
        R = T @ look((s * 0.62, 0.45, 0.66))
        a.add(ball(h(s * 0.198, 0.170, 0.075), 0.076, R), eye_bead)
        a.add(lid(h(s * 0.198, 0.170, 0.075), 0.076, R, tilt=22, open_=0.38), "skin")
    # A little sand always stays on the skull.
    for i in range(16):
        t, r = rng.uniform(0, 6.28), rng.uniform(0, 0.10)
        a.add(ball(h(math.cos(t) * r * 0.8, 0.185 - r * 0.25, -0.06 + math.sin(t) * r), rng.uniform(0.016, 0.034), n=8), "shovel", group="crumb", line=i % 2 == 0)

    # Neck flaps: red skin that stands off on both sides, and two small digging fins below.
    for s in (-1, 1):
        p0 = c[28] + V(s * 0.17, 0.0, 0.02)
        wide = 1.0 if (hero or s > 0) else 0.92

        def flap(u, v, s=s, p0=p0, wide=wide):
            t = (u - 0.5) * 1.35 - 0.62
            L = (0.245 + 0.030 * np.cos(u * 2 * np.pi * 3)) * (1 - 0.35 * np.abs(u * 2 - 1) ** 3) * wide
            x = s * np.cos(t) * L * v
            y = np.sin(t) * L * v * 0.95 + 0.06 * v * v + (u - 0.5) * 0.20
            z = -0.10 * v + 0.09 * np.sin(np.pi * v) + 0.030 * np.cos(u * 2 * np.pi * 3) * v
            return p0 + np.stack([x, y, z], -1)
        a.add(skin(flap, 50, 16), lambda P: P.pick(P.full("flap"), (np.abs((P.u * 6) % 1 - 0.5) < 0.05) & (P.v > 0.15) & (P.v < 0.88) | (P.v < 0.07), "ring"), group=f"flap{s}", gloss=0.5)
        q = c[17] + V(s * 0.20, 0, 0.05)
        tilt = 0.16 if (hero and s > 0) else 0
        e = q + V(s * 0.22, -0.10 + tilt, 0.08)
        fin = Blob(0.03).cone(q, 0.075, e, 0.062)
        for j in range(4):
            g = e + V(s * (0.145 - 0.030 * j), -0.055 - 0.050 * j + tilt * 0.8, 0.055 - 0.03 * j)
            fin.cone(e, 0.050, g, 0.030, k=0.02)
            a.add(loft([g, g + V(s * 0.040, -0.025 + tilt * 0.3, 0.02), g + V(s * 0.055, -0.070 + tilt * 0.3, 0.035)], [0.027, 0.022, 0.004], n=6, m=8), "shovel", group=f"fc{s}{j}")
        a.add(fin.mesh(0.015), "ring", group=f"fin{s}", rough=0.08)

    # Ring of pushed up sand that hides where it comes out.
    def heap(u, v):
        t = u * 2 * np.pi
        r = 0.22 + v * (0.34 + 0.05 * np.sin(3 * t + 1) + 0.025 * np.sin(7 * t))
        y = 0.20 * np.sin(np.pi * np.clip(0.30 + 0.70 * v, 0, 1)) * (1 + 0.28 * np.sin(2 * t + 0.6) + 0.12 * np.sin(5 * t))
        return np.stack([np.cos(t) * r * 0.92 + pts[0][0], y, np.sin(t) * r + pts[0][2]], -1)
    a.add(skin(heap, 90, 18, closed=True), lambda P: P.pick(P.full("shovel"), np.abs((P.v * 4.5 + 0.3 * np.sin(P.u * 37)) % 1 - 0.5) < 0.05, "skin"), rough=0.16, grain=(22, 22, 22), name="sand")
    for i in range(13):
        t = rng.uniform(0, 6.28)
        r = rng.uniform(0.44, 0.60)
        a.add(ball((math.cos(t) * r * 0.92 + pts[0][0], 0.035, math.sin(t) * r + pts[0][2]), rng.uniform(0.018, 0.04), n=8), "shovel", group=f"cl{i}")
    return a
