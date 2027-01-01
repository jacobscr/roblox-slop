from ink import *
from cold import *

INFO = dict(
    name="Glintle", rarity="gewöhnlich", kind="Hüpfer, Einauge auf Springschwanz",
    air=("#7f8fb8", "#44507f", "#20264a"),
    labels=dict(skin="Haut", belly="Bauch", tip="Schwanzspitze", iris="Iris (Signal)"),
    profile=["Ein Tier ohne Arme und Beine: oben ein einziges großes Auge, unten ein aufgerollter Schwanz, der zugleich Fuß und Feder ist.",
             "Drei Lidblätter schließen sich um das Auge wie die Blende einer Kamera.",
             "Es federt auf der Stelle, um besser zu sehen, zwinkert Lichtern zu und wartet ernsthaft auf Antwort."],
    motion=[("Drei Lidblätter", "Gehen bei Neugier ganz auf, blinzeln drehend und schließen sich bei Scheu bis auf einen Punkt."),
            ("Schwanzspirale, zwei Windungen", "Staucht sich und schnellt hoch, oben und unten etwas versetzt."),
            ("Kopf am Hals", "Bleibt beim Federn fast still, der Körper arbeitet darunter.")],
    fit=(1, 1.7), sizes=[("Kopf ohne Auge", (0.86, 0.84, 0.80)), ("Auge", "eye"), ("Lidblatt", "lid0"), ("Spirale", "coil"), ("Nackenkamm", "crest")],
    catch=dict(cover="kristall", text="Zwischen den Spitzen geht ein grünes Auge auf, schließt sich drehend und geht wieder auf.", yaw=24, pitch=4, size=0.92, sink=0.34, edge=0.36, gap=0.5, seed=8),
    hero=dict(yaw=34, pitch=8), headroom=420, floor=220)


def build(pose):
    a = Animal(dict(skin="#25406B", belly="#8397BE", tip="#1A2140", iris="#A6E07C"))
    hero = pose == "hero"
    k = 1.22 if hero else 1.0           # stretched spring
    # Spring tail: two turns on the ground, the end runs out behind like the tail of a comma.
    pts, rad = [(-0.72, 0.34 * k, -0.86), (-0.60, 0.13, -0.66), (-0.20, 0.13, -0.62)], [0.02, 0.075, 0.115]
    for i in range(27):
        t = i / 26
        an = math.radians(200 + 690 * t)
        r = lerp(0.50, 0.25, t ** 1.3)
        pts.append((math.sin(an) * r * 1.05, lerp(0.165, 0.74 * k, t ** 1.15), math.cos(an) * r - 0.06))
        rad.append(lerp(0.155, 0.185, t))
    top = pts[-1]
    H = V(0, 1.17 * k + 0.02, 0.20)
    c = spline(pts, 110)
    rr = spline(rad, 110)[:, 0]
    coil = loft(c, rr, n=150, m=26, mod=lambda v, u: 1 + 0.035 * np.cos(v * 200) * (np.cos(2 * np.pi * u) > -0.5))

    def tail(P):
        out = P.full("skin")
        y0 = np.interp(P.v, np.linspace(0, 1, 110), c[:, 1])
        r0 = np.interp(P.v, np.linspace(0, 1, 110), rr)
        P.pick(out, (P.p[:, 1] - y0) / r0 < -0.35, "belly")
        P.pick(out, P.v < 0.13 + 0.03 * np.sin(P.u * 12.6), "tip")
        f1, _, q = cells(P.p, 5.0, 3)
        return P.pick(out, (f1 < 0.26) & (q > 0.62) & ((P.p[:, 1] - y0) / r0 > 0.0), "tip")
    a.add(coil, tail, name="coil", gloss=1.1, rough=0.04)
    # Neck and head in one sweep.
    b = Blob(0.10)
    b.chain([top, (0.02, 0.88 * k, 0.10), (0, 1.02 * k, 0.06)], [0.185, 0.21, 0.27])
    b.ell(H + V(0, 0, -0.06), (0.43, 0.41, 0.40))
    b.cone(H + V(0, 0.20, -0.30), 0.20, H + V(0, 0.05, -0.50), 0.07)

    def head(P):
        q = P.p - H
        out = P.full("skin")
        P.pick(out, (q[:, 1] < -0.20 - 0.35 * np.abs(q[:, 0]) + 0.05 * noise(P.p, 9)) & (q[:, 2] > -0.10 + 0.5 * np.abs(q[:, 0])), "belly")
        P.pick(out, (np.abs(q[:, 1] + 0.385 + 0.5 * q[:, 0] ** 2) < 0.010) & (np.abs(q[:, 0]) < 0.10) & (q[:, 2] > 0), "ink")
        f1, _, w = cells(P.p, 5.5, 9)
        return P.pick(out, (f1 < 0.27) & (w > 0.62) & (q[:, 2] < 0.10) & (q[:, 1] > -0.05), "tip")
    a.add(b.mesh(0.022), head, name="head", gloss=1.1, rough=0.04)
    # Soft crest down the neck.
    for i in range(6):
        t = i / 5
        p = H + V(0, 0.36 * math.cos(t * 1.9) , -0.06 - 0.40 * math.sin(t * 1.9))
        d = unit(V(0, math.cos(t * 1.9) + 0.1, -math.sin(t * 1.9) - 0.45))
        L = 0.20 * math.sin(math.pi * (0.25 + 0.6 * t)) + 0.05
        a.add(tongue(p, d, (1, 0, 0), L, 0.075, 0.5, (0, -0.1, -0.35)), "tip", name="crest")

    # The eye: fine rays in the iris, round pupil.
    R = look((0.10 if hero else 0, 0.10, 1))
    E, r = H + R @ V(0, 0, 0.13), 0.345

    def iris(P):
        x, y, z = P.rest.T
        an, q = np.arctan2(x, y), np.hypot(x, y)
        out = P.full("iris")
        ray = np.abs((an * 17 / 6.283 + 0.10 * np.sin(q * 9)) % 1 - 0.5)
        P.pick(out, (ray < 0.13 * (1 - ((q - 0.62) / 0.24) ** 2)) & (q > 0.44), "skin")
        P.pick(out, (q > 0.86) | (z < 0.1), "tip")
        P.pick(out, q < 0.36 + 0.02 * np.cos(an * 3), "ink")
        return P.pick(out, ((x + 0.30) / 1.5) ** 2 + (y - 0.44) ** 2 < 0.010, "shine")
    a.add(ball(E, r, R, n=40), iris, name="eye")
    # Three lid blades that overlap like a camera shutter.
    op = 0.92 if hero else 0.80
    for i in range(3):
        a0 = math.radians(120 * i + 20)

        def blade_(u, v, a0=a0):
            th = np.where(True, lerp(op + 0.42 * (1 - u) ** 2 - 0.10 * np.sin(np.pi * u), 1.75, v), 0)
            an = a0 + u * math.radians(165) + (1 - v) * 0.25
            q = r * (1.055 + 0.075 * u)
            return (np.stack([np.sin(th) * np.sin(an), np.sin(th) * np.cos(an), np.cos(th)], -1) * q[:, None]) @ R.T + E
        a.add(skin(blade_, 40, 14), lambda P: P.pick(P.full("skin"), P.v < 0.10, "belly"), group=f"lid{i}", gloss=0.9)
    return a
