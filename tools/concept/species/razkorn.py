from ink import *

INFO = dict(
    name="Razkorn", rarity="mythisch", kind="Läufer, schwerer Knöchelgänger, nur nachts", dark=True,
    air=("#5a2f2e", "#281a22", "#0d0b11"), night=0.15,
    labels=dict(plate="Platten", edge="Bruchkanten", hot="Heiße Ränder", glow="Fugen, Augen (Signal)"),
    profile=["Ein Knöchelgänger aus den Rosenfelsen, mit hohen Schultern, abfallendem Rücken und einem Kopf, der tief davor hängt.",
             "Seine Haut sind Platten aus Basalt, dazwischen glühen die Fugen, ein Maul sieht man nicht, nur eine Naht.",
             "Es geht sehr langsam und völlig lautlos, der Wind hört auf, und es setzt die Hand neben kleinen Tieren ab, nie darauf."],
    mark="Auf den Schultern trägt es eine Krone aus abgebrochenen Basaltsäulen. Steht es still, ist es ein Fels unter Felsen.",
    motion=[("Kopf am tiefen Hals", "Dreht sich allein zu dir, der Körper bleibt stehen. Kein Blinzeln."),
            ("Arme: Schulter, Ellbogen, Knöchel", "Passgang, jede Faust wird erst abgelegt, dann belastet."),
            ("Fugenglut", "Atmet langsam, bei Scheu erlischt sie bis auf einen Spalt.")],
    fit=(1, 4.0), sizes=[("Rumpf", "trunk"), ("Krone", "crown"), ("Kopf", "head"), ("Arm mit Faust", "arm1"), ("Hinterbein", "hl1"), ("Schwanz mit Keule", "tail")],
    catch=dict(cover="basalt", text="Ein Felsen zu viel zwischen den Felsen. Vier schmale Glutspalte gehen auf, und der Wind hört auf.", yaw=20, pitch=3, size=0.98, sink=0.30, edge=0.38, gap=0.45),
    hero=dict(yaw=31, pitch=-3, eye=17), floor=210)


def build(pose):
    a = Animal(dict(plate="#2A242B", edge="#54454A", hot="#7A2E22"), glow="#FF5A2E")
    a.hot, a.hotc = 0.65, "#FFC070"
    hero = pose == "hero"
    rng = np.random.default_rng(21)
    SC = 2.05                     # plates per stud
    heart = V(0, 2.2, 0.6)

    def crust(p):
        """Plates stand proud, seams sink in, each plate has its own height."""
        q = p.reshape(-1, 3)
        f1, f2, k = cells(q, SC, 5)
        return ((smooth(0.03, 0.20, f2 - f1) * 0.060 + (k - 0.5) * 0.075)).reshape(p.shape[:-1])

    def skinpaint(P, far=1.0):
        q = P.p
        f1, f2, k = cells(q, SC, 5)
        g = f2 - f1
        out = P.full("plate")
        P.pick(out, (k > 0.80), "edge")
        chip = noise(q, 9, 3)
        P.pick(out, (g < 0.24) & (chip > 0.52), "edge")
        d = np.linalg.norm((q - heart) * V(0.8, 1, 0.75), axis=1)
        w = np.clip(1.15 - d / 3.4, 0.12, 1) * (1.0 if hero else 0.85)
        live = noise(q, 1.3, 9) > 0.36 + 0.42 * np.clip(d / 3.2 - 0.30, 0, 1)
        P.pick(out, (g < 0.045 + 0.065 * w) & live, "hot")
        P.pick(out, (g < 0.016 + 0.040 * w) & live, "glow")
        P.pick(out, (g < 0.04) & ~live, "ink")
        return out

    # Trunk: a wall of shoulders, back falling away to low hips.
    b = Blob(0.34)
    b.ell((0, 2.25, 0.52), (1.30, 0.80, 0.92))
    b.ell((0.88, 2.42, 0.48), (0.62, 0.62, 0.72), both=True)
    b.cone((0, 2.05, 0.1), 0.90, (0, 1.38, -1.45), 0.66)
    b.ell((0, 1.34, -1.55), (0.80, 0.62, 0.66))
    b.cone((0, 2.05, 1.05), 0.62, (0, 1.78, 1.50), 0.46)
    b.bump = crust
    a.add(b.mesh(0.046), skinpaint, rough=0.10, grain=(5, 5, 5), group="trunk")

    # Arms: longer than the hind legs, heaviest at the forearm, fists on the ground.
    for s in (-1, 1):
        if hero and s > 0:         # this hand is just being set down, beside something small
            J = [V(1.25, 2.30, 0.66), V(1.92, 1.62, 1.00), V(1.72, 0.86, 1.86)]
            F, tip = V(1.68, 0.62, 2.16), 0.42
        else:
            J = [V(s * 1.25, 2.30, 0.60), V(s * 1.98, 1.42, 0.52), V(s * 1.72, 0.62, 0.98)]
            F, tip = V(s * 1.68, 0.36, 1.20), 0.0
        arm = Blob(0.20).cone(J[0], 0.60, J[1], 0.44).cone(J[1], 0.47, lerp(J[1], J[2], 0.55), 0.56).cone(lerp(J[1], J[2], 0.55), 0.56, J[2], 0.42)
        arm.ell(F, (0.47, 0.34, 0.44), k=0.16)
        arm.bump = crust
        if tip == 0:
            arm.ground()
        a.add(arm.mesh(0.046), skinpaint, rough=0.10, grain=(5, 5, 5), group=f"arm{s}")
        for j in range(4):           # knuckles: four blunt stone fingers folded under
            x = F[0] + (j - 1.5) * 0.245
            k0 = V(x, F[1] + 0.12, F[2] + 0.30)
            k1 = V(x, F[1] - 0.08, F[2] + 0.50 - 0.05 * abs(j - 1.5))
            k2 = V(x, max(F[1] - 0.30, 0.12), F[2] + 0.34)
            fg = Blob(0.03).cone(k0, 0.150, k1, 0.160).cone(k1, 0.160, k2, 0.125)
            if tip == 0:
                fg.ground()
            fg.bump = lambda p, j=j: 0.022 * (np.cos(p[..., 1] * 21 + j) > 0.2)
            a.add(fg.mesh(0.030), lambda P, k1=k1: P.pick(P.pick(P.full("plate"), noise(P.p, 7, 2) > 0.62, "edge"), P.p[:, 1] > k1[1] + 0.13, "edge"), rough=0.10, group=f"fg{s}{j}")
        # Loose slabs on the outer arm.
        for j in range(5):
            t = 0.12 + 0.19 * j
            q = lerp(J[0], J[1], t) + V(s * 0.50, 0.22 - 0.05 * j, 0)
            d = unit(V(s * 0.75, 0.75 - 0.15 * j, -0.25 + 0.1 * (j % 2)))
            a.add(prism(q - d * 0.15, q + d * rng.uniform(0.14, 0.34), rng.uniform(0.17, 0.25), spin=rng.uniform(0, 1), cap=0.07, seed=j + 40), lambda P: P.pick(P.full("plate"), P.v > 0.999, "edge"), group=f"sl{s}{j}")

    # Short hind legs.
    for s in (-1, 1):
        dz = (0.22 if s < 0 else -0.10) if hero else 0
        leg = Blob(0.18).cone((s * 0.62, 1.32, -1.50), 0.52, (s * 0.98, 0.84, -1.16 + dz), 0.40).cone((s * 0.98, 0.84, -1.16 + dz), 0.38, (s * 0.96, 0.30, -1.52 + dz), 0.30)
        leg.ell((s * 0.98, 0.17, -1.38 + dz), (0.38, 0.22, 0.46), k=0.10)
        leg.bump = crust
        leg.ground()
        a.add(leg.mesh(0.046), skinpaint, rough=0.10, grain=(5, 5, 5), group=f"hl{s}")

    # Tail with a stone club.
    sw = 0.75 if hero else 0.0
    pts = [V(0, 1.30, -1.95), V(0.10 * sw, 0.98, -2.55), V(0.55 * sw, 0.66, -3.05), V(1.05 * sw, 0.55, -3.42)]
    t = Blob(0.16).chain(pts, [0.50, 0.36, 0.27, 0.30])
    C = pts[-1] + V(0.10 * sw, 0.02, -0.16)
    t.ell(C, (0.46, 0.40, 0.44), k=0.12)
    t.bump = crust
    t.ground()
    a.add(t.mesh(0.046), skinpaint, rough=0.10, grain=(5, 5, 5), group="tail")
    for j in range(9):
        d = unit(V(*(rng.normal(size=3) * V(1, 0.7, 0.9) + V(0, 0.55, -0.35))))
        a.add(prism(C + d * 0.22, C + d * rng.uniform(0.50, 0.72), rng.uniform(0.13, 0.19), spin=j, cap=0.06, seed=j), lambda P: P.pick(P.pick(P.full("plate"), P.v > 0.999, "edge"), P.v < 0.45, "hot"), group=f"cl{j}")

    # Crown: hexagonal columns packed side by side, broken at different heights.
    def column(P, warm=0.5):
        out = P.full("plate")
        P.pick(out, P.v > 0.999, "edge")                                     # broken top
        n = noise(P.p, (3, 9, 3), 6)
        P.pick(out, (np.abs((P.p[:, 1] * 2.3 + P.tag * 7 + 0.3 * n) % 1 - 0.5) < 0.035) & (P.v < 0.97), "ink")
        side = np.abs(P.u * 6 % 1 - 0.5) > 0.455
        P.pick(out, side & (P.v < 0.999) & (n > 0.42), "edge")
        return out
    n = 0
    R0 = 0.232
    for r in range(-3, 5):
        for c in range(-6, 7):
            x = (c + 0.5 * (r % 2)) * R0 * 1.80
            z = 0.50 + r * R0 * 1.58
            e = (x / 1.42) ** 2 + ((z - 0.45) / 0.92) ** 2
            if e > 1.0:
                continue
            e += rng.uniform(-0.08, 0.08)
            base = V(x * 0.94, 2.62 - 0.35 * e, z)
            d = unit(V(x * 0.42, 1.0, (z - 0.55) * 0.34 - 0.12))
            tall = (1.62 - 1.30 * e) * rng.uniform(0.62, 1.15) + 0.30 + 0.22 * math.sin(x * 3.1 + 0.7) * (1 - e)
            if rng.random() < 0.14:
                tall *= 0.5
            m = prism(base, base + d * max(0.34, tall), R0 * rng.uniform(0.93, 1.04), spin=math.pi / 6, cap=0.11, taper=0.96, seed=n)
            m.tag[:] = rng.random()
            a.add(m, column, rough=0.04, group=f"col{n}")
            n += 1
    for x in (-0.9, -0.3, 0.3, 0.9):
        a.lamp(V(x, 2.86, 1.34), 0.62, 0.42)
    # A few lone columns run down the spine, smaller and smaller.
    for j, (x, z, L, rr) in enumerate(((0.16, -0.62, 0.50, 0.20), (-0.20, -0.86, 0.42, 0.18), (0.10, -1.16, 0.36, 0.16), (-0.08, -1.48, 0.28, 0.14), (0.05, -1.78, 0.22, 0.12))):
        y = np.interp(z, [-1.8, -1.45, -0.5], [1.82, 1.96, 2.48])
        m = prism(V(x, y - 0.1, z), V(x * 1.3, y + L, z - 0.28 * L), rr, cap=0.08, seed=90 + j)
        a.add(m, column, group=f"sp{j}")

    # Head: a heavy wedge that hangs low in front, no mouth, only a seam.
    H = V(0.10 if hero else 0, 1.62, 2.08)
    T = rot((0, 1, 0), 12 if hero else 0) @ rot((1, 0, 0), 20)
    h = lambda x, y, z: H + T @ V(x, y, z)
    k = Blob(0.10)
    k.ell(h(0, 0.06, -0.08), (0.56, 0.46, 0.52), R=T)
    k.cone(h(0, -0.06, 0.10), 0.40, h(0, -0.34, 0.66), 0.27)
    k.ell(h(0, -0.48, 0.70), (0.31, 0.17, 0.20), R=T, k=0.06)
    k.chain([h(0.46, 0.16, 0.10), h(0.27, 0.19, 0.40), h(0.04, 0.10, 0.58)], [0.13, 0.13, 0.11], k=0.05, both=False)
    k.chain([h(-0.46, 0.16, 0.10), h(-0.27, 0.19, 0.40), h(-0.04, 0.10, 0.58)], [0.13, 0.13, 0.11], k=0.05, both=False)
    k.ell(h(0.40, -0.17, 0.10), (0.17, 0.21, 0.26), k=0.08); k.ell(h(-0.40, -0.17, 0.10), (0.17, 0.21, 0.26), k=0.08)

    def hcrust(p):
        q = (p.reshape(-1, 3) - H) @ T
        f1, f2, c = cells(np.abs(q) * V(1, 1, 1), 2.7, 11)
        return (smooth(0.02, 0.16, f2 - f1) * 0.035 + (c - 0.5) * 0.04).reshape(p.shape[:-1])
    k.bump = hcrust

    def face(P):
        q = (P.p - H) @ T
        f1, f2, c = cells(np.abs(q), 2.7, 11)
        g = f2 - f1
        out = P.full("plate")
        P.pick(out, c > 0.72, "edge")
        P.pick(out, (g < 0.17) & (noise(P.p, 11, 3) > 0.55), "edge")
        P.pick(out, g < 0.040, "ink")
        P.pick(out, (g < 0.055) & (q[:, 2] < 0.05), "hot")
        P.pick(out, (g < 0.024) & (q[:, 2] < 0.02), "glow")
        seam = np.abs(q[:, 1] + 0.42 - 0.10 * np.abs(q[:, 0]) * 2 + 0.03 * np.sin(q[:, 2] * 15))
        P.pick(out, (seam < 0.030) & (q[:, 2] > 0.22), "hot")
        return P.pick(out, (seam < 0.011) & (q[:, 2] > 0.30), "glow")
    a.add(k.mesh(0.030), face, rough=0.10, grain=(7, 7, 7), group="head")
    # Four narrow slits of ember, two on each side, never blinking.
    for s in (-1, 1):
        for p, q, w in (((0.13, 0.015, 0.60), (0.345, 0.085, 0.415), 0.042), ((0.205, -0.085, 0.535), (0.385, -0.045, 0.375), 0.028)):
            A, B = h(s * p[0], p[1], p[2]), h(s * q[0], q[1], q[2])
            o = T @ V(s * 0.45, 0.05, 0.85)
            mid_ = lerp(A, B, 0.5) + o * 0.045
            a.add(loft([A, mid_, B], [0.006, 0.062, 0.006], [0.004, w, 0.004], up=T @ V(0, 1, 0), n=16, m=12), "glow", group=f"ey{s}{w}")
            sock = Blob(0.03).chain([A + T @ V(0, 0.045, -0.01), mid_ + T @ V(0, 0.070, -0.005), B + T @ V(0, 0.040, 0)], [0.030, 0.042, 0.030])
            a.add(sock.mesh(0.020), "plate", group=f"so{s}{w}")
    # Broken stubs over the brow.
    for j, (x, L, rr) in enumerate(((-0.34, 0.30, 0.115), (-0.14, 0.42, 0.125), (0.10, 0.34, 0.12), (0.31, 0.46, 0.115))):
        p = h(x, 0.30, 0.02 - 0.3 * abs(x))
        d = T @ unit(V(x * 0.7, 0.9, -0.55))
        m = prism(p, p + d * L, rr, cap=0.06, seed=60 + j)
        a.add(m, column, group=f"br{j}")

    for _ in range(24 if hero else 0):
        a.motes.append((V(rng.uniform(-2.0, 2.2), rng.uniform(0.3, 4.6), rng.uniform(-0.5, 2.4)), rng.uniform(0.009, 0.022)))
    return a.scaled(0.86)
