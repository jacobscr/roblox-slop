from ink import *

INFO = dict(
    name="Duskaboo", rarity="episch", kind="Flieger, Mantelflieger auf Greiffüßen, nur nachts", dark=True,
    air=("#5a4a6e", "#2b2440", "#0e0c18"), night=0.3,
    labels=dict(out="Mantel außen, Fell", inn="Mantel innen", face="Gesicht, Streben", glow="Augenflecken (Signal)"),
    profile=["Ein aufrecht gehender Flieger, dessen Flughaut wie ein Mantel rund um den Hals wächst und von zwei langen Fingerstreben je Seite gespannt wird.",
             "Ruhend wickelt er sich zu einem schmalen dunklen Kegel, aus dem nur die Ohren ragen, unten halten ihn zwei Greiffüße.",
             "Reißt er den Mantel auf, leuchten innen zwei große Flecken aus Lichtzellen wie die Augen eines viel größeren Tiers, dann wartet er, was du tust."],
    mark="Im aufgerissenen Mantel leuchten zwei große Augenflecken aus Lichtzellen, Ring in Ring, und täuschen ein riesiges Gesicht vor.",
    motion=[("Mantel: Schulter, Handgelenk, zwei Finger", "Springt in einem Ruck auf und wickelt sich langsam wieder zu, im Flug weiche, seltene Schläge."),
            ("Zwei Ohren", "Drehen sich einzeln zum Geräusch, im Kegel legen sie sich zur Spitze zusammen."),
            ("Greiffüße", "Kleine aufrechte Schritte, die Zehen greifen bei jedem Tritt nach.")],
    fit=(1, 2.6), sizes=[("Körper mit Kopf", "body"), ("Ohr", "ear1"), ("Mantelhälfte, offen", "cloak1"), ("Fingerstrebe, lang", "strutA1"), ("Augenfleck", (0.95, 0.95, 0.05)), ("Fuß", "foot1"), ("Kegel, gewickelt", (1.20, 2.60, 1.20))],
    catch=dict(cover="sandnacht", text="Auf dem Dünenkamm steht ein dunkler Kegel, der vorher nicht da war. In einem Spalt glimmt ein Ringauge und sieht dich an.", yaw=16, pitch=3, size=0.74, sink=0.16, edge=0.30, gap=0.5, pose="cone"),
    hero=dict(yaw=24, pitch=3, eye=12), headroom=300, floor=170)

C0 = V(0, 1.80)                                        # the cloak fans out from the nape
TIPS = [(56, 0.36), (85.8, 1.40), (91.8, 2.32), (118.8, 2.30), (143, 1.92), (166, 1.56), (180, 1.44)]   # angle from straight up, reach
BAYS = [0.13, 0.02, 0.20, 0.17, 0.14, 0.05]
SPOT = V(1.02, 1.12)


def reach(al):
    """How far the cloak goes in each direction: pointed at the struts, bays in between, one old tear."""
    out = np.zeros_like(al)
    for i in range(len(TIPS) - 1):
        (a0, r0), (a1, r1) = TIPS[i], TIPS[i + 1]
        t = np.clip((al - a0) / (a1 - a0), 0, 1)
        m = (al >= a0) & (al <= a1)
        out[m] = (lerp(r0, r1, t) * (1 - BAYS[i] * np.sin(np.pi * t) ** 1.0))[m]
    return out * (1 - 0.10 * np.exp(-((al - 130.5) / 1.3) ** 2)) * (1 - 0.05 * np.exp(-((al - 101) / 0.9) ** 2))


def place(x, y, s, f, phi_end, layer=0.0, off=0.0):
    """A point of the flat, open cloak (x sideways from the spine, y up) in space. f = 0 open, 1 wrapped to a cone.

    Wrapped, the fan from the nape becomes a hood and a cone: the hem goes to the ground, the two leading edges meet in front.
    """
    x, y = np.asarray(x, float), np.asarray(y, float)
    t = np.clip(x / 2.32, 0, 1)
    flat = np.stack([x * 1.06, y + 0.62 * t ** 1.5 - 0.10 * np.sin(np.pi * t), -0.26 + 0.95 * t ** 2 + 0.05 * np.sin(x * 5.0 + y * 2.0) * t + off], -1)
    q = np.stack([x, y], -1) - C0
    rho, al = np.linalg.norm(q, axis=-1), np.degrees(np.arctan2(q[..., 0], q[..., 1]))
    rn = np.clip(rho / np.interp(al, [56, 86, 91.8, 118.8, 143, 166, 180], [2.30, 2.30, 2.32, 2.30, 1.92, 1.56, 1.44]), 0, 1.05)
    yy = np.maximum(2.52 - rn * 2.50, 0.02)
    ta = np.clip((180 - al) / 124, 0, 1)
    front = np.clip((ta - 0.71) / 0.29, 0, 1)
    ph = np.interp(yy, [0, 1.5, 1.85, 2.15, 2.45], phi_end)
    phi = np.radians(-90 + np.minimum(ta / 0.71, 1) ** 0.9 * (ph + 90) + 12 * front)
    r = np.interp(rn, [0, 0.06, 0.18, 0.45, 1], [0.05, 0.25, 0.35, 0.41, 0.60]) * (1 + 0.06 * np.sin(7 * phi + 2.2 * yy) * np.clip(rn * 2 - 0.5, 0, 1)) + layer + off + 0.025 * front
    wrap = np.stack([r * np.cos(phi), yy, r * np.sin(phi) + 0.06], -1)
    p = lerp(flat, wrap, f)
    p[..., 0] *= s
    return p


def build(pose):
    a = Animal(dict(out="#3F2E4B", inn="#9C4E57", face="#221A2C"), glow="#FFC46E")
    a.hot = 0.35
    hero, cone = pose == "hero", pose == "cone"
    rng = np.random.default_rng(9)
    # How far each side is wrapped, and where its front edge ends (degrees round the body, bottom and top).
    fold = {1: 1.0, -1: 1.0} if cone else ({1: 0.0, -1: 0.62} if hero else {1: 0.0, -1: 0.0})
    ends = {1: (122, 100, 36, 36, 84), -1: (116, 104, 96, 96, 90)}
    layer = {1: 0.0, -1: 0.04}

    # Body: narrow, upright, deep chest. Fur in the colour of the cloak.
    b = Blob(0.14)
    b.ell((0, 1.50, 0.04), (0.25, 0.30, 0.21))
    b.ell((0, 1.08, 0.05), (0.21, 0.34, 0.19))
    b.ell((0, 0.74, 0.02), (0.19, 0.20, 0.17))
    b.ell((0.20, 1.66, 0.0), (0.13, 0.11, 0.12), both=True)
    b.cone((0, 1.70, 0.05), 0.15, (0, 1.93, 0.10), 0.13)
    HD = V(0.03, 2.08, 0.16) if hero else (V(0, 2.05, 0.08) if cone else V(0, 2.07, 0.14))
    T = rot((0, 1, 0), 14) @ rot((1, 0, 0), 6) @ rot((0, 0, 1), -5) if hero else rot((1, 0, 0), 24 if cone else 8)
    h = lambda x, y, z: HD + T @ V(x, y, z)
    b.ell(HD, (0.225, 0.205, 0.215), R=T, k=0.08)
    b.cone(h(0, -0.045, 0.12), 0.125, h(0, -0.075, 0.275), 0.085, k=0.06)           # short blunt muzzle
    b.ell(h(0, -0.050, 0.335), (0.070, 0.052, 0.040), R=T, k=0.03)                   # nose pad
    for s in (-1, 1):
        b.chain([h(s * 0.185, 0.075, 0.09), h(s * 0.115, 0.125, 0.165), h(s * 0.035, 0.085, 0.20)], [0.034, 0.040, 0.026], k=0.04)   # brow
        b.ell(h(s * 0.125, -0.085, 0.10), (0.085, 0.075, 0.095), R=T, k=0.05)       # cheek

    def coat(P):
        q = (P.p - HD) @ T
        x, y, z = np.abs(q[:, 0]), q[:, 1], q[:, 2]
        n = noise(P.p, (16, 5, 16)) - 0.5
        out = P.full("out")
        mask = (z > 0.045 + 0.05 * n + 0.10 * np.clip(y - 0.10, 0, 1)) & (y > -0.21) & (y < 0.19 + 0.04 * n - 0.55 * np.clip(x - 0.10, 0, 1)) & (np.linalg.norm(q, axis=1) < 0.45)
        P.pick(out, mask, "face")
        P.pick(out, (((x - 0.030) / 0.013) ** 2 + ((y + 0.046) / 0.020) ** 2 < 1) & (z > 0.30), "ink")
        P.pick(out, (np.abs(y + 0.118 + 0.9 * x * x) < 0.006) & (z > 0.16) & (x < 0.10), "ink")
        belly = (P.p[:, 1] < 1.42) & (P.p[:, 2] > 0.10) & (np.abs(P.p[:, 0]) < 0.13 + 0.05 * n) & (P.p[:, 1] > 0.72)
        return P.pick(out, belly, "face")
    body = b.mesh(0.022)
    a.add(body, coat, name="body", rough=0.16, grain=(15, 5, 15))

    # Ring eyes: dark bead, narrow amber ring.
    def ring(P):
        x, y, z = P.rest.T
        rr = np.hypot(x, y)
        out = P.full("ink")
        P.pick(out, (rr > 0.50) & (rr < 0.70) & (z > 0), "glow")
        return P.pick(out, (x + 0.24) ** 2 + (y - 0.26) ** 2 < 0.012, "shine")
    for s in (-1, 1):
        R = T @ look((s * 0.30, 0.02, 0.95))
        c = h(s * 0.105, 0.030, 0.150)
        a.add(ball(c, 0.066, R), ring, gloss=0, group=f"eye{s}", name="body")
        a.add(lid(c, 0.066, R, tilt=24, open_=0.42), "face", name="body")

    # Ears: tall pointed leaves with a notch, ribbed inside. In the cone they close to one point.
    for s in (-1, 1):
        lean = -0.10 if cone else (0.40 if not hero else (0.46 if s > 0 else 0.30))
        e0 = h(s * 0.135, 0.150, -0.02)
        up = unit(V(s * lean, 1, -0.02)) if cone else T @ V(s * lean, 1, -0.10)
        L = 0.56 if s > 0 else 0.53
        pts = [e0 - up * 0.04, e0 + up * L * 0.30 + T @ V(s * 0.03, 0, 0), e0 + up * L * 0.70 + T @ V(s * 0.02, 0, -0.01), e0 + up * L * 1.02 + T @ V(-s * 0.015, 0, -0.03)]
        notch = (lambda v, u: 1 - 0.30 * np.exp(-((v - 0.62) / 0.035) ** 2) * (np.cos(2 * np.pi * u) * -s > 0.6)) if s > 0 else None
        ear = loft(pts, [0.075, 0.140, 0.072, 0.0], [0.045, 0.030, 0.018, 0.0], up=T @ V(-s * 0.30, 0, 1), n=30, m=24, mod=notch)

        def earp(P):
            inside = np.sin(2 * np.pi * P.u) > 0.40
            out = P.full("out")
            P.pick(out, inside, "inn")
            P.pick(out, inside & (np.abs((P.v * 7 + 0.8 * np.cos(2 * np.pi * P.u)) % 1 - 0.5) < 0.045) & (P.v > 0.15) & (P.v < 0.85), "face")
            return P.pick(out, P.v > 0.93, "face")
        a.add(ear, earp, group=f"ear{s}", name=f"ear{s}")
        t0 = e0 + T @ V(s * 0.02, 0.02, 0.06)      # small flap in front of the ear opening
        a.add(loft([t0, t0 + up * 0.10, t0 + up * 0.17], [0.030, 0.034, 0.0], [0.014, 0.012, 0.0], up=T @ V(0, 0, 1), n=8, m=10), "face", group=f"tr{s}")

    # Ruff where cloak and fur meet, and fur down chest and back.
    def tip(P):
        return P.pick(P.full("out"), P.v > 0.98 - 0.30 * P.tag, "inn")
    p, nn = spread(body, 44, lambda c: ((c[:, 1] > 1.62) & (c[:, 1] < 1.88) & (np.linalg.norm(c - HD, axis=1) > 0.20)) * 1.0, seed=2)
    a.add(tufts(p, nn, lambda q, m: V(q[0] * 1.6, -1, 0.25), 0.27, 0.070, lift=0.55, seed=3), tip, rough=0.05, name="body")
    p, nn = spread(body, 110, lambda c: ((c[:, 1] < 1.62) & (c[:, 1] > 0.66) & ~((c[:, 2] > 0.12) & (np.abs(c[:, 0]) < 0.12) & (c[:, 1] < 1.40))) * 1.0, seed=4)
    a.add(tufts(p, nn, V(0, -1, 0.05), 0.17, 0.055, lift=0.22, seed=5), "out", rough=0.05, name="body")
    p, nn = spread(body, 26, lambda c: ((np.linalg.norm(c - HD, axis=1) < 0.30) & (((c - HD) @ T)[:, 2] < 0.02) & (((c - HD) @ T)[:, 1] > -0.12)) * 1.0, seed=6)
    a.add(tufts(p, nn, lambda q, m: T @ V(0, 0.2, -1), 0.11, 0.048, lift=0.30, seed=7), "out", rough=0.05, name="body")

    # The cloak: one skin per side from the nape. Dark outside, dusky red inside with one eye spot of light cells.
    def paint(sign):
        def f(P):
            x, y = np.abs(P.rest[:, 0]), P.rest[:, 1]
            inside = P.back if sign < 0 else ~P.back
            q = np.stack([x, y], -1) - C0
            rad, al = np.linalg.norm(q, axis=1), np.degrees(np.arctan2(q[:, 0], q[:, 1]))
            edge = rad / np.maximum(reach(al), 1e-3)
            out = P.full("out")
            P.pick(out, inside, "inn")
            # Veins fan out from the wrist, folds run along the struts.
            w = np.stack([x - 1.36, y - 1.90], -1)
            wa = np.degrees(np.arctan2(w[:, 1], w[:, 0]))
            vein = (np.abs(((wa + 4 * np.sin(np.linalg.norm(w, axis=1) * 5)) / 13.0) % 1 - 0.5) < 0.045) & (np.linalg.norm(w, axis=1) > 0.22) & (wa < -8) & (wa > -118)
            rib = np.abs(((al + 3 * np.sin(rad * 4)) / 11.0) % 1 - 0.5) < 0.05
            P.pick(out, inside & (vein | (rib & (al > 128) & (rad > 0.55))) & (edge < 0.93), "out")
            P.pick(out, inside & (edge > 0.955), "out")
            P.pick(out, ~inside & (rib | vein) & (edge < 0.95) & (rad > 0.5), "face")
            # Eye spot: core, dark ring, bright ring, loose outer cells.
            d = np.linalg.norm(np.stack([x, y], -1) - SPOT, axis=1)
            f1, f2, idn = cells(np.stack([x, y, np.zeros_like(x)], -1), 15.0, 4)
            wall = f2 - f1 < 0.13
            P.pick(out, inside & (d < 0.50), "face")
            P.pick(out, inside & (d < 0.47) & (d > 0.40) & ~wall & (idn > 0.45), "glow")
            P.pick(out, inside & (d < 0.355) & (d > 0.215) & ~wall, "glow")
            P.pick(out, inside & (d < 0.215) & (d > 0.135), "face")
            g1, g2, _ = cells(np.stack([x, y, np.zeros_like(x)], -1), 24.0, 8)
            P.pick(out, inside & (d < 0.115) & (g2 - g1 > 0.12), "glow")
            # A few stray cells trail off towards the hem.
            return P.pick(out, inside & (d > 0.52) & (d < 0.80) & (y < SPOT[1]) & (f1 < 0.22) & (idn > 0.86), "glow")
        return f

    def flat_xy(u, v):
        al = 56 + 124 * u
        r = reach(al) * v
        return C0[0] + r * np.sin(np.radians(al)), C0[1] + r * np.cos(np.radians(al))

    for s in (-1, 1):
        f, pe, ly = fold[s], ends[s], layer[s]
        sk = lambda u, v, s=s, f=f, pe=pe, ly=ly: place(*flat_xy(u, v), s, f, pe, ly)
        m = skin(sk, 300, 40)
        x, y = flat_xy(m.uv[:, 0], m.uv[:, 1])
        m.rest = np.stack([x * s, y, np.zeros_like(x)], -1)
        opened = skin(lambda u, v, s=s: place(*flat_xy(u, v), s, 0.0, pe), 12, 6)
        a.add(m, paint(np.sign(opened.n[:, 2].mean())), group=f"cloak{s}", name=f"cloak{s}", rough=0.05, grain=(5, 5, 5))

        # Arm and two finger struts lie in the skin and show on both sides.
        def strut(pts2, radii, name, group):
            c = spline(np.array(pts2, float), 34)
            p3 = place(c[:, 0], c[:, 1], s, f, pe, ly)
            a.add(loft(list(p3), list(spline(radii, 34)[:, 0]), n=60, m=10), "face", group=group, name=name, gloss=0.3)
            return p3
        sh, el, wr = (0.22, 1.70), (0.80, 1.80), (1.36, 1.90)
        strut([sh, (0.50, 1.78), el, (1.08, 1.88), wr], [0.075, 0.060, 0.058, 0.046, 0.050], f"arm{s}", f"arm{s}")
        strut([wr, (1.84, 1.82), (2.14, 1.755), (2.36, 1.71)], [0.040, 0.030, 0.022, 0.006], f"strutA{s}", f"fa{s}")
        strut([wr, (1.62, 1.46), (1.82, 1.04), (2.06, 0.64)], [0.040, 0.030, 0.022, 0.006], f"strutA{s}", f"fb{s}")
        strut([(0.20, 0.50), (0.55, 0.49), (0.88, 0.39), (1.19, 0.23)], [0.030, 0.024, 0.018, 0.005], f"spur{s}", f"fc{s}")     # thin spur from the flank
        for q, r in ((el, 0.066), (wr, 0.060)):
            a.add(ball(place(q[0], q[1], s, f, pe, ly), r, n=12), "face", group=f"j{s}{q[0]}")
        # Thumb claw at the wrist.
        w3 = place(wr[0], wr[1], s, f, pe, ly)
        w4 = place(wr[0] + 0.10, wr[1] + 0.16, s, f, pe, ly)
        fw = unit(w3 - place(wr[0], wr[1], s, f, pe, ly, off=-0.1)) * (1 if f < 0.5 else 0.4)
        a.add(loft([w3, lerp(w3, w4, 0.6) + fw * 0.04, w4 + fw * 0.10 + unit(w4 - w3) * 0.03], [0.034, 0.026, 0.004], n=9, m=8), "out", group=f"th{s}", gloss=0.6)
        if f < 0.3:
            sp = place(SPOT[0], SPOT[1], s, f, pe, ly)
            a.lamp(sp + V(0, 0, 0.35), 0.95, 0.8)

    # Legs and gripping feet: three toes forward, one back, hooked claws.
    for s in (-1, 1):
        hip, knee, ank = V(s * 0.12, 0.72, 0.02), V(s * 0.21, 0.42, 0.16), V(s * 0.19, 0.13, 0.02 + (0.06 if hero and s > 0 else 0))
        leg = Blob(0.05).chain([hip, knee, ank], [0.125, 0.075, 0.058])
        leg.ell(ank + V(0, -0.055, 0.04), (0.075, 0.050, 0.085), k=0.04)
        toes = [(V(s * 0.150, 0, 1.0), 0.23), (V(s * -0.10, 0, 1.0), 0.25), (V(s * 0.62, 0, 0.78), 0.20), (V(s * 0.25, 0, -1.0), 0.15)]
        for j, (d, L) in enumerate(toes):
            d = unit(d)
            t0 = ank + V(0, -0.06, 0.04) + d * 0.05
            t1, t2 = t0 + d * L * 0.55 + V(0, 0.030, 0), t0 + d * L + V(0, -0.035, 0)
            leg.chain([t0, t1, t2], [0.042, 0.040, 0.034], k=0.025)
            a.add(loft([t2 - d * 0.01, t2 + d * 0.055 + V(0, 0.012, 0), t2 + d * 0.10 + V(0, -0.045, 0)], [0.028, 0.020, 0.004], n=8, m=8), "out", group=f"cl{s}{j}", gloss=0.7, name=f"foot{s}")
        leg.ground()
        a.add(leg.mesh(0.017), lambda P, kn=knee: P.pick(P.full("face"), P.p[:, 1] > kn[1] - 0.02 + 0.08 * (noise(P.p, 14) - 0.5), "out"), group=f"leg{s}", name=f"foot{s}", rough=0.10, grain=(12, 6, 12))
    return a
