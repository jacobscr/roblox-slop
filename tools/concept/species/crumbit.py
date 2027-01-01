from starsea_kit import *

INFO = dict(
    name="Crumbit", rarity="gewöhnlich", kind="Krabbler, Asteroiden-Einsiedler", dark=True,
    air=("#6a5f5c", "#35313f", "#12131f"),
    labels=dict(stone="Stein", crater="Krater, Beine", edge="Bruchkanten", glow="Glut in den Rissen (Signal)"),
    profile=["Ein weiches Krebstier, das sich in einen kleinen Asteroiden gebohrt hat. Außen ist echter Stein, innen die Wärme seines Stoffwechsels.",
             "Aus der Kerbe an der Unterseite greifen vier gebogene Klammerbeine, aus einem Krater schauen zwei Augen.",
             "Es treibt mit kleinen Gasstößen umher und sucht etwas Warmes zum Festhalten, am liebsten ein Schiff."],
    motion=[("Vier Klammerbeine", "Greifen paarweise zu. Bei Scheu klappen sie ganz in die Kerbe."),
            ("Glut in den Rissen", "Atmet langsam, bei Warnung ein Blitz, bei Scheu aus."),
            ("Augen und Tasthaare", "Schieben sich aus dem Krater, die Haare tasten einzeln.")],
    fit=(1, 1.8), sizes=[("Brocken", "rock"), ("Augenkrater", (0.62, 0.5, 0.25)), ("Klammerbein", "leg1"), ("Tasthaar", "fe1"), ("Auge", "eye")],
    catch=dict(cover="brocken", text="Ein Brocken unter vielen. Dann glimmen seine Risse auf, und aus dem Krater schauen zwei Augen.", yaw=20, pitch=4, size=1.0, sink=0.26, edge=0.28, gap=0.5, seed=8),
    hero=dict(yaw=30, pitch=6, eye=10))

FACES = [((0.3, 1, 0.1), .76), ((-0.7, 0.8, 0.2), .80), ((1, 0.45, 0.3), .86), ((0.9, -0.3, -0.5), .88), ((-1, 0.1, 0.45), .90), ((-0.9, -0.4, -0.3), .86), ((0.2, 0.5, 1), .80),
         ((-0.5, 0.2, 1), .84), ((0.75, 0.0, 0.9), .84), ((0.1, 0.6, -1), .88), ((-0.6, -0.1, -1), .90), ((0.6, 0.9, -0.5), .84), ((-0.3, 1, -0.6), .78), ((0.5, -1, 0.2), .70), ((-0.4, -1, 0.0), .72), ((0.0, -0.75, 1), .78)]


def build(pose):
    a = Animal(dict(stone="#77604F", crater="#3B302B", edge="#A58A72"), glow="#E27F38")
    a.hot, a.hotc = 0.6, "#FFD28A"
    hero = pose == "hero"
    rng = np.random.default_rng(5)
    N = np.array([unit(V(*n)) for n, _ in FACES])
    D = np.array([d for _, d in FACES]) * 1.02
    E = V(0.02, 0.18, 0.74)           # eye crater
    pits = [((0.60, 0.50, 0.42), 0.20), ((-0.62, 0.52, 0.10), 0.24), ((0.20, 0.80, -0.10), 0.16), ((0.80, -0.05, -0.20), 0.22), ((-0.25, 0.35, -0.86), 0.28), ((-0.80, 0.0, 0.10), 0.13), ((0.45, 0.1, -0.84), 0.15)]
    b = Blob(0.05)
    b.ell((0, 0, 0), (1.06, 0.98, 1.02))
    for n, d in zip(N, D):
        cut(b, n, d, 0.018)
    for c, r in pits:
        b.ell(V(*c) * 1.10, r, k=0.03, cut=True)
    b.ell(E, (0.36, 0.27, 0.34), k=0.05, cut=True)
    b.ell((0, -0.62, 0.60), (0.86, 0.20, 0.55), R=rot((1, 0, 0), 18), k=0.04, cut=True)         # the cleft
    b.bump = lambda p: 0.030 * (noise(p.reshape(-1, 3), 4.5, 3).reshape(p.shape[:-1]) - 0.5)
    crack = lambda p: cells(p, 1.35, 11)

    def stone(P):
        q = P.rest
        g = np.sort(D - q @ N.T, axis=1)
        out = P.full("stone")
        n = noise(q, 10, 2)
        P.pick(out, (g[:, 1] - g[:, 0] < 0.030 + 0.035 * n) & (g[:, 0] < 0.06), "edge")
        for c, r in pits:
            d = np.linalg.norm(q - V(*c) * 1.10, axis=1)
            P.pick(out, d < r + 0.050, "edge")
            P.pick(out, d < r + 0.006, "crater")
        d = np.linalg.norm((q - E) / V(0.36, 0.27, 0.34), axis=1)
        low = np.abs((q - V(0, -0.62, 0.60)) @ rot((1, 0, 0), 18))
        cleft = (low[:, 1] / 0.20) ** 2 + (low[:, 0] / 0.86) ** 2 + (low[:, 2] / 0.55) ** 2
        f1, f2, _ = crack(q + 0.05 * np.stack([n, n, n], -1))
        heat = 1.15 - np.minimum(np.linalg.norm(q - E, axis=1), np.linalg.norm(q - V(0, -0.55, 0.55), axis=1)) * 0.85
        w = np.clip(heat, 0.0, 1)
        P.pick(out, (f2 - f1 < 0.030 + 0.075 * w) & (w > 0.02), "crater")
        P.pick(out, (f2 - f1 < 0.058 * w), "glow")
        P.pick(out, (d < 1.24), "edge")
        P.pick(out, (d < 1.10) | (cleft < 1.06), "crater")
        return out
    a.add(b.mesh(0.026), stone, name="rock", rough=0.12, grain=(7, 7, 7))

    # Two dark eyes deep in the crater, soft skin around them.
    for s in (-1, 1):
        c = E + V(s * 0.135, -0.010, -0.085 + (0.07 if hero else 0))
        sock = Blob(0.03).cone(c - V(0, 0.02, 0.20), 0.10, c, 0.112)
        a.add(sock.mesh(0.018), "stone", group=f"so{s}", gloss=0.5)
        a.add(ball(c + V(s * 0.005, 0.012, 0.030), 0.098, look((s * 0.22, 0.05, 1))), eye_bead, name="eye")
        a.add(lid(c + V(s * 0.005, 0.012, 0.030), 0.098, look((s * 0.22, 0.05, 1)), tilt=2, open_=0.60), "stone")
        p = [E + V(s * 0.10, 0.13, 0.0), E + V(s * 0.28, 0.40, 0.34), E + V(s * (0.58 + 0.08 * (s > 0)), 0.62 + 0.10 * (s < 0), 0.42), E + V(s * 0.92, 0.52 + 0.20 * (s < 0), 0.56)]
        a.add(loft(p, [0.030, 0.026, 0.020, 0.010], n=60, m=8, mod=rings(14, 0.30)), lambda P: P.pick(P.full("crater"), P.v > 0.90, "edge"), group=f"fe{s}", name=f"fe{s}")

    # Clasping legs: two joints, rough plates, a hooked double claw.
    for s in (-1, 1):
        for k, (x, z, reach, fwd) in enumerate(((0.34, 0.80, 0.50, 0.34), (0.62, 0.42, 0.60, -0.14))):
            r0 = V(s * x, -0.56, z - 0.16)
            grab = hero and s > 0 and k == 0
            knee = r0 + V(s * (reach + (0.10 if grab else 0)), 0.22 + (0.42 if grab else 0), fwd + (0.22 if grab else 0))
            foot = knee + (V(s * 0.20, 0.12, 0.62) if grab else V(s * 0.10, -0.72, 0.16))
            tip = foot + (V(-s * 0.16, -0.20, 0.20) if grab else V(-s * 0.26, -0.18, 0.12))
            leg = Blob(0.03).cone(r0, 0.135, lerp(r0, knee, 0.55), 0.115).cone(lerp(r0, knee, 0.5), 0.100, knee, 0.120).cone(knee, 0.115, lerp(knee, foot, 0.5), 0.125).cone(lerp(knee, foot, 0.5), 0.118, foot, 0.070)
            leg.cone(foot, 0.068, tip, 0.016)
            d = unit(foot - knee)
            sd = unit(np.cross(d, V(0, 0, 1)))
            leg.cone(foot - d * 0.05, 0.05, foot + d * 0.16 + sd * 0.10 * s, 0.014)

            def paint(P, knee=knee, foot=foot, r0=r0):
                q = P.rest
                out = P.full("crater")
                t = np.linalg.norm(q - knee, axis=1)
                P.pick(out, np.abs(t - 0.155) < 0.020, "glow")
                P.pick(out, (noise(q, 9, k) > 0.60), "stone")
                return P.pick(out, np.linalg.norm(q - tip, axis=1) < 0.12, "edge")
            a.add(leg.mesh(0.020), paint, gloss=0.8, rough=0.08, group=f"leg{s}{k}", name=f"leg{s}" if k == 0 else f"lg{s}")
            for j in range(3):
                q = lerp(knee, foot, 0.15 + 0.26 * j)
                a.add(loft([q + V(s * 0.08, 0.02, 0), q + V(s * 0.17, 0.06, 0), q + V(s * 0.21, 0.02, 0)], [0.040, 0.030, 0.004], n=6, m=7), "edge", group=f"th{s}{k}{j}")
    a.lamp(E + V(0, -0.15, 0.10), 0.62, 0.55)
    a.lamp(V(0, -0.50, 0.75), 0.75, 0.55)
    if hero:
        turn(a, rot((0, 0, 1), 9) @ rot((1, 0, 0), -5))
        dust(a, rng, 18, (-1.2, -1.3, 0.2), (1.3, 0.6, 1.3), (0.006, 0.016))
    return settle(a)
