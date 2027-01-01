from ink import *

INFO = dict(
    name="Blibbo", rarity="gewöhnlich", kind="Hüpfer, Zweibein-Springer mit Kehlsack",
    air=("#c3d0bd", "#8fae9f", "#4f7468"),
    labels=dict(back="Rücken", belly="Bauch", spot="Flecken, Zehen", sac="Kehlsack (Signal)"),
    profile=["Ein zweibeiniger Springer vom Ufer, ohne Arme, mit langen gefalteten Hinterbeinen und kurzem Stützschwanz.",
             "Unter dem breiten Maul sitzt ein dehnbarer Kehlsack, aufgeblasen fast so groß wie der Körper.",
             "Er wartet lange, springt dann weit und flach, und manchmal erschrickt er vor der eigenen Blase und schaut ihr nach."],
    motion=[("Kehlsack", "Wächst und pulsiert bei Neugier, fällt bei Scheu zusammen, blitzt bei Warnung."),
            ("Ober- und Unterschenkel", "Falten sich in der Pause ganz zusammen und strecken sich beim Sprung."),
            ("Augenhöcker", "Sinken beim Blinzeln in den Kopf, blicken sonst einzeln umher.")],
    fit=(1, 1.7), sizes=[("Rumpf mit Schwanz", "body"), ("Kopf", (0.8, 0.5, 0.75)), ("Kehlsack, halb voll", "sack"), ("Bein, gefaltet", "leg1"), ("Auge", "eye")],
    catch=dict(cover="schilf", text="Zwei Augenhöcker über dem Halm, dann bläht sich zwischen den Stängeln der türkise Sack.", yaw=26, size=0.90, sink=0.34, edge=0.40),
    hero=dict(yaw=40, pitch=8), headroom=420, floor=215)


def build(pose):
    a = Animal(dict(back="#3E7A6E", belly="#C6CFA6", spot="#25493F", sac="#5CCFC4"))
    hero = pose == "hero"
    b = Blob(0.16)
    b.chain([(0, 0.60, -0.40), (0, 0.82, -0.12), (0, 1.06, 0.14)], [0.30, 0.37, 0.34])
    b.ell((0, 1.24, 0.30), (0.37, 0.21, 0.33), R=rot((1, 0, 0), 6))                  # broad flat head
    b.ell((0, 1.19, 0.52), (0.31, 0.12, 0.17), k=0.10)
    b.ell((0.235, 1.43, 0.24), (0.135, 0.13, 0.14), k=0.09, both=True)                # eye bumps
    b.chain([(0, 0.52, -0.55), (0, 0.30, -0.72), (0.04, 0.10, -0.88)], [0.20, 0.13, 0.055])  # prop tail
    rng = np.random.default_rng(4)
    warts = []
    for _ in range(44):
        t = rng.uniform(0, 1)
        q = lerp(V(0, 0.62, -0.45), V(0, 1.24, 0.15), t)
        ang = rng.uniform(-1.15, 1.15)
        d = V(math.sin(ang), math.cos(ang) * 0.78, -math.cos(ang) * 0.62)
        warts.append((q + d * 0.36, rng.uniform(0.02, 0.05)))
    b.bump = lambda p: sum(r * 0.55 * np.exp(-((p - c) ** 2).sum(-1) / (2 * (r * 1.1) ** 2)) for c, r in warts)

    def hide(P):
        out = P.full("back")
        x, y, z = P.p.T
        n = noise(P.p, 6) - 0.5
        low = (y - 0.95) * 0.62 - (z - 0.28) * 0.95 + 0.16 * n
        P.pick(out, (low < -0.10 - 0.16 * (y < 0.75)) & (y < 1.135 + 0.03 * n + 0.10 * np.abs(x)), "belly")
        f1, _, k = cells(P.p, 4.2, 3)
        P.pick(out, (f1 < 0.20 + 0.22 * k) & (low > 0.10) & (k > 0.35), "spot")
        jaw = np.abs(y - (1.155 + 0.10 * np.abs(x) - 0.22 * (0.60 - z) * (z < 0.60))) < 0.011
        P.pick(out, jaw & (z > 0.22), "ink")
        return P.pick(out, ((np.abs(x) - 0.06) ** 2 + ((y - 1.255) * 1.3) ** 2 < 0.00032) & (z > 0.5), "ink")
    a.add(b.mesh(0.026), hide, name="body", gloss=0.9, rough=0.05)

    for s in (-1, 1):
        R = look((s * 0.80, 0.25, 0.50))
        c = V(s * 0.262, 1.455, 0.265)
        a.add(ball(c, 0.112, R), eye_bead, name=f"eye{s}".replace("eye1", "eye"))
        a.add(lid(c, 0.112, R, tilt=26, open_=0.45), "back", gloss=0.6)

    # Throat sac: taut skin with darker folds where it leaves the neck.
    r = 0.43 if hero else 0.34
    c = V(0, 1.02 - r * 0.62, 0.42 + r * 0.55)
    sac = Blob(0.14).ell(c, (r * 1.04, r * 0.93, r)).cone((0, 1.02, 0.42), 0.22, c, r * 0.72).ell(c + V(0.03, -r * 0.24, r * 0.06), (r * 0.98, r * 0.78, r * 0.96), k=0.1)
    sac.bump = lambda p: 0.012 * np.cos(np.arctan2(p[..., 0], p[..., 2] - 0.36) * 11) * np.clip((p[..., 1] - c[1]) / r + 0.35, 0, 1)

    def sack(P):
        d = P.p - V(0, 1.10, 0.36)
        t = np.linalg.norm(d, axis=1) / (r * 1.7)
        ang = np.arctan2(d[:, 0], d[:, 2])
        out = P.full("sac")
        fold = np.abs((ang * 11 / 6.283 + 0.5 + 0.10 * np.sin(t * 11 + ang * 5)) % 1 - 0.5) < 0.15 * np.clip(0.86 - t, 0, 1)
        return P.pick(out, fold, "spot")
    a.add(sac.mesh(0.026), sack, name="sack", gloss=1.9)

    # Folded jumping legs.
    for s in (-1, 1):
        z = 0.10 if (hero and s > 0) else 0.0
        hip, knee, ank, toe = V(s * 0.30, 0.66, -0.34), V(s * 0.47, 0.80, 0.18 + z), V(s * 0.43, 0.20, -0.30 + z), V(s * 0.46, 0.075, 0.10 + z)
        leg = Blob(0.06).cone(hip, 0.27, knee, 0.155).cone(knee, 0.135, ank, 0.085).cone(ank, 0.088, toe, 0.095)
        leg.ell(lerp(hip, knee, 0.35), (0.17, 0.27, 0.30), k=0.08)
        for k, (sp, L) in enumerate(((-0.38, 0.28), (0.03, 0.35), (0.44, 0.28))):
            e = toe + V(math.sin(sp) * L + s * 0.02, -0.01, math.cos(sp) * L)
            leg.cone(toe, 0.062, e, 0.042, k=0.03).ell(e + V(0, -0.005, 0.01), (0.078, 0.052, 0.085), k=0.03)
        leg.ground()

        def skin_(P, s=s):
            out = P.full("back")
            x, y, zz = P.p.T
            bar = (((y * 0.55 + zz * 0.95) * 4.1 + 0.55 * noise(P.p, 5)) % 1 < 0.30) & (x * s > 0.33) & (y > 0.24)
            P.pick(out, bar, "spot")
            P.pick(out, y < 0.17 + 0.03 * noise(P.p, 12), "spot")
            return P.pick(out, (x * s < 0.34) & (y > 0.2) & (zz > -0.05), "belly")
        a.add(leg.mesh(0.024), skin_, gloss=0.8, rough=0.05, group=f"leg{s}")
    return a
