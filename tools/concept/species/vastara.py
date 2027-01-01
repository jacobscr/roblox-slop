from starsea_kit import *

INFO = dict(
    name="Vastara", rarity="mythisch", kind="Schweber, Mantelwesen, nur beim Comet Pass", dark=True,
    air=("#5f7fa0", "#1c2747", "#06080f"),
    labels=dict(cloak="Mantel außen", edge="Mantelkanten", inner="Mantel innen", glow="Stern, Bogen (Signal)"),
    profile=["Eine hohe, nach vorn gebeugte Säule in einem Mantel aus sechs Schwingen, älter als die Sterne ringsum.",
             "Es hat kein Gesicht, nur eine glatte Kopfplatte mit sechs schmalen Lichtspalten, und im hohlen Mantel steht ein kleiner weißer Stern.",
             "Es kommt nicht näher, es ist beim nächsten Hinsehen näher, und solange es da ist, werden die Sterne schwächer."],
    mark="Verneigt es sich, öffnet sich der Mantel wie ein Altar: innen ist es hohl, und dort steht ein kleiner weißer Stern.",
    motion=[("Zwei Torschwingen vorn", "Öffnen sich beim Verneigen langsam zur Seite, bei Scheu schließen sie bis auf einen Lichtstrich."),
            ("Säule und Kopfplatte", "Beugen sich als Ganzes, die sechs Spalten gehen nacheinander auf, nie gleichzeitig."),
            ("Lichtbogen aus fünf Stücken", "Schwebt über dem Kopf, die Stücke treiben langsam und berühren sich nie.")],
    fit=(1, 11.0), ship=True,
    sizes=[("Säule mit Schultern", "column"), ("Kopfplatte", "plate"), ("Torschwinge vorn", "door1"), ("Rückenschwinge", "back1"), ("Schulterschwinge", "cape1"), ("Lichtbogen", "arc"), ("Stern", "star")],
    catch=dict(cover="tiefe", text="Die Sterne ringsum werden schwächer. Im Dunkel steht ein Strich aus Licht, darüber ein gebrochener Bogen.", pose="rest", yaw=16, pitch=2, size=1.12, sink=0.36, edge=0.36, gap=0.5, seed=5, halo=0.35),
    hero=dict(yaw=20, pitch=-6, eye=30))


def _bend(p, A, y0=0.9, y1=3.1, z0=-0.30):
    """Bows forward: the higher, the more."""
    a = np.radians(A) * smooth(y0, y1, p[:, 1])
    y, z = p[:, 1] - y0, p[:, 2] - z0
    return np.stack([p[:, 0], y0 + y * np.cos(a) - z * np.sin(a), z0 + y * np.sin(a) + z * np.cos(a)], -1)


def _wing(inner, half, rs, ys, side, ns, seed, nu=64, nv=56, fray=0.24, pleat=0.045, swing=None, flip=None, crest=0.0):
    """One panel of the cloak, wrapped round the upright axis. inner = angle of its front edge, half = half width in degrees."""
    rng = np.random.default_rng(seed)
    lens = 1 - fray * rng.random(ns) ** 1.3
    lens[rng.integers(ns)] = 1.0
    T = np.linspace(0, 1, 120)
    tab = [spline(np.asarray(q, float), 120)[:, 0] for q in (inner, half, rs, ys)]

    def fn(u, v):
        k = np.clip(np.floor(u * ns), 0, ns - 1).astype(int)
        f = u * ns - k
        t = v * lens[k] * (1 - 0.15 * np.abs(2 * f - 1) ** 1.5)
        i_, h_, r_, y_ = (np.interp(t, T, q) for q in tab)
        r = r_ * (1 + 0.27 * smooth(0.0, 0.2, t)) * (1 + pleat * np.cos(2 * np.pi * f) * smooth(0.08, 0.5, t))
        if swing is not None:
            r = r * (1 + np.interp(t, T, spline(np.asarray(swing, float), 120)[:, 0]) * (1 - u))
        y_ = y_ + crest * np.sin(np.pi * u) * np.exp(-((t - 0.22) / 0.13) ** 2)
        th = np.radians(i_ + 2 * u * h_) * side
        return np.stack([r * np.sin(th), y_, r * np.cos(th)], -1)
    m = skin(fn, nu, nv)
    m.flipped = ((m.n[:, 0] * m.v[:, 0] + m.n[:, 2] * m.v[:, 2]).mean() < 0) if flip is None else flip
    if m.flipped:
        m.f, m.n = m.f[:, ::-1], -m.n
    m.tag[:] = ns
    return m


def build(pose):
    a = Animal(dict(cloak="#1F1738", edge="#4A3A78", inner="#C9A8F0"), glow="#FFE2AA")
    a.hot, a.hotc = 0.75, "#ffffff"
    hero = pose == "hero"
    rng = np.random.default_rng(8)
    A = 33 if hero else 12
    parts = []

    def put(m, paint, **k):
        parts.append((m, paint, k))

    # Column: a spine down the back, a yoke of shoulders, a thin neck.
    b = Blob(0.16)
    b.chain([(0, -0.3, -0.40), (0, 1.3, -0.50), (0, 2.5, -0.42), (0, 3.0, -0.16)], [0.04, 0.15, 0.21, 0.28])
    b.ell((0, 3.04, -0.06), (0.80, 0.20, 0.42))
    b.cone((0, 3.1, 0.0), 0.17, (0, 3.62, 0.0), 0.09).cone((0, 3.62, 0.0), 0.09, (0, 4.0, 0.08), 0.07)
    b.bump = lambda p: 0.022 * np.cos(p[..., 1] * 19) * (p[..., 1] < 2.75)

    def column(P):
        out = P.full("cloak")
        y = P.rest[:, 1]
        return P.pick(out, (np.cos(y * 19) > 0.72) & (y < 2.75), "edge")
    put(b.mesh(0.05), column, name="column", group="column", gloss=0.3)

    # Cloak: two doors in front, two long wings behind, two short ones over the shoulders.
    def cloth(P):
        ns = np.round(P.tag)
        f = (P.u * ns) % 1
        rim = (np.abs(2 * P.u - 1) > 0.955) | (P.v > 0.93 - 0.05 * np.abs(2 * f - 1))
        rib = np.abs(f - 0.5) > 0.47
        fine = np.abs((f * 3) % 1 - 0.5) > 0.46
        out = np.where(P.back, a.i("inner"), a.i("cloak"))
        P.pick(out, ~P.back & (rim | (rib & (P.v > 0.10)) | (fine & (P.v > 0.55 + 0.25 * np.sin(P.u * 40)))), "edge")
        P.pick(out, P.back & (rib | rim | (P.v > 0.84 - 0.10 * np.abs(2 * f - 1))) & (P.v > 0.06), "edge")
        P.pick(out, P.back & (P.v < 0.10), "cloak")
        return out

    for s in (1, -1):
        sd = 3 if s > 0 else 11
        ys = [3.12, 2.85, 2.1, 1.2, 0.2, -0.75 if s > 0 else -0.45]
        closed = _wing([3.5] * 6, [31, 35, 37, 37, 32, 22], [0.40, 0.82, 0.96, 1.0, 0.90, 0.66], ys, s, 7, sd)
        if hero:      # the doors swing out on their outer edge and show their pale inside
            put(_wing([62, 66, 69, 70, 70, 69], [2, -1, -2, -2, -2, -1], [0.40, 0.84, 0.98, 1.0, 0.90, 0.70], ys, s, 7, sd, swing=[0.0, 0.75, 1.1, 1.15, 1.1, 0.95], flip=closed.flipped),
                cloth, name=f"door{s}", group=f"door{s}")
        else:
            put(closed, cloth, name=f"door{s}", group=f"door{s}")
        put(_wing([90, 82, 80, 82, 92, 108], [45, 50, 51, 49, 40, 26], [0.36, 0.76, 0.92, 0.98, 0.90, 0.68], [3.10, 2.8, 2.0, 1.0, -0.2, -1.55 if s > 0 else -1.15], s, 8, sd + 1, fray=0.30),
            cloth, name=f"back{s}", group=f"back{s}")
        k = 1.14 if hero else 1.0
        put(_wing([40, 42, 50, 58, 66, 76], [30, 40, 40, 34, 24, 10], [0.45, 1.02 * k, 1.26 * k, 1.22 * k, 1.20 * k, 1.12 * k], [3.1, 3.62 + 0.2 * (k > 1), 3.45 + 0.2 * (k > 1), 2.5, 1.3, 0.05 if s > 0 else 0.4], s, 6, sd + 2, fray=0.30, pleat=0.06, crest=0.5),
            cloth, name=f"cape{s}", group=f"cape{s}")

    # Head plate: smooth, no face, six slits in two rows.
    Hc = V(0, 4.12, 0.16)
    T = rot((1, 0, 0), 16 if hero else -2)
    wx = [0.02, 0.22, 0.35, 0.36, 0.26, 0.13, 0.02]
    plate = loft([Hc + T @ V(0, y, 0) for y in (0.98, 0.70, 0.36, 0.0, -0.40, -0.74, -1.02)], wx, [0.02, 0.07, 0.10, 0.105, 0.085, 0.05, 0.015], up=T @ V(0, 0, 1), n=34, m=26)
    put(plate, lambda P: P.pick(P.full("cloak"), np.abs(np.cos(2 * np.pi * P.u)) > 0.93, "edge"), name="plate", group="plate", gloss=1.4)
    for row, (y, L) in enumerate(((0.30, 0.36), (-0.20, 0.24))):
        for j, x in enumerate((-0.135, 0.0, 0.135)):
            LL = L * (1.0, 1.25, 0.9)[j] if row == 0 else L * (0.85, 1.0, 1.2)[j]
            z = 0.100 * math.sqrt(1 - (x / 0.33) ** 2) + 0.004
            q = [Hc + T @ V(x, y + LL / 2, z - 0.006), Hc + T @ V(x, y, z + 0.004), Hc + T @ V(x, y - LL / 2, z - 0.008)]
            put(loft(q, [0.005, 0.030, 0.005], [0.004, 0.014, 0.004], up=T @ V(0, 0, 1), n=12, m=10), "glow", name="slit", group=f"slit{row}{j}", line=False)

    # Broken arc of light over the head: five pieces, one out of line.
    Ac = Hc + V(0, 0.12, -0.30)
    for j, (d0, d1, off) in enumerate(((-86, -60, 0.0), (-51, -29, 0.03), (-20, 9, 0.0), (17, 41, 0.12), (52, 84, -0.02))):
        R = 1.32 + off
        q = [Ac + V(R * math.sin(math.radians(d)), R * math.cos(math.radians(d)), 0.05 * off * 10) for d in np.linspace(d0, d1, 7)]
        put(loft(q, [0.012, 0.062, 0.070, 0.072, 0.070, 0.062, 0.012], [0.008, 0.04, 0.042, 0.042, 0.042, 0.04, 0.008], up=(0, 0, 1), n=22, shape="ridge"), "glow", name="arc", group=f"arc{j}")

    # The star in the hollow, and the line of light when the cloak is closed.
    S = V(0, 1.85, 0.34)
    put(ball(S, 0.19, n=14), "glow", name="star", group="star")
    for d, L in (((0, 1, 0), 0.72), ((0, -1, 0), 1.05), ((1, 0, 0), 0.50), ((-1, 0, 0), 0.50), ((0, 0, 1), 0.34)):
        put(loft([S, S + V(*d) * L * 0.4, S + V(*d) * L], [0.085, 0.028, 0.001], n=8, m=8), "glow", name="star", group="star", line=False)
    if not hero:
        put(loft([V(0, 2.86, 0.98), V(0, 2.1, 1.22), V(0, 1.2, 1.28), V(0, 0.3, 1.10)], [0.006, 0.050, 0.040, 0.004], [0.02] * 4, up=(0, 0, 1), n=16, m=8), "glow", name="line", group="line", line=False)

    for m, paint, k in parts:
        m.v = _bend(m.v, A)
        m.n = m.normals() if not (k.get("name") in ("star", "slit", "line")) else m.n
        a.add(m, paint, **k)
    L = _bend(np.array([S + V(0, 0, 0.15), S + V(0, -0.8, 0.1), Hc + T @ V(0, 0, 0.35)]), A)
    a.lamp(L[0], 1.7, 1.15 if hero else 0.5)
    a.lamp(L[1], 1.3, 0.55 if hero else 0.2)
    a.lamp(L[2], 0.5, 0.35)
    if hero:
        dust(a, rng, 34, (-2.8, -1.4, -0.8), (2.8, 5.2, 2.8))
    return settle(a)
