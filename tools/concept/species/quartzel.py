from ink import *
from cold import *

INFO = dict(
    name="Quartzel", rarity="episch", kind="Hüpfer, Klettertier mit Quarzhörnern", dark=True,
    air=("#6d6a95", "#37365c", "#151629"), night=0.10,
    labels=dict(fur="Fell", light="Bauch, Fesseln", dark="Schnauze, Kiefer", quartz="Quarz (Signal)", glow="Hornspitzen, Adern"),
    profile=["Ein Kletterer der Kristallwände mit kurzem, starkem Rumpf, steilen Schultern und sehr beweglichen Fesseln.",
             "Hörner, Hufe und Schulterplatte sind Quarz, der langsam nachwächst und bei jedem Aufprall klingt.",
             "Es stellt alle vier Hufe auf einen Punkt, prüft, springt, und schwierige Wege nimmt es zweimal, offenbar weil es sie mag."],
    mark="Aus den Schultern wachsen Quarzspitzen wie ein Panzer, und die zwei Hörner zeigen nach vorn wie Lanzen, in denen Licht steht.",
    motion=[("Beine: vier Hufe auf einem Punkt", "Zusammenziehen, strecken, mit weichen Fesseln landen."),
            ("Kopf am steilen Hals", "Senkt die Hörner zum Prüfen, schaut nach dem Sprung zurück."),
            ("Horn- und Plattenlicht", "Blitzt bei jedem Aufprall auf und klingt dann langsam ab.")],
    fit=(1, 2.6), sizes=[("Rumpf mit Hals", "body"), ("Kopf", (0.42, 0.50, 0.72)), ("Horn", "horn1"), ("Schulterplatte", "plate1"), ("Vorderbein", "fl1"), ("Hinterbein", "hl1"), ("Huf", "hoof")],
    catch=dict(cover="kristall", text="Ein heller Ton, ein Lichtring auf dem Stein. Zwei Spitzen zwischen den Kristallen drehen sich um und schauen dich an.", yaw=32, pitch=4, size=1.0, sink=0.38, edge=0.36, gap=0.45, seed=11),
    hero=dict(yaw=38, pitch=2), headroom=360, floor=200)


def build(pose):
    a = Animal(dict(fur="#5D5678", light="#BFB9CE", dark="#34304A", quartz="#7ADDEB"), glow="#C9FBFF")
    a.cast, a.hot = "#7ADDEB", 0.5
    hero = pose == "hero"
    rng = np.random.default_rng(6)
    w = 1.0 if hero else 0.0
    yaw = rot((0, 1, 0), 16 * w)
    H = V(0.10 * w, 1.98, 0.92)                       # head
    h = lambda x, y, z: H + yaw @ rot((1, 0, 0), 14 + 4 * w) @ V(x, y, z)

    b = Blob(0.14)
    b.ell((0, 1.24, 0.28), (0.34, 0.42, 0.42))
    b.ell((0, 1.24, -0.42), (0.32, 0.37, 0.42))
    b.cone((0, 1.22, 0.3), 0.36, (0, 1.24, -0.4), 0.33)
    b.ell((0, 1.50, 0.20), (0.26, 0.26, 0.34))
    b.chain([(0, 1.36, 0.46), (0.02 * w, 1.66, 0.66), h(0, -0.02, -0.14)], [0.30, 0.215, 0.18])
    b.ell(h(0, 0.02, 0.0), (0.185, 0.19, 0.23), R=yaw)
    b.cone(h(0, -0.03, 0.14), 0.145, h(0, -0.07, 0.42), 0.100, k=0.06)
    b.ell(h(0, -0.06, 0.45), (0.105, 0.088, 0.085), R=yaw, k=0.04)
    b.cone(h(0, -0.14, 0.05), 0.11, h(0, -0.155, 0.34), 0.060, k=0.05)
    b.ell(h(0.10, 0.085, 0.14), (0.07, 0.05, 0.09), k=0.04); b.ell(h(-0.10, 0.085, 0.14), (0.07, 0.05, 0.09), k=0.04)

    Rh = yaw @ rot((1, 0, 0), 14 + 4 * w)

    def coat(P):
        x, y, z = P.p.T
        q = (P.p - H) @ Rh
        n = noise(P.p, 7) - 0.5
        out = P.full("fur")
        P.pick(out, (y < 1.02 + 0.10 * n) | ((z > 0.62 + 0.1 * n) & (y < 1.72 + 0.1 * n) & (np.abs(x) < 0.13 + 0.06 * n) & (q[:, 2] < 0.05)), "light")
        hd = q[:, 2] > -0.10
        P.pick(out, hd & (q[:, 2] > 0.22 + 0.10 * n), "dark")
        P.pick(out, hd & (q[:, 1] < -0.10 + 0.04 * n) & (q[:, 2] < 0.30), "light")
        P.pick(out, hd & (np.abs(np.abs(q[:, 0]) - 0.13) < 0.035) & (np.abs(q[:, 1] - 0.03 + 0.25 * (q[:, 2] - 0.15)) < 0.022 + 0.05 * (0.25 - q[:, 2])) & (q[:, 2] < 0.34) & (q[:, 2] > 0.02), "dark")
        P.pick(out, hd & (np.hypot((np.abs(q[:, 0]) - 0.045) / 1.3, q[:, 1] + 0.045) < 0.017) & (q[:, 2] > 0.47), "ink")
        return P.pick(out, hd & (np.abs(q[:, 1] + 0.118 - 0.06 * (q[:, 2] - 0.3)) < 0.008) & (q[:, 2] > 0.20), "ink")
    body = b.mesh(0.022)
    a.add(body, coat, name="body", rough=0.14, grain=(12, 5, 12))
    for s in (-1, 1):
        a.add(ball(h(s * 0.158, 0.045, 0.115), 0.058, Rh @ look((s * 0.86, 0.12, 0.50))), eye_level("quartz", 0.24))
        # Ears: narrow, turned on their own.
        d = Rh @ unit(V(s * 0.95, 0.10 + 0.25 * (s > 0) * w, -0.30))
        e0 = h(s * 0.15, 0.10, -0.06)
        a.add(loft([e0, e0 + d * 0.17, e0 + d * 0.34 + V(0, -0.02, 0)], [0.055, 0.080, 0.008], [0.040, 0.035, 0.006], up=Rh @ V(0, 0.4, 1), n=16, m=14), lambda P: P.pick(P.full("fur"), (np.sin(2 * np.pi * P.u) > 0.25) & (P.v > 0.15) & (P.v < 0.85), "light"), group=f"ear{s}")

    def quartz(P):
        out = icy("quartz", "shine", None, line=0.05)(P)
        x = P.u % 1
        k = (P.u.astype(int) * 7 + (P.tag * 50).astype(int)) % 3
        P.pick(out, (P.v > 1.30 + 0.5 * np.abs(x - 0.5)), "glow")
        P.pick(out, (k == 1) & (np.abs(x - 0.5 + 0.22 * np.sin(P.v * 9)) < 0.035) & (P.v > 0.10) & (P.v < 1.0), "glow")
        return P.pick(out, P.v < 0.08, "dark")
    # Two parallel horns, three grown pieces each, pointing forward. The left tip is broken.
    for s in (-1, 1):
        p = [h(s * 0.085, 0.14, 0.02), h(s * 0.15, 0.48, 0.02), h(s * 0.19, 0.78, 0.26), h(s * 0.20, 0.88, 0.98 if s > 0 else 0.62)]
        a.add(gem(p[0], lerp(p[0], p[1], 1.18), 0.108, sides=6, shoulder=0.86, seed=3, foot=1.0), quartz, name=f"horn{s}", group=f"h{s}0", gloss=1.2)
        a.add(gem(lerp(p[0], p[1], 0.82), lerp(p[1], p[2], 1.15), 0.096, sides=6, shoulder=0.86, seed=8, foot=0.9), quartz, name=f"horn{s}", group=f"h{s}1", gloss=1.2)
        a.add(gem(lerp(p[1], p[2], 0.82), p[3], 0.082, sides=6, shoulder=0.55 if s > 0 else 0.90, seed=6 + s, foot=0.9), quartz, name=f"horn{s}", group=f"h{s}2", gloss=1.2)
        for j in range(3):
            q = h(s * (0.085 + 0.035 * math.sin(j * 2.1)), 0.12, 0.05 * math.cos(j * 2.1))
            a.add(gem(q, q + Rh @ unit(V(s * 0.5 * math.sin(j * 2.1), 0.6, 0.6 * math.cos(j * 2.1))) * 0.14, 0.040, sides=5, seed=j + 20), quartz, group=f"hb{s}{j}")
        # Shoulder plate: a druse, large points up and back, small ones at the rim.
        for j, (y, z, L, r, dx, dy, dz) in enumerate(((1.56, 0.22, 0.62, 0.120, 0.55, 1.0, -0.40), (1.50, 0.02, 0.52, 0.105, 0.60, 0.80, -0.72), (1.44, 0.38, 0.40, 0.095, 0.85, 0.75, 0.10), (1.34, 0.14, 0.36, 0.100, 1.0, 0.35, -0.35),
                                                      (1.24, 0.34, 0.26, 0.080, 1.0, 0.05, 0.15), (1.32, -0.10, 0.28, 0.075, 1.0, 0.30, -0.90), (1.14, 0.18, 0.20, 0.070, 1.0, -0.35, -0.1))):
            d = unit(V(s * dx, dy, dz))
            q = V(s * (0.20 if y > 1.45 else 0.27), y, z)
            L *= (1.0 if s > 0 else 0.86) * (0.62 if (s < 0 and j == 1) else 1)
            a.add(gem(q - d * 0.08, q + d * L, r, sides=6, shoulder=0.70, seed=j * 3 + s + 1, foot=0.9), quartz, name=f"plate{s}", group=f"pl{s}{j}", gloss=1.2)

    # Legs: strong thighs, thin shins, soft fetlocks, quartz hooves.
    gather = 0.13 * w
    for s in (-1, 1):
        for kind in ("f", "h"):
            if kind == "f":
                z0 = 0.34
                J = [V(s * 0.20, 1.16, z0), V(s * 0.25, 0.86, z0 - 0.08), V(s * (0.21 - 0.3 * gather), 0.54, z0 + 0.06 - gather * 0.5), V(s * (0.20 - gather * 0.5), 0.22, z0 - 0.02 - gather * 1.4), V(s * (0.20 - gather * 0.6), 0.12, z0 + 0.06 - gather * 1.5)]
                r = [0.20, 0.150, 0.088, 0.066, 0.076]
                if hero and s > 0:      # testing the next hold
                    J = [V(0.20, 1.16, z0), V(0.26, 0.98, z0 + 0.22), V(0.23, 0.72, z0 + 0.46), V(0.22, 0.50, z0 + 0.28), V(0.22, 0.38, z0 + 0.30)]
            else:
                z0 = -0.50
                J = [V(s * 0.19, 1.20, z0), V(s * 0.27, 0.92, z0 + 0.20 + gather), V(s * (0.23 - gather * 0.3), 0.54, z0 - 0.16 + gather * 1.2), V(s * (0.21 - gather * 0.4), 0.22, z0 - 0.06 + gather * 2.4), V(s * (0.21 - gather * 0.5), 0.12, z0 + 0.03 + gather * 2.6)]
                r = [0.27, 0.190, 0.090, 0.068, 0.078]
            g = Blob(0.05)
            for i in range(4):
                g.cone(J[i], r[i], J[i + 1], r[i + 1])
            knee = J[2]
            a.add(g.mesh(0.019), lambda P, y=J[3][1], k=knee: P.pick(P.pick(P.full("fur"), P.p[:, 1] < y + 0.16 + 0.10 * (noise(P.p, 9) - 0.5), "light"), np.linalg.norm(P.p - k, axis=1) < 0.095, "dark"), rough=0.12, grain=(12, 5, 12), name=f"{kind}l{s}", group=f"{kind}l{s}")
            f = J[4]
            for t in (-1, 1):           # split hoof
                q = f + V(t * 0.045, 0.02, 0.0)
                m = gem(q + V(0, 0.02, -0.03), q + V(t * 0.012, -0.135, 0.085), 0.072, sides=5, shoulder=0.78, seed=t + 4, foot=0.85, lean=0.2)
                m.v[:, 1] = np.maximum(m.v[:, 1], f[1] - 0.12)
                a.add(m, quartz, name="hoof" if (s, kind, t) == (1, "h", 1) else None, group=f"hf{kind}{s}{t}", gloss=1)
            p, nn = spread(a.parts[-3]["mesh"], 26, lambda c, y=J[3][1]: (np.abs(c[:, 1] - y) < 0.07) * 1.0, seed=3)
            a.add(tufts(p, nn, V(0, -1, -0.3), 0.11, 0.032, lift=0.35, seed=4), "light", group=f"ft{kind}{s}")

    # Chest beard, mane on the nape, short lifted tail.
    fur = lambda P: P.pick(P.full("fur"), P.v > 0.80, "light")
    for i in range(16):
        t = i / 15
        p = lerp(V(0, 1.62, 0.84), V(0, 1.06, 0.66), t) + V(rng.uniform(-0.11, 0.11), 0, 0)
        a.add(tongue(p, (rng.uniform(-0.25, 0.25), -1, 0.30), (0, 0, 1), rng.uniform(0.20, 0.30), 0.055, 0.35, (0, -0.1, -0.1)), "light", group=f"bd{i}")
    for i in range(13):
        t = i / 12
        p = lerp(h(0, 0.16, -0.16), V(0, 1.66, 0.10), t) + V(0.02 * (-1) ** i, 0, 0)
        a.add(tongue(p, (0.18 * (-1) ** i, 0.9, -0.8), (1, 0, 0), 0.20 * rng.uniform(0.8, 1.2), 0.055, 0.45, (0, -0.1, -0.35)), lambda P: P.pick(P.full("dark"), P.v > 0.8, "light"), group=f"mn{i}")
    for i in range(5):
        a.add(tongue(V(0.03 * (i - 2), 1.42, -0.80), (0.16 * (i - 2), 0.55, -1), (0, 1, 0.5), 0.26 - 0.03 * abs(i - 2), 0.06, 0.45, (0, 0.25, 0)), fur, group=f"tl{i}")
    p, nn = spread(body, 90, lambda c: (c[:, 2] < 0.45) & (c[:, 2] > -0.85) & (c[:, 1] > 1.0), seed=6)
    a.add(tufts(p, nn, V(0, -0.55, -1), 0.17, 0.060, lift=0.16, seed=6), fur, rough=0.05)
    a.lamp(V(0.55, 1.75, 0.15), 0.55, 0.30); a.lamp(V(-0.55, 1.75, 0.15), 0.55, 0.30)
    for _ in range(12 if hero else 0):
        a.motes.append((V(rng.uniform(-0.8, 0.9), rng.uniform(0.2, 2.4), rng.uniform(-0.2, 1.2)), rng.uniform(0.006, 0.014)))
    return a
