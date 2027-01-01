from ink import *

INFO = dict(
    name="Noctulip", rarity="episch", kind="Krabbler, Pflanzentier auf Wurzelfüßen, nur nachts", dark=True,
    air=("#3b4a5c", "#1e2636", "#0c0f19"), night=0.35,
    labels=dict(out="Lappen außen", inn="Lappen innen", stem="Stiel", root="Wurzelfüße", glow="Leuchtherz (Signal)"),
    profile=["Halb Tier, halb Pflanze: ein Bündel aus sechs Wurzelfüßen, ein biegsamer Stiel und ein Kopf aus fünf ledrigen Lappen.",
             "Hinter den Lappen sitzen die Lichtorgane, mit denen es Nachtfalter anlockt, zwischen ihnen liegen fünf Augenpunkte.",
             "Es gleitet ohne zu schwanken, gähnt mit dem ganzen Kopf und hält still, wenn Falter auf ihm sitzen."],
    mark="Der Kopf klappt auf wie eine Blüte, und darin schlägt ein grün leuchtendes Herz an Fäden, das man weit durch den Wald sieht.",
    motion=[("Fünf Lappen am Kelch", "Öffnen sich nachts einzeln nacheinander, bei Scheu bleibt nur ein Lichtspalt."),
            ("Stiel in zwei Gelenken", "Neigt den Kopf zu dir herunter, folgt dir langsam."),
            ("Sechs Wurzelfüße", "Kriechen wellenförmig, der Stiel bleibt dabei ruhig.")],
    fit=(1, 2.5), sizes=[("Wurzelfüße, alle", "roots"), ("Stiel", "stem"), ("Kopf als Knospe", "bud"), ("Kopf offen", (1.75, 1.85, 0.95)), ("Ein Lappen, zu", "lobe0"), ("Leuchtherz", "heart")],
    catch=dict(cover="farn", text="Im dunklen Farn geht ein grüner Spalt auf. Falter kreisen darum, dann öffnet sich Lappen für Lappen der Kopf.", yaw=24, pitch=2, size=1.02, sink=0.50, edge=0.36, gap=0.5),
    hero=dict(yaw=30, pitch=2, eye=10), floor=190)


def build(pose):
    a = Animal(dict(out="#4B3050", inn="#8C5B86", stem="#3D5A3E", root="#8A6A3C"), glow="#CFE88A")
    hero = pose == "hero"
    rng = np.random.default_rng(12)
    if hero:
        st = [(0, 0.38, -0.10), (0.05, 0.85, -0.36), (0.06, 1.35, -0.42), (0.02, 1.72, -0.22), (0, 1.80, 0.06)]
        axis, head = unit(V(0.02, -0.10, 1)), V(0, 1.78, 0.14)
    else:
        st = [(0, 0.38, -0.06), (0.05, 0.80, -0.26), (0.05, 1.25, -0.28), (0.01, 1.58, -0.12), (0, 1.66, 0.06)]
        axis, head = unit(V(0, 0.34, 1)), V(0, 1.66, 0.10)
    X = unit(np.cross(V(0, 1, 0), axis)); Y = np.cross(axis, X)

    # Stem with soft ribs and healed thorn scars.
    def stem(P):
        out = P.full("stem")
        rib = np.abs((P.u * 7 + 0.45 * np.sin(P.v * 9)) % 1 - 0.5) < 0.075
        P.pick(out, rib, "root")
        f1, _, k = cells(P.p, 7.5, 2)
        P.pick(out, (f1 < 0.26) & (k > 0.62), "glow")
        return P.pick(out, P.v > 0.93, "out")
    ribs = lambda v, u: 1 + 0.06 * np.cos(2 * np.pi * u * 7 + 2.8 * np.sin(v * 9))
    a.add(loft(st, [0.175, 0.125, 0.112, 0.125, 0.19], n=90, m=42, mod=ribs), stem, name="stem", rough=0.06, grain=(6, 6, 6))
    cc = spline(st, 40)
    for i in range(11):
        k = 7 + int(i * 2.5)
        t = unit(cc[min(k + 1, 39)] - cc[k])
        g = unit(np.cross(t, V(math.cos(i * 2.4), 0.1, math.sin(i * 2.4))))
        p = cc[k] + g * 0.10
        L = rng.uniform(0.09, 0.15)
        a.add(loft([p, p + g * L * 0.6 + t * 0.02, p + g * L - t * 0.05], [0.038, 0.024, 0.003], n=7, m=8), "root", group=f"th{i}")
    # Two sheaths at the base.
    for s, L, tw in ((-1, 0.62, 0.5), (1, 0.48, -0.9)):
        d = V(s * math.cos(tw), 0, math.sin(tw))
        p = V(0, 0.42, -0.08)
        a.add(loft([p + d * 0.08, p + d * 0.30 + V(0, L * 0.55, 0), p + d * 0.52 + V(0, L * 0.90, 0), p + d * 0.78 + V(0, L * 0.74, 0)], [0.11, 0.17, 0.12, 0.0], [0.05, 0.035, 0.03, 0.0], up=-d + V(0, 0.6, 0), n=30, m=22), lambda P: P.pick(P.pick(P.full("stem"), np.abs(np.cos(2 * np.pi * P.u)) < 0.07 * (1.1 - P.v), "root"), P.v > 0.88, "out"), rough=0.06, group=f"sh{s}")

    # Root feet: thick at the knot, creeping ends, small side roots.
    knot = Blob(0.10)
    knot.ell((0, 0.36, -0.08), (0.23, 0.20, 0.23))
    tips = []
    for i in range(6):
        t = 2 * math.pi * i / 6 + 0.3 + rng.uniform(-0.15, 0.15)
        o, q = V(math.sin(t), 0, math.cos(t)), V(math.cos(t), 0, -math.sin(t))
        L = rng.uniform(0.74, 0.92)
        lift = 0.20 if (hero and i == 0) else 0.0
        w = rng.uniform(-0.16, 0.16)
        pts = [V(0, 0.34, -0.08) + o * 0.12, V(0, 0.42, -0.08) + o * 0.34 + q * w * 0.3, V(0, 0.14 + lift, -0.08) + o * 0.58 + q * w, V(0, 0.05 + lift * 1.1, -0.08) + o * L + q * w * 0.4]
        c = spline(pts, 9)
        r = np.interp(np.linspace(0, 1, 9), [0, 0.35, 0.7, 1], [0.135, 0.105, 0.07, 0.022])
        knot.chain(list(c), list(r), k=0.05)
        for sd in (-1, 1):
            b0 = c[6]
            e = b0 + (q * sd * 0.9 + o * 0.6) * 0.20
            e[1] = max(0.02, b0[1] * 0.3 + lift * 0.3)
            knot.cone(b0, 0.046, e, 0.014, k=0.03)
    knot.bump = lambda p: 0.014 * np.sin(np.arctan2(p[..., 0], p[..., 2] + 0.08) * 24 + p[..., 1] * 9)
    knot.ground()

    def bark(P):
        out = P.full("root")
        r = np.hypot(P.p[:, 0], P.p[:, 2] + 0.08)
        g = noise(P.p, (5, 11, 5), 4)
        P.pick(out, P.p[:, 1] + 0.18 * g > 0.47, "stem")
        return P.pick(out, (r > 0.62 + 0.12 * g), "out")
    a.add(knot.mesh(0.022), bark, name="roots", rough=0.22, grain=(11, 4, 11))

    # Cup that holds the head.
    cup = Blob(0.08).ell(head - axis * 0.03, (0.21, 0.21, 0.20)).ell(head + axis * 0.06, (0.24, 0.24, 0.13))
    a.add(cup.mesh(0.024), "out", rough=0.05)

    # Five leathery lobes: one closed piece each, rough outside, smooth inside.
    opens = [0.96, 0.86, 1.0, 0.78, 0.90] if hero else [0.34, 0.26, 0.22, 0.30, 0.24]
    for i in range(5):
        a0 = math.radians(72 * i + 4)
        op = opens[i]
        L = (1.14, 1.00, 1.08, 0.96, 1.05)[i] * (1 if hero else 0.90)

        def lobe(u, v, a0=a0, op=op, L=L, i=i):
            x = np.where(u < 0.5, u * 4 - 1, 3 - u * 4)             # out along the back, in along the front
            inner = (u >= 0.5)
            s = v
            wid = 0.37 * np.sin(np.pi * np.clip(0.15 + 0.85 * s, 0, 1)) ** 0.85 * (1 - 0.18 * s) * (1 + 0.07 * np.sin(s * 23 + i) * np.abs(x)) + 0.004
            # Bud and open flower are two profiles; the lobe is somewhere between.
            r0, z0 = 0.15 + 0.24 * np.sin(np.pi * np.clip(s * 1.02, 0, 1) ** 0.8), s * L
            ang = 0.55 + 1.25 * s + 0.9 * s ** 3
            r1 = 0.16 + L * 0.90 * (np.sin(0.45 + 0.95 * s) - math.sin(0.45)) * 1.25 + 0.05 * s
            z1 = L * (0.62 * np.sin(np.pi * np.clip(s * 0.62, 0, 1)) - 0.20 * s ** 2.5)
            r, z = lerp(r0, r1, op), lerp(z0, z1, op)
            th = 0.030 * (1 - x * x) ** 0.5 * (1 - 0.6 * s) + 0.006
            r = r + np.where(inner, -th, th) * (0.5 + 0.5 * (1 - op)); z = z + np.where(inner, th, -th) * op
            da = x * wid / np.maximum(r, 0.17) * lerp(1.15, 1.0, op)
            da = np.clip(da, -0.86, 0.86)
            curl = 0.07 * x * x * op * np.sin(np.pi * s)
            t = a0 + da
            return head + X * (np.sin(t) * r)[:, None] + Y * (np.cos(t) * r)[:, None] + axis * (z + curl)[:, None]

        def leather(P, i=i):
            x = np.where(P.u < 0.5, P.u * 4 - 1, 3 - P.u * 4)
            inner = P.u >= 0.5
            v = P.v
            out = P.full("out")
            P.pick(out, inner, "inn")
            ax = np.abs(x)
            vein = (np.abs(ax - 0.42 * np.sin(np.pi * np.clip(v, 0, 1))) < 0.035) | (ax < 0.03 * (1.3 - v))
            P.pick(out, inner & vein & (v > 0.12) & (v < 0.9), "out")
            f1, _, k = cells(np.stack([x * 1.7, v * 6.5, np.full_like(v, i * 7.0)], -1))
            P.pick(out, inner & (f1 < 0.20 + 0.14 * k) & (k > 0.30) & (v > 0.24) & (v < 0.80) & (ax < 0.8), "glow")
            P.pick(out, inner & ((v > 0.93) | (ax > 0.95)), "out")
            P.pick(out, ~inner & (vein | (np.abs((v * 8 - ax * 1.4) % 1 - 0.5) < 0.045)) & (v < 0.92), "inn")
            return P.pick(out, ~inner & (v < 0.10), "stem")
        m = skin(lobe, 65, 44)
        a.add(m, leather, rough=0.08, grain=(9, 9, 9), group=f"lobe{i}", gloss=0.4)
        # Hooked tip.
        e = lobe(np.array([0.25, 0.25]), np.array([0.90, 1.0]))
        d = unit(e[1] - e[0])
        out_d = unit(e[1] - head - axis * ((e[1] - head) @ axis))
        a.add(loft([e[1] - d * 0.05, e[1] + d * 0.05, e[1] + d * 0.13 + out_d * 0.05 * op - axis * 0.02], [0.045, 0.032, 0.004], n=8, m=8), "stem", group=f"lobe{i}")

        # Stiff lashes along the rim, they mesh when the head is shut.
        for sd in (0.0, 0.5):
            for j in range(6):
                v0 = 0.34 + 0.095 * j
                uu = np.array([sd + 0.002, sd + 0.06]) if sd == 0 else np.array([sd - 0.002, sd - 0.06])
                rimp = lobe(uu, np.array([v0, v0]))
                dr = unit(rimp[0] - rimp[1] + d * 0.05 + axis * (0.02 if hero else 0.05))
                ll = 0.16 * (1 - 0.08 * j)
                a.add(loft([rimp[1] * 0.3 + rimp[0] * 0.7, rimp[0] + dr * ll * 0.5, rimp[0] + dr * ll + axis * 0.03], [0.024, 0.017, 0.003], n=7, m=7), "out", group=f"la{i}{sd}{j}")

        # An eye point in the gap to the next lobe.
        t = a0 + math.radians(36)
        rad = X * math.sin(t) + Y * math.cos(t)
        r = 0.29 if hero else 0.335
        q = head + rad * r + axis * (0.13 if hero else 0.10)
        a.add(ball(q, 0.060, n=14), "ink", gloss=0)
        a.add(ball(q + axis * 0.032 + rad * 0.026, 0.030, n=12), "glow", group=f"eye{i}")

    # The heart: five swollen chambers, hung in threads.
    hc = head + axis * (0.28 if hero else 0.36)
    pump = Blob(0.045)
    for i in range(5):
        t = math.radians(72 * i + 40)
        o = X * math.sin(t) + Y * math.cos(t)
        pump.ell(hc + o * 0.085 + axis * 0.02, 0.095 if i != 2 else 0.115)
    pump.cone(hc, 0.10, hc + axis * 0.16 + Y * 0.02, 0.060)
    a.add(pump.mesh(0.018), lambda P: P.pick(P.full("glow"), np.abs(noise(P.p, 11, 5) - 0.5) < 0.035, "stem"), group="heart")
    for i in range(10):
        t = math.radians(36 * i + 10)
        o = X * math.sin(t) + Y * math.cos(t)
        L = 0.42 if i % 2 else 0.30
        k = 1.0 if hero else 0.45
        p0, p3 = head + o * 0.13 + axis * 0.10, head + o * (0.13 + L * 0.62 * k) + axis * (0.30 + L)
        mid_ = lerp(p0, p3, 0.5) + o * 0.05 * k
        if hero or i % 5 == 0:
            a.add(loft([p0, mid_, p3], [0.018, 0.013, 0.011], n=14, m=7), "inn", group=f"s{i}")
            a.add(ball(p3, 0.034, n=10), "glow", group=f"s{i}")
    a.lamp(hc + axis * 0.18, 0.72, 0.75 if hero else 0.45)

    # Night moths that it holds still for.
    for k, (p, ang) in enumerate(((V(0.62, 2.28, 0.62), 30), (V(-0.70, 1.20, 0.80), -40), (V(-0.34, 2.52, 0.35), 15)) if hero else ()):
        for s in (-1, 1):
            d = rot((0, 0, 1), ang) @ V(s * 0.9, 0.5, 0.1)
            a.add(loft([p, p + d * 0.06, p + d * 0.13 + V(0, -0.02, 0)], [0.012, 0.045, 0.02], [0.006, 0.008, 0.004], up=(0, 0, 1), n=8, shape="blade", tip=False), "glow", group=f"m{k}{s}")
        a.add(loft([p + V(0, 0.035, 0), p - V(0, 0.05, 0)], [0.012, 0.010], n=5, m=6), "stem", group=f"m{k}")
    for _ in range(16 if hero else 0):
        t, r = rng.uniform(0, 6.28), rng.uniform(0.4, 1.3)
        a.motes.append((head + X * math.cos(t) * r + Y * math.sin(t) * r + axis * rng.uniform(0.2, 1.0), rng.uniform(0.006, 0.013)))
    return a
