from ink import *
from cold import *

INFO = dict(
    name="Flapsi", rarity="ungewöhnlich", kind="Flieger, Drehflügler mit drei Blättern", float=0.7,
    air=("#a79dc0", "#5b5279", "#292440"),
    labels=dict(body="Körper", wing="Flügel", dark="Flügelspitzen", leaf="Nasenblatt (Signal)"),
    profile=["Ein Höhlenflieger, der wie ein Ahornsamen fliegt: Drei lange Flügel sitzen auf einem drehbaren Ring im Nacken, der Körper darunter bleibt ruhig.",
             "Er sieht schlecht und hört sehr gut, das gefaltete Nasenblatt schickt die Töne aus, die großen Ohren fangen sie wieder ein.",
             "Er schraubt sich hinauf, sinkt trudelnd zurück, und nach jeder Landung ist ihm kurz schwindelig."],
    motion=[("Halsring mit drei Flügeln", "Dreht sich als Ganzes, schnell beim Steigen, langsam beim Trudeln."),
            ("Flügel am Ring", "Kippen einzeln, bei Scheu falten sie sich zu einer Knospe um den Körper."),
            ("Nasenblatt und Ohren", "Zittern beim Orten, drehen sich bei Warnung steil nach vorn.")],
    fit=(1, 2.1), sizes=[("Körper mit Kopf", "body"), ("Halsring", "ring"), ("Flügel", "wing0"), ("Nasenblatt", "leaf"), ("Ohr", "ear1"), ("Greiffuß", "foot1")],
    catch=dict(cover="pilz", text="Etwas trudelt zwischen die Pilze und hält sich fest. Über den Hüten drehen sich noch langsam drei Flügel aus.", yaw=22, pitch=12, size=0.76, sink=0.24, edge=0.34, gap=0.5, seed=4),
    hero=dict(yaw=24, pitch=14), headroom=330, floor=170)


def build(pose):
    a = Animal(dict(body="#3D3654", wing="#877BA8", dark="#221D33", leaf="#DB5E76"))
    hero = pose == "hero"
    T = rot((0, 0, 1), -9 if hero else 0)
    O = V(0, 1.42, -0.04)
    at = lambda q: (np.asarray(q, float) - O) @ T.T + O

    b = Blob(0.10)
    b.ell((0, 0.98, -0.06), (0.27, 0.33, 0.25))
    b.ell((0, 0.74, -0.08), (0.21, 0.22, 0.19))
    b.cone((0, 1.20, -0.05), 0.17, (0, 1.36, -0.05), 0.12)
    H = V(0, 1.02, 0.26)
    b.ell(H, (0.215, 0.205, 0.20), k=0.07)
    b.cone(H + V(0, -0.05, 0.10), 0.135, H + V(0, -0.08, 0.20), 0.10, k=0.05)

    def coat(P):
        q = P.p - H
        n = noise(P.p, 8) - 0.5
        out = P.full("body")
        P.pick(out, (P.p[:, 2] > 0.02 + 0.06 * n) & (q[:, 1] < -0.13 + 0.05 * n) & (P.p[:, 1] > 0.66) & (q[:, 2] < 0.12), "wing")
        P.pick(out, q[:, 2] > 0.155 + 0.03 * n, "dark")
        return P.pick(out, (np.abs(q[:, 1] + 0.125 + 0.8 * q[:, 0] ** 2) < 0.008) & (q[:, 2] > 0.10), "ink")
    body = b.mesh(0.020)
    a.add(body, coat, name="body", rough=0.12, grain=(9, 5, 9))
    p, nn = spread(body, 130, lambda q: (np.linalg.norm(q - H, axis=1) > 0.24) & (q[:, 1] < 1.24) & (q[:, 1] > 0.62), seed=2)
    a.add(tufts(p, nn, V(0, -1, -0.25), 0.16, 0.045, lift=0.25, seed=2), lambda P: P.pick(P.full("body"), P.v > 0.84, "wing"), rough=0.04)
    for s in (-1, 1):
        a.add(ball(H + V(s * 0.122, 0.055, 0.150), 0.036, look((s * 0.5, 0.1, 1)), n=16), eye_bead)
        # Ear: a deep, ribbed cup.
        d, f = unit(V(s * 0.72, 0.80, 0.02)), unit(V(s * 0.35, 0.05, 1))
        side = np.cross(d, f)

        def cup(u, v, d=d, f=f, side=side, s=s):
            x = u * 2 - 1
            w = 0.155 * np.sin(np.pi * np.clip(0.18 + 0.80 * v, 0, 1)) ** 0.75
            dep = 0.095 * np.sin(np.pi * np.clip(0.12 + 0.75 * v, 0, 1))
            return H + V(s * 0.125, 0.12, -0.02) + d * (v * 0.50)[:, None] + side * (x * w)[:, None] - f * (dep * (1 - x * x))[:, None]
        a.add(skin(cup, 30, 30), lambda P: P.pick(P.pick(P.full("body"), ~P.back & (np.abs(P.u - 0.5) < 0.44), "wing"), (np.abs((P.v * 8) % 1 - 0.5) < 0.09) & (np.abs(P.u - 0.5) < 0.34) | (P.v > 0.95), "dark"), group=f"ear{s}")
    # Nose leaf: folded, with a spear in the middle and two side lobes.
    n0 = H + V(0, -0.045, 0.275)
    for k, (x, lean, L, w, z) in enumerate(((0, 0, 0.33, 0.085, 0.0), (-0.055, -0.55, 0.20, 0.055, 0.012), (0.055, 0.55, 0.20, 0.055, 0.012))):
        d = V(math.sin(lean), math.cos(lean), 0.16)
        m = loft([n0 + V(x, 0, z), n0 + V(x, 0, z) + d * L * 0.5 + V(0, 0, 0.035), n0 + V(x, 0, z) + d * L], [w * 0.7, w, 0.004], [0.026, 0.022, 0.004], up=(0, 0, 1), n=18, m=14)
        a.add(m, lambda P: P.pick(P.full("leaf"), (np.abs(np.cos(2 * np.pi * P.u)) < 0.10) & (P.v < 0.8), "dark"), gloss=0.8, name="leaf", group=f"leaf{k}")

    # Turning ring in the nape.
    def ring(u, v):
        t, q = u * 2 * np.pi, v * 2 * np.pi
        r = 0.175 + 0.055 * np.cos(q)
        return at(O + np.stack([np.sin(t) * r, 0.075 * np.sin(q), np.cos(t) * r], -1))
    a.add(skin(ring, 90, 18, closed=True), lambda P: P.pick(P.full("dark"), np.cos(P.u * 2 * np.pi * 9) > 0.55, "wing"), name="ring", gloss=0.9)
    a.add(Blob(0.03).ell(at(O + V(0, 0.03, 0)), (0.13, 0.085, 0.13)).mesh(0.018), "body", group="hub")

    # Three blades like maple seeds: thick leading edge, thin wavy trailing edge.
    spin = 24 if hero else 0
    for i in range(3):
        az = math.radians(180 + 120 * i + spin)
        rise = math.radians(23 if i else 30)
        d = V(math.sin(az) * math.cos(rise), math.sin(rise), math.cos(az) * math.cos(rise))
        e = unit(np.cross(d, V(0, 1, 0)))                         # across the blade
        nrm = np.cross(e, d)
        L = (1.62, 1.66, 1.50)[i]

        def blade_(u, v, d=d, e=e, nrm=nrm, L=L, i=i):
            x = u
            w = 0.48 * np.sin(np.pi * np.clip(0.07 + 0.83 * v ** 0.85, 0, 1)) ** 0.8 * (1 + 0.05 * np.sin(v * 34 + i) * x)
            p = O + d * (0.15 + v * L)[:, None] - e * (0.10 * np.sin(np.pi * v))[:, None] + e * (x * w)[:, None]
            return at(p + nrm * (0.03 * np.sin(v * 21 + i) * x ** 2 - 0.14 * x * w + 0.10 * np.sin(np.pi * v * 0.9) - 0.16 * v ** 3)[:, None])

        def paint(P):
            x, v = P.u, P.v
            out = P.full("wing")
            vein = np.abs((v * 9 - x * 1.5) % 1 - 0.5) < 0.055 * (1.15 - x)
            P.pick(out, vein & (x > 0.08) & (x < 0.90), "body")
            P.pick(out, (x > 0.94) | (v > 0.84 + 0.06 * np.cos(x * 9)) | (v < 0.05), "dark")
            return P.pick(out, (v > 0.70 - 0.10 * x) & (v < 0.75 - 0.10 * x), "body")
        a.add(skin(blade_, 26, 90), paint, gloss=0.7, group=f"wing{i}")
        t = np.linspace(0, 1, 9)
        edge = blade_(np.zeros(9), t)
        a.add(loft(edge, [0.060, 0.056, 0.052, 0.050, 0.046, 0.042, 0.036, 0.028, 0.016], n=40, m=12), lambda P: P.pick(P.full("body"), P.v > 0.84, "dark"), gloss=0.8, group=f"wing{i}", name=f"wing{i}")

    # Hanging feet with long hooked toes.
    for s in (-1, 1):
        sw = -0.10 if hero else 0
        hip, kn, an = V(s * 0.13, 0.66, -0.08), V(s * 0.20, 0.50, 0.02), V(s * 0.17 + sw * 0.5, 0.33, -0.05 + sw)
        g = Blob(0.03).cone(hip, 0.085, kn, 0.050).cone(kn, 0.046, an, 0.036)
        for k in range(3):
            t = (k - 1) * 0.95
            o = V(math.sin(t) * 0.95, 0, math.cos(t))
            g.chain([an, an + o * 0.10 + V(0, -0.04, 0), an + o * 0.14 + V(0, -0.14, 0), an + o * 0.08 + V(0, -0.21, 0)], [0.036, 0.030, 0.026, 0.010], k=0.015)
        g.chain([an, an + V(0, -0.05, -0.09), an + V(0, -0.15, -0.09)], [0.034, 0.026, 0.009], k=0.015)
        a.add(g.mesh(0.014), lambda P, y=an[1]: P.pick(P.full("dark"), P.p[:, 1] < y - 0.15, "wing"), gloss=0.7, group=f"foot{s}")
    return a
