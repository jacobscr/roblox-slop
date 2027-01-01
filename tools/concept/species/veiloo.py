from starsea_kit import *

INFO = dict(
    name="Veiloo", rarity="episch", kind="Schweber, Faltvorhang", dark=True,
    air=("#7d5a86", "#1f2440", "#070a14"),
    labels=dict(rod="Rückenstab", top="Bahnen, Lichtseite", fold="Faltenschatten", glow="Saum, Punkte (Signal)"),
    profile=["Ein Lichtvorhang aus fünf gefalteten Bahnen, dünn wie Papier, der an einem dunklen Rückenstab im Polarlicht hängt.",
             "Fast alles an ihm ist Haut, der Stab trägt Nerven und sieben Sinnespunkte, ein Vorn und Hinten kennt es nicht.",
             "Es lebt vom Licht und spricht in Formen: Es faltet sich zu einem Bild, hält es zwei Atemzüge und lässt es wieder fallen."],
    mark="Es faltet sich in den Umriss deiner Rakete: Spitze, Rumpf und Flossen, ganz aus Falten.",
    motion=[("Fünf Bahnen, je zwei Gelenke", "Hängen und wellen sich wie Stoff im Wasser, der Saum kommt später nach."),
            ("Rückenstab", "Biegt sich beim Falten zum Bogen, in Ruhe liegt er fast gerade."),
            ("Falten", "Legen sich eng oder weit, so entsteht die neue Form. Bei Scheu wird alles ein schmaler Streifen.")],
    fit=(0, 7.0), ship=True,
    sizes=[("Rückenstab", "rod"), ("Bahn Mitte", "panel2"), ("Bahn außen", "panel0"), ("Sinnespunkt", "dot"), ("Saum einer Bahn", (1.35, 0.3, 0.45)), ("Falte, Tiefe", (0.15, 3.8, 0.2))],
    catch=dict(cover="licht", text="Zwischen den Lichtbahnen hängt eine, die sich anders faltet. Ihr Saum leuchtet magenta.", pose="rest", yaw=18, pitch=2, size=1.1, sink=0.30, edge=0.34, gap=0.5, seed=8),
    hero=dict(yaw=16, pitch=-2, eye=22))


def _curve(pts):
    c = spline(np.array(pts, float), 120)
    T = np.linspace(0, 1, 120)
    return lambda t: np.stack([np.interp(t, T, c[:, i]) for i in range(3)], -1)


def _panel(top, bot, left, right, n, amp, wave, bow=0.10):
    """A sheet between four edges, folded in n real zigzag pleats that run from the rod to the hem."""
    def fn(u, v):
        c00, c10, c01, c11 = top(0 * u), top(0 * u + 1), bot(0 * u), bot(0 * u + 1)
        p = (1 - v)[:, None] * top(u) + v[:, None] * bot(u) + (1 - u)[:, None] * left(v) + u[:, None] * right(v)
        p = p - ((1 - u) * (1 - v))[:, None] * c00 - (u * (1 - v))[:, None] * c10 - ((1 - u) * v)[:, None] * c01 - (u * v)[:, None] * c11
        zig = 2 * np.abs((u * n) % 1 - 0.5) * 2 - 1
        p[:, 2] += amp * zig * (0.35 + 0.65 * smooth(0.0, 0.25, v)) + bow * (1 - np.abs(2 * v - 1)) + wave(p, v)
        return p
    m = skin(fn, 2 * n + 1, 30).flat()
    m.tag[:] = n
    return m


def build(pose):
    a = Animal(dict(rod="#1C4039", top="#3CB982", fold="#2C7F78"), glow="#BE52AC")
    a.hot, a.hotc = 0.45, "#FFD8F4"
    hero = pose == "hero"
    rng = np.random.default_rng(4)

    def cloth(P):
        n = np.round(P.tag)
        face = np.floor(P.u * 2 * n + 1e-6) % 2 == 0
        out = np.where(face, a.i("top"), a.i("fold"))
        P.pick(out, (P.v < 0.045) | (np.abs(P.v - 0.5) < 0.006), "rod")
        P.pick(out, (P.v > 0.84) & (P.v < 0.865), "fold")
        P.pick(out, (P.v > 0.74) & (P.v < 0.84) & ~face, "rod")
        return P.pick(out, P.v > 0.865, "glow")

    if hero:
        # The outline of a rocket: the rod bends to the nose, three panels close to the body, the outer two spread as fins.
        rod = _curve([(-0.84, 2.45, 0), (-0.80, 3.05, 0), (-0.50, 3.85, 0), (0, 4.55, 0), (0.50, 3.85, 0), (0.80, 3.05, 0), (0.84, 2.45, 0)])
        wave = lambda p, v: 0.0 * v
        seg = lambda i, j: (lambda t: rod((i + (j - i) * t) * 0.2 + 0 * t))
        line = lambda *pts: _curve(list(pts))
        r = lambda t: tuple(rod(np.array([t]))[0])
        g = 0.025
        panels = [
            (seg(0, 1), line((-1.98, 0.02, 0.1), (-1.45, 0.42, 0.1), (-0.93, 0.98, 0.1)), line(r(0.0), (-1.02, 1.75, 0.1), (-1.38, 0.85, 0.1), (-1.98, 0.02, 0.1)), line(r(0.2), (-0.93, 2.3, 0.1), (-0.93, 1.6, 0.1), (-0.93, 0.98, 0.1)), 5, 0.10),
            (seg(1, 2), line((-0.86, 0.78, 0), (-0.60, 0.62, 0), (-0.29 - g, 0.56, 0)), line(r(0.2), (-0.86, 2.3, 0), (-0.86, 1.5, 0), (-0.86, 0.78, 0)), line(r(0.4 - 0.004), (-0.29 - g, 2.6, 0), (-0.29 - g, 1.5, 0), (-0.29 - g, 0.56, 0)), 6, 0.085),
            (seg(2, 3), line((-0.29, 0.50, 0), (0, 0.36, 0), (0.29, 0.50, 0)), line(r(0.4), (-0.29, 2.6, 0), (-0.29, 1.5, 0), (-0.29, 0.50, 0)), line(r(0.6), (0.29, 2.6, 0), (0.29, 1.5, 0), (0.29, 0.50, 0)), 6, 0.085),
            (seg(3, 4), line((0.29 + g, 0.56, 0), (0.60, 0.62, 0), (0.86, 0.78, 0)), line(r(0.6 + 0.004), (0.29 + g, 2.6, 0), (0.29 + g, 1.5, 0), (0.29 + g, 0.56, 0)), line(r(0.8), (0.86, 2.3, 0), (0.86, 1.5, 0), (0.86, 0.78, 0)), 6, 0.085),
            (seg(4, 5), line((0.93, 0.98, 0.1), (1.45, 0.42, 0.1), (1.98, 0.02, 0.1)), line(r(0.8), (0.93, 2.3, 0.1), (0.93, 1.6, 0.1), (0.93, 0.98, 0.1)), line(r(1.0), (1.02, 1.75, 0.1), (1.38, 0.85, 0.1), (1.98, 0.02, 0.1)), 5, 0.10)]
    else:
        # Hanging curtain: five panels of different length, the floor line waves.
        zw = lambda x: 0.26 * np.sin(1.5 * x + 0.6)
        rod = _curve([(x, 2.72 + 0.14 * (1 - (x / 2.25) ** 2), 0.55 * zw(x)) for x in np.linspace(-2.25, 2.25, 9)])
        wave = lambda p, v: zw(p[:, 0] + 0.5 * v) * (0.55 + 0.75 * v) + 0.10 * np.sin(p[:, 0] * 4.0 + 1.0) * v ** 2 - 0.55 * zw(p[:, 0]) * (1 - v)
        seg = lambda i, j: (lambda t: rod((i + 0.03 + (j - i - 0.06) * t) * 0.2 + 0 * t))
        panels = []
        for i, (L, d) in enumerate(((1.95, 0.10), (2.40, -0.06), (2.68, 0.04), (2.28, 0.10), (1.72, -0.10))):
            t0, t1 = rod(np.array([(i + 0.03) * 0.2]))[0], rod(np.array([(i + 0.97) * 0.2]))[0]
            b0, b1 = t0 - V(-0.03 + d * 0.3, L + d, 0) * V(1, 1, 0), t1 - V(0.03 + d * 0.3, L - d, 0) * V(1, 1, 0)
            mid = lerp(b0, b1, 0.5) + V(0, -0.14, 0)
            q1, q3 = lerp(b0, b1, 0.25) + V(0, 0.03, 0), lerp(b0, b1, 0.75) + V(0, -0.02, 0)
            panels.append((seg(i, i + 1), _curve([b0, q1, mid, q3, b1]), _curve([t0, lerp(t0, b0, 0.5) + V(0.03, 0, 0), b0]), _curve([t1, lerp(t1, b1, 0.5) - V(0.03, 0, 0), b1]), 6, 0.11))

    for i, (top, bot, left, right, n, amp) in enumerate(panels):
        a.add(_panel(top, bot, left, right, n, amp, wave), cloth, name=f"panel{i}", group=f"panel{i}")

    # Rod: thin, dark, a knot where each panel hangs, seven sense points in a row.
    T = np.linspace(0, 1, 41)
    pts = rod(T)
    ends = [pts[0] + (pts[0] - pts[1]) * 1.6 + V(0, 0.05, 0), pts[-1] + (pts[-1] - pts[-2]) * 1.6 + V(0, 0.05, 0)]
    knots = lambda v, u: np.full(len(u), 1 + 0.42 * np.exp(-((((v * 1.09 - 0.045) * 5 + 0.5) % 1 - 0.5) / 0.055) ** 2))
    a.add(loft([ends[0]] + list(pts) + [ends[1]], [0.012] + [0.062] * 41 + [0.012], up=(0, 0, 1), n=130, m=12, mod=knots), "rod", name="rod", group="rod", gloss=0.8)
    for j in range(7):
        t = 0.5 + (j - 3) * (0.118 + 0.006 * (j % 2))
        p = rod(np.array([t]))[0]
        d = rod(np.array([t + 0.01]))[0] - p
        nrm = unit(np.cross(V(0, 0, 1), d))
        nrm = nrm if nrm[1] > 0 else -nrm
        for z in (1, -1):            # it has no front and no back
            a.add(ball(p + nrm * 0.02 + V(0, 0, z * 0.05), 0.036, n=10), "glow", name="dot", group=f"dot{j}{z}", line=False)
    if hero:
        for x in (-1.4, 0, 1.4):
            a.lamp(V(x, 0.45, 0.5), 0.9, 0.55)
        dust(a, rng, 26, (-2.3, -0.4, -0.6), (2.3, 4.8, 1.2))
    return settle(a)
