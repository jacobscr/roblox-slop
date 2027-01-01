from starsea_kit import *

INFO = dict(
    name="Orbitoo", rarity="ungewöhnlich", kind="Schweber, Doppeltier", dark=True,
    air=("#7a86b4", "#2c3762", "#0b1026"),
    labels=dict(copper="Große Hälfte", petrol="Kleine Hälfte", pale="Bauch, Innenseiten", glow="Band (Signal)"),
    profile=["Zwei Tiere, die ihr Leben lang verbunden bleiben: eine große kupferne Hälfte, die frisst, und eine kleine petrolfarbene, die steuert.",
             "Jede Hälfte hat einen Kranz aus vier Flossenlappen und ein einziges Ringauge. Die flachen Innenseiten passen wie Zapfen und Mulde zusammen.",
             "Sie kreisen an einem dünnen, warmen Band umeinander und sind sich nicht immer einig, wohin es geht."],
    motion=[("Zwei Hälften am Band", "Kreisen um die Bandmitte. Bei Scheu klappen sie zu einer Linse zusammen."),
            ("Band", "Spannt und lockert sich beim Kreisen, glimmt heller, wenn beide dich ansehen."),
            ("Acht Flossenlappen", "Die kleine Hälfte rudert und lenkt, die große hält nur die Lage.")],
    fit=(1, 2.1), sizes=[("Große Hälfte", "big"), ("Kleine Hälfte", "small"), ("Mulde, innen", (0.1, 1.0, 0.7)), ("Band", "band"), ("Flossenlappen, groß", "finb2"), ("Flossenlappen, klein", "fins2"), ("Auge, groß", "eyeb")],
    catch=dict(cover="hafen", text="Hinter der Strebe kreist etwas Kupfernes vorbei, gleich danach etwas Kleines in Petrol. Dazwischen glimmt ein dünnes Band.", yaw=16, pitch=4, size=1.0, sink=0.42, edge=0.30, gap=0.5, seed=3),
    hero=dict(yaw=22, pitch=8, eye=11))

SEAT = (0.58, 0.40)          # outline of plug and socket on the inner faces


def half(a, tag, w, rad, col, other, fins, T, R, eye_r, mouth):
    """One half body. It is modelled with its flat face in the plane x = 0 and the dome towards w, then moved to its place."""
    put = lambda m: m.move(t=T, r=R)
    dep, ry, rz = rad
    b = Blob(0.05)
    b.ell((0, 0, 0), rad)
    cut(b, (-w, 0, 0), 0.0, 0.035)
    if mouth:
        b.ell((0, 0, 0), (0.075, SEAT[0] + 0.02, SEAT[1] + 0.02), k=0.03, cut=True)          # socket
    else:
        b.ell((0, 0, 0), (0.090, SEAT[0], SEAT[1]), k=0.02)                                   # plug
    b.ell((w * 0.16, 0, 0), (0.09, ry * 1.005, rz * 1.01), k=0.05)                             # thick lip where the fins grow
    b.bump = lambda p: (0.010 * np.sin(np.abs(p[..., 0]) * 46) * (np.abs(p[..., 0]) > 0.25))

    def coat(P):
        x, y, z = P.rest.T
        out = P.full(col)
        n = noise(P.rest, 3.5, 4) - 0.5
        ax = np.abs(x)
        P.pick(out, (np.sin(ax * 46) < -0.86) & (ax > 0.25) & (y > -0.30 * ry), other)        # thin growth lines in the partner's colour
        P.pick(out, y < -0.36 * ry + 0.10 * n - 0.25 * ax, "pale")
        P.pick(out, w * x < 0.045, "pale")
        e = (y / SEAT[0]) ** 2 + (z / SEAT[1]) ** 2
        P.pick(out, (w * x < 0.05) & (np.abs(e - (1.12 if mouth else 0.98)) < 0.09), col)
        if mouth:      # a plain fold: it is the one that eats
            P.pick(out, (np.abs(y + 0.50 * ry) < 0.013) & (z > 0.30 * rz) & (ax > 0.30 * dep) & (ax < 0.72 * dep), "ink")
        return out
    a.add(put(b.mesh(0.022)), coat, name=tag, group=tag, gloss=0.9, rough=0.06, grain=(5, 5, 5))

    # One ring eye, on the front of the dome.
    u = unit(V(w * 0.50, 0.12, 0.86))
    pe = V(*rad) * u
    nr = unit(u / V(*rad))
    Re = look(nr)
    a.add(put(ball(pe - nr * eye_r * 0.45, eye_r, Re)), eye_ring("pale", 0.50, 0.20), name="eye" + tag[0], group="eye" + tag, gloss=2)
    a.add(put(lid(pe - nr * eye_r * 0.45, eye_r, Re, tilt=4, open_=0.66, thick=1.13)), col, group="lid" + tag)

    # Fin fringe: four lobes on the lip, swept away from the partner.
    for k, (deg, L) in enumerate(fins):
        def lobe(uu, vv, deg=deg, L=L):
            s = uu * 2 - 1
            ph = np.radians(deg + s * 23)
            fan = np.radians(deg + s * 34)
            root = np.stack([np.full_like(ph, w * 0.16), ry * 1.02 * np.cos(ph), rz * 1.03 * np.sin(ph)], -1)
            d = unit(np.stack([np.full_like(ph, w * 0.88), np.cos(fan) * 0.62, np.sin(fan) * 0.62], -1))
            ln = L * vv * (1 - 0.40 * s ** 2) * (1 + 0.07 * np.cos(uu * 7 * 2 * np.pi))
            return root + d * ln[:, None] + V(w, 0, 0) * (0.34 * L * vv ** 2 + 0.03 * np.sin(uu * 7 * 2 * np.pi) * vv)[:, None]

        def rays(P):
            out = P.full("pale")
            P.pick(out, np.abs((P.u * 7) % 1 - 0.5) < 0.13 * (1.15 - P.v), col)
            return P.pick(out, (P.v < 0.16) | (P.v > 0.955), col)
        a.add(put(skin(lobe, 44, 16)), rays, name=f"fin{tag[0]}{k}", group=f"fin{tag}{k}", gloss=0.7)
    # The navel that holds the band.
    nb = Blob(0.03).cone((0, 0, 0), 0.085, (-w * 0.13, 0, 0), 0.050)
    a.add(put(nb.mesh(0.012)), lambda P: P.pick(P.full(col), np.abs(P.rest[:, 0]) > 0.12, "glow"), group="navel" + tag, name="navel")
    return T + R @ V(-w * 0.14, 0, 0), R @ V(-w, 0, 0)


def build(pose):
    a = Animal(dict(copper="#B4693A", petrol="#2C6F73", pale="#E3C49B"), glow="#E3EE7C")
    a.hot, a.hotc = 0.5, "#FFFBE0"
    hero = pose == "hero"
    rng = np.random.default_rng(8)
    if hero:       # mid circle: the small one swings up and forward and looks back at you
        T1, R1 = V(-0.50, 1.00, -0.05), rot((0, 0, 1), -14) @ rot((0, 1, 0), 10)
        T2, R2 = V(0.66, 1.44, 0.26), rot((0, 0, 1), -16) @ rot((0, 1, 0), -12)
    else:
        T1, R1 = V(-0.47, 1.10, 0.0), np.eye(3)
        T2, R2 = V(0.50, 1.30, 0.0), rot((0, 0, 1), -4)
    p1, n1 = half(a, "big", -1, (1.00, 0.90, 0.64), "copper", "petrol", ((28, 0.46), (152, 0.40), (212, 0.50), (328, 0.32)), T1, R1, 0.150, True)
    p2, n2 = half(a, "small", 1, (0.72, 0.62, 0.44), "petrol", "copper", ((26, 0.50), (154, 0.42), (210, 0.54), (332, 0.46)), T2, R2, 0.125, False)
    gap = np.linalg.norm(p2 - p1)
    sag = V(0, -0.10, 0.05) if not hero else V(0.02, -0.12, 0.06)
    pts = [p1 - n1 * 0.03, p1 + n1 * gap * 0.22 + sag * 0.6, lerp(p1, p2, 0.5) + sag + V(0, 0.03, 0), p2 + n2 * gap * 0.22 - sag * 0.3, p2 - n2 * 0.03]
    a.add(loft(pts, [0.046, 0.032, 0.028, 0.032, 0.044], n=60, m=10, tip=False), "glow", name="band", group="band", line=False)
    a.lamp(p1 + n1 * 0.16, 0.75, 0.50)
    a.lamp(p2 + n2 * 0.16, 0.60, 0.50)
    if hero:
        dust(a, rng, 14, (-0.6, 0.6, 0.2), (0.8, 1.9, 1.0), (0.006, 0.014))
    return settle(a)
