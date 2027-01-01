from ink import *

INFO = dict(
    name="Glubbin", rarity="selten", kind="Schwimmer, Kiemenmolch mit vier kurzen Beinen",
    air=("#9fc4bb", "#4f8c8a", "#1f4a50"),
    labels=dict(back="Rücken", belly="Bauch", marble="Marmorierung", gill="Kiemen (Signal)", glow="Kiemenlicht"),
    profile=["Ein langer, flacher Molch aus dem Bach, der auf langen Fingern über den Grund läuft.",
             "Der Flossensaum wächst aus dem Rücken und läuft hoch um den ganzen Schwanz, der Kopf ist breit und flach mit weitem Maul.",
             "Er legt den Kopf schief, hört zu und vergisst dabei, den Mund zuzumachen."],
    mark="Sechs Kiemenäste stehen wie ein Geweih aus rotem Farn um den Kopf, an den Spitzen glimmen Lichtpunkte.",
    motion=[("Sechs Kiemenäste am Kopf", "Fächern bei Neugier nach vorn, liegen bei Scheu flach am Hals."),
            ("Schwanz in vier Gliedern", "Welle von vorn nach hinten, jedes Glied etwas später und weiter."),
            ("Unterkiefer und Kopf", "Der Kopf kippt schief, das Maul steht einen Spalt offen.")],
    fit=(2, 4.0), sizes=[("Körper mit Schwanz", "body"), ("Kopf", (1.1, 0.45, 0.85)), ("Rückensaum", "finu"), ("Kiemenast, oben", "g10"), ("Kiemenast, Mitte", "g11"), ("Bein mit Fuß", "leg0")],
    catch=dict(cover="bach", text="Unter dem Überhang wedelt roter Farn, der keiner ist. Dann schiebt sich der breite Kopf aus dem Bach, Blasen steigen auf.", yaw=32, pitch=8, size=0.95, sink=0.40, edge=0.42, dx=60),
    hero=dict(yaw=42, pitch=13), headroom=330, floor=250)


def build(pose):
    a = Animal(dict(back="#206A6B", belly="#DCD2B4", marble="#123E43", gill="#D6583C"), glow="#FFB48A")
    hero = pose == "hero"
    rng = np.random.default_rng(9)
    bend = 1.0 if hero else 0.0
    spine = np.array([(0, 0.46, 0.95), (0, 0.52, 0.45), (-0.02 * bend, 0.55, -0.10), (-0.10 * bend, 0.52, -0.62), (-0.02 * bend, 0.46, -1.10), (0.30 * bend, 0.42, -1.55), (0.72 * bend, 0.44, -1.95 + 0.12 * bend), (1.10 * bend, 0.50, -2.35 + 0.35 * bend)], float)
    rad = np.array([0.30, 0.335, 0.35, 0.30, 0.215, 0.145, 0.085, 0.030])
    cen, rr = spline(spine, 60), spline(rad, 60)[:, 0]
    H = V(0.02 * bend, 0.56 + 0.05 * bend, 1.16)
    T = rot((0, 0, 1), -11 * bend) @ rot((0, 1, 0), 4 * bend)
    h = lambda x, y, z: H + T @ V(x, y, z)

    b = Blob(0.14)
    b.chain(list(cen[::3]), list(rr[::3] * 0.96), k=0.06)
    b.ell(h(0, 0.00, 0.02), (0.57, 0.215, 0.45), R=T)
    b.ell(h(0, -0.01, 0.34), (0.47, 0.15, 0.26), R=T, k=0.12)
    for s in (-1, 1):
        b.ell(h(s * 0.38, 0.13, 0.24), (0.115, 0.095, 0.115), k=0.07)
        b.ell(h(s * 0.34, -0.06, -0.02), (0.18, 0.16, 0.28), k=0.10)
    # Mouth: a wide slit, a little open.
    gap = 0.050 if hero else 0.028
    b.ell(h(0, -0.065, 0.42), (0.49, gap, 0.30), R=T @ rot((1, 0, 0), 4), k=0.02, cut=True)
    for x, z in ((0.27, 0.28), (-0.27, 0.34), (0.26, -0.62), (-0.26, -0.56)):
        i = int(np.argmin(np.abs(cen[:, 2] - z)))
        b.ell((cen[i, 0] + x, 0.42, z), (0.15, 0.16, 0.19), k=0.10)
    body = b.mesh(0.028)

    def hide(P):
        x, y, z = P.p.T
        q = (P.p - H) @ T
        out = P.full("back")
        n = noise(P.p, 5)
        i = np.argmin(np.abs(cen[None, :, 2] - z[:, None]), 1)
        low = y - cen[i, 1]
        # Marbling in soft islands, denser along the back.
        m = noise(P.p, (3.6, 3.6, 2.6), 5) * 0.65 + noise(P.p, 9, 2) * 0.35
        P.pick(out, (m > 0.545) & (low > -0.10), "marble")
        P.pick(out, (noise(P.p, 17, 8) > 0.84) & (low > 0), "belly")
        P.pick(out, low < -0.095 - 0.13 * (n - 0.5), "belly")
        head = z > 0.86
        P.pick(out, head & (q[:, 1] < -0.055 + 0.035 * (n - 0.5)), "belly")
        inside = head & (np.abs(q[:, 1] + 0.065) < gap * 0.97) & (np.abs(q[:, 0]) < 0.47) & (q[:, 2] > 0.14)
        P.pick(out, inside & (q[:, 2] < 0.555), "gill")
        lips = head & (np.abs(q[:, 1] + 0.065) < 0.009) & (q[:, 2] > 0.06)
        P.pick(out, lips, "ink")
        nos = (np.abs(np.abs(q[:, 0]) - 0.095) < 0.018) & (np.abs(q[:, 1] - 0.055) < 0.014) & (q[:, 2] > 0.45)
        return P.pick(out, nos, "ink")
    a.add(body, hide, name="body", gloss=1.5, rough=0.04, grain=(6, 6, 6))
    for s in (-1, 1):
        R = T @ look((s * 0.75, 0.42, 0.62))
        a.add(ball(h(s * 0.415, 0.155, 0.275), 0.080, R), eye_bead)

    # Fin: pulled out of the back line, high around the tail, with soft rays.
    k0, k1 = 17, 59
    def fin(sign, hgt, start):
        def f(u, v):
            j = lerp(float(start), float(k1), u)
            i = np.clip(j.astype(int), 0, k1 - 1)
            fr = (j - i)[:, None]
            c = lerp(cen[i], cen[i + 1], fr)
            r = lerp(rr[i], rr[i + 1], fr[:, 0])
            t = unit(cen[np.minimum(i + 2, 59)] - cen[np.maximum(i - 2, 0)])
            hh = hgt * np.sin(np.pi * np.clip(u, 0, 1) ** 1.25 * 0.94 + 0.03) ** 0.8 * (1 + 0.07 * np.sin(u * 34) * v)
            side = np.cross(t, V(0, 1, 0))
            y = r * 0.80 + v * hh
            p = c + V(0, sign, 0) * y[:, None] + side * (0.05 * np.sin(u * 15) * v ** 2)[:, None] - t * (0.24 * v * hh)[:, None]
            p[:, 1] = np.maximum(p[:, 1], 0.03)
            return p
        return f
    def finpaint(P):
        out = P.full("back")
        ray = np.abs((P.u * 30) % 1 - 0.5) < 0.10 * (1.2 - P.v)
        P.pick(out, P.v > 0.42 + 0.14 * np.sin(P.u * 30 * 2 * np.pi) * 0.5, "marble")
        P.pick(out, ray & (P.v > 0.08) & (P.v < 0.92), "marble")
        P.pick(out, ray & (P.v > 0.52) & (P.v < 0.92), "back")
        return P.pick(out, P.v > 0.90, "gill")
    a.add(skin(fin(1, 0.66, k0), 150, 16), finpaint, gloss=0.8, group="finu")
    a.add(skin(fin(-1, 0.34, 32), 110, 12), finpaint, gloss=0.8, group="finl")

    # Gills: three fern branches on each side, each with paired fringes.
    fold = 1.0 if hero else 0.72
    for s in (-1, 1):
        for g, (ang, L, z, back) in enumerate(((62, 1.52, -0.06, 0.34), (28, 1.20, -0.13, 0.52), (-3, 0.82, -0.17, 0.55))):
            t = math.radians(ang)
            d = V(s * math.cos(t), math.sin(t), -back * (1.25 - 0.55 * fold))
            p0 = h(s * 0.33, 0.07 - 0.065 * g, z)
            L = L * (0.92 if s < 0 and g == 1 else 1)
            p1 = p0 + T @ d * L * 0.42
            p2 = p0 + T @ (d * L * 0.80 + V(-s * 0.10, 0.05, 0.02))
            p3 = p0 + T @ (d * L * 0.98 + V(-s * 0.24 * math.sin(t) + s * 0.05, 0.05 - 0.12 * (g == 2), 0.12))
            pts = [p0, p1, p2, p3]
            a.add(loft(pts, [0.085, 0.062, 0.040, 0.016], n=30, m=12), lambda P: P.pick(P.full("gill"), P.v < 0.16, "marble"), gloss=0.8, group=f"g{s}{g}", rough=0.06)
            cc = spline(pts, 26)
            for i in range(5, 26):
                dd = unit(cc[i] - cc[i - 1])
                w = np.cross(dd, T @ V(0, 0, 1))
                f = (i - 4) / 21
                ll = (0.30 * math.sin(math.pi * (0.16 + 0.78 * f)) + 0.03) * (1 if g < 2 else 0.82)
                for q in (-1, 1):
                    e = cc[i] + unit(w * q + dd * 0.75) * ll * rng.uniform(0.85, 1.12) + V(0, -0.03, 0.02 * q)
                    a.add(loft([cc[i], lerp(cc[i], e, 0.55) + dd * 0.02, e], [0.018, 0.027, 0.007], [0.012, 0.014, 0.004], up=T @ V(0, 0, 1), n=7, shape="blade", tip=False), "gill", group=f"g{s}{g}{i % 2}{q}", line=i % 2 == 0)
                    if i % 4 == 1 and i > 8:
                        a.add(ball(e, 0.026, n=8), "glow", group=f"g{s}{g}", line=False)
            a.add(ball(cc[-1], 0.034, n=10), "glow", group=f"g{s}{g}", line=False)

    # Short legs, long fingers.
    step = 0.14 if hero else 0
    for i, (x, z, out, dz) in enumerate(((0.30, 0.30, 0.46, step), (-0.30, 0.34, 0.46, -step), (0.28, -0.64, 0.42, -step), (-0.28, -0.58, 0.42, step))):
        s = math.copysign(1, x)
        j = int(np.argmin(np.abs(cen[:, 2] - z)))
        sh = V(cen[j, 0] + x, 0.40, z)
        el = sh + V(s * 0.30, 0.03, -0.10 + dz * 0.5)
        wr = sh + V(s * out, -0.33, 0.06 + dz)
        leg = Blob(0.06).cone(sh, 0.135, el, 0.095).cone(el, 0.09, wr, 0.060)
        for k, (sp, L) in enumerate(((-0.75, 0.25), (-0.2, 0.33), (0.35, 0.32), (0.9, 0.22))):
            t = sp + s * 0.45
            e = wr + V(math.sin(t) * L, -0.04, math.cos(t) * L)
            leg.cone(wr + V(0, -0.02, 0), 0.046, e, 0.030, k=0.02).ell(e, 0.042, k=0.02)
        leg.ground()
        a.add(leg.mesh(0.019), lambda P: P.pick(P.pick(P.full("back"), noise(P.p, 7, 3) > 0.60, "marble"), P.p[:, 1] < 0.10, "gill"), gloss=1.0, group=f"leg{i}")
    return a
