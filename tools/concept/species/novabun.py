from starsea_kit import *

INFO = dict(
    name="Novabun", rarity="legendär", kind="Hüpfer, Weltenspringer", dark=True,
    air=("#6f8fa6", "#243352", "#090b16"),
    labels=dict(fur="Fell", belly="Bauch, Läufe", edge="Segelkanten, Hufe", eye="Auge", glow="Brustrisse, Segel (Signal)"),
    profile=["Ein Weltenspringer zwischen Känguru und Antilope, mit riesigen Hinterläufen und feinem, kurzem Kupferfell.",
             "Seine Ohren sind zwei harte Sonnensegel, geformt wie Sensenblätter und länger als der ganze Körper, mit Grat und Kerben wie alte Klingen.",
             "Es duckt sich, spannt die Segel und macht einen einzigen, sehr weiten Sprung, dann schaut es zurück, ob du noch da bist."],
    mark="Zwei Sensenblätter aus Licht, länger als der Körper, und durch die Brust laufen Risse, unter denen es glüht.",
    motion=[("Hinterläufe: Hüfte, Knie, Ferse, Zehen", "Stauchen tief, strecken sich ganz durch, im Flug hängen sie lang nach hinten."),
            ("Zwei Sensensegel", "Richten sich beim Aufstehen auf, legen sich im Sprung über den Rücken und kommen einen Moment später an."),
            ("Schwanz", "Stützt im Stand wie ein drittes Bein, steuert im Flug, die Quaste schwingt nach.")],
    fit=(2, 7.5), ship=True,
    sizes=[("Rumpf", "trunk"), ("Kopf", "head"), ("Sensensegel", "sail1"), ("Hinterlauf", "leg1"), ("Vorderlauf", "arm1"), ("Schwanz", "tail")],
    catch=dict(cover="brocken", text="Zwei helle Sensen stehen über den Brocken, darunter glimmen Risse. Es hat dich längst gesehen.", pose="rest", yaw=24, pitch=3, size=1.18, sink=0.40, edge=0.40, gap=0.55, seed=6),
    hero=dict(yaw=44, pitch=6, eye=32))

REST = dict(
    pelvis=(0, 1.95, -0.35), waist=(0, 2.48, -0.16), chest=(0, 3.05, 0.10), neck0=(0, 3.46, 0.24), neck1=(0, 3.92, 0.38), head=(0, 4.12, 0.52), nose=(0, 3.93, 1.20),
    hip=[(0.40, 1.95, -0.45)] * 2, knee=[(0.64, 1.35, 0.55)] * 2, hock=[(0.54, 0.44, -0.75)] * 2, toe=[(0.62, 0.10, 0.75)] * 2,
    sho=[(0.36, 3.00, 0.30)] * 2, elb=[(0.46, 2.52, 0.20)] * 2, wri=[(0.40, 2.30, 0.58), (0.40, 2.20, 0.50)],
    tail=[(0, 1.75, -0.75), (0, 0.90, -1.50), (0, 0.22, -2.30), (0, 0.11, -3.05), (0, 0.30, -3.50)],
    sail=[[(0.17, 4.30, 0.36), (0.75, 5.25, 0.20), (1.65, 5.78, -0.35), (2.40, 5.45, -1.15), (2.70, 4.50, -1.90)]] * 2,
    sailref=(-0.35, -1.0, -0.10), ventral=(0, -0.25, 1.0), hang=(0, -1, -0.15), ground=True)
HERO = dict(
    pelvis=(0, 0.0, -0.70), waist=(0, 0.08, 0.0), chest=(0, 0.04, 0.75), neck0=(0, 0.24, 1.22), neck1=(0, 0.52, 1.70), head=(0, 0.64, 1.94), nose=(0, 0.48, 2.62),
    hip=[(0.40, -0.05, -0.80)] * 2, knee=[(0.58, -0.72, -1.50), (0.58, -0.62, -1.64)], hock=[(0.50, -0.36, -2.95), (0.50, -0.14, -3.08)], toe=[(0.50, -0.86, -4.25), (0.50, -0.50, -4.45)],
    sho=[(0.34, -0.12, 0.86)] * 2, elb=[(0.40, -0.56, 1.22), (0.40, -0.60, 1.05)], wri=[(0.34, -0.50, 1.78), (0.34, -0.74, 1.52)],
    tail=[(0, 0.10, -1.10), (0, 0.46, -2.00), (0, 0.90, -2.90), (0, 1.12, -3.70), (0, 1.06, -4.25)],
    sail=[[(0.17, 0.86, 1.74), (0.42, 1.50, 1.22), (0.78, 2.04, 0.05), (1.02, 2.10, -1.50), (1.08, 1.50, -3.10)],
          [(0.17, 0.86, 1.74), (0.50, 1.58, 1.30), (0.96, 2.26, 0.20), (1.30, 2.46, -1.30), (1.42, 2.00, -2.95)]],
    sailref=(0.30, -1.0, -0.15), ventral=(0, -1.0, 0.12), hang=(0, -0.25, -1), ground=False)


def _scythe(pts, ref, side, seed):
    """Hard sail: a thick ridge along the outer curve, a thin blade with old notches along the inner one."""
    rng = np.random.default_rng(seed)
    c = spline(np.array(pts, float), 160)
    t = unit(np.gradient(c, axis=0))
    ref = np.asarray(ref, float)
    ac = unit(ref - (t @ ref)[:, None] * t)
    nr = np.cross(t, ac)
    T = np.linspace(0, 1, 160)
    notch = [(rng.uniform(0.25, 0.92), rng.uniform(0.18, 0.42), rng.uniform(0.012, 0.03)) for _ in range(7)]

    def fn(u, v):
        wide = 0.62 * np.sin(np.pi * np.clip(u, 0, 1) ** 0.5) ** 0.9 * (1 - 0.30 * u) + 0.015
        for tc, d, w in notch:
            wide = wide * (1 - d * np.clip(1 - np.abs(u - tc) / w, 0, 1) * smooth(0.55, 1.0, v))
        i = np.clip((u * 159).astype(int), 0, 159)
        return c[i] + ac[i] * (v * wide)[:, None] + nr[i] * (0.07 * np.sin(np.pi * v) * wide * side)[:, None]
    blade = skin(fn, 160, 14)
    ridge = loft(pts, [0.12, 0.125, 0.10, 0.075, 0.02], [0.10, 0.09, 0.07, 0.05, 0.015], up=nr[80], n=70, m=10, mod=lambda v, u: np.full(len(u), 1 + 0.10 * (np.sin(v * 90) > 0.55)))
    return blade, ridge


def build(pose):
    a = Animal(dict(fur="#6E352C", belly="#D98E53", edge="#3E1F20", eye="#E2A63C"), glow="#FFD0B0")
    a.hot, a.hotc = 0.6, "#FFF6E6"
    hero = pose == "hero"
    J = HERO if hero else REST
    rng = np.random.default_rng(5)
    g = lambda n: V(*J[n])
    side = lambda n, s: V(*J[n][0 if s > 0 else 1]) * V(s, 1, 1)
    ven, hang = unit(V(*J["ventral"])), unit(V(*J["hang"]))
    Cc = g("chest") + ven * 0.46 + unit(g("chest") - g("waist")) * 0.10          # middle of the cracked chest

    def crack(p):
        f1, f2, _ = cells(p, 3.4, 4)
        d = np.linalg.norm(p - Cc, axis=-1)
        return f2 - f1, d

    # Trunk: deep chest, narrow waist, heavy hips.
    b = Blob(0.20)
    b.chain([g("pelvis"), g("waist"), g("chest")], [0.50, 0.38, 0.50])
    b.ell(g("chest") + ven * 0.12, (0.44, 0.44, 0.44))
    b.cone(g("chest") - ven * 0.1, 0.36, g("neck0"), 0.27).cone(g("neck0"), 0.27, g("neck1"), 0.185)
    b.cone(g("pelvis"), 0.46, V(*J["tail"][0]), 0.30)

    def sunk(p):
        q = p.reshape(-1, 3)
        e, d = crack(q)
        return (-0.035 * (e < 0.07) * (d < 0.60)).reshape(p.shape[:-1])
    b.bump = sunk
    trunk = b.mesh(0.05)

    def coat(P):
        q = P.rest
        ax = g("chest") - g("pelvis")
        t = np.clip(((q - g("pelvis")) @ ax) / (ax @ ax), -0.3, 1.6)
        dv = (q - (g("pelvis") + t[:, None] * ax)) @ ven
        n = noise(q, (9, 9, 9)) - 0.5
        out = P.full("fur")
        P.pick(out, dv > 0.18 + 0.10 * (noise(q, 2.5) - 0.5), "belly")
        e, d = crack(q)
        P.pick(out, d < 0.60 + 0.1 * n, "edge")
        return P.pick(out, (e < 0.075) & (d < 0.60 + 0.1 * n), "glow")
    a.add(trunk, coat, name="trunk", group="trunk", rough=0.10, grain=(12, 12, 12))
    a.lamp(Cc + ven * 0.25, 1.1, 0.9 if hero else 0.6)

    # Head: long, narrow, antelope-like. No mouth to speak of, a dark nose.
    H, N = g("head"), g("nose")
    fw = unit(N - H)
    up = unit(np.cross(fw, V(1, 0, 0)) * -1)
    up = up if up[1] > 0 else -up
    h = Blob(0.09)
    h.ell(H, (0.24, 0.25, 0.30), R=np.stack([V(1, 0, 0), up, fw], -1))
    h.cone(H + fw * 0.12 - up * 0.02, 0.19, N - fw * 0.08, 0.105)
    h.ell(N - fw * 0.06 - up * 0.01, (0.115, 0.095, 0.10), k=0.04)
    h.ell(H + fw * 0.12 + up * 0.13 + V(0.15, 0, 0), (0.10, 0.07, 0.15), k=0.05, both=True)            # brow

    def face(P):
        q = P.rest - H
        f, u_ = q @ fw, q @ up
        out = P.full("fur")
        P.pick(out, (u_ < -0.03 - 0.10 * (noise(P.rest, 12) - 0.5)) & (f > -0.05), "belly")
        P.pick(out, (np.abs(q[:, 0]) < 0.035) & (u_ > 0.02) & (f > 0.05) & (f < 0.50), "belly")       # blaze down the nose
        return P.pick(out, f > np.linalg.norm(N - H) - 0.10, "edge")
    a.add(h.mesh(0.028), face, name="head", group="head", rough=0.08, grain=(12, 12, 12))
    for s in (1, -1):
        E = H + fw * 0.13 + up * 0.055 + V(s * 0.195, 0, 0)
        a.add(ball(E, 0.064, look(unit(V(s * 0.9, 0, 0) + fw * 0.45 + up * 0.1), up), n=16), eye_slit("eye", wide=0.18, high=0.66), group=f"eye{s}")

    # Sails: the ears, hard as blades, longer than the body.
    def sail(P):
        ribs = np.abs((P.u * 22 + P.v * 2.2) % 1 - 0.5) > 0.40
        out = P.full("glow")
        P.pick(out, ribs | (P.v > 0.66 - 0.05 * np.sin(P.u * 70)) | (P.v < 0.10), "edge")
        P.pick(out, P.u < 0.10 + 0.10 * P.v, "fur")
        return P.pick(out, (P.u < 0.20 + 0.10 * P.v) & (np.abs((P.v * 5) % 1 - 0.5) < 0.25), "fur")
    for s in (1, -1):
        pts = [V(*p) * V(s, 1, 1) for p in J["sail"][0 if s > 0 else 1]]
        blade, ridge = _scythe(pts, V(*J["sailref"]) * V(s, 1, 1), s, 3 if s > 0 else 9)
        a.add(blade, sail, name=f"sail{s}", group=f"sail{s}")
        a.add(ridge, lambda P: P.pick(P.full("edge"), P.v < 0.10, "fur"), name=f"sail{s}", group=f"ridge{s}", gloss=0.6)
        a.lamp(pts[2], 1.0, 0.35)

    # Hind legs: enormous thigh, long shank, long foot on two dark hooves.
    for s in (1, -1):
        hip, knee, hock, toe = side("hip", s), side("knee", s), side("hock", s), side("toe", s)
        L = Blob(0.16)
        al = unit(knee - hip)
        pr = unit(np.cross(V(1, 0, 0), al))
        L.ell(lerp(hip, knee, 0.40), (0.29, 0.70, 0.50), R=np.stack([np.cross(al, pr), al, pr], -1))
        L.cone(lerp(hip, knee, 0.6), 0.27, knee, 0.23)
        L.cone(knee, 0.23, lerp(knee, hock, 0.45), 0.17, k=0.10).cone(lerp(knee, hock, 0.45), 0.17, hock, 0.115, k=0.08)
        L.cone(hock, 0.125, lerp(hock, toe, 0.8), 0.10, k=0.06)
        if J["ground"]:
            L.ground()

        def leg(P, hip=hip):
            d = np.linalg.norm(P.rest - hip, axis=1)
            return P.pick(P.full("belly"), d < 0.95 + 0.22 * (noise(P.rest, 2.2) - 0.5), "fur")
        a.add(L.mesh(0.045), leg, name=f"leg{s}", group=f"leg{s}", rough=0.08, grain=(12, 12, 12))
        fd = unit(toe - hock)
        for j in (-1, 1):
            q0 = lerp(hock, toe, 0.74) + V(j * 0.065, 0, 0)
            hf = Blob(0.03).cone(q0, 0.085, toe + V(j * 0.085, 0.0, 0), 0.075).cone(toe + V(j * 0.085, 0, 0), 0.075, toe + fd * 0.17 + V(j * 0.09, -0.02, 0), 0.03)
            if J["ground"]:
                hf.ground()
            a.add(hf.mesh(0.03), "edge", name=f"leg{s}", group=f"hoof{s}{j}", gloss=0.7)

    # Small forelegs, held close.
    for s in (1, -1):
        sh, el, wr = side("sho", s), side("elb", s), side("wri", s)
        F = Blob(0.08).cone(sh, 0.17, el, 0.10).cone(el, 0.10, wr, 0.065)
        a.add(F.mesh(0.03), lambda P, sh=sh: P.pick(P.full("belly"), np.linalg.norm(P.rest - sh, axis=1) < 0.30, "fur"), name=f"arm{s}", group=f"arm{s}", rough=0.08)
        d = unit(wr - el)
        a.add(Blob(0.03).cone(wr, 0.07, wr + d * 0.13 + hang * 0.02, 0.035).mesh(0.022), "edge", name=f"arm{s}", group=f"fh{s}", gloss=0.7)

    # Tail: a third leg when standing, a rudder in the air.
    tp = [V(*p) for p in J["tail"]]
    tb = Blob(0.12).chain(tp, [0.30, 0.21, 0.14, 0.09, 0.05])
    if J["ground"]:
        tb.ground()
    tail = tb.mesh(0.04)
    a.add(tail, "fur", name="tail", group="tail", rough=0.08, grain=(12, 12, 12))

    # Fine fur as layered tufts: ruff round the chest, mane down the neck, brush at the tail.
    def tip(P):
        return P.pick(P.full("fur"), P.v > 0.98 - 0.30 * P.tag, "belly")
    ax = unit(g("chest") - g("pelvis"))

    def ruff(c):
        d = np.linalg.norm(c - Cc, axis=1)
        chest = (d > 0.50) & (d < 0.92) & ((c - g("chest")) @ ven > -0.15)
        mane = ((c - g("neck0")) @ ven < -0.05) & ((c - g("chest")) @ ax > 0.0)
        return 1.0 * chest + 1.0 * mane
    p, n = spread(trunk, 300, ruff, seed=2)
    a.add(tufts(p, n, lambda q, m: hang + unit(q - Cc) * 0.5, 0.30, 0.032, lift=0.22, seed=3), tip, rough=0.04, name="fur", group="ruff")
    p, n = spread(tail, 110, lambda c: 0.25 + 3.0 * (np.linalg.norm(c - tp[-1], axis=1) < 0.75), seed=4)
    td = unit(tp[-1] - tp[-2])
    a.add(tufts(p, n, lambda q, m: td + hang * 0.3, lambda q: 0.20 + 0.34 * (np.linalg.norm(q - tp[-1]) < 0.75), 0.032, lift=0.25, seed=5), tip, rough=0.04, name="fur", group="brush")

    if hero:
        for _ in range(38):          # the strip of morning light that follows the leap
            t = rng.uniform(0, 1)
            a.motes.append((V(rng.normal(0, 0.5), 0.3 + rng.normal(0, 0.5) - 0.4 * t, -4.0 - 4.0 * t ** 0.8 + rng.normal(0, 0.3)) * V(1, 1, 1), rng.uniform(0.010, 0.026)))
        dust(a, rng, 14, (-1.6, -1.4, -2.0), (1.6, 2.6, 2.6))
        turn(a, rot((1, 0, 0), -16))
    return settle(a)
