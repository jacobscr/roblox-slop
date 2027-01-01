from ink import *

INFO = dict(
    name="Wadlo", rarity="gewöhnlich", kind="Läufer, zweibeiniger Watläufer",
    air=("#d3cdb9", "#a2ab9d", "#5b6f73"),
    labels=dict(back="Rücken", belly="Bauch", cap="Kappe, Schwanz", foot="Füße, Löffel (Signal)"),
    profile=["Ein Watläufer aus dem Flachwasser mit bootsförmigem Rumpf, Löffelschnabel und steifen Ruderlappen statt Flügeln.",
             "Seine Schwimmfüße sind ihm sichtbar zu groß, darum hebt er bei jedem Schritt das Knie bis an den Bauch.",
             "Er schwenkt den Löffel links und rechts durch Pfützen, siebt Kleintiere heraus und kommt trotz der Füße überall hin."],
    motion=[("Hals und Löffel", "Schwenkt flach links und rechts, der Unterschnabel klappert leise."),
            ("Bein an der Hüfte", "Knie bis an den Bauch, der Fuß klappt beim Aufsetzen platt auf."),
            ("Hautlappen", "Rudern beim Gleichgewicht, bei Scheu verschwindet der Löffel darunter.")],
    fit=(1, 1.8), sizes=[("Rumpf mit Hals", "body"), ("Kopf", (0.4, 0.38, 0.45)), ("Löffelschnabel", "spoon"), ("Hautlappen", "flap1"), ("Bein", "l1"), ("Fuß", "f1")],
    catch=dict(cover="wasser", text="Steht bis zum Bauch im Flachwasser, der Löffel zieht Ringe. Der Kopf mit dem Schopf ragt neben dem Schilf heraus.", yaw=48, size=0.95, sink=0.47, edge=0.40, at=0.48),
    hero=dict(yaw=42, pitch=9), headroom=360, floor=215)


def build(pose):
    a = Animal(dict(back="#4A6678", belly="#D6CBAC", cap="#2C3D49", foot="#DE8A3A"))
    hero = pose == "hero"
    rng = np.random.default_rng(8)
    HEAD = V(0.10 if hero else 0, 1.52, 0.58)
    b = Blob(0.14)
    b.chain([(0, 0.98, -0.66), (0, 0.90, -0.34), (0, 0.88, 0.06), (0, 1.00, 0.34)], [0.16, 0.34, 0.37, 0.25])
    b.chain([(0, 1.02, 0.34), (0, 1.22, 0.50), (HEAD[0] * 0.6, 1.40, 0.50), HEAD], [0.24, 0.155, 0.145, 0.19], k=0.10)
    b.ell(HEAD + V(0, 0.01, 0.0), (0.195, 0.185, 0.22), k=0.06)

    def coat(P):
        x, y, z = P.p.T
        n = noise(P.p, (9, 9, 4)) - 0.5
        out = P.full("back")
        line = np.interp(z, [-0.9, -0.4, 0.2, 0.42, 0.6, 0.9], [1.02, 0.90, 0.86, 1.08, 1.42, 1.44])
        P.pick(out, y < line + 0.10 * n, "belly")
        h = P.p - HEAD
        cap = (h[:, 1] > 0.045 + 0.05 * n - 0.15 * h[:, 2]) & (y > 1.35)
        P.pick(out, cap | ((z < 0.50) & (y > 1.20) & (np.abs(x - 0.03) < 0.075 + 0.05 * n)), "cap")
        f1, _, k = cells(P.p, (5.5, 5.5, 3.6), 2)                                  # dark drops on wet hide
        P.pick(out, (f1 < 0.15 + 0.16 * k) & (k > 0.3) & (y > line + 0.10) & (y < 1.25) & (z < 0.45), "cap")
        return out
    body = b.mesh(0.026)
    a.add(body, coat, name="body", rough=0.05, grain=(14, 14, 5), gloss=0.5)

    # Spoon: narrow bridge, broad round end, a thin lower half that hangs slightly open.
    yaw = 0.25 if hero else 0
    f = unit(V(math.sin(yaw), -0.16, math.cos(yaw)))
    o = HEAD + V(0, -0.02, 0.12)

    def spoon(P):
        out = P.full("cap")
        x = np.cos(2 * np.pi * P.u)
        P.pick(out, (np.abs(x) > 0.80 - 0.5 * smooth(0.78, 1.0, P.v)) & (P.v > 0.22), "foot")
        return P.pick(out, (np.abs(np.abs(x) - 0.26) < 0.07) & (np.abs(P.v - 0.24) < 0.04) & (np.sin(2 * np.pi * P.u) > 0), "ink")
    a.add(loft([o, o + f * 0.26, o + f * 0.50, o + f * 0.72 + V(0, 0.015, 0), o + f * 0.84 + V(0, 0.01, 0)], [0.10, 0.080, 0.125, 0.255, 0.13], [0.085, 0.05, 0.038, 0.034, 0.02], n=40, m=30), spoon, name="spoon", gloss=0.9)
    dn = V(0, -0.055, 0)
    a.add(loft([o + dn * 0.9, o + f * 0.26 + dn, o + f * 0.50 + dn * 1.3, o + f * 0.70 + dn * 1.7, o + f * 0.79 + dn * 1.8], [0.085, 0.066, 0.108, 0.222, 0.10], [0.05, 0.03, 0.024, 0.02, 0.014], n=40, m=30), "foot")
    for s in (-1, 1):
        R = look((s * 0.93, 0.08, 0.36))
        c = HEAD + V(s * 0.158, 0.035, 0.085)

        def eye(P):
            r = np.hypot(P.rest[:, 0], P.rest[:, 1])
            out = P.full("foot")
            P.pick(out, (r < 0.50) | (P.rest[:, 2] < 0.25), "ink")
            return P.pick(out, (P.rest[:, 0] + 0.2) ** 2 + (P.rest[:, 1] - 0.3) ** 2 < 0.02, "shine")
        a.add(ball(c, 0.072, R), eye)
    # Short crest that always stands off to one side.
    for k, (dx, L) in enumerate(((-0.05, 0.20), (0.01, 0.27), (0.06, 0.18))):
        p = HEAD + V(dx, 0.13, -0.10)
        a.add(loft([p, p + V(dx * 0.6 + 0.02, 0.05, -L * 0.6), p + V(dx * 1.2 + 0.05, 0.03 + 0.03 * k, -L * 1.2)], [0.035, 0.042, 0], [0.025, 0.022, 0], n=9, shape="blade", tip=False), "cap")

    # Rudder flaps: stiff skin, not wings.
    for s in (-1, 1):
        open_ = 0.34 if hero else 0.06
        r0 = V(s * 0.30, 1.04, 0.16)
        pts = [r0, r0 + V(s * (0.13 + open_ * 0.5), -0.04, -0.22), r0 + V(s * (0.14 + open_), -0.20 + open_ * 0.3, -0.56), r0 + V(s * (0.10 + open_ * 1.1), -0.30 + open_ * 0.5, -0.80)]

        def flap(P):
            x = np.cos(2 * np.pi * P.u)
            out = P.full("back")
            rib = np.abs((x * 1.6 + 0.9 * P.v) % 1 - 0.5) < 0.05
            P.pick(out, rib & (P.v > 0.2) & (P.v < 0.9), "cap")
            return P.pick(out, P.v > 0.86 + 0.05 * np.cos(x * 5), "cap")
        a.add(loft(pts, [0.09, 0.19, 0.17, 0.05], [0.07, 0.045, 0.03, 0.015], up=V(s * 1.0, 0.25, 0), n=30, m=24), flap, rough=0.06, group=f"flap{s}")
    # Fan tail.
    for i in range(7):
        t = (i - 3) / 3
        p = V(0.07 * t, 1.00 - 0.02 * abs(t), -0.70)
        L = 0.42 - 0.07 * abs(t)
        d = unit(V(0.62 * t, 0.42, -1))
        a.add(loft([p, p + d * L * 0.55, p + d * L + V(0, 0.05, 0)], [0.045, 0.085, 0.035], [0.022, 0.02, 0.01], up=(0, 1, 0.3), n=10, shape="blade", tip=False), "cap", group=f"t{i}")

    # Legs: short shanks, feet that are far too big.
    for s in (-1, 1):
        lift = hero and s > 0
        hip = V(s * 0.22, 0.76, -0.06)
        knee = V(s * 0.33, 0.76, 0.36) if lift else V(s * 0.31, 0.50, 0.08)
        ank = V(s * 0.34, 0.47, 0.20) if lift else V(s * 0.33, 0.13, -0.08)
        leg = Blob(0.06).cone(hip, 0.20, knee, 0.10).cone(knee, 0.082, ank, 0.066)
        a.add(leg.mesh(0.022), lambda P, k=knee: P.pick(P.full("belly"), P.p[:, 1] < k[1] + 0.03 + 0.05 * (noise(P.p, 14) - 0.5), "foot"), rough=0.10, group=f"l{s}")
        pitch = rot((1, 0, 0), 30 if lift else 0)
        toes = []
        for sp, L in ((-0.56, 0.50), (-0.02, 0.60), (0.52, 0.50)):
            toes.append(V(math.sin(sp) * L + s * 0.03, -0.085, math.cos(sp) * L))
        web = Blob(0.05)
        web.cone((0, 0.0, 0), 0.075, (0, -0.06, 0.10), 0.075)
        for t in toes:
            web.chain([(0, -0.045, 0.05), t * V(0.55, 0.4, 0.55) + V(0, 0.012, 0), t], [0.066, 0.052, 0.046], k=0.03)
        web.cone((0, -0.05, -0.02), 0.055, (-s * 0.03, -0.085, -0.20), 0.038)
        m = web.mesh(0.018)
        a.add(m.move(t=ank, r=pitch), "foot", group=f"f{s}", rough=0.05, gloss=0.3)
        for i in range(2):       # webbing sags between the toes
            A, B = toes[i], toes[i + 1]

            def sheet(u, v, A=A, B=B):
                e = lerp(A[None], B[None], u[:, None])
                edge = 1.0 - 0.17 * np.sin(np.pi * u)
                return V(0, -0.04, 0.05) + (e - V(0, -0.04, 0.05)) * (v * edge)[:, None] + V(0, -1, 0) * (0.018 * np.sin(np.pi * u) * v)[:, None]
            a.add(skin(sheet, 16, 12).move(t=ank, r=pitch), "foot", group=f"f{s}")
        for t in toes:
            q = t + unit(t) * 0.03
            a.add(loft([q, q + unit(t) * 0.06, q + unit(t) * 0.10 + V(0, -0.02, 0)], [0.036, 0.028, 0.006], n=6, m=8).move(t=ank, r=pitch), "cap", group=f"n{s}{t[0]}")
    return a
