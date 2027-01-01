from starsea_kit import *

INFO = dict(
    name="Floofel", rarity="ungewöhnlich", kind="Schweber, Segelträger", dark=True,
    air=("#6f6fb0", "#2c2f66", "#0c0e28"),
    labels=dict(sail="Segel", vein="Segeladern", pod="Kapsel", pale="Unterseite, Haken", thread="Fäden (Signal)"),
    profile=["Das Tier ist nur die kleine Samenkapsel. Das große, gebogene Blattsegel darüber ist sein einziger Besitz.",
             "Es hält das Segel mit zwei dünnen Fangfäden an der dicken Mittelader, an der Kapsel sitzen vier Greifhaken und zwei kurze Stielaugen.",
             "Es lässt das Segel los, fällt ein Stück, wirft die Fäden aus und fängt es wieder. Ist der Rand zu zerschlissen, sucht es sich ein neues."],
    motion=[("Zwei Fangfäden", "Drehpunkt an der Kapsel. Lassen los, werfen aus, wickeln sich um die Mittelader."),
            ("Blattsegel", "Kippt und bläht sich im Sonnenwind. Bei Scheu wickelt sich das Tier darin ein."),
            ("Stielaugen und Haken", "Die Augen drehen einzeln, die Haken spreizen sich vor dem Fangen.")],
    fit=(1, 2.1), sizes=[("Blattsegel", "sail"), ("Mittelader mit Stiel", "rib"), ("Kapsel", "pod"), ("Fangfaden", "th1"), ("Greifhaken", "hook0"), ("Stielauge", "stalk1")],
    catch=dict(cover="petrol", text="Über dem Staub steht ein einzelnes Blatt im Wind. Darunter hängt an zwei Fäden etwas Kleines und schaut herüber.", yaw=24, pitch=-4, size=1.0, sink=0.22, edge=0.26, gap=0.5, seed=7),
    hero=dict(yaw=30, pitch=-6, eye=10))

TEARS = {1: [(0.60, 0.50, 0.030), (0.28, 0.16, 0.018), (0.84, 0.30, 0.020), (0.45, 0.10, 0.012)], -1: [(0.40, 0.24, 0.020), (0.72, 0.14, 0.014), (0.16, 0.12, 0.014)]}
VEINS = 14


def blade(t, s):
    """The leaf lying flat: t along the midrib, s across (-1..1). Side veins slant to the tip, tears follow them."""
    sd = np.where(s >= 0, 1, -1)
    m = np.ones_like(t)
    for side, cuts in TEARS.items():
        for t0, deep, wide in cuts:
            m = m - (sd == side) * deep * np.clip(1 - np.abs(t - t0) / wide, 0, 1)
    m = m - 0.035 * (np.sin(t * 131) > 0.55) - 0.02 * (np.sin(t * 57 + 1) > 0.8)          # frayed rim
    ta = np.clip(t + 0.15 * np.abs(s) * m * (1 - t), 0, 1)
    x = lerp(-1.05, 1.05, ta)
    wide = np.where(sd > 0, 0.80, 0.64) * np.sin(np.pi * ta ** 0.85) ** 0.62
    z = s * wide * m
    y = -0.40 * (x / 1.05) ** 2 - 0.34 * z ** 2 + 0.022 * np.cos(t * VEINS * 2 * np.pi) * np.abs(s) + 0.05 * np.sin(x * 2.2)
    return np.stack([x, y, z + 0.10 * np.sin(ta * 3.0)], -1)


def build(pose):
    a = Animal(dict(sail="#8E9F48", vein="#586540", pod="#6D5A41", pale="#D2C79A", thread="#BC5488"))
    hero = pose == "hero"
    rng = np.random.default_rng(2)
    RL = rot((0, 1, 0), 32) @ rot((0, 0, 1), -6 if not hero else -20) @ rot((1, 0, 0), -40 if not hero else -48)
    S = V(0.0, 1.72, -0.18) + (V(0.26, 0.10, 0.0) if hero else 0)
    place = lambda p: p @ RL.T + S
    up = RL @ V(0, 1, 0)

    def paint(under):
        def f(P):
            t, s = P.u, np.abs(P.v * 2 - 1)
            out = P.full("sail")
            rib = np.abs((t * VEINS) % 1 - 0.5) > 0.5 - 0.055 * (1.25 - s)
            P.pick(out, rib & (t > 0.04) & (t < 0.97), "pale" if under else "vein")
            n = noise(P.rest, 7, 1)
            P.pick(out, s > 0.915 - 0.05 * n, "pod")                                       # the rim is dry
            return P.pick(out, s < 0.045, "pale" if under else "vein")
        return f
    top = skin(lambda u, v: place(blade(u, v * 2 - 1) + V(0, 0.014, 0)), 260, 30)
    low = skin(lambda u, v: place(blade(u, v * 2 - 1) - V(0, 0.014, 0)), 260, 30)
    a.add(top, paint(False), group="sail", name="sail", gloss=0.6, rough=0.06, grain=(5, 5, 5))
    a.add(low, paint(True), group="sail", name="sail", rough=0.06, grain=(5, 5, 5))

    # Thick midrib on the underside, running out into a curled stalk.
    mid = lambda t: place(blade(np.array([t]), np.array([0.0]))[0] - V(0, 0.045, 0))
    base = mid(0.0)
    pts = [base + RL @ V(-0.36, -0.20, 0.14), base + RL @ V(-0.26, -0.04, 0.05), base] + [mid(t) for t in (0.15, 0.32, 0.5, 0.68, 0.85, 0.985)]
    a.add(loft(pts, [0.050, 0.052, 0.066, 0.060, 0.052, 0.044, 0.034, 0.022, 0.006], n=90, m=12, mod=lambda v, u: 1 + 0.06 * np.sin(v * 70)),
          lambda P: P.pick(P.full("pale"), P.v < 0.13, "pod"), group="rib", name="rib", gloss=0.5)
    for t in np.arange(1, VEINS) / VEINS:             # stubs where the side veins leave the midrib
        for sd in (-1, 1):
            p0 = mid(t)
            p1 = place(blade(np.array([t]), np.array([sd * 0.30]))[0] - V(0, 0.022, 0))
            a.add(loft([p0, lerp(p0, p1, 0.5), p1], [0.022 * (1.2 - t), 0.014, 0.003], n=6, m=6, tip=False), "pale", group="rib", name="vein", line=False)

    # The animal: a ribbed seed capsule.
    K = V(0.02, 0.46, 0.12)
    RK = rot((0, 0, 1), 14) @ rot((1, 0, 0), -10) if hero else rot((1, 0, 0), -6)
    kp = lambda x, y, z: K + RK @ V(x, y, z)
    b = Blob(0.09)
    b.ell(K, (0.27, 0.33, 0.27), R=RK)
    b.cone(kp(0, -0.20, 0), 0.19, kp(0, -0.44, 0), 0.045, k=0.10)
    b.cone(kp(0, 0.26, 0), 0.15, kp(0, 0.36, 0), 0.115, k=0.04)
    b.bump = lambda p: (0.030 * np.cos(5 * np.arctan2(((p.reshape(-1, 3) - K) @ RK)[:, 0], ((p.reshape(-1, 3) - K) @ RK)[:, 2]) + 0.6)
                        * smooth(0.40, 0.18, np.abs(((p.reshape(-1, 3) - K) @ RK)[:, 1] + 0.02))).reshape(p.shape[:-1])

    def husk(P):
        q = (P.rest - K) @ RK
        out = P.full("pod")
        c = np.cos(5 * np.arctan2(q[:, 0], q[:, 2]) + 0.6)
        P.pick(out, (c < -0.975) & (np.abs(q[:, 1]) < 0.30), "vein")                  # seams between the five valves
        P.pick(out, (q[:, 1] > 0.275), "pale")
        P.pick(out, np.abs(q[:, 1] - 0.270) < 0.012, "vein")
        return P.pick(out, q[:, 1] < -0.40, "pale")
    a.add(b.mesh(0.014), husk, group="pod", name="pod", rough=0.14, grain=(14, 5, 14), gloss=0.3)

    # Two short eye stalks on top.
    for s in (-1, 1):
        r0 = kp(s * 0.075, 0.36, 0.05)
        lean = (0.10 if s > 0 else -0.02) if hero else 0.0
        e = kp(s * (0.17 + lean), 0.58, 0.13 + (0.05 if hero else 0))
        a.add(loft([r0 - RK @ V(0, 0.05, 0), lerp(r0, e, 0.5) + RK @ V(s * 0.015, 0.02, 0), e], [0.040, 0.030, 0.034], n=14, m=10), lambda P: P.pick(P.full("pod"), P.v > 0.80, "pale"), group=f"stalk{s}", name=f"stalk{s}")
        a.add(ball(e + RK @ V(0, 0.035, 0.02), 0.064, RK @ look((s * 0.35, 0.15, 1))), eye_bead, group=f"eye{s}", name=f"stalk{s}", gloss=2)

    # Four grappling hooks around the lower half.
    for k in range(4):
        t = math.radians(45 + 90 * k + (8 if k == 1 else 0))
        o = V(math.sin(t), 0, math.cos(t))
        op = 1.25 if hero else 1.10
        p = [kp(*(o * 0.17 + V(0, -0.14, 0))), kp(*(o * 0.32 * op + V(0, -0.27, 0))), kp(*(o * 0.45 * op + V(0, -0.23, 0))), kp(*(o * 0.48 * op + V(0, -0.08, 0))), kp(*(o * 0.41 * op + V(0, 0.01, 0)))]
        a.add(loft(p, [0.048, 0.040, 0.034, 0.022, 0.004], n=22, m=10), lambda P: P.pick(P.full("pale"), P.v < 0.22, "pod"), group=f"hook{k}", name=f"hook{k}", gloss=1.0)

    # Two catch threads: pivot at the capsule, a few turns around the midrib.
    ax = unit(mid(0.55) - mid(0.45))
    for i, (s, t) in enumerate(((-1, 0.31), (1, 0.69))):
        r0 = kp(s * 0.12, 0.34, -0.03)
        at = mid(t)
        free = hero and s > 0
        sd = unit(np.cross(ax, up))
        if free:          # just thrown: the loop is still open next to the midrib
            at = at - up * 0.26 + sd * 0.10 + ax * 0.05
        coil = [at + ax * (0.030 * j / 3 - 0.06) + (sd * math.cos(j * math.pi / 3) - up * math.sin(j * math.pi / 3)) * ((0.085 + 0.012 * j) if free else 0.068) for j in range(14 if not free else 9)]
        drop = lerp(r0, coil[-1], 0.5) + (V(s * 0.16, -0.10, 0.12) if free else V(s * 0.05, 0.0, 0.05))
        pts = [r0 - RK @ V(0, 0.04, 0), lerp(r0, drop, 0.5) + V(s * 0.03, 0.03, 0), drop, lerp(drop, coil[-1], 0.6)] + coil[::-1]
        a.add(loft(pts, [0.026, 0.019] + [0.017] * (len(pts) - 3) + [0.008], n=150, m=8), "thread", group=f"th{s}", name=f"th{s}", gloss=0.8)
        a.add(ball(r0, (0.045, 0.03, 0.045), RK, n=10), "thread", group=f"th{s}", name="knot")
    return settle(a)
