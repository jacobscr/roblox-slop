from starsea_kit import *

INFO = dict(
    name="Snoozle", rarity="gewöhnlich", kind="Krabbler, Bärtierchen mit acht Beinen", dark=True,
    air=("#4c7f93", "#213a56", "#0a1226"),
    labels=dict(skin="Lederhaut", fold="Falten, Krallen", belly="Bauch", ring="Mundring (Signal)"),
    profile=["Ein riesiges Bärtierchen: eine gekrümmte Walze aus fünf ledrigen Wülsten, die sich wie Dachziegel überlappen.",
             "Acht Stummelbeine mit je vier Krallen stehen seitlich ab, vorn sitzt eine runde Mundröhre mit einem rötlichen Ring.",
             "Es treibt schlafend durchs All, strampelt im Traum, geht drei Schritte ins Leere und schläft weiter."],
    motion=[("Acht Stummelbeine", "Strampeln paarweise versetzt. Bei Scheu zieht es alle ein und wird zur Tonne."),
            ("Mundröhre mit Ring", "Schiebt sich bei Neugier vor, der Ring öffnet sich."),
            ("Fünf Wülste", "Schieben sich beim Krümmen ineinander, die Falten werden tiefer.")],
    fit=(1, 1.9), sizes=[("Kopf mit Mundröhre", "head"), ("Rumpfwulst, Mitte", "seg2"), ("Hinterteil", "seg4"), ("Bein mit Krallen", "leg1"), ("Mundring", "ring"), ("Auge", "eye1")],
    catch=dict(cover="mond", text="Am Kraterrand liegt eine faltige Tonne. Dann schiebt sich vorn eine Röhre heraus, und zwei Beine strampeln ins Leere.", yaw=32, pitch=6, size=1.0, sink=0.44, edge=0.32, gap=0.5, seed=6),
    hero=dict(yaw=38, pitch=8, eye=10))

#        centre              radii                 tilt about x
SEGS = [((0, 0.72, 0.90), (0.36, 0.34, 0.38), 30),
        ((0, 1.02, 0.50), (0.54, 0.50, 0.40), 16),
        ((0, 1.14, 0.07), (0.62, 0.57, 0.41), 2),
        ((0, 1.08, -0.36), (0.59, 0.55, 0.40), -14),
        ((0, 0.88, -0.76), (0.48, 0.47, 0.40), -30)]
#        segment, out, forward, foot height: no ground out here, so every pair stands differently
LEGS = [(1, 0.20, 0.30, 0.0), (2, 0.46, 0.02, 0.30), (3, 0.30, -0.16, 0.05), (4, 0.20, -0.36, 0.28)]


def build(pose):
    a = Animal(dict(skin="#B3AC97", fold="#787159", belly="#D6D0BC", ring="#CF8763"))
    hero = pose == "hero"
    rng = np.random.default_rng(12)
    curl = 1.0 if hero else 0.0

    def seg(i):
        c, r, t = SEGS[i]
        c = V(*c) + V(0, -0.10 * curl * abs(i - 2) ** 1.5 * 0.5, 0)
        return c, V(*r), rot((1, 0, 0), t * (1 + 0.25 * curl))

    for i in range(5):
        c, r, R = seg(i)
        b = Blob(0.05)
        b.ell(c, r, R=R)
        if i == 0:
            m = R @ unit(V(0, -0.10, 1))
            push = 0.10 if hero else 0.0
            b.cone(c + m * 0.22, 0.190, c + m * 0.44, 0.165, k=0.04)
            b.cone(c + m * 0.40, 0.140, c + m * (0.54 + push), 0.135, k=0.015)
            b.ell(c + R @ V(0.21, 0.17, 0.20), 0.085, k=0.05, both=True)          # brow over each eye
            tube = (c, m, push)
        # Wrinkles run around the body, deeper towards the back edge of each bulge.
        b.bump = lambda p, c=c, R=R, i=i: (0.024 * np.sin(((p.reshape(-1, 3) - c) @ R)[:, 2] * 34 + 5 * noise(p.reshape(-1, 3), 2.2, i)) * smooth(0.95, -0.10, ((p.reshape(-1, 3) - c) @ R)[:, 2])
                                            + 0.012 * (noise(p.reshape(-1, 3), 9, i) - 0.5)).reshape(p.shape[:-1])

        def hide(P, c=c, R=R, r=r, i=i):
            q = (P.rest - c) @ R
            out = P.full("skin")
            n = noise(P.rest, 4, 3) - 0.5
            P.pick(out, q[:, 1] < -0.50 * r[1] + 0.10 * n, "belly")
            wr = np.sin(q[:, 2] * 34 + 5 * noise(P.rest, 2.2, i))
            P.pick(out, (wr < -0.78) & (q[:, 2] < 0.24) & (q[:, 1] > -0.62 * r[1]), "fold")
            P.pick(out, q[:, 2] < -0.80 * r[2], "fold")                                # shaded under the overlap
            if i == 0:
                d = (P.rest - tube[0]) @ tube[1]
                P.pick(out, (d > 0.385) & (d < 0.425), "fold")
                P.pick(out, d > 0.585, "belly")
            return out
        a.add(b.mesh(0.024), hide, name="head" if i == 0 else f"seg{i}", group=f"seg{i}", rough=0.12, grain=(9, 9, 3), gloss=0.15)

    # Mouth: a round tube, the signal ring around it, small feelers on the rim.
    c, m, push = tube
    e = c + m * (0.66 + push)
    Rm = look(m)
    wide = 0.118 if hero else 0.095

    def torus(u, v):
        t, q = u * 2 * np.pi, v * 2 * np.pi
        rr = wide + 0.040 + 0.040 * np.cos(q)
        return e + (np.stack([np.sin(t) * rr, np.cos(t) * rr, 0.040 * np.sin(q) * np.ones_like(t)], -1)) @ Rm.T
    a.add(skin(torus, 48, 12, closed=True), lambda P: P.pick(P.full("ring"), np.abs((P.u * 12) % 1 - 0.5) < 0.07, "fold"), name="ring", group="ring", gloss=0.8)
    a.add(ball(e + m * 0.012, (wide + 0.02, wide + 0.02, 0.03), Rm, n=14), "ink", group="hole", line=False)
    for k in range(6):
        t = 2 * math.pi * (k + 0.5) / 6
        o = Rm @ V(math.sin(t), math.cos(t), 0)
        p0 = e - m * 0.09 + o * 0.150
        a.add(loft([p0, p0 + o * 0.060 + m * 0.060, p0 + o * 0.075 + m * 0.125], [0.030, 0.026, 0.012], n=8, m=8), "belly", group=f"pap{k}")

    # Two bead eyes under heavy lids, mostly asleep.
    c0, _, R0 = seg(0)
    for s in (-1, 1):
        ec = c0 + R0 @ V(s * 0.225, 0.125, 0.235)
        Re = R0 @ look((s * 0.55, 0.25, 0.80))
        a.add(ball(ec, 0.060, Re), eye_bead, name=f"eye{s}", group=f"eye{s}", gloss=2)
        op = (0.55 if s > 0 else 0.20) if hero else 0.10
        a.add(lid(ec, 0.060, Re, tilt=-12, open_=op, thick=1.18), "fold", group=f"lid{s}")

    # Eight stumpy legs: always the same leg, each pair turned differently, four claws on each.
    for s in (-1, 1):
        for k, (i, out, fwd, foot_y) in enumerate(LEGS):
            c, r, R = seg(i)
            kick = (rng.uniform(-1, 1) if hero else 0.0)
            root = c + V(s * r[0] * 0.66, -r[1] * 0.52, 0.02 if k < 3 else -0.10)
            foot = V(root[0] + s * (out + 0.10 * abs(kick)), foot_y + (0.16 + 0.14 * kick if hero else 0), root[2] + fwd + 0.26 * kick)
            if hero and s > 0 and k == 0:          # reaching for you
                foot = root + V(s * 0.62, -0.26, 0.40)
            knee = lerp(root, foot, 0.50) + V(s * 0.08, 0.03, 0.03 * (1 if k < 2 else -1))
            d = unit(foot - knee)
            lg = Blob(0.035)
            lg.cone(root, 0.245, knee, 0.200).cone(knee - d * 0.02, 0.172, foot, 0.150)
            lg.bump = lambda p, root=root, d=d: (0.010 * np.sin(((p.reshape(-1, 3) - root) @ unit(foot - root)) * 30)).reshape(p.shape[:-1])

            def sock(P, knee=knee, d=d, foot=foot, root=root):
                t = (P.rest - knee) @ d
                out_ = P.full("skin")
                P.pick(out_, np.abs(t + 0.005) < 0.020, "fold")
                return P.pick(out_, (P.rest - foot) @ d > 0.03, "belly")
            a.add(lg.mesh(0.018), sock, name=f"leg{s}" if k == 0 else f"lg{s}{k}", group=f"leg{s}{k}", rough=0.10, grain=(9, 9, 9), gloss=0.15)
            # Claws fan out from the sole, hooked back towards the body.
            sd = unit(np.cross(d, V(0, 0, 1) if k < 3 else V(1, 0, 0)))
            fw = np.cross(sd, d)
            tw = rot(d, (-34, 8, 38, -70)[k] * s)
            for j in range(4):
                g = math.radians(-54 + 36 * j)
                o = tw @ (sd * math.sin(g) + fw * math.cos(g))
                p0 = foot + d * 0.10 + o * 0.075
                ln = 0.20 * (1.0 if j in (1, 2) else 0.82)
                pts = [p0 - d * 0.06, p0 + d * ln * 0.45 + o * ln * 0.50, p0 + d * ln * 0.95 + o * ln * 0.40, p0 + d * ln * 1.12 + o * ln * 0.02]
                a.add(loft(pts, [0.034, 0.030, 0.019, 0.004], n=12, m=8), "fold", group=f"cl{s}{k}{j}", name=f"leg{s}" if k == 0 else f"lg{s}{k}", gloss=1.2)
    if hero:
        turn(a, rot((0, 0, 1), 12) @ rot((1, 0, 0), -10), about=(0, 1.1, 0))
    return settle(a)
