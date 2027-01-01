from starsea_kit import *

INFO = dict(
    name="Nebbit", rarity="selten", kind="Schwimmer, Springkrebs", dark=True,
    air=("#3f8f8a", "#1d4250", "#0a1424"),
    labels=dict(shell="Panzer", edge="Ringkanten, Beine", dark="Rücken, Adern", glow="Schwanzfächer"),
    profile=["Ein Springkrebs in einem Panzer aus sieben Ringen, die sich ineinander schieben, gekrümmt wie eine gespannte Feder.",
             "Zwei steife, geäderte Antennenblätter stehen wie Segel hoch und steuern, feine Beinkämme kämmen Staub aus, die Augen sitzen auf kurzen Stielen.",
             "Es spannt sich, schnellt rückwärts durch eine Wolke und schaut dann durch das runde Loch, das es hinterlassen hat."],
    mark="Der Schwanzfächer aus fünf Blättern leuchtet rosa wie ein erleuchtetes Fenster. Er liegt nach vorn eingerollt unter der Brust, man sieht ihn auch von vorn.",
    motion=[("Sieben Panzerringe", "Krümmen sich zum Sprung und strecken sich mit einem Schlag."),
            ("Zwei Antennenblätter", "Stehen bei Neugier hoch, legen sich bei Scheu flach nach hinten."),
            ("Schwanzfächer", "Spreizt sich vor dem Sprung und wird heller.")],
    fit=(1, 2.3),
    sizes=[("Kopf mit Brust", "head"), ("Antennenblatt", "blade1"), ("Panzerring, größter", "ring1"), ("Schwanzfächer", "fan"),
           ("Beinkamm", "legs1"), ("Augenstiel mit Auge", "eye1")],
    catch=dict(cover="petrol", text="In der Wolke ist ein rundes Loch. Zwei Blätter schieben sich hoch, dahinter leuchtet es rosa.",
               yaw=32, pitch=4, size=1.0, sink=0.32, edge=0.32, gap=0.6, seed=8),
    hero=dict(yaw=40, pitch=8, eye=11))


def build(pose):
    a = Animal(dict(shell="#9E4F58", edge="#DDB9A0", dark="#57303E"), glow="#E58BB0")
    hero = pose == "hero"
    rng = np.random.default_rng(14)

    # Spine (x = 0): over the back, down and curled forward under the belly.
    sp = [V(0, 1.60, 0.38), V(0, 1.74, -0.25), V(0, 1.52, -0.98), V(0, 1.00, -1.36), V(0, 0.42, -1.20), V(0, 0.10, -0.66), V(0, 0.02, 0.0), V(0, 0.04, 0.55), V(0, 0.10, 0.84)]
    NS = 240
    c = spline(sp, NS)
    rad = [0.42, 0.43, 0.40, 0.355, 0.30, 0.245, 0.20]

    def section(v, u):
        """An arch of armour with a flap hanging down each side."""
        ang = (2 * np.pi * u - np.pi / 2) % (2 * np.pi) - np.pi            # 0 = straight down
        k = 1 + 0.30 * np.exp(-((np.abs(ang) - 0.80) / 0.30) ** 2) - 0.32 * np.exp(-(ang / 0.48) ** 2)
        return k * (0.84 + 0.38 * v ** 2.6)

    for i in range(7):
        t0, t1 = max(0.0, i / 7 - 0.02), min(1.0, (i + 1) / 7 + 0.045)
        seg = c[int(t0 * (NS - 1)):int(t1 * (NS - 1)) + 1]
        seg = seg[::max(1, len(seg) // 7)]
        r = rad[i]

        def plate(P, i=i):
            ang = (2 * np.pi * P.u - np.pi / 2) % (2 * np.pi) - np.pi
            top = np.cos(ang) * -1
            n = noise(P.p, 9, 2) - 0.5
            out = P.full("shell")
            P.pick(out, (top > 0.48 + 0.10 * n) & (P.v < 0.78) & (P.v > 0.10), "dark")                     # saddle along the back
            P.pick(out, (np.abs(ang) < 0.50) & (P.v < 0.80), "edge")                         # soft belly between the flaps
            P.pick(out, P.v > 0.86, "edge")                                                  # rear rim of the ring
            if i == 3:                                                                       # an old healed scar
                P.pick(out, (np.abs(ang - 1.9 - 1.2 * (P.v - 0.5)) < 0.07) & (P.v > 0.2) & (P.v < 0.75), "edge")
            return out
        a.add(loft(list(seg), [r * 0.80] * len(seg), [r] * len(seg), n=14, m=40, mod=section, tip=False), plate,
              name=f"ring{i + 1}", group=f"ring{i}", gloss=0.9, rough=0.05)

    # Head with chest: one shield with a pointed beak.
    b = Blob(0.10)
    b.ell((0, 1.50, 0.80), (0.345, 0.40, 0.62))
    b.ell((0, 1.30, 0.70), (0.30, 0.26, 0.50), k=0.08)
    b.chain([(0, 1.66, 1.10), (0, 1.66, 1.50), (0, 1.58, 1.86)], [0.13, 0.07, 0.015], k=0.06)
    b.ell((0.20, 1.58, 1.28), (0.09, 0.08, 0.12), k=0.05, both=True)

    def shield(P):
        x, y, z = P.rest.T
        n = noise(P.rest, 8, 5) - 0.5
        out = P.full("shell")
        P.pick(out, (y > 1.74 + 0.05 * n - 0.5 * np.abs(x)) & (z < 1.25), "dark")
        P.pick(out, (y > 1.66) & (z >= 1.25) & (np.abs(x) < 0.05), "dark")
        P.pick(out, y < 1.19 + 0.04 * n, "edge")
        groove = np.abs(z - 0.62 + 0.55 * (y - 1.45) ** 2 * 3) < 0.012                       # the fold between head and chest
        return P.pick(out, groove & (y > 1.22) & (y < 1.72), "dark")
    a.add(b.mesh(0.022), shield, name="head", group="head", gloss=0.9, rough=0.05)

    # Eyes: beads on short stalks.
    for s in (-1, 1):
        lift = 0.06 if hero else 0
        p0, p1 = V(s * 0.21, 1.60, 1.33), V(s * 0.36, 1.70 + lift, 1.50)
        a.add(loft([p0, lerp(p0, p1, 0.5) + V(0, 0.02, 0), p1], [0.055, 0.045, 0.05], n=10, m=12), "edge", name=f"eye{s}", group=f"stalk{s}")
        a.add(ball(p1 + unit(p1 - p0) * 0.05, 0.076, look((s * 0.55, 0.1, 0.8)), n=16), eye_bead, name=f"eye{s}", group=f"eye{s}")
        # A short feeler beside the beak.
        q = [V(s * 0.12, 1.52, 1.36), V(s * 0.20, 1.48, 1.70), V(s * 0.30, 1.36, 1.98), V(s * 0.36, 1.18, 2.12)]
        a.add(loft(q, [0.030, 0.022, 0.015, 0.008], n=24, m=8), lambda P: P.pick(P.full("edge"), (P.v * 9) % 1 < 0.25, "shell"), group=f"feel{s}")

    # Antenna blades: stiff sails on a rib, veined, notched at the trailing edge.
    for s in (-1, 1):
        out_ = (0.62 if s > 0 else 0.50) if hero else 0.50
        b0 = V(s * 0.33, 1.66, 1.00)
        r = unit(V(s * out_, 0.86, -0.42 + (0.14 if hero and s < 0 else 0)))
        hdir = unit(V(s * 0.62, 0.0, -0.78))
        hdir = unit(hdir - (hdir @ r) * r)
        nrm = np.cross(r, hdir) * s
        L = 1.42 if s > 0 else 1.36
        notch = [(0.50, 0.050, 0.50), (0.74, 0.035, 0.38)] if s > 0 else [(0.40, 0.040, 0.42), (0.66, 0.050, 0.55), (0.86, 0.03, 0.3)]

        def sail(u, v, b0=b0, r=r, hdir=hdir, nrm=nrm, L=L, notch=notch):
            w = 0.70 * np.sin(np.pi * np.clip(u, 0, 1) ** 1.30) ** 0.80 + 0.015
            for at_, wd, dp in notch:
                w = w * (1 - dp * np.clip(1 - np.abs(u - at_) / wd, 0, 1) * (v > 0.3))
            x = -0.10 + 1.10 * v
            lean = -0.16 * u * u
            return b0 + r * (L * u)[:, None] + V(0, 0, 1) * (lean - 0.18 * x * w * u)[:, None] + hdir * (x * w)[:, None] + nrm * (0.07 * np.sin(np.pi * v) * np.sin(np.pi * u))[:, None]

        def veins(P):
            out = P.full("shell")
            P.pick(out, np.abs(((P.u - 0.42 * P.v) * 7.5) % 1 - 0.5) < 0.075, "dark")
            P.pick(out, P.v < 0.16, "dark")
            P.pick(out, (P.v > 0.90) | (P.u > 0.965), "edge")
            return out
        a.add(skin(sail, 90, 20), veins, name=f"blade{s}", group=f"blade{s}", rough=0.04)
        rib = [b0 - r * 0.30 + V(-s * 0.06, -0.04, 0.06), b0, b0 + r * L * 0.5 + V(0, 0, -0.04), b0 + r * L + V(0, 0, -0.16)]
        a.add(loft(rib, [0.085, 0.060, 0.038, 0.012], n=30, m=10, mod=rings(9, 0.10)), lambda P: P.pick(P.full("dark"), P.v < 0.16, "shell"), name=f"blade{s}", group=f"rib{s}")

    # Leg combs: fine legs that comb dust, in two rows under the chest.
    for s in (-1, 1):
        for j in range(10):
            z = 1.14 - 0.095 * j
            L = 0.42 + 0.10 * math.sin(j * 1.1 + s)
            sw = (0.10 * math.sin(j * 0.9 + 1.5 * s)) if hero else 0
            p = [V(s * 0.20, 1.12, z), V(s * 0.36, 1.12 - 0.42 * L, z + 0.10 + sw), V(s * 0.31, 1.12 - 0.85 * L, z + 0.26 + sw), V(s * 0.20, 1.12 - L, z + 0.40 + sw)]
            a.add(loft(p, [0.026, 0.022, 0.016, 0.005], n=16, m=8), lambda P: P.pick(P.full("edge"), P.v > 0.86, "dark"), name=f"legs{s}", group=f"leg{s}{j}")

    # Tail fan: five leaves, lit from inside like a window with dark bars.
    B = V(0, 0.10, 0.82)
    a.add(ball(B + V(0, 0, -0.04), (0.19, 0.20, 0.16), n=14), "shell", group="ring6", name="ring7")
    wide = 1.18 if hero else 1.0
    for j, (deg, L, W) in enumerate(((-60, 0.92, 0.25), (-30, 1.12, 0.29), (0, 1.20, 0.27), (30, 1.08, 0.29), (60, 0.92, 0.25))):
        t = math.radians(deg * wide)
        d = unit(V(math.sin(t), 0.66 * math.cos(t) + 0.12, 0.75 * math.cos(t) + 0.45 * abs(math.sin(t))))
        nr = unit(np.cross(d, V(math.cos(t), 0, -0.4 * math.sin(t))))
        p = [B + d * 0.02, B + d * L * 0.40, B + d * L * 0.78, B + d * L]

        def pane(P):
            edge_ = np.abs(np.cos(2 * np.pi * P.u))
            out = P.full("glow")
            P.pick(out, edge_ < 0.10, "dark")
            P.pick(out, (np.abs((P.v * 4.2 + 0.25 * edge_) % 1 - 0.5) > 0.44) & (P.v > 0.12), "dark")
            P.pick(out, (edge_ > 0.93) | (P.v > 0.955), "shell")
            return P.pick(out, P.v < 0.10, "shell")
        a.add(loft(p, [0.07, W, W * 0.92, 0.02], [0.030, 0.022, 0.016, 0.008], up=nr, n=30, m=20), pane, name="fan", group=f"fan{j}")
    a.lamp(B + V(0, 0.6, 1.1), 1.1, 0.75)
    a.lamp(B + V(0, 0.45, 0.15), 0.8, 0.5)

    if hero:
        turn(a, rot((0, 0, 1), -8) @ rot((1, 0, 0), -14), about=(0, 1.0, 0))
        dust(a, rng, 26, (-1.0, -0.2, -2.2), (1.0, 2.4, -0.6), (0.006, 0.016))
    return settle(a)
