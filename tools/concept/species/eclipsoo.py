from starsea_kit import *

INFO = dict(
    name="Eclipsoo", rarity="legendär", kind="Schwimmer, Schattenrochen", dark=True,
    air=("#8a6a58", "#2b2440", "#080a14"),
    labels=dict(back="Rücken", mark="Rückenzeichnung", belly="Unterseite", glow="Randkorona (Signal)"),
    profile=["Ein riesiger schwarzer Rochen, der mit gewölbten Flügeln durch das All gleitet und dabei kaum schlägt.",
             "Sein Rücken schluckt das Licht, am Rand sitzen Zellen, die Sonnenlicht wieder abgeben, und am Ende des Peitschenschwanzes hängt eine kleine Laterne.",
             "Er schiebt sich vor die Sonne, bis es dunkel wird, kippt dann zur Seite und gibt das Licht zurück."],
    mark="Der ganze Rand des schwarzen Körpers brennt als Korona, wie die Sonne hinter dem Mond.",
    motion=[("Flügel: innen und außen", "Langsame Welle von vorn nach hinten, die Spitzen kommen später nach. Bei Scheu klappen sie zur Scheibe."),
            ("Zwei Kopflappen", "In Ruhe eingerollt, bei Neugier rollen sie sich nach vorn aus."),
            ("Peitschenschwanz mit Laterne", "Steht im Bogen über dem Rücken und schwingt langsam nach, die Laterne pendelt.")],
    fit=(0, 13.0), ship=True,
    sizes=[("Körper mit Flügeln", "wings"), ("Kopflappen", "lobe1"), ("Auge", "eye1"), ("Schwanz", "tail"), ("Laterne", "lantern"), ("Koronazunge, groß", (0.25, 0.3, 1.1))],
    catch=dict(cover="eis", text="Hinter dem Kometeneis wird es dunkel. Dann steht ein brennender Bogen über der Kante, und zwei Bernsteinaugen sehen herab.", yaw=14, pitch=4, size=1.0, sink=0.12, edge=0.34, gap=0.4, seed=4),
    hero=dict(yaw=24, pitch=34, eye=40))

W = 3.2            # half span


def _le(a):
    return 1.25 - 1.75 * a ** 1.5 + 0.50 * np.exp(-(a / 0.17) ** 2)


def _te(a):
    return -1.70 + 1.20 * a ** 1.8 - 0.35 * np.exp(-(a / 0.10) ** 2)


def _surf(s, c, top, arch=((2.0, 1.2), (2.0, 1.2)), wave=0.0):
    """Point of the body: s = -1..1 across the span, c = 0 trailing edge .. 1 leading edge, top = 1 back, -1 belly (may be fractions)."""
    s, c, top = np.asarray(s, float), np.asarray(c, float), np.asarray(top, float)
    a = np.abs(s)
    H = np.where(s > 0, lerp(arch[0][1], arch[0][0], c), lerp(arch[1][1], arch[1][0], c))       # the leading edge hangs lower than the trailing edge
    mid = np.where(s > 0, arch[0][0] + arch[0][1], arch[1][0] + arch[1][1]) / 2
    H = mid + (H - mid) * (1 - a ** 5)                          # both edges meet in one point at the tip
    y = 0.45 * np.sin(np.pi * a) * (1 - a) - H * a ** 1.8
    y = y + 0.16 * np.sin(a * 8.0 + wave) * (1 - c) ** 2 * smooth(0.15, 0.6, a)            # the trailing edge ripples
    T = 0.56 * np.exp(-(a / 0.21) ** 2) + 0.13 * np.clip(1 - a, 0, 1) ** 0.8 + 0.012
    g = np.sin(np.pi * np.clip(c, 0, 1) ** 0.80) ** 0.6
    fold = 1 + 0.32 * np.cos(np.arctan2(s * W, _le(a) * 0 + (c - 0.55) * 3.0 + 1.2) * 26) * smooth(0.22, 0.5, a) * (top > 0)
    y = y + T * g * np.where(top > 0, 1.0, 0.45) * top * fold
    z = lerp(_te(a), _le(a), c)
    return np.stack([s * W, y, z], -1)


def build(pose):
    a = Animal(dict(back="#1E1A1C", mark="#4C3A63", belly="#C9B394"), glow="#FFAE4A")
    a.hot, a.hotc = 0.55, "#FFF0C0"
    hero = pose == "hero"
    rng = np.random.default_rng(12)
    arch = ((1.5, 0.9), (0.5, -0.5)) if hero else ((2.0, 1.2), (2.0, 1.2))
    wave = 1.2 if hero else 0.0

    # Body and wings in one piece.
    def fn(u, v):
        ang = 2 * np.pi * u
        return _surf(2 * v - 1, 0.5 + 0.5 * np.cos(ang), np.sin(ang), arch, wave)
    body = skin(fn, 56, 150, closed=True)

    def hide(P):
        s = 2 * P.v - 1
        aa = np.abs(s)
        c = 0.5 + 0.5 * np.cos(2 * np.pi * P.u)
        top = np.sin(2 * np.pi * P.u) > 0
        x, z = s * W, lerp(_te(aa), _le(aa), c)
        chord = _le(aa) - _te(aa)
        edge = np.minimum(c, 1 - c) * chord + 0.5 * np.clip(0.10 - (1 - aa) * W * 0.25, 0, 1)
        n = noise(np.stack([x * 2.6, z * 2.6, top * 3.0], -1))
        head = (aa < 0.125) & (c > 0.5)
        out = np.where(top, a.i("back"), a.i("belly"))
        # Back: rays like fin bones, a broken ring on each wing, a line round the hump.
        ang = np.arctan2(x, z + 0.9)
        r = np.hypot(x, z + 0.3)
        ray = (np.abs((ang * 6.2) % 1 - 0.5) > 0.465 - 0.012 * (r > 2.0)) & (r > 0.95) & (aa > 0.2)
        hump = np.abs(np.hypot(x / 0.74, (z + 0.12) / 1.62) - 1) < 0.035
        ring = np.hypot(np.abs(x) - 1.55, z + 0.28)
        ecl = (np.abs(ring - 0.50) < 0.055) & (np.arctan2(z + 0.28, np.abs(x) - 1.55) % 6.283 > 0.9)
        moon = (np.hypot(np.abs(x) - 1.66, z + 0.20) < 0.27) & (ring < 0.40)
        spine = (np.abs(x) < 0.03 + 0.05 * (np.abs((z * 2.4) % 1 - 0.5) < 0.16)) & (z < 1.2)
        P.pick(out, top & (ray | hump | ecl | moon | spine), "mark")
        P.pick(out, top & (edge < 0.34 + 0.16 * n) & ~head, "mark")
        # Belly: dark margin, gill slits, mouth.
        P.pick(out, ~top & (edge < 0.40 + 0.25 * n) & ~head, "mark")
        P.pick(out, ~top & (edge < 0.24 + 0.14 * n) & ~head, "back")
        for j in range(5):
            zj = 0.95 - 0.21 * j
            P.pick(out, ~top & (np.abs(z - zj + 0.45 * (np.abs(x) - 0.2)) < 0.022) & (np.abs(x) > 0.17) & (np.abs(x) < 0.50 - 0.03 * j), "ink")
        P.pick(out, (edge < 0.105 + 0.075 * n) & ~head, "glow")
        P.pick(out, (aa < 0.085) & (c > 0.985), "ink")
        return out
    a.add(body, hide, name="wings", group="wings", gloss=0.5)

    # Corona: a skirt of light that leaves the rim in streamers and trails behind.
    k = 1.0 if hero else 0.75

    peaks = [(rng.random(), rng.uniform(0.18, 0.55) + 0.75 * rng.random() ** 3, rng.uniform(0.004, 0.011)) for _ in range(85)]

    def corona(u, v):
        back = u < 0.62                                   # trailing edge first, then the leading edge back to the start
        s = np.where(back, lerp(-1, 1, u / 0.62), lerp(1, -1, (u - 0.62) / 0.38))
        c = np.where(back, 0.0, 1.0)
        p = _surf(s, c, 0, arch, wave)
        q = _surf(s, np.where(back, 0.10, 0.90), 0, arch, wave)
        out = unit(p - q)
        aa = np.abs(s)
        d = unit(out * np.where(back, 0.7, 0.35)[:, None] + np.stack([np.sign(s) * (0.10 + 0.9 * aa ** 3), 0.12 + 0 * s, -1.0 + 0 * s], -1))
        L = 0.06 + 0.05 * np.sin(u * 300)
        for uc, hh, ww in peaks:                           # pointed streamers of very different length
            L = np.maximum(L, hh * np.clip(1 - np.abs(u - uc) / ww, 0, 1) ** 1.7)
        L = L * k * np.where(back, 1.0, 0.30) * np.where(~back & (aa < 0.2), 0.0, 1.0)
        lift = np.stack([0 * s, 0.22 * np.sin(u * 90) + 0.10, 0 * s], -1)
        side = np.stack([np.sign(s) * np.sin(u * 61.0) * 0.16, 0 * s, 0 * s], -1)
        return p - d * 0.03 + (d * v[:, None] + (lift + side) * (v ** 2)[:, None]) * L[:, None]
    a.add(skin(corona, 1100, 5), "glow", name="corona", group="corona", line=False)

    # Head lobes: rolled up at rest, rolled out when curious.
    for s in (1, -1):
        B = V(s * 0.33, -0.02, 1.36)
        if hero:
            pts = [B, B + V(s * 0.10, -0.16, 0.40), B + V(s * 0.16, -0.36, 0.70), B + V(s * 0.12, -0.50, 0.98), B + V(s * 0.02, -0.40, 1.16), B + V(-s * 0.04, -0.22, 1.10)]
            rx = [0.26, 0.26, 0.23, 0.18, 0.12, 0.05]
        else:
            pts = [B, B + V(s * 0.06, -0.26, 0.36), B + V(s * 0.09, -0.62, 0.50), B + V(s * 0.09, -0.90, 0.30), B + V(s * 0.08, -0.84, 0.04), B + V(s * 0.07, -0.62, 0.04), B + V(s * 0.07, -0.60, 0.22)]
            rx = [0.26, 0.26, 0.24, 0.21, 0.17, 0.12, 0.05]
        m = loft(pts, rx, [0.12] + [0.065] * (len(rx) - 2) + [0.03], up=(0, 0.3, -1), n=40, m=18)

        def lobe(P, s=s):
            inside = np.sin(2 * np.pi * P.u) * s < -0.80
            out = np.where(inside, a.i("belly"), a.i("back"))
            P.pick(out, ~inside & (np.abs((P.v * 9) % 1 - 0.5) > 0.42), "mark")
            return P.pick(out, (np.abs(np.cos(2 * np.pi * P.u)) > 0.90) & (P.v > 0.12), "glow")
        a.add(m, lobe, name=f"lobe{s}", group=f"lobe{s}", gloss=0.4)
        # Amber eyes far out, on the side of the lobe base.
        E = V(s * 0.60, 0.05, 1.20)
        R = look((s * 0.62, 0.30, 0.72))
        sock = Blob(0.06).ell(E - V(s * 0.06, 0.0, 0.03), (0.17, 0.13, 0.22))
        a.add(sock.mesh(0.03), "back", group=f"sock{s}")
        a.add(ball(E + V(s * 0.03, 0.02, 0.04), 0.12, R, n=18), eye_slit("glow", wide=0.17, high=0.66), name=f"eye{s}", group=f"eye{s}", gloss=0)

    # Whip tail, carried in a bow over the back, with the lantern at its end.
    sw = 0.8 if hero else 0.0
    tp = [V(0, 0.08, -1.95), V(0.1 * sw, 0.16, -2.9), V(0.5 * sw, 0.75, -3.75), V(1.0 * sw, 1.75, -3.95), V(1.2 * sw, 2.55, -3.40), V(1.0 * sw, 2.85, -2.75)]
    a.add(loft(tp, [0.15, 0.10, 0.075, 0.055, 0.04, 0.03], up=(1, 0, 0), n=60, m=12, mod=rings(26, 0.16)), lambda P: P.pick(P.full("back"), (P.v * 26) % 1 > 0.82, "mark"), name="tail", group="tail", gloss=0.4)
    tip, d = tp[-1], unit(tp[-1] - tp[-2])
    Lc = tip + d * 0.10 + V(0, -0.30, 0.02)
    a.add(loft([tip, tip + d * 0.10 + V(0, -0.08, 0), Lc + V(0, 0.16, 0)], [0.028, 0.022, 0.02], n=8, m=8), "back", name="lantern", group="stalk")
    a.add(loft([Lc + V(0, 0.19, 0), Lc + V(0, 0.08, 0), Lc + V(0, -0.10, 0), Lc + V(0, -0.24, 0)], [0.03, 0.13, 0.15, 0.01], n=16, m=14), "glow", name="lantern", group="lantern")
    cap = loft([Lc + V(0, 0.22, 0), Lc + V(0, 0.15, 0), Lc + V(0, 0.07, 0)], [0.04, 0.10, 0.145], n=8, m=14)
    a.add(cap, "back", name="lantern", group="cap")
    a.lamp(Lc, 1.3, 0.8)
    for s_ in (-0.8, -0.45, 0.45, 0.8):
        a.lamp(_surf(s_, 0.0, 0, arch, wave) + V(0, 0.2, -0.2), 0.9, 0.4)

    if hero:
        dust(a, rng, 40, (-4.0, -1.2, -4.2), (4.0, 3.4, 2.6))
        turn(a, rot((1, 0, 0), 12) @ rot((0, 0, 1), -10))
    return settle(a)
