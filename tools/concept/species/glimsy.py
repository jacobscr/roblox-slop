from starsea_kit import *

INFO = dict(
    name="Glimsy", rarity="gewöhnlich", kind="Schweber, Perlboot", dark=True,
    air=("#8f6f9a", "#3a2a5c", "#0e0c24"),
    labels=dict(shell="Schale", band="Bänder, Kappe", dark="Kammer innen", skin="Arme, Kopf", glow="Kammerpunkte (Signal)"),
    profile=["Ein Perlboot: Die Schale ist in einer Ebene aufgerollt und endet in einer großen, offenen Kammer, die innen tiefschwarz ist.",
             "An der Kammerwand sitzen kleine Leuchtpunkte auf kurzem Abstand, darunter hockt der Kopf mit einem Bündel kurzer Arme und einer ledrigen Kappe.",
             "Es schaukelt rückwärts durch den Staub und dreht sich manchmal so, dass man in seine Kammer sehen kann."],
    motion=[("Kappe am oberen Rand", "Hebt sich bei Neugier wie ein Visier. Bei Scheu schließt sie die Mündung ganz."),
            ("Armbündel in drei Gruppen", "Tasten einzeln vor, ziehen sich beim Gasstoß zusammen."),
            ("Punkte in der Kammer", "Gehen nacheinander an, bei Scheu alle aus.")],
    fit=(1, 1.8), sizes=[("Schale", "shell"), ("Mündung", (1.0, 0.8, 0.1)), ("Kappe", "hood"), ("Armbündel", "arms"), ("Kopf", "head"), ("Auge", "eye1"), ("Kammerpunkt, groß", "dot0")],
    catch=dict(cover="glimmer", text="Im violetten Staub steht ein dunkles Loch mit ein paar Lichtern darin. Dann hebt sich darüber eine Kappe.", yaw=30, pitch=6, size=1.0, sink=0.38, edge=0.30, gap=0.5, seed=4),
    hero=dict(yaw=34, pitch=8, eye=9))

R1, AL, BE = 0.72, 0.55, 0.74           # radius of the last whorl, half height and half width of the tube as a share of it
GROW = math.log(3.0) / (2 * math.pi)    # each whorl three times the one before
T0, T1 = -2.55 * 2 * math.pi, 0.0
C = V(0, R1, 0)                          # centre of the spiral, the mouth is centred on 0


def whorl(th, ph, k=1.0, lip=True):
    """Point of the tube: th along the spiral, ph around it (0 = outer keel, pi = towards the centre)."""
    r = R1 * np.exp(GROW * (th - T1))
    r = r * (1 + 0.010 * np.sin(th * 26)) * ((1 + 0.07 * smooth(T1 - 0.30, T1, th)) if lip else 1)
    o = np.stack([np.zeros_like(th), -np.cos(th), np.sin(th)], -1)
    rad = r * (1 + AL * k * np.cos(ph))
    return C + o * rad[:, None] + V(1, 0, 0) * (BE * k * r * np.sin(ph) * (1 + 0.10 * np.cos(ph)))[:, None]


def build(pose):
    a = Animal(dict(shell="#877F9E", band="#473C5E", dark="#14112E", skin="#C3AEB9"), glow="#86EBC4")
    a.hot, a.hotc = 0.5, "#F2FFF6"
    hero = pose == "hero"
    rng = np.random.default_rng(3)
    W = 3.0

    def coat(P):
        th = lerp(T0, T1, P.v)
        ph = P.u * 2 * np.pi
        out = P.full("shell")
        n = noise(P.rest, 5, 2) - 0.5
        # Flame bands running from the navel over the flanks, fading to the keel and to the young end of the shell.
        s = (th * 3.1 + 0.55 * np.cos(ph) + 0.8 * n) % 1
        wide = 0.50 * smooth(0.80, -0.35, np.cos(ph) + 0.5 * n) * smooth(T1 - 0.55, T1 - 1.5, th)
        P.pick(out, s < wide, "band")
        P.pick(out, (np.abs((th * 14) % 1 - 0.5) < 0.05) & (th > T1 - 1.2) & (np.cos(ph) < 0.75), "band")   # growth lines
        P.pick(out, np.cos(ph) < -0.86, "band")                                                              # the navel side
        inside = ((1 + AL * np.cos(ph) - W) / (AL * W)) ** 2 + (np.sin(ph) / W) ** 2 < 0.93
        return P.pick(out, inside & (th + 2 * np.pi < T1 + 0.05), "dark")
    a.add(skin(lambda u, v: whorl(lerp(T0, T1, v), u * 2 * np.pi), 56, 230, closed=True), coat, name="shell", group="shell", gloss=1.3, rough=0.05, grain=(5, 5, 5))
    # The chamber: a second wall inside, black all the way down.
    a.add(skin(lambda u, v: whorl(lerp(T1 - 4.2, T1 - 0.004, v), u * 2 * np.pi, 0.955), 48, 80, closed=True), "dark", group="room", name="room", line=False)

    def lip(u, v):
        ph, ps = u * 2 * np.pi, v * 2 * np.pi
        p = whorl(np.full_like(ph, T1), ph, 0.98)
        n = unit(np.stack([BE * np.sin(ph), -AL * np.cos(ph), np.zeros_like(ph)], -1))
        return p + n * (0.034 * np.cos(ps))[:, None] + V(0, 0, 1) * (0.045 * np.sin(ps) + 0.005)[:, None]
    a.add(skin(lip, 72, 10, closed=True), lambda P: P.pick(P.full("band"), (np.abs((P.u * 30) % 1 - 0.5) < 0.12), "shell"), group="lip", name="lip", gloss=1.0)

    # Light points on the chamber wall, standing off it.
    A_, Wd = AL * R1 * 1.07, BE * R1 * 1.07
    dots = [(-0.62, 0.15, 0.055), (-0.88, -0.55, 0.044), (-0.95, 0.75, 0.040), (-0.45, -0.95, 0.034), (-1.12, 0.10, 0.034), (-0.50, 1.05, 0.030), (-0.74, -1.35, 0.026),
            (-1.25, -0.80, 0.024), (-0.30, 0.45, 0.024), (-1.30, 0.95, 0.022), (-0.98, 1.60, 0.022), (-0.36, -1.75, 0.026), (-1.50, 0.30, 0.018), (-0.66, 2.15, 0.020)]
    on = len(dots) if hero else 13
    for i, (th, ph, r) in enumerate(dots[:on]):
        p = whorl(np.array([th]), np.array([ph]), 0.955 - 0.16 - r)[0]
        to = unit(whorl(np.array([th]), np.array([ph]), 0.2)[0] - p)
        a.add(ball(p, (r, r, r * 0.55), look(to), n=12), "glow", group=f"dot{i}", name="dot0" if i == 0 else "dots", line=False)
        w = whorl(np.array([th]), np.array([ph]), 0.95)[0]
        a.add(loft([w, p], [r * 0.30, r * 0.22], n=4, m=6, tip=False), "dark", group=f"dot{i}", line=False)
    a.lamp(V(0, 0.16, -0.42), 0.62, 0.55)

    # Head low in the mouth, eyes on bulges at the sides.
    hb = Blob(0.08)
    hb.ell((0, -0.60 * A_, -0.06), (0.66 * Wd, 0.36 * A_, 0.30))
    hb.ell((0, -0.70 * A_, 0.12), (0.50 * Wd, 0.25 * A_, 0.20))
    hb.ell((0.70 * Wd, -0.30 * A_, 0.06), (0.125, 0.135, 0.15), both=True, k=0.06)
    hb.bump = lambda p: 0.012 * (noise(p.reshape(-1, 3), 14, 4).reshape(p.shape[:-1]) - 0.5)

    def head(P):
        x, y, z = P.rest.T
        out = P.full("skin")
        return P.pick(out, y > -0.50 * A_ + 0.025 * np.sin(x * 24) - 0.25 * (z - 0.1), "band")
    a.add(hb.mesh(0.016), head, name="head", group="head", gloss=0.5, rough=0.08, grain=(10, 10, 10))
    for s in (-1, 1):
        Rr = look((s * 0.80, 0.10, 0.60))
        c = V(s * (0.70 * Wd + 0.045), -0.28 * A_, 0.125)
        a.add(ball(c, 0.098, Rr), eye_slit("skin", 0.17, 0.66, 0.24, lie=True), name=f"eye{s}", group=f"eye{s}")
        a.add(lid(c, 0.098, Rr @ rot((0, 0, 1), -s * 16), tilt=-6, open_=0.62, thick=1.12), "band", group=f"lid{s}")

    # Leathery hood, hinged at the upper rim. It lies under the older whorl, so it swings between level and shut.
    up = (2 if hero else 24)
    g = math.radians(up)
    d = V(0, -math.sin(g), math.cos(g))
    nrm = V(0, math.cos(g), math.sin(g))
    L = 0.66
    hd = Blob(0.10)
    for ps in range(-72, 73, 9):
        t = math.radians(ps)
        st = V(0.95 * Wd * math.sin(t), A_ * (0.54 * math.cos(t) + 0.40), -0.08)
        ln = L * (0.60 + 0.40 * math.cos(t) ** 2) * (0.84 if ps == 27 else 1)       # one notch in the front edge
        en = st + d * ln - nrm * 0.13 * (1 - math.cos(t)) + V(-0.12 * math.sin(t), 0, 0)
        mid_ = lerp(st, en, 0.5) + nrm * 0.06
        hd.cone(st, 0.075, mid_, 0.068).cone(mid_, 0.068, en, 0.042)
    hd.bump = lambda p: 0.020 * (noise(p.reshape(-1, 3), (16, 16, 3), 7).reshape(p.shape[:-1]) - 0.5)

    def leather(P):
        q = P.rest
        out = P.full("band")
        reach = (q - V(0, A_ * 0.9, -0.08)) @ d
        t = np.arctan2(q[:, 0], 0.5)
        edge = L * (0.60 + 0.40 * np.cos(np.arctan2(q[:, 0], 0.95 * Wd * 0.75)) ** 2)
        return P.pick(out, (reach > edge - 0.075) & (reach < edge - 0.035), "shell")       # pale seam along the front edge
    a.add(hd.mesh(0.017), leather, name="hood", group="hood", rough=0.20, grain=(16, 16, 4), gloss=0.25)

    # Short arms in three groups below the head, each ringed, each curled differently.
    n = 17
    for i in range(n):
        f = i / (n - 1) * 2 - 1
        row = i % 2
        root = V(0.50 * Wd * f, -0.72 * A_ - 0.10 * A_ * row + 0.12 * A_ * abs(f), 0.20 - 0.10 * abs(f))
        ln = (0.50 + 0.26 * rng.random() + 0.16 * row) * (1 + 0.30 * abs(f))
        reach = hero and i in (6, 9)
        dr = unit(V(1.15 * f + 0.10 * rng.normal(), -0.30 - 0.30 * row + (0.45 if reach else 0), 1.0))
        curl = rng.uniform(-0.5, 1.0) * (0.3 if reach else 1)
        if reach:
            ln *= 1.25
        p = [root - V(0, 0, 0.12), root + dr * ln * 0.35, root + dr * ln * 0.72 + V(0.03 * f, -0.06 * curl, 0), root + dr * ln * 0.95 + V(0.08 * f, -0.20 * curl, -0.03 * curl), root + dr * ln * 0.98 + V(0.10 * f, -0.30 * curl, -0.12 * abs(curl))]
        a.add(loft(p, [0.054, 0.048, 0.036, 0.022, 0.008], n=34, m=10, mod=rings(9, 0.16, 0.8)),
              lambda P: P.pick(P.full("skin"), (np.sin(2 * np.pi * P.u) > 0.15 + 0.9 * P.v) | ((P.v * 9) % 1 < 0.16) & (P.v > 0.5), "band"),
              group=f"arm{i}", name="arms", gloss=0.5)

    turn(a, rot((1, 0, 0), -14))
    if hero:
        turn(a, rot((0, 0, 1), -8) @ rot((1, 0, 0), -6))
        dust(a, rng, 16, (-0.9, -0.4, 0.2), (0.9, 1.2, 1.2), (0.006, 0.014))
    return settle(a)
