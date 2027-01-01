from ink import *

INFO = dict(
    name="Kitelo", rarity="selten", kind="Flieger, Gleiter mit Flughaut", float=1.1,
    air=("#f3dcc0", "#d9a184", "#7d5650"),
    labels=dict(back="Rücken", under="Unterseite", dark="Streben, Rand", leaf="Steuerblätter (Signal)"),
    profile=["Ein flacher Gleiter, der sich wie ein Drachen in die Böe stellt und fast still darin hängt.",
             "Zwischen den langen Armen und Beinen spannt sich eine feste Flughaut mit dickem Rand und vier dunklen Streben, der kurze spitze Kopf hat eine Nasenfurche für den Wind.",
             "Es fliegt dieselbe Kurve noch einmal, wenn sie gut war."],
    mark="Eine Raute im Wind mit einer Pfote an jeder Ecke, darunter hängt der Schwanz mit drei türkisen Steuerblättern.",
    motion=[("Drei Steuerblätter am Schwanz", "Drehen sich einzeln gegen den Wind, bei Scheu liegen sie flach aneinander."),
            ("Flughaut an vier Streben", "Wölbt sich in der Böe, kippt über eine Ecke, nach der Landung wird sie ausgeschüttelt."),
            ("Kopf und Hals", "Bleibt ruhig im Wind stehen, während der Körper darunter pendelt.")],
    fit=(0, 4.4), sizes=[("Rumpf mit Kopf", "body"), ("Flughaut, eine Seite", "skin1"), ("Strebe, vorn", "strut10"), ("Arm mit Pfote", "arm1"), ("Bein mit Pfote", "hind1"), ("Schwanz", "tail"), ("Steuerblatt, Mitte", "leaf2")],
    catch=dict(cover="sandfels", pose="rest", text="Über dem Fels steht eine Raute mit dunklem Rand still in der Böe. Darunter pendeln drei türkise Blätter, dann kippt sie über eine Ecke.", yaw=24, pitch=-4, size=0.80, sink=0.10, edge=0.20, gap=0.5),
    hero=dict(yaw=34, pitch=22), headroom=330, floor=190)

U = [0.0, 0.27, 0.54, 0.80, 1.0]
INNER = np.array([(0.20, 0.72), (0.25, 0.25), (0.25, -0.25), (0.20, -0.66), (0.03, -0.88)])
OUTER = np.array([(2.05, 0.28), (1.74, -0.30), (1.36, -0.80), (0.96, -1.24), (0.03, -1.02)])
NECK = np.array((0.17, 0.92))
SCALLOP = [0.11, 0.10, 0.09, 0.26]


def eye_slit(P):
    """E3: pale iris, narrow upright pupil, dark rim."""
    x, y, z = P.rest.T
    out = P.full("under")
    P.pick(out, z < 0.28, "ink")
    P.pick(out, (x / 0.15) ** 2 + (y / 0.66) ** 2 < 1, "ink")
    return P.pick(out, (x + 0.34) ** 2 + (y - 0.40) ** 2 < 0.012, "shine")


def build(pose):
    a = Animal(dict(back="#AE4430", under="#E2BD87", dark="#3B2B2D", leaf="#4AA9A6"))
    hero = pose == "hero"
    rng = np.random.default_rng(5)
    # Everything is built lying flat (x sideways, y = back, z = nose), then tipped into the wind.
    M = rot((0, 1, 0), 6) @ rot((0, 0, 1), -34) @ rot((1, 0, 0), 20) if hero else rot((1, 0, 0), -56)
    OFF = V(0, 1.30 if hero else 1.72, 0)
    put = lambda m: [q.move(OFF, M) for q in m] if isinstance(m, list) else m.move(OFF, M)
    loc = lambda p: (p - OFF) @ M
    W = lambda p: OFF + M @ np.asarray(p, float)
    billow = 1.0 if not hero else 0.8

    def sheet(u, v, s=1):
        """The flight skin of one side: u runs from arm to tail, v from the flank to the rim."""
        i = np.clip(np.searchsorted(U, u, side="right") - 1, 0, 3)
        f = (u - np.take(U, i)) / (np.take(U, i + 1) - np.take(U, i))
        inn = np.stack([np.interp(u, U, INNER[:, 0]), np.interp(u, U, INNER[:, 1])], -1)
        out = np.stack([np.interp(u, U, OUTER[:, 0]), np.interp(u, U, OUTER[:, 1])], -1)
        out = out + unit(inn - out) * (np.take(SCALLOP, i) * np.sin(np.pi * f) ** 0.85)[:, None]
        q = lerp(inn, out, np.clip(v, 0, 1)[:, None])
        dome = billow * np.sin(np.pi * np.clip(v, 0, 1)) ** 0.8 * (0.11 + 0.13 * np.sin(np.pi * f) ** 0.7) * np.where(i == 3, 0.5, 1.0)
        return np.stack([s * q[:, 0], dome + 0.045 * q[:, 0] ** 2, q[:, 1]], -1)
    one = lambda u, v, s=1: sheet(np.atleast_1d(float(u)), np.atleast_1d(float(v)), s)[0]
    dors = M @ V(0, 1, 0)

    def hide(P):
        u, v = P.u, P.v
        top = P.n @ dors > 0
        i = np.clip(np.searchsorted(U, u, side="right") - 1, 0, 3)
        f = (u - np.take(U, i)) / (np.take(U, i + 1) - np.take(U, i))
        out = np.where(top, a.i("back"), a.i("under"))
        crease = (np.abs((f * 5 + 0.5) % 1 - 0.5) < 0.030 * (1.2 - v)) & (v > 0.50 + 0.12 * np.cos(f * 31)) & (v < 0.93) & (f > 0.1) & (f < 0.9)
        P.pick(out, crease & top, "dark")
        P.pick(out, crease & ~top, "back")
        band = (v > 0.885 - 0.02 * np.sin(np.pi * f)) & (v < 0.93)
        P.pick(out, band & top, "under")                 # pale line inside the rim
        P.pick(out, ~top & (v < 0.10 + 0.10 * noise(P.p, 7)) & (u < 0.8), "back")   # fur creeps onto the skin from the flank
        return P.pick(out, v >= 0.93, "dark")

    for s in (-1, 1):
        a.add(put(skin(lambda u, v, s=s: sheet(u, v, s), 150, 30)), hide, group=f"skin{s}", name=f"skin{s}", gloss=0.5, rough=0.05, grain=(5, 5, 5))
        # Thick rim, and two finger struts that run out of the flank to the rim.
        rim = [one(u, 1.0, s) for u in np.linspace(0.0, 1.0, 70)]
        a.add(put(loft(rim, [0.036] * 64 + [0.03, 0.026, 0.022, 0.02, 0.018, 0.016], n=210, m=8)), "dark", group=f"rim{s}", name=f"skin{s}")
        for j, u0 in enumerate((0.27, 0.54)):
            pts = [one(u0, v, s) + V(0, 0.006, 0) for v in np.linspace(0.0, 1.0, 12)]
            a.add(put(loft(pts, [0.050, 0.044, 0.036, 0.030, 0.026, 0.024], [0.040, 0.034, 0.028, 0.024, 0.02, 0.02], n=40, m=8)), "dark", group=f"strut{s}{j}", name=f"strut{s}{j}")
            tip = one(u0, 1.0, s)
            dr = unit(tip - one(u0, 0.9, s))
            a.add(put(loft([tip - dr * 0.03, tip + dr * 0.06, tip + dr * 0.14 + V(0, -0.03, 0)], [0.034, 0.024, 0.003], n=8, m=8)), "under", group=f"spur{s}{j}", name=f"strut{s}{j}")   # horn spur
        # A narrow skin in front of the arm, from the neck to the wrist.
        def fore(u, v, s=s):
            arm, lead = lerp(INNER[0], OUTER[0], u[:, None]), lerp(NECK, OUTER[0], u[:, None])
            lead = lead + unit(arm - lead + 1e-9) * (0.10 * np.sin(np.pi * u) ** 0.9)[:, None]
            q = lerp(arm, lead, v[:, None])
            return np.stack([s * q[:, 0], 0.045 * q[:, 0] ** 2 + billow * 0.07 * np.sin(np.pi * v) * np.sin(np.pi * u), q[:, 1]], -1)
        a.add(put(skin(fore, 50, 10)), lambda P: P.pick(np.where(P.n @ dors > 0, a.i("back"), a.i("under")), P.v > 0.86, "dark"), group=f"fore{s}", name=f"skin{s}", gloss=0.5)
        a.add(put(loft([fore(np.array([u]), np.array([1.0]))[0] for u in np.linspace(0.10, 1, 24)], [0.028], n=60, m=8)), "dark", group=f"rim{s}", name=f"skin{s}")
        # Arm and leg are the front and rear spars. A paw sits on each corner.
        for nm, u0, r0, r1 in (("arm", 0.0, 0.125, 0.060), ("hind", 0.80, 0.135, 0.062)):
            p0, p1, p2 = one(u0, 0.0, s), one(u0, 0.5, s), one(u0, 1.0, s)
            p1 = p1 + V(0, -0.02, 0.05 if nm == "arm" else -0.03)
            out = unit(p2 - p1)
            fw = unit(V(0, 0, 1) - out * out[2]) * (1 if nm == "arm" else -1)
            limb = Blob(0.05).cone(p0, r0, p1, r0 * 0.66).cone(p1, r0 * 0.62, p2, r1).ell(p1, r0 * 0.74, k=0.04)
            paw = p2 + out * 0.05
            limb.ell(paw, (0.095, 0.060, 0.085), k=0.04)
            claws = []
            for c, ang in enumerate((-58, -22, 12, 44)):
                dr = rot((0, 1, 0), -ang * s * (1 if nm == "arm" else -1)) @ out
                dr = unit(dr + fw * 0.15)
                kn, tp = paw + dr * 0.13 + V(0, 0.012, 0), paw + dr * (0.22 + 0.02 * (c in (1, 2))) + V(0, -0.035, 0)
                limb.cone(paw, 0.040, kn, 0.032, k=0.02).cone(kn, 0.032, tp, 0.024, k=0.015)
                claws.append((tp, unit(tp - kn)))

            def sleeve(P, p1=p1, p2=p2, paw=paw):
                q = loc(P.p)
                out = P.full("back")
                P.pick(out, q[:, 1] < 0.045 * q[:, 0] ** 2 - 0.03 + 0.03 * (noise(q, 9) - 0.5), "under")
                return P.pick(out, np.linalg.norm(q - paw, axis=1) < 0.125 + 0.04 * (noise(q, 14) - 0.5), "dark")
            a.add(put(limb.mesh(0.020)), sleeve, group=f"{nm}{s}", name=f"{nm}{s}", rough=0.10, grain=(14, 6, 14))
            for tp, dr in claws:
                a.add(put(loft([tp - dr * 0.01, tp + dr * 0.05 + V(0, -0.012, 0), tp + dr * 0.09 + V(0, -0.045, 0)], [0.020, 0.014, 0.002], n=7, m=6)), "under", group=f"{nm}{s}", line=False, name=f"{nm}{s}")

    # Flat trunk, short neck, and a short pointed head that stays level in the wind.
    look_to = V(-0.50, -0.14, 1) if hero else V(0, -0.10, 1)
    T = M.T @ look(look_to)
    H = V(-0.02, 0.10, 1.22) if hero else V(0, -0.15, 1.24)
    K = 1.18
    h = lambda x, y, z: H + T @ V(x, y, z) * K
    b = Blob(0.10)
    b.ell((0, 0.03, 0.02), (0.285, 0.20, 0.84))
    b.ell((0, 0.05, 0.52), (0.29, 0.215, 0.30))
    b.ell((0, 0.03, -0.58), (0.25, 0.18, 0.26))
    b.chain([V(0, 0.02, 0.78), lerp(V(0, 0.0, 0.80), H, 0.55) + V(0, 0.03, 0), h(0, 0, -0.05)], [0.21, 0.175, 0.165], k=0.08)
    b.ell(h(0, 0, 0), (0.242, 0.195, 0.265), R=T, k=0.06)
    b.cone(h(0, -0.03, 0.13), 0.147, h(0, -0.065, 0.40), 0.055, k=0.06)
    for s in (-1, 1):
        b.ell(h(s * 0.155, 0.045, 0.085), (0.083, 0.073, 0.10), R=T, k=0.04)
    b.ell(h(0, 0.045, 0.33), (0.013, 0.045, 0.15), R=T @ rot((1, 0, 0), 12), k=0.012, cut=True)        # the wind furrow on the nose
    body = b.mesh(0.022)

    def coat(P):
        q = loc(P.p)
        g = (q - H) @ T / K
        n = noise(q, 8) - 0.5
        out = P.full("back")
        head = q[:, 2] > 0.98
        P.pick(out, ~head & (q[:, 1] < -0.035 + 0.05 * n), "under")
        P.pick(out, ~head & (np.abs(q[:, 0]) < 0.030 + 0.012 * np.sin(q[:, 2] * 19)) & (q[:, 1] > 0.1) & (q[:, 2] < 0.78), "dark")     # line down the spine
        P.pick(out, head & (g[:, 1] < -0.055 + 0.03 * n + 0.03 * smooth(0.1, 0.4, g[:, 2])), "under")
        P.pick(out, head & (np.abs(g[:, 1] - 0.045 - 0.10 * np.maximum(0, -g[:, 2])) < 0.030) & (np.abs(g[:, 0]) > 0.10) & (g[:, 2] < 0.075) & (g[:, 2] > -0.24), "dark")   # stripe behind the eye
        return P.pick(out, head & (g[:, 2] > 0.385), "dark")
    a.add(put(body), coat, name="body", rough=0.10, grain=(14, 6, 14))
    for s in (-1, 1):
        R = T @ look((s * 0.90, 0.16, 0.46))
        c = h(s * 0.172, 0.050, 0.095)
        a.add(put(ball(c, 0.068, R)), eye_slit, gloss=1.2, group=f"eye{s}")
        a.add(put(lid(c, 0.068, R, tilt=24, open_=0.40)), "back", group=f"lid{s}")
        # Small pointed ears, flat and swept out to the side.
        e0 = h(s * 0.135, 0.095, -0.10)
        a.add(put(loft([e0, e0 + T @ V(s * 0.11, 0.075, -0.05), e0 + T @ V(s * 0.23, 0.115, -0.13), e0 + T @ V(s * 0.33, 0.105, -0.24)], [0.050, 0.070, 0.045, 0.0], [0.028, 0.016, 0.010, 0.0], up=T @ V(0, 0.35, 1), n=16, m=14)),
              lambda P: P.pick(P.pick(P.full("back"), (np.sin(2 * np.pi * P.u) > 0.80) & (P.v > 0.15), "under"), P.v > 0.72, "dark"), group=f"ear{s}", name="body")
        for j in range(3):
            w0 = h(s * 0.06, -0.055 - 0.012 * j, 0.31 - 0.02 * j)
            dr = T @ unit(V(s * 1.0, 0.18 - 0.2 * j, -0.25))
            a.add(put(loft([w0, w0 + dr * 0.11, w0 + dr * 0.22 + T @ V(0, -0.02, -0.03)], [0.004, 0.003, 0.001], n=8, m=5)), "dark", group=f"wh{s}", line=False, name="whisker")
    # Ruff at the neck and along the flanks, combed back by the wind.
    p, nn = spread(body, 70, lambda q: ((q[:, 2] > 0.55) & (q[:, 2] < 0.95) & (q[:, 1] > 0.02)) * 1.0, seed=2)
    a.add(put(tufts(p, nn, V(0, 0.1, -1), 0.15, 0.040, lift=0.28, seed=3)), lambda P: P.pick(P.full("back"), P.v > 0.78, "dark"), rough=0.04, name="body")
    p, nn = spread(body, 50, lambda q: ((q[:, 2] > 0.30) & (q[:, 2] < 0.95) & (q[:, 1] < -0.06)) * 1.0, seed=4)
    a.add(put(tufts(p, nn, V(0, -0.1, -1), 0.14, 0.040, lift=0.28, seed=5)), "under", rough=0.04, name="body")
    p, nn = spread(body, 30, lambda q: ((q[:, 2] < -0.45) & (q[:, 1] > 0.04)) * 1.0, seed=6)
    a.add(put(tufts(p, nn, V(0, 0.1, -1), 0.13, 0.038, lift=0.25, seed=7)), "back", rough=0.04, name="body")

    # Tail: hangs under the kite, with three rudder leaves that each turn on their own.
    pb = W((0, 0.02, -0.86))
    if hero:
        tl = [pb, W((0, 0.10, -1.20)), W((0.14, 0.22, -1.54)), W((0.12, 0.34, -1.88)), W((-0.06, 0.40, -2.16))]
    else:
        tl = [pb, pb + V(0, -0.18, -0.26), pb + V(0.04, -0.44, -0.44), pb + V(0.02, -0.70, -0.50), pb + V(-0.04, -0.92, -0.48)]
    a.add(loft(tl, [0.085, 0.058, 0.040, 0.032, 0.030], n=60, m=10), lambda P: P.pick(P.pick(P.full("back"), np.cos(2 * np.pi * P.u) < -0.45, "under"), ((P.v * 7) % 1 < 0.16) & (P.v > 0.25) | (P.v > 0.93), "dark"), group="tail", name="tail")
    c0, d0 = tl[-1], unit(tl[-1] - tl[-2])
    e0 = unit(np.cross(dors if hero else V(0, 0.3, 1), d0))
    n0 = np.cross(d0, e0)
    for j, (ang, L, Wl, tw) in enumerate(((-54, 0.56, 0.118, 30), (50, 0.60, 0.125, -26), (-3, 0.74, 0.150, 8))):
        F = rot(n0, ang)
        dd = F @ d0
        e, nr = rot(dd, tw) @ (F @ e0), rot(dd, tw) @ n0
        bend = rng.uniform(-0.05, 0.05)

        def leaf(u, v, c0=c0, d0=d0, dd=dd, e=e, nr=nr, L=L, Wl=Wl, bend=bend, j=j):
            x = u * 2 - 1
            w = Wl * np.sin(np.pi * np.clip(v, 0, 1) ** 0.85) ** 1.25
            if j == 1:                            # one leaf has lost a piece
                w = np.where(x > 0, w * (1 - 0.40 * np.exp(-((v - 0.62) / 0.05) ** 2) * smooth(0.5, 0.95, np.abs(x))), w)
            return c0 - d0 * (0.0 if j == 2 else 0.10 + 0.06 * j) + dd * (v * L)[:, None] + e * (x * w + bend * v ** 2)[:, None] + nr * (0.22 * x * x * w - 0.05 * v ** 2 + 0.012 * np.sin(v * 16) * np.abs(x))[:, None]

        def teal(P):
            x, v = P.u * 2 - 1, P.v
            ax = np.abs(x)
            out = P.full("leaf")
            P.pick(out, (ax < 0.05 * (1.25 - v)) | ((np.abs((v * 6 - ax * 1.3) % 1 - 0.5) < 0.05) & (ax < 0.78) & (v > 0.08) & (v < 0.9)), "dark")
            return P.pick(out, (ax > 0.93) | (v > 0.975), "under")
        a.add(skin(leaf, 31, 50), teal, group=f"leaf{j}", name=f"leaf{j}", gloss=0.8)
    return a
