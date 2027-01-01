from ink import *
from cold import *

INFO = dict(
    name="Lumello", rarity="selten", kind="Gräber, Leuchtraupe am Faden", dark=True, float=0.35,
    air=("#2f4a50", "#182a33", "#0a1016"), night=0.25,
    labels=dict(skin="Haut", back="Glieder oben", head="Kopfkapsel, Faden", glow="Bauchlaternen (Signal)"),
    profile=["Eine pralle Höhlenraupe aus sechs Gliedern, die sich an einem einzigen Faden von der Decke abseilt.",
             "Am Bauch jedes Glieds sitzt ein Leuchtorgan hinter einer Hautblende, vorn halten sechs kurze Greiffüße alles fest, was sie berühren.",
             "Sie spannt sich über den Stein, lässt sich auf Augenhöhe herab und leuchtet dir den Boden vor den Füßen aus, nicht sich selbst."],
    mark="Sechs Laternen hängen unter ihrem Bauch wie eine Perlenkette und gehen von vorn nach hinten einzeln an.",
    motion=[("Sechs Glieder", "Stauchen und strecken sich nacheinander, jedes etwas später als das davor."),
            ("Laternen", "Blenden öffnen sich einzeln von vorn nach hinten, bei Scheu schließen alle."),
            ("Faden am Hinterende", "Lässt sie sinken und pendeln, bei Scheu rollt sie sich daran nach oben.")],
    fit=(1, 2.3), sizes=[("Kopfkapsel", "head"), ("Glied, vorn", "seg0"), ("Glied, hinten", "seg5"), ("Laterne", "lan1"), ("Greiffuß", "leg01")],
    catch=dict(cover="pilz", text="Im dunklen Pilzhain geht ein grünes Licht an, dann noch eins. Sie hängt am Faden und beleuchtet deinen Weg.", yaw=42, pitch=-14, size=1.0, sink=0.16, edge=0.30, gap=0.45, seed=9),
    hero=dict(yaw=42, pitch=-17), headroom=330, floor=170)


def build(pose):
    a = Animal(dict(skin="#24403D", back="#4E6E62", head="#B9A77C"), glow="#6CEBAE")
    hero = pose == "hero"
    w = 1.0 if hero else 0.0
    # A hanging bow: thread, tail, belly side outwards, head raised.
    path = [(0.26, 1.90, -0.86), (0.25, 1.42, -0.88), (0.20, 0.92, -0.70), (0.10, 0.62, -0.28), (-0.02, 0.56, 0.20), (-0.14, 0.76, 0.62), (-0.22, 1.16 + 0.06 * w, 0.86)]
    c = spline(np.array(path), 400)
    L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(c, axis=0), axis=1))])
    at = lambda s: np.array([np.interp(s * L[-1], L, c[:, i]) for i in range(3)])
    X = V(1, 0, 0)
    pos = [0.975, 0.80, 0.625, 0.455, 0.295, 0.150, 0.030]     # head first, then six segments
    rad = [0.26, 0.335, 0.355, 0.345, 0.325, 0.295, 0.245]
    fr = []
    for s in pos:
        t = unit(at(min(1, s + 0.02)) - at(max(0, s - 0.02)))
        fr.append((at(s), t, unit(np.cross(X, t))))             # third: outward = belly side
    if fr[3][2][1] > 0:
        fr = [(p, t, -n) for p, t, n in fr]

    b = Blob(0.10)
    for i in range(1, 7):
        p, t, n = fr[i]
        R = np.stack([X, np.cross(t, X), t], -1)
        b.ell(p, (rad[i] * 1.0, rad[i] * 1.0, rad[i] * 0.86), R=R)
        b.ell(p - n * rad[i] * 0.55, (rad[i] * 0.80, rad[i] * 0.52, rad[i] * 0.60), R=R)
    b.cone(fr[6][0], 0.18, fr[6][0] + V(0, 0.20, 0), 0.085, k=0.05)
    centers = np.array([f[0] for f in fr[1:]])
    outs = np.array([f[2] for f in fr[1:]])
    tans = np.array([f[1] for f in fr[1:]])
    rs = np.array(rad[1:])
    rng = np.random.default_rng(2)
    warts = []
    for i in range(1, 7):
        p, t, n = fr[i]
        for j in range(9):
            an = math.radians(lerp(-118, 118, j / 8))
            d = X * math.sin(an) - n * math.cos(an)
            warts.append((p + d * rad[i] * (1.02 + 0.06 * (math.cos(an) > 0.3)) + t * 0.05 * (-1) ** j, rng.uniform(0.030, 0.046)))
    W = np.array([q for q, _ in warts]); WR = np.array([r for _, r in warts])

    def bump(p):
        q = p.reshape(-1, 3)
        out = np.zeros(len(q))
        for c0, r in zip(W, WR):
            out += r * 0.8 * np.exp(-((q - c0) ** 2).sum(1) / (2 * (r * 0.85) ** 2))
        return out.reshape(p.shape[:-1])
    b.bump = bump

    def hide(P):
        i = np.argmin(((P.p[:, None] - centers[None]) ** 2).sum(2), 1)
        q = P.p - centers[i]
        o = (q * outs[i]).sum(1) / rs[i]
        s = (q * tans[i]).sum(1) / rs[i]
        n = noise(P.p, 9) - 0.5
        out = P.full("skin")
        P.pick(out, (o < 0.10 + 0.22 * n) & (np.abs(s) < 0.56), "back")
        d = np.sqrt(((P.p[:, None] - W[None]) ** 2).sum(2)).min(1)
        P.pick(out, d < 0.034, "head")
        r = np.hypot(q[:, 0] / rs[i] / 0.56, s / 0.44)
        return P.pick(out, (o > 0.5) & (r < 1.12) & (r > 0.88), "back")
    a.add(b.mesh(0.022), hide, gloss=1.3, rough=0.05, group="trunk")
    for i in range(1, 7):       # sizes only: one plain ring per segment would be the model part
        pass
    # Lanterns behind a split lid.
    for i in range(1, 7):
        p, t, n = fr[i]
        R = np.stack([X, t, n], -1)
        r = rad[i]
        cen = p + n * r * 0.84
        a.add(ball(cen, (r * 0.56, r * 0.46, r * 0.38), R, n=24), lambda P: P.pick(P.full("glow"), np.abs(P.rest[:, 0]) < 0.045, "back"), name=f"lan{i}", group=f"lan{i}")
        for s in (-1, 1):       # lid folds left and right, open
            m = loft([cen + t * r * 0.45 + X * s * r * 0.16, cen + X * s * r * 0.60 + n * r * 0.05, cen - t * r * 0.45 + X * s * r * 0.16], [0.018, 0.045, 0.018], n=16, m=8)
            a.add(m, "back", group=f"ld{i}{s}")
        a.lamp(p + n * r * 1.9, 0.62, 0.55)

    # Head capsule: hard, split by a seam, short jaws, three tiny eyes each side.
    p, t, n = fr[0]
    f = unit(n * 0.85 + t * 0.45) if not hero else unit(n * 1.0 + t * 0.25)
    up = unit(np.cross(f, X)) * (1 if np.cross(f, X)[1] > 0 else -1)
    R = np.stack([np.cross(up, f), up, f], -1)
    h = lambda x, y, z: p + R @ V(x, y, z)
    k = Blob(0.05).ell(p, (0.27, 0.25, 0.235), R=R).ell(h(0.095, 0.06, 0.04), (0.17, 0.19, 0.19), R=R, k=0.03).ell(h(-0.095, 0.06, 0.04), (0.17, 0.19, 0.19), R=R, k=0.03)
    k.cone(h(0, -0.12, 0.13), 0.12, h(0, -0.17, 0.19), 0.085)

    def capsule(P):
        q = (P.p - p) @ R
        out = P.full("head")
        P.pick(out, (np.abs(q[:, 0]) < 0.016) & (q[:, 1] > -0.02), "skin")
        P.pick(out, (q[:, 1] < -0.10) & (q[:, 2] > 0.05), "skin")
        return P.pick(out, (noise(P.p, 13, 4) > 0.68) & (q[:, 1] > 0.05), "back")
    a.add(k.mesh(0.018), capsule, name="head", gloss=1.7)
    for s in (-1, 1):
        for dx, dy, r in ((0.135, 0.005, 0.040), (0.195, -0.035, 0.032), (0.150, -0.075, 0.028)):
            a.add(ball(h(s * dx, dy, 0.215 - 0.35 * (dx - 0.12)), r, R @ look((s * 0.4, 0.1, 1)), n=14), eye_bead, group=f"e{s}{dx}")
        a.add(loft([h(s * 0.07, -0.19, 0.20), h(s * 0.10, -0.25, 0.25), h(s * 0.02, -0.29, 0.26)], [0.040, 0.036, 0.008], n=10, m=9), "skin", group=f"j{s}", gloss=1)
        a.add(loft([h(s * 0.10, 0.20, 0.08), h(s * 0.21, 0.36, 0.10), h(s * 0.33, 0.44, 0.18)], [0.030, 0.022, 0.014], n=12, m=8), "skin", group=f"an{s}")
        # Three pairs of short grasping feet.
        for j in range(3):
            q, t2, n2 = fr[1 + j]
            r = rad[1 + j]
            g0 = q + X * s * r * 0.72 + n2 * r * 0.55
            reach = (0.07 if j == 0 else 0) * w
            g1 = g0 + X * s * 0.17 + n2 * (0.13 + reach) + t2 * 0.02
            g2 = g1 + n2 * (0.12 + reach) - X * s * 0.05 + t2 * 0.05
            a.add(Blob(0.03).cone(g0, 0.080, g1, 0.052).cone(g1, 0.050, g2, 0.016).mesh(0.014), lambda P, g=g1: P.pick(P.full("skin"), np.linalg.norm(P.p - g, axis=1) > 0.10, "head") if False else P.pick(P.full("back"), np.linalg.norm(P.p - g, axis=1) < 0.045, "head"), gloss=1, group=f"leg{j}{s}")
    # Spinneret and thread.
    q = fr[6][0]
    top = q + V(0, 0.60, 0)
    a.add(loft([q + V(0, 0.18, 0), q + V(0, 0.27, 0)], [0.07, 0.030], n=8, m=12), "head", group="spin", gloss=1)
    a.add(loft([q + V(0, 0.22, 0), lerp(q, top, 0.7), top], [0.020, 0.017, 0.015], n=12, m=8), "head", group="thread")
    for _ in range(8 if hero else 0):
        i = rng.integers(1, 7)
        a.motes.append((fr[i][0] + fr[i][2] * rng.uniform(0.5, 0.9) + X * rng.uniform(-0.5, 0.5), rng.uniform(0.007, 0.014)))
    # Plain copies for the size table are measured from the soft body.
    INFO["sizes"] = [("Kopfkapsel", "head"), ("Glied, vorn", tuple(round(2 * rad[1] * x, 2) for x in (1, 1, 0.8))), ("Glied, hinten", tuple(round(2 * rad[6] * x, 2) for x in (1, 1, 0.8))), ("Laterne", "lan1"), ("Greiffuß", "leg01")]
    return a
