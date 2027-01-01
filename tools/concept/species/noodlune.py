from starsea_kit import *

INFO = dict(
    name="Noodlune", rarity="ungewöhnlich", kind="Schwimmer, Bandfisch", dark=True,
    air=("#8a6f86", "#3a2f55", "#0d0e22"),
    labels=dict(body="Körper", pale="Unterseite, Auge", band="Querbänder", fin="Flosse und Kamm"),
    profile=["Ein Riemenfisch: ein sehr langes, flaches Band, das in weiten Schlaufen durch den Raum zieht.",
             "Über den ganzen Rücken läuft eine gewellte Flosse, auf dem Kopf stehen fünf lange Flossenstrahlen als Kamm, darunter hängen zwei Tastfäden.",
             "Die Welle läuft von vorn nach hinten durch. Der Kopf begrüßt dich, und das Schwanzende kommt eine halbe Minute später an."],
    motion=[("Band aus acht Gliedern", "Eine Welle läuft von vorn nach hinten, bei Scheu rollt es sich zur flachen Scheibe."),
            ("Kamm aus fünf Strahlen", "Liegt im Zug an, stellt sich bei Neugier einzeln auf."),
            ("Zwei Tastfäden", "Tasten vor dem Kopf, schleppen sonst nach.")],
    fit=(2, 9.0), ship=True,
    sizes=[("Kopf", "head"), ("Kamm", "comb"), ("Band, ein Glied", (0.28, 0.64, 1.9)), ("Rückenflosse, Höhe", (0.18, 0.33, 1.9)),
           ("Tastfaden", "feel1"), ("Auge", "eye1")],
    catch=dict(cover="glimmer", text="Aus dem Staub schiebt sich ein Kopf mit rotem Kamm. Der Rest des Bandes steckt noch in der Wolke.",
               yaw=38, pitch=5, size=1.15, sink=0.30, edge=0.30, gap=0.6, seed=6),
    hero=dict(yaw=52, pitch=10, eye=24))


def build(pose):
    a = Animal(dict(body="#2B7065", pale="#C7D2B2", band="#1A443F", fin="#C0526A"))
    hero = pose == "hero"
    rng = np.random.default_rng(9)
    H = V(0, 2.25, 3.55)                                   # neck joint, the head looks along +z

    # The band: a wide corkscrew, so that it reads as loops from every side.
    turns, long_, ax, ay, ph = (1.30, 7.4, 1.10, 0.62, 0.5) if hero else (1.30, 7.9, 1.55, 1.05, 0.0)
    pts = []
    for s in np.linspace(0, 1, 40):
        f = 2 * math.pi * turns * s + ph
        grow = smooth(0.0, 0.10, s)
        k = 1 - 0.45 * s
        x = ax * k * math.sin(f) * grow - (ax * math.sin(ph) * 0 if not hero else 0)
        y = 1.0 + ay * k * math.cos(f) * grow + (H[1] - 1.0) * (1 - smooth(0.0, 0.16, s))
        pts.append(V(x, y, H[2] - 0.05 - long_ * s))
    NB = 260
    high = [0.36, 0.33, 0.31, 0.30, 0.29, 0.27, 0.24, 0.20, 0.14, 0.08, 0.03]
    thick = [0.125, 0.135, 0.125, 0.115, 0.105, 0.095, 0.08, 0.065, 0.05, 0.035, 0.015]

    c = spline(pts, NB)
    rh, rt = spline(high, NB)[:, 0], spline(thick, NB)[:, 0]
    tan = unit(np.gradient(c, axis=0))
    top = unit(V(0, 1, 0) - tan[:, 1:2] * tan)                     # the back always points up, the band never rolls over
    side = np.cross(tan, top)
    at = lambda arr, u: np.stack([np.interp(u * (NB - 1), np.arange(NB), arr[:, m]) for m in range(arr.shape[1])], -1) if arr.ndim > 1 else np.interp(u * (NB - 1), np.arange(NB), arr)

    def tube(u, v):
        f = 2 * np.pi * (v - 0.25)                                 # seam along the belly
        return at(c, u) + at(side, u) * (np.cos(f) * at(rt, u))[:, None] + at(top, u) * (np.sin(f) * at(rh, u))[:, None]

    def scales(P):
        up = np.sin(2 * np.pi * (P.v - 0.25))
        n = noise(np.stack([P.u * 60, up * 1.5, np.zeros(len(up))], -1), 1.0, 3) - 0.5
        out = P.full("body")
        seg = (P.u * 44 + 0.35 * n - 0.10 * up) % 1
        wide = 0.34 + 0.14 * np.sin(P.u * 97)                                    # bands of different width
        P.pick(out, (seg < wide) & (up > -0.30 + 1.1 * np.abs(seg / wide - 0.5)), "band")
        P.pick(out, up < -0.52 + 0.08 * n, "pale")
        return P.pick(out, (np.abs(up - 0.02) < 0.03) & ((P.u * 130) % 1 < 0.55), "pale")    # dotted side line
    a.add(skin(tube, NB, 25), scales, name="band", group="band", gloss=1.0, rough=0.04)

    # Dorsal fin: one wavy hem over the whole length, one bite out of it.
    def hem(u, v):
        w = 0.012 + 0.955 * u
        tall = (0.30 + 0.06 * np.sin(w * 75)) * (1 - 0.72 * w ** 2.2) * smooth(0.0, 0.03, u) * (1 - 0.78 * np.exp(-((w - 0.335) / 0.011) ** 2))
        wave = 0.085 * np.sin(w * 2 * np.pi * 34 + (2.0 if hero else 0)) * v
        return at(c, w) + at(top, w) * (at(rh, w) * 0.93 + tall * v)[:, None] + at(side, w) * wave[:, None]

    def rays(P):
        out = P.full("fin")
        P.pick(out, (np.abs((P.u * 150) % 1 - 0.5) < 0.13) & (P.v > 0.10), "band")
        return P.pick(out, P.v < 0.10, "band")
    a.add(skin(hem, 620, 6), rays, name="fin", group="fin")

    # Head: deep and narrow, steep forehead, the lower jaw reaches forward.
    h = lambda x, y, z: H + V(x, y, z)
    b = Blob(0.09)
    b.ell(h(0, 0.00, 0.20), (0.135, 0.40, 0.42))
    b.ell(h(0, 0.14, 0.46), (0.125, 0.27, 0.24), k=0.07)
    b.cone(h(0, -0.16, 0.40), 0.125, h(0, -0.25, 0.80), 0.060, k=0.06)
    b.cone(h(0, -0.02, 0.50), 0.115, h(0, -0.10, 0.74), 0.060, k=0.06)
    b.ell(h(0.105, 0.09, 0.46), (0.06, 0.13, 0.13), k=0.05, both=True)            # eye sockets

    def face(P):
        x, y, z = (P.rest - H).T
        out = P.full("body")
        P.pick(out, y < -0.17 - 0.10 * (z - 0.3), "pale")
        P.pick(out, (np.abs(np.hypot(z - 0.27, (y - 0.02) * 0.8) - 0.27) < 0.014) & (z < 0.10), "band")   # gill cover
        P.pick(out, (np.abs(y + 0.175 - 0.42 * (z - 0.55)) < 0.010) & (z > 0.52), "ink")                   # mouth, slanting up
        P.pick(out, (z > 0.44) & (y > 0.12 + 1.5 * (0.70 - z)) & (np.abs(x) < 0.09), "band")               # dark forehead
        return out
    a.add(b.mesh(0.018), face, name="head", group="head", gloss=1.0, rough=0.04)
    for s in (-1, 1):
        e = h(s * 0.118, 0.095, 0.47)
        R = look((s * 1.0, 0.05, 0.22))
        a.add(ball(e, 0.105, R, n=18), eye_ring("pale", 0.50, 0.30), name=f"eye{s}", group=f"eye{s}")

    # Comb: five long fin rays on the crown, webbed at the base, one broken short.
    spec = [(0.50, 1.15, -0.34, 4), (0.40, 1.30, -0.14, -10), (0.28, 1.12, 0.05, -24), (0.15, 0.50, 0.22, -38), (0.02, 0.80, 0.38, -50)]
    curves = []
    for i, (z0, L, lean, deg) in enumerate(spec):
        if hero:
            deg, lean = deg + 14 - 5 * i, lean * 1.25
        d = unit(V(lean * 1.5, math.cos(math.radians(deg)), math.sin(math.radians(deg))))
        p0 = h(0, 0.36 + 0.03 * math.sin(i * 2.0), z0)
        ray = [p0, p0 + d * L * 0.35 + V(0, 0, -0.02 * L), p0 + d * L * 0.70 + V(lean * 0.08, 0, -0.10 * L), p0 + d * L + V(lean * 0.22, -0.04 * L, -0.26 * L)]
        curves.append(ray)
        stub = i == 3
        a.add(loft(ray, [0.034, 0.028, 0.022, 0.016], n=36, m=8), "fin" if not stub else (lambda P: P.pick(P.full("fin"), P.v > 0.93, "pale")), name="comb", group=f"ray{i}")
        if not stub:                                                   # small flag at the tip
            t0, t1 = along(ray, 0.80)[0], along(ray, 1.0)[0]
            e = t1 + unit(t1 - t0) * 0.16
            a.add(loft([t0, lerp(t0, t1, 0.6), t1, e], [0.02, 0.085, 0.07, 0.0], [0.012, 0.014, 0.012, 0.0], up=(1, 0, 0), n=16, m=10),
                  lambda P: P.pick(P.full("fin"), np.abs(np.cos(2 * np.pi * P.u)) > 0.86, "band"), name="comb", group=f"flag{i}")
    for i in range(4):
        A, B = spline(curves[i], 60), spline(curves[i + 1], 60)

        def web(u, v, A=A, B=B):
            k = np.clip(u * 0.42 * (1 - 0.55 * np.sin(np.pi * v)), 0, 1) * 59
            pa = np.stack([np.interp(k, np.arange(60), A[:, m]) for m in range(3)], -1)
            pb = np.stack([np.interp(k, np.arange(60), B[:, m]) for m in range(3)], -1)
            return lerp(pa, pb, v[:, None])
        a.add(skin(web, 14, 10), lambda P: P.pick(P.full("fin"), P.u > 0.86, "band"), name="comb", group=f"web{i}")

    # Two feeler threads from under the throat, each with a small paddle.
    for s in (-1, 1):
        sw = (0.30 if s > 0 else -0.12) if hero else 0.0
        p = [h(s * 0.07, -0.36, 0.14), h(s * 0.20, -0.72, 0.30 + sw), h(s * 0.34, -1.15, 0.22 + 1.6 * sw), h(s * 0.40, -1.52, -0.02 + 2.0 * sw), h(s * 0.38, -1.80, -0.34 + 1.8 * sw)]
        a.add(loft(p, [0.030, 0.024, 0.020, 0.018, 0.018], n=50, m=8), "fin", name=f"feel{s}", group=f"feel{s}")
        t0 = V(*p[-1])
        d = unit(V(*p[-1]) - V(*p[-2]))
        a.add(loft([t0 - d * 0.03, t0 + d * 0.13, t0 + d * 0.27], [0.02, 0.085, 0.0], [0.014, 0.016, 0.0], up=(1, 0, 0), n=14, m=10), "pale", name=f"feel{s}", group=f"pad{s}")

    if hero:
        turn(a, rot((0, 1, 0), -10) @ rot((1, 0, 0), -6), about=H)
    return settle(a)
