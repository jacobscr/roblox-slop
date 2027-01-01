from ink import *

INFO = dict(
    name="Boldozy", rarity="ungewöhnlich", kind="Läufer, Panzergänger auf vier Säulenbeinen",
    air=("#ead0b0", "#c1977a", "#6d4f47"),
    labels=dict(a="Schicht 1", b="Schicht 2", skin="Haut", eye="Iris, Flechten (Signal)"),
    profile=["Ein uralter Panzergänger, der einen schiefen, geschichteten Felsbuckel trägt: Jedes Jahr wächst eine Lage Sinter dazu.",
             "Unter dem Überhang hängt an einem kurzen, faltigen Hals ein breiter Kopf mit zahnlosem Maul, die Beine sind Stümpfe wie bei einer Landschildkröte.",
             "Er macht alle zwei Sekunden einen Schritt und überlegt danach, auf seinem Rücken nisten kleinere Tiere."],
    motion=[("Vier Säulenbeine", "Ein Bein nach dem anderen, nach jedem Schritt eine lange Pause."),
            ("Lider der Kegelaugen", "Jedes Auge geht einzeln auf, meist nur einen Spalt."),
            ("Hals und Unterkiefer", "Zieht sich bei Scheu unter den Überhang, der Panzer sinkt bis auf den Boden.")],
    fit=(1, 2.3), sizes=[("Panzer", "shell"), ("Unterste Schicht", "slab0"), ("Kopf mit Hals", "head"), ("Kegelauge", "cone1"), ("Bein", "leg10")],
    catch=dict(cover="sandfels", text="Ein Felsen, von dem Sand rieselt. Ein Lid geht ganz auf, lange danach das zweite.", yaw=30, pitch=6, size=0.78, sink=0.22, edge=0.30, gap=0.45, seed=7),
    hero=dict(yaw=36, pitch=7), headroom=400, floor=230)


def build(pose):
    a = Animal(dict(a="#8D5D4D", b="#BD8B70", skin="#413736", eye="#E3AA45"))
    hero = pose == "hero"
    rng = np.random.default_rng(23)

    UP = 0.20          # the legs lift the load, so that light stands around the head
    # Shell: seven slabs, each one shifted, broken off square on one side, overhanging in front.
    # y of the underside, thickness, half width, half length, shift x, shift z
    slabs = [(0.74, 0.25, 1.06, 1.18, 0.00, -0.06), (0.96, 0.22, 1.17, 1.33, -0.03, 0.02), (1.16, 0.25, 1.10, 1.30, 0.05, 0.22), (1.39, 0.20, 0.96, 1.14, -0.08, 0.24),
             (1.57, 0.23, 0.84, 0.98, -0.16, 0.10), (1.78, 0.18, 0.62, 0.76, -0.22, 0.16), (1.94, 0.20, 0.44, 0.52, -0.30, 0.06)]
    for i, (y0, th, rx, rz, dx, dz) in enumerate(slabs):
        ph = i * 1.9

        def rim(t, i=i, ph=ph, rx=rx, rz=rz):
            k = 1 + 0.045 * np.sin(3 * t + ph) + 0.035 * np.sin(5 * t + 2.3 * ph) + 0.018 * np.sin(11 * t + ph) + 0.010 * np.sin(23 * t + 3 * ph)
            x, z = np.cos(t) * np.abs(np.cos(t)) ** -0.18 * rx * k, np.sin(t) * np.abs(np.sin(t)) ** -0.18 * rz * k
            # Broken edge: a slanted cut with small steps.
            lim = rx * (0.72 if i % 2 else 0.88) + 0.06 * np.sin(z * 5 + ph) + 0.05 * np.sign(np.sin(z * 6 + ph))
            return np.minimum(x, lim), z

        def slab(u, v, y0=y0, th=th, dx=dx, dz=dz, rim=rim, i=i):
            x, z = rim(u * 2 * np.pi + 1e-4)
            # v runs: centre of the underside -> edge -> centre of the top.
            r = np.where(v < 0.28, v / 0.28, np.where(v > 0.66, (1 - v) / 0.34, 1))
            r = np.clip(r, 0, 1) ** 0.8
            e = np.clip((v - 0.28) / 0.38, 0, 1)
            bulge = np.where((v >= 0.28) & (v <= 0.66), 0.055 * np.sin(np.pi * e) ** 0.6 + 0.014 * np.sin(e * 15 + 3 * u), 0)
            y = y0 + th * np.where(v < 0.28, 0, np.where(v > 0.66, 1 + 0.10 * (1 - r) * th, e))
            k = r * (0.945 + bulge)
            p = np.stack([x * k + dx, y, z * k + dz], -1)
            p[:, 1] += UP
            p[:, 1] += 0.085 * p[:, 0] * -1 + 0.045 * (p[:, 2]) + 0.035 * (noise(p * V(1, 0, 1), 2.4, 3) - 0.5) * 2
            return p

        def sinter(P, i=i, th=th, y0=y0):
            e = np.clip((P.v - 0.28) / 0.38, 0, 1)
            out = P.full("a" if i % 2 == 0 else "b")
            other = "b" if i % 2 == 0 else "a"
            n = noise(P.p, (5, 2, 5), 3 + i)
            side = (P.v > 0.28) & (P.v < 0.66)
            P.pick(out, side & (np.abs((e * 2.0 + 0.5 * n) % 1 - 0.5) < 0.07), other)
            P.pick(out, (P.v > 0.64) & (P.v < 0.70), other)
            crack = np.abs(noise(P.p, (6, 1.4, 6), 20 + i) - 0.5) < 0.006
            P.pick(out, side & crack & (e > 0.1), "ink")
            f1, _, k = cells(P.p, (4.2, 4.2, 4.2), 8)             # lichen on the weathered, upper layers
            old = noise(P.p, 1.5, 12) > 0.50
            if i >= 1:
                P.pick(out, (f1 < 0.33 * k) & (k > 0.45) & old & (P.v > 0.33), "eye")
            return P.pick(out, P.v < 0.24, "skin") if i == 0 else out
        a.add(skin(slab, 200, 54, closed=True), sinter, rough=0.16, grain=(8, 3, 8), group=f"slab{i}", name="slab0" if i == 0 else "shell")
    for i in range(7):         # loose splinters lie on the ledges
        t = rng.uniform(0, 6.28)
        q = V(math.cos(t) * 0.95 - 0.02, 1.43 + UP - 0.08 * math.cos(t), math.sin(t) * 1.12 + 0.12)
        a.add(prism(q - V(0, 0.05, 0), q + V(rng.uniform(-.05, .05), rng.uniform(0.05, 0.11), 0), rng.uniform(0.05, 0.10), sides=5, spin=t, cap=0.03, seed=i), "a" if i % 2 else "b", group=f"sp{i}", name="shell")

    # Body under the shell, short neck with folds, broad head below the overhang.
    b = Blob(0.16)
    b.ell((0, 0.84 + UP, -0.10), (0.84, 0.20, 1.02))
    a.add(b.mesh(0.045), "skin", rough=0.08, name="belly")
    if hero:
        N, H, T = [V(0, 0.98, 0.70), V(0.05, 0.86, 1.16), V(0.10, 0.80, 1.42)], V(0.13, 0.78, 1.62), rot((0, 1, 0), 15) @ rot((0, 0, 1), -5) @ rot((1, 0, 0), 4)
    else:
        N, H, T = [V(0, 0.98, 0.70), V(0, 0.76, 1.10), V(0, 0.60, 1.32)], V(0, 0.50, 1.50), rot((1, 0, 0), 10)
    h = lambda x, y, z: H + T @ V(x, y, z)
    k = Blob(0.10).chain(N, [0.24, 0.160, 0.160])
    k.ell(h(0, 0.02, 0.0), (0.325, 0.225, 0.30), R=T)
    k.ell(h(0, 0.00, 0.22), (0.285, 0.165, 0.17), R=T, k=0.08)
    k.cone(h(-0.17, -0.03, 0.30), 0.085, h(0.17, -0.03, 0.30), 0.085, k=0.06)
    k.bump = lambda p: 0.022 * np.maximum(0, np.sin((p[..., 2] * 0.9 - p[..., 1] * 0.6) * 42 + 1.3 * np.cos(p[..., 0] * 7))) * (p[..., 2] < H[2] - 0.16)

    def hide(P):
        q = (P.p - H) @ T
        out = P.full("skin")
        f1, f2, c = cells(q, (8.5, 8.5, 8.5), 5)
        P.pick(out, (f2 - f1 > 0.30) & (q[:, 2] > -0.15) & (q[:, 1] > 0.02) & (c > 0.35), "a")
        P.pick(out, np.abs(q[:, 1] + 0.075 + 0.05 * np.cos(q[:, 0] * 8)) < 0.012 * (q[:, 2] > 0.02), "ink")
        P.pick(out, (q[:, 2] > 0.16) & (q[:, 1] < -0.045 - 0.05 * np.cos(q[:, 0] * 8) + 0.035) & (q[:, 1] > -0.070 - 0.05 * np.cos(q[:, 0] * 8)), "a")
        return P.pick(out, (((np.abs(q[:, 0]) - 0.065) / 0.022) ** 2 + ((q[:, 1] - 0.055) / 0.018) ** 2 < 1) & (q[:, 2] > 0.28), "ink")
    a.add(k.mesh(0.022), hide, name="head", rough=0.12, grain=(9, 9, 9))
    jaw = Blob(0.06)
    jaw.chain([h(-0.24, -0.14, 0.02), h(-0.17, -0.155, 0.26), h(0.17, -0.155, 0.26), h(0.24, -0.14, 0.02)], [0.085, 0.075, 0.075, 0.085]).ell(h(0, -0.14, 0.10), (0.24, 0.075, 0.20))
    a.add(jaw.mesh(0.022), lambda P: P.pick(P.full("skin"), noise(P.p, 9) > 0.66, "a"), name="jaw", rough=0.10)
    for s in (-1, 1):                # turret eyes: a cone of folded lid, each at its own opening
        R = T @ look((s * 0.80, 0.34, 0.50))
        c = h(s * 0.325, 0.135, 0.10)
        wide = 0.34 if (s < 0) == hero else 0.56
        a.add(ball(c, 0.105, R), eye_level("eye", size=0.24, rim=0.2), gloss=0.8)
        def cone(u, v, c=c, R=R, wide=wide):
            t = u * 2 * np.pi
            r = lerp(0.175, 0.095, v) * (1 + 0.055 * np.sin(v * 22))
            lid_ = np.stack([np.sin(t) * r * 1.0, np.cos(t) * r * lerp(1, 0.62 if wide < 0.5 else 0.34, v ** 2) + 0.012 * v, -0.075 + v * 0.165 - 0.03 * np.sin(t) ** 2 * v], -1)
            return lid_ @ R.T + c
        a.add(skin(cone, 60, 30, closed=True), lambda P: P.pick(P.pick(P.full("skin"), (np.abs((P.v * 2) % 1 - 0.5) < 0.10), "a"), P.v > 0.94, "b"), group=f"cone{s}", name=f"cone{s}", rough=0.06)
    # Column legs well apart, so that the head stays free between them.
    for s in (-1, 1):
        for i, z in enumerate((0.62, -0.82)):
            st = ((0.16 if s > 0 else -0.08) if i == 0 else (-0.10 if s > 0 else 0.10)) if hero else 0
            x = 0.90
            leg = Blob(0.08).cone((s * (x - 0.10), 1.04, z), 0.27, (s * x, 0.50, z + st * 0.5), 0.185).cone((s * x, 0.50, z + st * 0.5), 0.185, (s * (x + 0.02), 0.12, z + st), 0.215)
            leg.bump = lambda p: 0.016 * np.sin(p[..., 1] * 34 + np.sin(p[..., 0] * 9) * 1.4) * (p[..., 1] > 0.2)
            leg.ground()

            def rind(P):
                f1, f2, c = cells(P.p, (6.5, 6.5, 6.5), 6)
                return P.pick(P.full("skin"), (f2 - f1 > 0.26) & (c > 0.42) & (P.p[:, 1] < 0.72), "a")
            a.add(leg.mesh(0.028), rind, group=f"leg{s}{i}", rough=0.12)
            for j in range(4):
                t = math.radians(-54 + 36 * j)
                q = V(s * (x + 0.02) + math.sin(t) * 0.20, 0.075, z + st + math.cos(t) * 0.20)
                a.add(ball(q, (0.058, 0.075, 0.056), look((math.sin(t), 0, math.cos(t))), n=14), "b", group=f"nail{s}{i}{j}")
    tl = [V(0, 1.00, -1.02), V(0.04, 0.80, -1.32), V(0.08, 0.54, -1.44)]
    a.add(loft(tl, [0.15, 0.09, 0.02], n=16, m=12), "skin", name="tail", rough=0.1)
    return a
