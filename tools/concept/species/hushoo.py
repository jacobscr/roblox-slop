from ink import *
from cold import *

INFO = dict(
    name="Hushoo", rarity="selten", kind="Flieger, lautloser Jäger mit Schallschüssel",
    air=("#c9d3dc", "#8a9bb0", "#46536a"),
    labels=dict(feather="Gefieder", band="Bänder, Tellerfläche", rim="Tellerrand, Schnabel", iris="Iris (Signal)"),
    profile=["Ein lautloser Jäger vom Seeufer, dessen ganzes Gesicht ein flacher, hohler Schalltrichter aus steifen Federn ist.",
             "Der Schnabel sitzt klein in der Mitte, die Augen weit außen am Tellerrand, die Schwungfedern sind weich und an den Kanten gefranst.",
             "Ein Flügelschlag, dann gleitet es lange und tief ohne einen Ton, und im Sitzen dreht es nur den Kopf."],
    mark="Der Gesichtsteller ist breiter als der ganze Rumpf. Er neigt ihn zur Seite, weiter als man erwartet, um dir zuzuhören.",
    motion=[("Gesichtsteller, zwei Hälften", "Neigt sich weit zur Seite, bei Scheu klappt er schmal zusammen wie ein abgebrochener Ast."),
            ("Flügel: Schulter und Handgelenk", "Ein Schlag, dann langes Gleiten. Die Fransen der Kanten zittern nach."),
            ("Kopf auf dem Rumpf", "Dreht sich allein, der Körper bleibt still.")],
    fit=(1, 2.4), sizes=[("Rumpf", "body"), ("Gesichtsteller", "dish"), ("Auge", "eye1"), ("Flügel, ganz", "wing1"), ("Schwungfeder, lang", "prim1"), ("Schwanz", "tail"), ("Bein mit Fuß", "leg1")],
    catch=dict(cover="schnee", text="Zwischen zwei Fichten steht ein heller Teller und neigt sich langsam zur Seite. Zwei orange Ringe sehen dich an.", yaw=22, pitch=4, size=0.95, sink=0.42, edge=0.40, gap=0.5),
    hero=dict(yaw=30, pitch=4), headroom=330, floor=170)


def build(pose):
    a = Animal(dict(feather="#A9AFBD", band="#DDE1E6", rim="#4A4F61", iris="#E0942F"))
    hero = pose == "hero"
    rng = np.random.default_rng(8)

    # Body: upright, deep chest, feathered to the toes.
    b = Blob(0.16)
    b.ell((0, 1.02, -0.06), (0.47, 0.60, 0.48))
    b.ell((0, 1.22, 0.10), (0.40, 0.42, 0.38))
    b.ell((0, 1.72, -0.04), (0.40, 0.36, 0.36))            # skull behind the dish
    body = b.mesh(0.035)

    def breast(P):
        out = P.full("feather")
        x, y, z = P.p.T
        return P.pick(out, (z > 0.05) & (y < 1.45) & (np.abs(x) < 0.34 - 0.2 * (1.0 - y) ** 2), "band")
    a.add(body, breast, name="body", rough=0.10, grain=(8, 4, 8))

    def barred(P):
        """Soft feather: pale bars across, a dark shaft, and a frayed pale end."""
        out = P.full("feather")
        P.pick(out, ((P.v * 2.4 + P.tag * 3) % 1 < 0.26) & (P.v > 0.12), "band")
        P.pick(out, (np.abs(P.u - 0.5) < 0.022) & (P.v < 0.8) & (P.u > 0.2), "rim")
        return P.pick(out, P.v > 0.93, "band")

    def soft(P):
        return P.pick(P.pick(P.full("feather"), P.v > 0.70 - 0.2 * P.tag, "band"), (P.v > 0.50 - 0.2 * P.tag) & (P.v < 0.58 - 0.2 * P.tag), "rim")
    p, nn = spread(body, 150, lambda c: (c[:, 1] < 1.62) * ((c[:, 2] < 0.12) | (np.abs(c[:, 0]) > 0.26)) * 1.0, seed=2)
    a.add(tufts(p, nn, V(0, -1, -0.25), 0.30, 0.10, lift=0.18, thick=0.28, seed=3, kink=0.10), lambda P: P.pick(P.full("feather"), P.v > 0.78, "band"), rough=0.05)
    p, nn = spread(body, 60, lambda c: (c[:, 1] < 1.45) * (c[:, 2] > 0.12) * (np.abs(c[:, 0]) < 0.3) * 1.0, seed=4)
    a.add(tufts(p, nn, V(0, -1, 0.05), 0.24, 0.10, lift=0.16, thick=0.28, seed=5, kink=0.08), lambda P: P.pick(P.full("band"), (P.v > 0.62) & (P.v < 0.80), "feather"), rough=0.05)

    # The dish: two stiff halves with a seam, slightly hollow. It can tilt much further than a head should.
    O = V(0, 1.74, 0.40)
    Rz = rot((0, 0, 1), -47 if hero else 5) @ rot((0, 1, 0), 10 if hero else 0)
    d = Blob(0.05)
    for s in (-1, 1):
        R = rot((0, 1, 0), s * 16)
        d.ell((s * 0.30, 0.08 , 0.05), (0.70, 0.70, 0.15), R=R)
    for s in (-1, 1):
        d.ell((s * 0.31, 0.08, 0.27), (0.63, 0.63, 0.17), R=rot((0, 1, 0), s * 16), k=0.10, cut=True)
    d.ell((-0.90, 0.46, 0.12), (0.13, 0.09, 0.3), k=0.03, cut=True)
    d.ell((0, -0.74, 0.1), (0.16, 0.16, 0.3), k=0.10, cut=True)        # planned flaw: a nick in the rim
    dm = d.mesh(0.022)
    dm.v = dm.v @ Rz.T + O
    dm.n = dm.n @ Rz.T

    def dish(P):
        q = (P.p - O) @ Rz
        x, y, z = np.abs(q[:, 0]), q[:, 1], q[:, 2]
        e = np.minimum(((x - 0.31) / 0.63) ** 2, (x < 0.31) * 0.0 + (x >= 0.31) * 9) + ((y - 0.08) / 0.63) ** 2
        th = np.arctan2(y + 0.10, x + 0.02)
        rr = np.hypot(x, y + 0.10)
        out = P.full("feather")
        ray = np.sin(th * 19 + 0.6 * np.sin(rr * 9))
        P.pick(out, (ray > 0.15) & (rr > 0.20) & (rr < 0.74 + 0.08 * np.sin(th * 7)), "band")                 # stiff feathers run out from the beak
        P.pick(out, (np.abs(rr - 0.47 - 0.03 * np.sin(th * 9)) < 0.022) & (ray < 0.6), "rim")                 # one dark ring, like a growth line
        front = (z > 0.15 - 0.20 * x) & (e < 0.88)
        P.pick(out, ~front, "rim")
        P.pick(out, front & (np.hypot((x - 0.70) / 0.23, (y - 0.20) / 0.19) < 1), "rim")                     # dark field round each eye
        return P.pick(out, (x < 0.012) & (z > 0.0) & (y < 0.62), "ink")
    a.add(dm, dish, name="dish", gloss=0.2)
    w = lambda x, y, z: O + Rz @ V(x, y, z)
    for s in (-1, 1):
        c = w(s * 0.70, 0.20, 0.27)
        a.add(ball(c, 0.105, Rz @ look((s * 0.42, 0.0, 0.9))), eye_ring("iris", 0.46, 0.20), gloss=1.4, group=f"eye{s}")
        a.add(loft([w(s * 0.55, 0.32, 0.30), w(s * 0.70, 0.36, 0.33), w(s * 0.84, 0.28, 0.27)], [0.02, 0.045, 0.02], [0.02, 0.035, 0.02], n=10, m=8), "rim", group=f"brow{s}")
    a.add(loft([w(0, 0.02, 0.19), w(0, -0.10, 0.31), w(0, -0.25, 0.27)], [0.07, 0.065, 0.006], [0.06, 0.07, 0.006], n=12, m=10), "rim", gloss=1.2, group="beak")

    # Wings: held open and tipped, so the soft fringed edge shows. Three layers of feathers over a slim arm.
    for s in (-1, 1):
        sh = V(s * 0.40, 1.48, -0.10)
        if hero:
            wr, tip = V(s * 1.08, 1.92 + 0.10 * s, 0.10), V(s * 1.92, 2.36 + 0.16 * s, -0.12)
            hang = V(0, -0.80, -0.55)
        else:
            wr, tip = V(s * 1.10, 1.64, 0.04), V(s * 2.00, 1.50, -0.16)
            hang = V(0, -0.86, -0.50)
        arm = Blob(0.08).chain([sh, wr, tip], [0.15, 0.10, 0.04]).mesh(0.03)
        a.add(arm, "feather", name=f"wing{s}", group=f"wing{s}")
        out = unit(tip - wr)
        n = 0
        for j in range(8):                      # primaries fan out round the wrist
            t = j / 7
            p0 = lerp(wr, tip, 0.12 * j)
            dd = unit(lerp(hang, out * 0.95 + hang * 0.22, t ** 1.15))
            L = (0.98 + 0.28 * math.sin(math.pi * (0.25 + 0.6 * t))) * (0.80 if (s < 0 and j == 5) else 1.0)
            m = tongue(p0 - unit(np.cross(dd, V(0, 0, 1))) * 0 + V(0, -0.03, -0.03 * j), dd, V(0, 0.45, 1), L, 0.155, thick=0.16, bend=(0, -0.06, -0.05), n=14, tag=rng.random())
            a.add(m, barred, name=f"prim{s}" if j == 3 else f"wing{s}", group=f"pr{s}{j}", rough=0.04)
        for j in range(7):                      # secondaries along the arm
            t = (j + 0.5) / 7
            p0 = lerp(sh, wr, t) + V(0, -0.04, -0.02)
            dd = unit(hang + V(s * 0.10 * (t - 0.3), 0, 0))
            m = tongue(p0, dd, V(0, 0.45, 1), 0.86 + 0.14 * t, 0.16, thick=0.16, bend=(0, -0.05, -0.05), n=14, tag=rng.random())
            a.add(m, barred, name=f"wing{s}", group=f"se{s}{j}", rough=0.04)
        for row, (L, wd, cnt, fz) in enumerate(((0.50, 0.13, 13, 0.05), (0.30, 0.11, 12, 0.10))):    # coverts
            for j in range(cnt):
                t = (j + 0.5) / cnt
                p0 = (lerp(sh, wr, t / 0.55) if t < 0.55 else lerp(wr, tip, (t - 0.55) / 0.45 * 0.8)) + V(0, 0.02, fz)
                dd = unit(hang + (out * 0.5 if t > 0.6 else 0) + V(0, 0, 0.12 * row))
                m = tongue(p0, dd, V(0, 0.45, 1), L * (1 - 0.3 * max(0, t - 0.6)), wd, thick=0.22, bend=(0, -0.04, 0.0), n=9, tag=rng.random())
                a.add(m, soft, name=f"wing{s}", group=f"co{s}{row}{j}", rough=0.04)

    # Tail: five broad feathers.
    for j in range(5):
        x = (j - 2) * 0.13
        m = tongue((x, 0.66, -0.46), (x * 0.9, -0.62, -0.72), (0, 1, -0.6), 0.74 - 0.05 * abs(j - 2), 0.15, thick=0.16, n=12, tag=rng.random())
        a.add(m, barred, name="tail", group=f"tail{j}", rough=0.04)

    # Legs: feathered trousers, four dark toes.
    for s in (-1, 1):
        fx = s * 0.24
        fz = 0.14 if (hero and s > 0) else 0.02
        leg = Blob(0.08).cone((s * 0.22, 0.66, 0.0), 0.22, (fx, 0.20, fz), 0.12)
        a.add(leg.mesh(0.028), lambda P: P.pick(P.full("feather"), (P.p[:, 1] * 9 % 1 < 0.3), "band"), name=f"leg{s}", group=f"leg{s}", rough=0.08)
        foot = Blob(0.03)
        for dx, dz, L in ((-0.13, 0.22, 1.0), (0.0, 0.28, 1.0), (0.13, 0.22, 1.0), (0.02, -0.20, 0.8)):
            foot.chain([(fx, 0.12, fz), (fx + dx * 0.6 * L, 0.075, fz + dz * 0.6), (fx + dx * L, 0.045, fz + dz)], [0.060, 0.048, 0.036])
        foot.ground()
        a.add(foot.mesh(0.018), "rim", name=f"leg{s}", group=f"foot{s}", gloss=0.6)
        for dx, dz in ((-0.13, 0.22), (0.0, 0.28), (0.13, 0.22)):
            c = V(fx + dx, 0.05, fz + dz)
            a.add(loft([c, c + V(dx * 0.3, 0.02, 0.07), c + V(dx * 0.4, -0.04, 0.11)], [0.03, 0.022, 0.004], n=6, m=7), "ink", group=f"cl{s}{dx}", line=False)
    return a
