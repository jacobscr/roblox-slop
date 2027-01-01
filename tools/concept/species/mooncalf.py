from starsea_kit import *

INFO = dict(
    name="Mooncalf", rarity="episch", kind="Schwimmer, Walkalb", dark=True, ship=True,
    air=("#8a6a5a", "#3a3448", "#0d1020"),
    labels=dict(back="Rücken", belly="Kehle, Bauch", patch="Flecken", ice="Eispocken", glow="Stirnpunkte (Signal)"),
    profile=["Das Kalb eines Bartenwals, der zwischen den Monden zieht: schon so lang wie ein Schiff, mit Brustflossen, in die es erst hineinwachsen muss.",
             "Die Kehle liegt in tiefen Furchen, auf der Haut stehen dunkle Flecken wie Mondmeere, über den Rücken läuft eine Reihe flacher Buckel.",
             "Es schwimmt in Wellen, rollt sich auf die Seite und streckt eine Flosse hoch, und es antwortet auf Töne mit einem tieferen Ton."],
    mark="Auf der Stirn trägt es ein Sternbild aus Leuchtpunkten, mit dem es im Dunkeln die Mutter findet.",
    motion=[("Brustflossen", "Viel zu groß, rudern langsam. Beim Rollen steht eine senkrecht nach oben."),
            ("Schwanzstiel und Fluke", "Schlagen auf und ab, der ganze Körper schwimmt in einer Welle."),
            ("Kehle und Unterkiefer", "Die Furchen dehnen sich beim Tönen, die Stirnpunkte glimmen dann heller.")],
    fit=(2, 11.0), sizes=[("Rumpf mit Kopf", "body"), ("Brustflosse", "fin1"), ("Fluke", "fluke"), ("Kehle mit Furchen", (3.4, 1.8, 4.9)), ("Sternbild", (1.3, 0.3, 2.2)), ("Auge", "eye1"), ("Rückenhöcker", (0.6, 0.4, 0.9))],
    catch=dict(cover="glimmer", text="Der Staub wölbt sich, als ginge darunter ein Mond auf. Dann steigt eine Stirn voller Lichter heraus, und eine riesige Flosse hebt sich.", yaw=34, pitch=6, size=1.05, sink=0.38, edge=0.40, gap=0.5, seed=6),
    hero=dict(yaw=38, pitch=8, eye=30))

ZS = np.array([-3.15, -2.55, -1.65, -0.60, 0.40, 1.30, 2.10, 2.72])
YS = np.array([1.02, 0.72, 0.36, 0.17, 0.12, 0.10, 0.10, 0.02])
RS = np.array([0.15, 0.27, 0.52, 0.80, 0.95, 0.90, 0.64, 0.27])
STARS = [(0.00, 2.30, 0.060), (-0.24, 2.02, 0.040), (0.27, 1.95, 0.046), (0.06, 1.72, 0.075), (-0.33, 1.52, 0.050), (0.36, 1.44, 0.036), (-0.06, 1.30, 0.042), (0.20, 1.16, 0.030)]
LINKS = [(0, 1), (0, 2), (1, 3), (2, 3), (3, 4), (3, 5), (4, 6), (6, 7)]
mouth = lambda z: np.interp(z, [1.10, 1.45, 2.05, 2.55, 2.95], [-0.30, -0.02, 0.10, 0.02, -0.10])     # arched jaw line of a baleen whale, ends low at the eye


def build(pose):
    a = Animal(dict(back="#5A6076", belly="#CEC7BC", patch="#3E4358", ice="#E6EEF0"), glow="#E0A074")
    a.hot, a.hotc = 0.55, "#FFE9CF"
    hero = pose == "hero"
    rng = np.random.default_rng(8)
    sw = 1.0 if hero else 0.0
    xs = np.array([0.55, 0.30, 0.08, 0, 0, 0, 0, 0]) * sw           # tail swings aside in the roll

    b = Blob(0.30)
    b.chain([V(x, y, z) for x, y, z in zip(xs, YS, ZS)], list(RS))
    b.ell((0, -0.40, 1.55), (0.90, 0.58, 1.30), k=0.25)                       # throat pouch, wider than the upper jaw
    b.ell((0, 0.42, 2.05), (0.50, 0.30, 0.80), k=0.22)                        # flat rostrum
    b.ell((0, 0.98, 0.95), (0.30, 0.16, 0.34), k=0.16)                        # blowhole mound
    for i, z in enumerate((-0.55, -0.98, -1.36, -1.70, -2.00, -2.27, -2.50)):  # low humps down the back, the first one is the dorsal hump
        y = np.interp(z, ZS, YS) + np.interp(z, ZS, RS) * 0.97
        s = (0.85, 0.62, 0.55, 0.48, 0.42, 0.36, 0.30)[i]
        b.ell((np.interp(z, ZS, xs), y + 0.03 * s, z), (0.17 * s + 0.04, 0.27 * s + 0.03, 0.24 * s + 0.05), k=0.05)
    for x, z, r in ((0.0, 2.72, 0.05), (0.22, 2.55, 0.045), (-0.22, 2.55, 0.045), (0.36, 2.25, 0.04), (-0.36, 2.25, 0.04), (0.0, 2.45, 0.04)):   # knobs on the snout
        b.ell((x, 0.42 + 0.24 * (1 - ((z - 2.05) / 0.8) ** 2) ** 0.5 * (1 - (x / 0.5) ** 2) ** 0.5, z), r * 1.5, k=0.05)

    def groove(q):
        az = np.arctan2(q[:, 0], -(q[:, 1] - 0.05))
        on = smooth(0.02, 0.16, mouth(q[:, 2]) - 0.05 - q[:, 1]) * smooth(-0.55, 0.15, q[:, 2]) * smooth(2.62, 2.25, q[:, 2]) * (np.abs(az) < 2.2)
        return np.cos(az * 24), on

    def relief(p):
        q = p.reshape(-1, 3)
        c, on = groove(q)
        out = -0.055 * on * smooth(0.30, 0.95, c)
        m = q[:, 1] - mouth(q[:, 2])
        out -= (0.075 * np.exp(-(m / 0.040) ** 2) - 0.05 * np.exp(-((m + 0.13) / 0.07) ** 2)) * (q[:, 2] > 1.12)
        for s in (-1, 1):                                                   # two blowholes
            out -= 0.03 * np.exp(-(((q[:, 0] - s * 0.07 - s * 0.10 * (0.95 - q[:, 2])) / 0.028) ** 2 + ((q[:, 2] - 0.98) / 0.13) ** 2)) * (q[:, 1] > 0.8)
        for x, z, r in STARS:                                               # each light sits in a shallow pit
            out -= 0.5 * r * np.exp(-((q[:, 0] - x) ** 2 + (q[:, 2] - z) ** 2) / (1.5 * r) ** 2) * (q[:, 1] > 0.3)
        return out.reshape(p.shape[:-1])
    b.bump = relief

    def hit(o, d, far=3.0):
        """Where a ray from inside meets the skin."""
        o, d = V(*o), unit(V(*d))
        lo, hi = 0.0, far
        for _ in range(26):
            mid = (lo + hi) / 2
            lo, hi = (mid, hi) if b.d((o + d * mid)[None])[0] < 0 else (lo, mid)
        return o + d * lo

    def hide(P):
        q = P.rest
        x, y, z = q.T
        yc, rr = np.interp(z, ZS, YS), np.interp(z, ZS, RS)
        rel = (y - yc) / rr
        out = P.full("back")
        mare = noise(q * V(1, 1, 0.8), 1.25, 3)
        P.pick(out, (mare > 0.61) & (rel > -0.1), "patch")                                   # seas like the ones on a moon
        for cx, cy, cz, r in ((0.7, 0.5, -0.1, 0.13), (-0.8, 0.45, 0.6, 0.10), (0.45, 0.75, -1.0, 0.08), (-0.5, 0.9, -0.3, 0.07), (0.8, 0.3, 0.9, 0.06)):
            d = np.linalg.norm((q - V(cx, cy, cz)) * V(0.6, 0.6, 1), axis=1)
            P.pick(out, d < r, "patch")
            P.pick(out, np.abs(d - r * 1.25) < r * 0.16, "back")
        wob = 0.10 * (noise(q, 1.6, 5) - 0.5)
        belly = np.where(z > 1.10, y < mouth(z) - 0.03, rel < -0.42 + wob + 0.30 * smooth(-0.8, -3.0, z))
        P.pick(out, belly, "belly")
        c, on = groove(q)
        P.pick(out, (on > 0.5) & (c > 0.72), "back")                                          # shade in the throat grooves
        P.pick(out, (np.abs(y - mouth(z)) < 0.022) & (z > 1.12), "ink")
        for s in (-1, 1):
            P.pick(out, (((x - s * 0.07 - s * 0.10 * (0.95 - z)) / 0.022) ** 2 + ((z - 0.98) / 0.12) ** 2 < 1) & (y > 0.8), "ink")
        for k, (z0, y0, sl, ln, sd) in enumerate(((0.2, 0.45, 0.5, 0.55, 1), (0.1, 0.36, 0.5, 0.45, 1), (0.28, 0.27, 0.5, 0.35, 1), (-1.3, 0.55, -0.35, 0.5, -1), (-1.25, 0.46, -0.35, 0.4, -1))):   # old rake marks
            P.pick(out, (np.abs(y - y0 - sl * (z - z0)) < 0.013) & (np.abs(z - z0) < ln / 2) & (x * sd > 0.3), "belly")
        for i, (sx, sz, r) in enumerate(STARS):
            d = np.hypot(x - sx, z - sz)
            P.pick(out, (d < r * 2.1) & (y > 0.3), "patch")
        for i, j in LINKS:                                                                    # faint lines of the constellation
            A, B = V(STARS[i][0], STARS[i][1]), V(STARS[j][0], STARS[j][1])
            ab = B - A
            t = np.clip(((x - A[0]) * ab[0] + (z - A[1]) * ab[1]) / (ab @ ab), 0, 1)
            P.pick(out, (np.hypot(x - A[0] - t * ab[0], z - A[1] - t * ab[1]) < 0.011) & (y > 0.3) & ((t * np.linalg.norm(ab) * 14) % 1 < 0.6), "patch")
        return out
    a.add(b.mesh(0.042), hide, name="body", group="body", rough=0.07, grain=(3, 3, 3), gloss=0.35)

    # The constellation on the brow.
    for sx, sz, r in STARS:
        r = r * 1.3
        p = hit((sx, 0.2, sz), (0, 1, 0))
        a.add(ball(p + V(0, -0.2 * r, 0), (r, r * 0.55, r)), "glow", group="stars", name="stars", line=False)
    a.lamp(hit((0, 0.2, 1.75), (0, 1, 0)) + V(0, 0.25, 0), 1.1, 0.5)

    # Small eye, low behind the corner of the mouth.
    for s in (-1, 1):
        c = hit((0, -0.38, 0.90), (s, 0, 0)) - V(s * 0.035, 0, 0)
        R = look((s, 0.02, 0.22))
        a.add(ball(c, 0.085, R), eye_level("belly", size=0.30), gloss=2.0, name=f"eye{s}", group=f"eye{s}")
        a.add(lid(c, 0.085, R, tilt=-4, open_=0.40, thick=1.16), "back", group=f"lid{s}")
        a.add(skin(lambda u, v, c=c, R=R: c + (R @ np.stack([np.cos(2 * np.pi * u) * (0.10 + 0.05 * v), np.sin(2 * np.pi * u) * (0.10 + 0.05 * v) * 0.8, 0.045 - 0.06 * v], 0)).T, 24, 4), "patch", group=f"ring{s}", line=False)

    # Pectoral fins: far too large, knobbed along the leading edge.
    def fin(d1, d2, d3):
        r0 = hit((0, -0.25, 0.55), (1, -0.55, 0)) - V(0.12, -0.05, 0)
        p1 = r0 + unit(V(*d1)) * 0.85
        p2 = p1 + unit(V(*d2)) * 1.05
        p3 = p2 + unit(V(*d3)) * 0.95
        pts = [r0, p1, p2, p3]
        nrm = unit(np.cross(p3 - r0, V(0, 0.25, 1)))
        nrm = nrm if nrm[1] > 0 else -nrm
        m = loft(pts, [0.26, 0.47, 0.50, 0.06], [0.15, 0.10, 0.060, 0.015], up=nrm, n=80, m=28,
                 mod=lambda v, u: 1 + (0.085 * np.maximum(0, np.cos(v * 52)) * (np.cos(2 * np.pi * u) > 0.55) + 0.05 * np.cos(v * 34) * (np.cos(2 * np.pi * u) < -0.75)) * (v > 0.12))

        def paint(P):
            x = np.cos(2 * np.pi * P.u)
            top = np.sin(2 * np.pi * P.u) > 0
            out = P.full("back")
            P.pick(out, ~top, "belly")
            P.pick(out, top & (noise(np.stack([P.v * 3.2, x * 1.2, x * 0], -1), 1.0, 9) > 0.60) & (P.v > 0.15), "patch")
            P.pick(out, (x > 0.80) & (np.cos(P.v * 52) > 0.55) & (P.v > 0.12), "belly")       # pale, worn knobs
            P.pick(out, (x < -0.5) & (np.abs(np.cos(P.v * 34)) < 0.10) & (P.v > 0.3), "patch")
            return out
        return m, paint, pts
    fins = {}
    RH = rot((0, 1, 0), 6) @ rot((0, 0, 1), -34) @ rot((1, 0, 0), -5)
    for s in (-1, 1):
        if hero:
            world = ((0.75, -0.45, -0.35), (0.60, -0.45, -0.65), (0.40, -0.30, -0.85)) if s > 0 else ((-0.30, 0.95, 0.10), (-0.08, 1.0, -0.10), (0.12, 0.95, -0.30))   # the far fin stands straight up in the roll
            m, paint, pts = fin(*[(RH.T @ V(*w)) * V(s, 1, 1) for w in world])
        else:
            m, paint, pts = fin((0.86, -0.36, -0.22), (0.80, -0.22, -0.52), (0.62, 0.02, -0.80))
        fins[s] = pts
        a.add(m if s > 0 else m.mirrored(), paint, name=f"fin{s}", group=f"fin{s}", rough=0.06, gloss=0.3)

    # Fluke: broad, level, notched in the middle.
    E = V(xs[0], YS[0], ZS[0])
    td = unit(V(xs[0] - xs[1], YS[0] - YS[1], ZS[0] - ZS[1]))
    upv = unit(np.cross(V(1, 0, 0), td))
    upv = upv if upv[1] > 0 else -upv
    for s in (-1, 1):
        side = unit(np.cross(upv, td)) * s
        lift = 0.10 * (s if hero else 0)
        pts = [E - td * 0.30, E + side * 0.45 + td * 0.12, E + side * 1.05 + td * 0.30 + upv * (0.05 + lift), E + side * 1.50 + td * 0.72 + upv * (0.12 + 2 * lift)]
        m = loft(pts, [0.24, 0.42, 0.34, 0.03], [0.14, 0.085, 0.045, 0.012], up=upv, n=46, m=22, mod=lambda v, u: 1 + 0.05 * np.cos(v * 38) * (np.cos(2 * np.pi * u) * 1 < -0.6))
        a.add(m, lambda P, s=s: P.pick(P.pick(P.pick(P.full("back"), np.sin(2 * np.pi * P.u) < -0.15, "belly"), (np.abs(np.cos(P.v * 38)) < 0.07) & (P.v > 0.25) & (np.cos(2 * np.pi * P.u) < 0), "patch"), (np.abs(np.cos(2 * np.pi * P.u)) > 0.90) & (P.v > 0.2), "patch"),
              name="fluke", group="fluke", rough=0.06, gloss=0.3)

    # Ice barnacles: a few small clusters where nothing rubs them off.
    def barnacles(p, n, count, size, seed):
        r2 = np.random.default_rng(seed)
        n = unit(n)
        t1 = unit(np.cross(n, V(0.3, 0.2, 1)))
        t2 = np.cross(n, t1)
        for j in range(count):
            o = p + (t1 * r2.normal() + t2 * r2.normal()) * size * 1.3
            r = size * r2.uniform(0.45, 1.0)
            d = unit(n + (t1 * r2.normal() + t2 * r2.normal()) * 0.25)
            m = prism(o - d * r * 0.6, o + d * r * 1.1, r, sides=6, spin=r2.uniform(0, 1), cap=r * 0.2, taper=0.55, seed=seed * 10 + j)
            a.add(m, lambda P: P.pick(P.pick(P.full("ice"), P.v > 0.999, "patch"), P.v < 0.25, "belly"), group=f"ice{seed}{j}", name="ice")
    chin = hit((0, -0.3, 2.3), (0.25, -0.6, 0.75))
    barnacles(chin, chin - V(0, -0.3, 2.0), 7, 0.075, 1)
    hump = hit((0, 0.3, -0.75), (0.35, 1, 0))
    barnacles(hump, V(0.35, 1, 0), 5, 0.06, 2)
    for s, t, cnt in ((1, 0.62, 5), (-1, 0.40, 4)):
        p, d = along(fins[s], t)
        lead = unit(np.cross(unit(np.cross(fins[s][3] - fins[s][0], V(0, 0.25, 1))), d))
        lead = lead if lead[2] > 0 else -lead
        p = (p + lead * 0.44) * V(s, 1, 1)
        barnacles(p, lead * V(s, 1, 1), cnt, 0.055, 3 + s)
    barnacles(E + unit(np.cross(upv, td)) * 1.25 + td * 0.40 + upv * 0.09, upv + td * 0.5, 4, 0.05, 6)

    if hero:
        turn(a, RH)
        dust(a, rng, 34, (-3.5, -2.0, -3.0), (3.5, 3.0, 3.0), r=(0.012, 0.03))
    return settle(a)
