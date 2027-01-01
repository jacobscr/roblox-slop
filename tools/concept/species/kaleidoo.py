from ink import *
from cold import *

INFO = dict(
    name="Kaleidoo", rarity="legendär", kind="Flieger, Falter mit sechs Flügeln", dark=True, float=0.7,
    air=("#4a4690", "#211f4c", "#0b0b1c"), night=0.15,
    labels=dict(chest="Brust, Rückseite", a="Schuppen, Seite A", b="Schuppen, Seite B", pale="Schuppenkanten", glow="Flügelsaum (Signal)"),
    profile=["Ein riesiger Nachtfalter mit pelziger Brust, eingerolltem Rüssel und sechs Flügeln, die sich überlappen wie eine Rosette.",
             "Jeder Flügel trägt Reihen sechseckiger Schuppen, die einzeln umklappen und eine zweite Farbe zeigen.",
             "Schlägt er auf, läuft eine Welle aus Farben über die Höhlenwände, und nach einer Weile trägt das Muster die Farben, die du trägst."],
    mark="Sechs Flügel voller Sechseckschuppen, und über alle läuft eine Welle, in der jede Schuppe einzeln von Violett nach Türkis umklappt.",
    motion=[("Sechs Flügel: oben, Mitte, unten", "Schlagen langsam und versetzt, bei Neugier gehen alle sechs auf."),
            ("Schuppenfelder", "Klappen reihenweise um, die Welle wandert von der Brust zum Saum."),
            ("Fühler und Rüssel", "Fühler fächern zu dir, der Rüssel rollt sich aus und tastet.")],
    fit=(1, 3.5), sizes=[("Körper mit Kopf", "body"), ("Flügel, oben", "w0"), ("Flügel, Mitte", "w1"), ("Flügel, unten", "w2"), ("Fühler", "feel1"), ("Rüssel", "tongue")],
    catch=dict(cover="kristall", text="Eine Schieferplatte an der Wand klappt auf. Dahinter dreht sich ein Muster aus Licht, und die ganze Höhle bekommt Farben.", yaw=14, pitch=2, size=0.77, sink=0.26, edge=0.38, gap=0.4, seed=14),
    hero=dict(yaw=20, pitch=2, eye=12), headroom=330, floor=200)


def hexcell(x, y, s):
    """Hexagon grid: centre of the cell each point is in, and how close it is to the cell's edge (0 middle, 1 edge)."""
    q, r = (math.sqrt(3) / 3 * x - y / 3) / s, (2 / 3 * y) / s
    a, c = q, r
    b_ = -a - c
    ra, rb, rc = np.round(a), np.round(b_), np.round(c)
    da, db, dc = abs(ra - a), abs(rb - b_), abs(rc - c)
    f1 = (da > db) & (da > dc)
    ra = np.where(f1, -rb - rc, ra)
    rc = np.where(~f1 & ~(db > dc), -ra - rb, rc)
    cx, cy = s * math.sqrt(3) * (ra + rc / 2), s * 1.5 * rc
    dx, dy = np.abs(x - cx), np.abs(y - cy)
    e = np.maximum(dx, dx * 0.5 + dy * math.sqrt(3) / 2) / (s * math.sqrt(3) / 2)
    return cx, cy, e


def build(pose):
    a = Animal(dict(chest="#38242E", a="#3F3591", b="#2AA9BB", pale="#9CC6DC"), glow="#EDAE55")
    a.hot, a.hotc = 0.45, "#FFE6B0"
    hero = pose == "hero"
    rng = np.random.default_rng(8)
    C = V(0, 1.72, 0.0)
    # Body: furry chest, ringed abdomen hanging back, small head.
    b = Blob(0.09)
    b.ell(C + V(0, 0.02, 0), (0.33, 0.38, 0.33))
    b.chain([C + V(0, -0.25, -0.05), C + V(0, -0.62, -0.18), C + V(0, -1.02, -0.36), C + V(0, -1.34, -0.44)], [0.24, 0.265, 0.19, 0.06])
    H = C + V(0, 0.46, 0.26)
    b.ell(H, (0.195, 0.175, 0.17), k=0.06)
    b.bump = lambda p: 0.018 * np.abs(np.sin((p[..., 1] - C[1] + 0.34) * 19)) * (p[..., 1] < C[1] - 0.34)

    def coat(P):
        y = P.p[:, 1] - C[1]
        out = P.full("chest")
        P.pick(out, (np.abs(np.sin((y + 0.34) * 19)) < 0.26) & (y < -0.36), "glow" if False else "a")
        return P.pick(out, (np.abs(P.p[:, 0]) < 0.05) & (y < -0.40) & (np.abs(np.sin((y + 0.34) * 19)) > 0.80) & (P.p[:, 2] > -0.3), "glow")
    body = b.mesh(0.024)
    a.add(body, coat, name="body", rough=0.10, grain=(10, 5, 10))
    p, nn = spread(body, 300, lambda c: (c[:, 1] > C[1] - 0.34) & (np.linalg.norm(c - H, axis=1) > 0.17), seed=2)
    a.add(tufts(p, nn, lambda q, m: V(q[0] * 1.2, -0.8, 0.10), 0.26, 0.050, lift=0.45, seed=2), lambda P: P.pick(P.full("chest"), P.v > 0.80, "glow") if False else P.pick(P.full("chest"), P.v > 0.86, "a"), rough=0.06)

    # Faceted half-globe eyes.
    for s in (-1, 1):
        def eye(P):
            f1, f2, k = cells(P.rest, 6.5, 2)
            out = P.full("b")
            P.pick(out, k > 0.55, "a")
            P.pick(out, k > 0.88, "pale")
            return P.pick(out, (f2 - f1 < 0.10) | (P.rest[:, 2] < 0.1), "ink")
        a.add(ball(H + V(s * 0.135, 0.02, 0.085), (0.105, 0.125, 0.105), look((s * 0.62, 0.05, 0.8)), n=36), eye, gloss=1.5)
        # Fern feelers.
        up = 0.10 if hero else 0
        q = [H + V(s * 0.07, 0.14, 0.05), H + V(s * 0.16, 0.55, 0.14), H + V(s * 0.40, 1.02 + up, 0.18), H + V(s * 0.78, 1.34 + up, 0.20)]
        a.add(loft(q, [0.030, 0.028, 0.022, 0.010], n=30, m=8), "chest", name=f"feel{s}", group=f"fe{s}")
        cc = spline(q, 26)
        for i in range(5, 26):
            d = unit(cc[i] - cc[i - 1])
            g = unit(np.cross(d, V(0, 0, 1)))
            L = 0.24 * math.sin(math.pi * (0.10 + 0.84 * (i - 4) / 22))
            for t in (-1, 1):
                e = cc[i] + unit(g * t + d * 0.8) * L
                a.add(loft([cc[i], lerp(cc[i], e, 0.5) + V(0, 0, 0.02), e], [0.015, 0.022, 0.004], [0.010, 0.012, 0.003], up=(0, 0, 1), n=6, shape="blade", tip=False), lambda P: P.pick(P.full("chest"), P.v > 0.55, "pale"), name=f"feel{s}", group=f"fe{s}{i % 2}{t}", line=i % 2 == 0)
    # Rolled tongue.
    q = []
    for i in range(30):
        t = i / 29
        an = 2 * math.pi * 1.9 * t
        r = lerp(0.145, 0.03, t)
        q.append(H + V(0, -0.27, 0.24) + V(0.02 * t, math.cos(an) * r, math.sin(an) * r))
    q = [H + V(0, -0.11, 0.14)] + q[1:]
    a.add(loft(q, [0.032, 0.028, 0.012], n=90, m=10), lambda P: P.pick(P.full("chest"), (P.v * 26 % 1) < 0.3, "glow"), name="tongue", gloss=0.8)

    # Six wings. Upper pair in front, each one a little behind the last, like cards held in a hand.
    wave = 0.56 if hero else 0.46
    spec = ((37, 2.42, 0.62, 0.02, 0.10), (1, 2.36, 0.52, -0.09, 0.02), (-41, 2.00, 0.50, -0.20, -0.10))
    for k, (deg, L, w, z, tw) in enumerate(spec):
        g = math.radians(deg + (4 if hero else 0) * (1 - k))
        back = 0.20 + (0.06 if hero else 0)
        d = unit(V(math.cos(g), math.sin(g), -back))
        e = unit(V(-math.sin(g), math.cos(g), tw))
        e = unit(e - d * (e @ d))
        nrm = np.cross(d, e)
        r0 = C + V(0.16, 0.10 * (1 - k), z)

        def shape(v, k=k, w=w):
            half = w * np.sin(np.pi * np.clip(0.05 + 0.74 * v ** 1.15, 0, 1)) ** 0.9 * (0.42 + 0.80 * v)
            return half * (1 + 0.045 * np.abs(np.sin(v * 15 + k)))

        def wing(u, v, d=d, e=e, nrm=nrm, r0=r0, L=L, k=k):
            x = u * 2 - 1
            end = L * (1 - 0.24 * np.abs(x - (0.35, 0.1, -0.3)[k]) ** 1.5 + 0.025 * np.cos(x * 12))
            return r0 + d * (v * end)[:, None] + e * (x * shape(v) + 0.10 * v ** 2 * (1 - k))[:, None] + nrm * (0.13 * np.sin(np.pi * v * 0.9) * (1 - x * x) - 0.22 * v ** 2 * 0.5 + 0.03 * np.sin(x * 8 + v * 5) * v)[:, None]

        def scales(P, L=L, k=k):
            x, v = P.u * 2 - 1, P.v
            X, Y = x * shape(v), v * L
            cx, cy, ed = hexcell(X, Y, 0.098)
            # Kaleidoscope: rings and rays that mirror across the wing's middle line.
            r = np.hypot(np.abs(cx) * 1.25, cy - L * 0.66)
            n = np.round(r / 0.150)
            turned = cy / L > wave - 0.05 + 0.35 * np.abs(cx)
            turned = np.where((n == 1) | (n == 2), n == 1, turned)
            out = P.full("a")
            P.pick(out, turned, "b")
            P.pick(out, (n == 0) | (np.abs(cy / L - wave + 0.05 - 0.35 * np.abs(cx)) < 0.035), "pale")
            P.pick(out, ed > 0.90, "chest")
            vein = (np.abs(x - 0.02) < 0.030 * (1.3 - v)) | (np.abs(np.abs(x) - 0.55 * np.sqrt(v)) < 0.020 * (1.3 - v))
            P.pick(out, vein & (v < 0.84), "chest")
            hem = (np.abs(x) > 0.955) | (v > 0.962)
            P.pick(out, (np.abs(x) > 0.905) | (v > 0.925) | (v < 0.06), "chest")
            P.pick(out, hem & (v > 0.20), "glow")
            P.pick(out, (n == 0) & (r < 0.035), "glow")
            slate = P.back
            out2 = P.full("chest")
            f1, f2, kk = cells(np.stack([X * 2, Y, 0 * X], -1), 3.0, 5 + k)
            P.pick(out2, kk > 0.66, "a")
            P.pick(out2, (ed > 0.90) & (kk > 0.45), "a")
            P.pick(out2, hem & (v > 0.20), "glow")
            return np.where(slate, out2, out)
        m = skin(wing, 110, 190)
        if m.n[:, 2].mean() < 0:
            m.n = -m.n
        a.add(m, scales, name=f"w{k}", group=f"w{k}r", gloss=0.5)
        a.add(m.mirrored(), scales, group=f"w{k}l", gloss=0.5)
        edge = wing(np.full(12, 1.0 if k < 2 else 1.0), np.linspace(0, 0.93, 12))
        lead = loft(edge, [0.055, 0.040, 0.022], n=40, m=10)
        a.both(lead, "chest", group=f"ld{k}")
        # Scales in the act of turning over: they stand out along the wave.
        for j in range(7):
            x = -0.72 + 0.24 * j
            v = np.clip(wave - 0.05 + 0.35 * abs(x * shape(wave)) + rng.uniform(-0.02, 0.02), 0.2, 0.86)
            c0 = wing(np.array([(x + 1) / 2]), np.array([v]))[0]
            tilt = rot(d * 0.7 + e * rng.uniform(-0.6, 0.6), rng.uniform(35, 75))
            E, D, N = tilt @ e, tilt @ d, tilt @ nrm
            sg = 1 if nrm[2] > 0 else -1
            ring = [c0 + nrm * sg * 0.06 + (E * math.cos(t) + D * math.sin(t)) * 0.098 for t in np.linspace(0, 2 * np.pi, 7)[:-1] + math.pi / 6]
            pts = ring + [c0 + nrm * sg * 0.06 + N * sg * 0.012]
            pl = facets(pts, [(i, (i + 1) % 6, 6) for i in range(6)], j)
            col = "b" if j % 3 else "pale"
            a.both(pl, lambda P, col=col: P.pick(P.full(col), np.minimum(P.u + P.v, 1) > 0.90, "glow" if False else "chest"), group=f"sc{k}{j}")

    # Six thin legs folded under the chest.
    for s in (-1, 1):
        for i in range(3):
            p0 = C + V(s * 0.15, -0.14 - 0.10 * i, 0.22 - 0.05 * i)
            p1 = p0 + V(s * (0.20 + 0.07 * i), -0.10, 0.22 - 0.08 * i)
            p2 = p1 + V(-s * 0.06, -0.30 - 0.05 * i, 0.05)
            p3 = p2 + V(s * 0.05, -0.13, 0.07)
            a.add(loft([p0, p1, p2, p3], [0.045, 0.034, 0.026, 0.010], n=26, m=9), lambda P: P.pick(P.full("chest"), np.abs((P.v * 5) % 1 - 0.5) < 0.12, "pale"), group=f"lg{s}{i}", gloss=0.6)
    a.lamp(C + V(0.9, 0.3, 0.7), 0.9, 0.18); a.lamp(C + V(-0.9, 0.3, 0.7), 0.9, 0.18)
    for _ in range(40 if hero else 0):
        t, r = rng.uniform(0, 6.28), rng.uniform(0.8, 1.9)
        a.motes.append((C + V(math.cos(t) * r, math.sin(t) * r * 0.75, rng.uniform(-0.2, 1.0)), rng.uniform(0.008, 0.022)))
    return a
