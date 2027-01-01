from starsea_kit import *

INFO = dict(
    name="Zippet", rarity="gewöhnlich", kind="Schwimmer, Pfeilkalmar", dark=True,
    air=("#5a84a0", "#274463", "#0d1830"),
    labels=dict(mantle="Mantel", pale="Unterseite", dark="Flossen, Streifen", glow="Düse (Signal)"),
    profile=["Ein kleiner Kalmar mit hartem, spitzem Mantel, zwei gepfeilten Flossen und einer Rückstoßdüse unter dem Kopf.",
             "Acht kurze Arme liegen als Bündel an, zwei lange Fangarme schleppen als Schweif hinterher, die Streifen auf der Haut wechseln schnell.",
             "Er steht zitternd still und ist dann weg. Er fliegt vor, wartet ungeduldig und kommt zurück, um dich zu holen."],
    motion=[("Zwei Flossen", "Liegen im Flug an, spreizen sich zum Bremsen wie Klappen."),
            ("Düse unter dem Kopf", "Pumpt auf, blitzt und stößt ihn weg. Zurück bleibt eine Staubwolke."),
            ("Zwei Fangarme", "Schleppen als lange Welle nach, holen ihn beim Halt ein.")],
    fit=(2, 3.4), sizes=[("Mantel", "mantle"), ("Kopf", "head"), ("Flosse", "fin1"), ("Armbündel", "arms"), ("Fangarm", "long1"), ("Auge", "eye1")],
    catch=dict(cover="eis", text="Zwischen den Eisbrocken zittert ein roter Pfeil. Die Düse blitzt, und er steht genau vor dir.", yaw=48, pitch=8, size=1.05, sink=0.20, edge=0.26, gap=0.45, seed=5),
    hero=dict(yaw=50, pitch=4, eye=9))


def build(pose):
    a = Animal(dict(mantle="#A5442F", pale="#E1C29C", dark="#4D211D"), glow="#9FE3F2")
    hero = pose == "hero"
    rng = np.random.default_rng(7)
    # Mantle: a hard spear point, soft and open at the back.
    prof = [0.016, 0.085, 0.175, 0.265, 0.325, 0.345, 0.325, 0.335]
    z = np.linspace(1.72, 0.05, len(prof))
    pts = [V(0, 0.02 * math.sin(i), k) for i, k in enumerate(z)]

    def coat(P):
        x, y, zz = P.rest.T
        out = P.full("mantle")
        n = noise(P.rest, (6, 6, 3), 2) - 0.5
        band = (zz * 3.1 + 0.9 * np.abs(y) + 0.5 * n) % 1
        P.pick(out, (band < 0.30) & (y > -0.05 - 0.1 * n), "dark")
        P.pick(out, y < -0.085 + 0.10 * n - 0.06 * np.clip(zz - 1, 0, 1), "pale")
        P.pick(out, (np.abs(x) < 0.030 * (1 + 0.6 * np.sin(zz * 20))) & (y > 0), "dark")
        P.pick(out, zz > 1.58, "pale")
        return P.pick(out, P.v > 0.965, "pale")
    a.add(loft(pts, prof, [q * 0.92 for q in prof], n=90, m=44, mod=lambda v, u: 1 + 0.035 * np.cos(u * 2 * np.pi * 9) * smooth(0.82, 1.0, v), tip=False), coat, name="mantle", gloss=1.1, rough=0.05)
    # Swept fins: arrow barbs, rippled at the trailing edge.
    for s in (-1, 1):
        sweep = 1.0 if not hero else 0.50
        lift = 0.10 if not hero else (0.40 if s > 0 else 0.16)

        def fin(u, v, s=s):
            # u from the front root backwards, v outwards
            zr = lerp(1.50, 0.58, u)
            out_ = v * 0.86 * (np.clip(u * 1.9, 0, 1) ** 0.85) * (1 - 0.20 * smooth(0.72, 1.0, u))
            back = v * (0.66 * sweep + (0.10 if hero else 0.30) * u)
            rr = np.interp(zr, z[::-1], np.array(prof)[::-1])
            return np.stack([s * (rr * 0.82 + out_), (0.15 if hero else 0.06) + lift * v ** 1.5 + 0.055 * np.sin(u * 17) * v * (u > 0.25), zr - back], -1)
        f = skin(fin, 60, 22)
        up_, dn = f.move(t=(0, 0.018, 0)), f.move(t=(0, -0.018, 0))

        def finpaint(P, c):
            out = P.full(c)
            P.pick(out, (np.abs((P.u * 13 + 0.35 * P.v) % 1 - 0.5) < 0.09) & (P.v > 0.12) & (P.v < 0.86), "mantle" if c == "dark" else "dark")
            return P.pick(out, (P.v > 0.93) | (P.u > 0.975), "pale")
        a.add(up_, lambda P: finpaint(P, "dark"), group=f"fin{s}", name=f"fin{s}", gloss=0.8)
        a.add(dn, lambda P: finpaint(P, "pale"), group=f"fin{s}", name=f"fin{s}")
    # Head behind the mantle, big side eyes, jet underneath.
    h = Blob(0.07)
    h.cone((0, 0, 0.16), 0.245, (0, 0.0, -0.20), 0.225)
    h.ell((0.17, 0.05, -0.08), (0.14, 0.16, 0.18), k=0.08, both=True)
    h.cone((0, 0.0, -0.20), 0.20, (0, -0.01, -0.42), 0.155)

    def face(P):
        x, y, zz = P.rest.T
        out = P.full("mantle")
        P.pick(out, y < -0.08, "pale")
        P.pick(out, (np.abs((zz * 5.5) % 1 - 0.5) < 0.13) & (y > 0.05) & (np.abs(x) < 0.17), "dark")
        return out
    a.add(h.mesh(0.020), face, name="head", gloss=1.0, rough=0.05)
    for s in (-1, 1):
        R = look((s * 0.90, 0.16, 0.42))
        c = V(s * 0.235, 0.070, -0.055)
        a.add(ball(c, 0.128, R), eye_slit("pale", 0.20, 0.72, 0.22), name=f"eye{s}", group=f"eye{s}")
        a.add(lid(c, 0.128, R, tilt=-4, open_=0.55, thick=1.10), "dark", group=f"lid{s}")
    jet = [V(0, -0.20, 0.10), V(0, -0.30, -0.06), V(0, -0.33, -0.26)]
    a.add(loft(jet, [0.10, 0.105, 0.085], n=20, m=16, tip=False), lambda P: P.pick(P.full("pale"), (P.v * 5) % 1 < 0.18, "mantle"), group="jet")
    a.add(ball(jet[-1] + V(0, 0, 0.005), (0.075, 0.075, 0.05), n=14), "glow", group="jl", name="jetlight")
    if hero:
        for i in range(3):
            q = jet[-1] + V(0, -0.02 - 0.03 * i, -0.13 - 0.15 * i)
            a.add(ball(q, 0.045 - 0.011 * i, n=10), "glow", group=f"pf{i}", line=False)
    a.lamp(jet[-1] + V(0, -0.02, -0.10), 0.55, 0.85)
    # Eight short arms in a tight bundle.
    for i in range(8):
        t = 2 * math.pi * (i + 0.5) / 8
        o = V(math.sin(t), math.cos(t), 0)
        w = 1 + 0.16 * math.sin(i * 2.4)
        sp = 0.07 if not hero else 0.13
        p = [V(0, 0, -0.34) + o * 0.115, V(0, 0, -0.62 * w) + o * 0.135, V(0, 0, -0.88 * w) + o * (0.10 + sp), V(0, 0, -1.08 * w) + o * (0.07 + sp * 2.1)]
        a.add(loft(p, [0.064, 0.056, 0.038, 0.008], n=24, m=10), lambda P: P.pick(P.pick(P.full("mantle"), (P.v * 8) % 1 < 0.28, "dark"), np.sin(2 * np.pi * P.u) < -0.5, "pale"), group=f"arm{i}", name="arms", gloss=0.7)
    # Two long tentacles with leaf shaped clubs.
    for s in (-1, 1):
        wv = 1.0 if not hero else 1.5
        p = [V(s * 0.10, -0.06, -0.36), V(s * 0.20, -0.12 * wv, -0.95), V(s * (0.20 + 0.05 * s), 0.13 * wv * s, -1.50), V(s * 0.34, 0.10 * s * wv, -2.02), V(s * (0.36 + 0.10 * s), -0.10 * s * wv + 0.05, -2.42), V(s * 0.34, 0.02 + 0.16 * s, -2.74)]
        a.add(loft(p, [0.040, 0.030, 0.027, 0.032, 0.105, 0.012], [0.040, 0.026, 0.022, 0.022, 0.030, 0.008], up=V(0, 1, 0.1), n=80, m=12), lambda P: P.pick(P.pick(P.full("mantle"), P.v > 0.70, "pale"), ((P.v * 26) % 1 < 0.45) & (P.v > 0.72) & (np.abs(np.cos(2 * np.pi * P.u)) < 0.55), "dark"), group=f"long{s}", name=f"long{s}", gloss=0.6)
    if hero:
        turn(a, rot((1, 0, 0), -10) @ rot((0, 0, 1), -14))
        dust(a, rng, 20, (-0.5, -0.9, -1.9), (0.4, 0.1, -0.4), (0.006, 0.014))
    return settle(a)
