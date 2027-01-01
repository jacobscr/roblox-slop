from ink import *
from cold import *

INFO = dict(
    name="Flurrbo", rarity="gewöhnlich", kind="Läufer, marderartiger Roller",
    air=("#c4d0d8", "#93a7b5", "#5d7284"),
    labels=dict(fur="Fell", dusk="Bauch, Stirn", dark="Schnauze, Krallen", paw="Pfoten (Signal)"),
    profile=["Ein schlanker Schneemarder mit krummem Rücken, kurzen Grabbeinen und einem runden Fettschwanz.",
             "Sein dichtes Fell hält Schnee fest, darum rollt er sich am Hang ein und kommt unten als Schneekugel an, der Schwanz dient dabei als Kissen.",
             "Unten platzt der Schnee ab, er schüttelt sich und läuft im Buckelgalopp sofort wieder hinauf."],
    motion=[("Rumpf vorn und hinten", "Knickt in der Mitte: Buckelgalopp, Aufrichten und Einrollen kommen aus diesem einen Gelenk."),
            ("Hals und Kopf", "Reckt sich beim Aufstehen senkrecht nach oben, die Schnauze wittert im Kreis."),
            ("Fettschwanz", "Stützt beim Stehen wie ein drittes Bein, liegt beim Rollen unter dem Kopf.")],
    fit=(1, 1.8), sizes=[("Rumpf mit Hals und Kopf", "body"), ("Kopf", (0.42, 0.40, 0.62)), ("Schwanz", "tail"), ("Vorderbein", "leg1f"), ("Hinterbein", "leg1h"), ("Ohr", (0.16, 0.18, 0.06))],
    catch=dict(cover="schnee", text="Hinter der Wehe reckt sich ein langer Hals. Der Marder steht auf den Hinterbeinen und wittert, die roten Pfoten hängen vor der Brust.", yaw=30, pitch=5, size=1.12, sink=0.50, edge=0.40, at=0.5),
    hero=dict(yaw=40, pitch=8), headroom=300, floor=200)


def build(pose):
    a = Animal(dict(fur="#D9CDB8", dusk="#9A8E80", dark="#4B5665", paw="#B2543A"))
    hero = pose == "hero"
    rng = np.random.default_rng(3)
    if hero:       # up on the hind legs, neck stretched, head turned a little
        sp = [V(0, 0.50, -0.30), V(0, 0.92, -0.16), V(0.02, 1.42, -0.06), V(0.05, 1.90, 0.04), V(0.08, 2.28, 0.10)]
        rad = [0.30, 0.33, 0.29, 0.24, 0.165]
        HEAD, fwd = V(0.12, 2.50, 0.20), unit(V(0.30, 0.10, 1))
        tail = [V(0, 0.42, -0.50), V(0.06, 0.26, -0.86), V(0.14, 0.24, -1.22)]
    else:          # standing with the back arched, head carried high
        sp = [V(0, 0.52, -0.86), V(0, 1.00, -0.50), V(0, 1.12, -0.02), V(0, 0.72, 0.46), V(0.02, 1.12, 0.70)]
        rad = [0.27, 0.31, 0.30, 0.25, 0.165]
        HEAD, fwd = V(0.05, 1.50, 0.82), unit(V(0.42, -0.10, 1))
        tail = [V(0, 0.46, -1.06), V(0.04, 0.40, -1.38), V(0.10, 0.36, -1.70)]
    side = unit(np.cross(V(0, 1, 0), fwd))
    upv = np.cross(fwd, side)
    F = np.stack([side, upv, fwd], -1)

    b = Blob(0.12)
    b.chain(sp, rad)
    b.cone(sp[-1], 0.165, HEAD - fwd * 0.06, 0.17, k=0.06)
    b.ell(HEAD, (0.20, 0.185, 0.23), R=F, k=0.05)
    b.cone(HEAD + fwd * 0.12 - upv * 0.03, 0.125, HEAD + fwd * 0.40 - upv * 0.075, 0.062, k=0.05)       # pointed muzzle
    NOSE = HEAD + fwd * 0.44 - upv * 0.07

    def coat(P):
        out = P.full("fur")
        n = noise(P.p, (7, 7, 7)) - 0.5
        h = (P.p - HEAD) @ F
        # belly: the underside, seen along the spine
        c = spline(sp, 40)
        i = np.argmin(np.linalg.norm(P.p[:, None] - c[None], axis=2), 1)
        t = unit(np.gradient(c, axis=0))[i]
        low = unit(np.cross(np.cross(t, V(0, 0, 1) if hero else V(0, -1, 0)), t))
        low = low if hero else low
        d = ((P.p - c[i]) * low).sum(1)
        P.pick(out, (d > 0.13 + 0.08 * n) & (np.linalg.norm(h, axis=1) > 0.3), "dusk")
        P.pick(out, (h[:, 1] > 0.085 + 0.05 * n) & (np.abs(h[:, 0]) < 0.11 + 0.10 * h[:, 2]) & (h[:, 2] > -0.12) & (np.linalg.norm(h, axis=1) < 0.42), "dusk")   # brow blaze
        P.pick(out, (h[:, 2] > 0.27 + 0.04 * n) & (np.linalg.norm(h, axis=1) < 0.6), "dark")
        return out
    body = b.mesh(0.024)
    a.add(body, coat, name="body", rough=0.08, grain=(9, 9, 9))
    a.add(ball(NOSE, (0.05, 0.042, 0.04), R=F, n=12), "ink", gloss=2, group="nose")

    # Tail: a round store of fat, thin at the root.
    tb = Blob(0.08).chain(tail, [0.10, 0.18, 0.25])
    tm = tb.mesh(0.024)
    a.add(tm, lambda P: P.pick(P.full("fur"), np.linalg.norm(P.p - tail[-1], axis=1) < 0.20 + 0.08 * (noise(P.p, 9) - 0.5), "dusk"), name="tail", rough=0.08)

    # Eyes and ears. One ear has a notch.
    for s in (-1, 1):
        c = HEAD + F @ V(s * 0.150, 0.055, 0.125)
        R = look(F @ V(s * 0.80, 0.15, 0.55), up=upv)
        a.add(ball(c, 0.041, R), eye_bead, gloss=1.5, group=f"eye{s}")
        e0 = HEAD + F @ V(s * 0.135, 0.15, -0.09)
        def ear(u, v, s=s, e0=e0):
            x = (u - 0.5) * 2
            w = 0.095 * np.sqrt(np.clip(1 - v ** 2.2, 0, 1)) * (0.85 + 0.3 * v)
            hgt = 0.13 * v
            notch = (0.05 * np.exp(-((x - 0.45) / 0.22) ** 2) * (v > 0.7)) if s < 0 else 0
            p = np.stack([s * 0.03 * v + x * w, hgt - notch, -0.03 * v + 0.05 * (1 - x * x) * v - 0.02], -1)
            return e0 + p @ (F @ rot((0, 0, 1), -s * 22)).T
        a.add(skin(ear, 14, 10), lambda P: P.pick(P.full("fur"), (np.abs(P.u - 0.5) < 0.26) & (P.v < 0.78) & ~P.back, "dusk"), group=f"ear{s}")

    # Whiskers as three flat blades a side.
    for s in (-1, 1):
        for j in range(3):
            p = HEAD + F @ V(s * 0.075, -0.075 + 0.012 * j, 0.32)
            a.add(tongue(p, F @ V(s, 0.12 - 0.22 * j, -0.12), upv, 0.26 - 0.03 * j, 0.012, thick=0.6), "dark", group=f"wh{s}", line=False)

    # Legs: short, strong, red digging paws with dark claws.
    def leg(name, hip, knee, ank, toe_dir, r=(0.16, 0.10, 0.075), grounded=True):
        L = Blob(0.06).cone(hip, r[0], knee, r[1]).cone(knee, r[1], ank, r[2])
        a.add(L.mesh(0.02), lambda P, k=ank: P.pick(P.full("fur"), np.linalg.norm(P.p - k, axis=1) < 0.10, "paw"), group=name, name=name, rough=0.07)
        td = unit(V(*toe_dir))
        sd = unit(np.cross(V(0, 1, 0), td)) if abs(td[1]) < 0.9 else V(1, 0, 0)
        Pw = Blob(0.04)
        Pw.ell(ank + td * 0.06, (0.085, 0.06, 0.10), R=look(td) if abs(td[1]) < 0.9 else None, k=0.03)
        for j in range(4):
            q = ank + td * 0.13 + sd * (j - 1.5) * 0.043
            Pw.cone(q, 0.034, q + td * 0.055, 0.03, k=0.015)
        if grounded:
            Pw.ground()
        a.add(Pw.mesh(0.014), "paw", group=name + "p", gloss=0.3)
        for j in range(4):
            q = ank + td * 0.19 + sd * (j - 1.5) * 0.045
            dn = V(0, -0.045, 0) if grounded else np.cross(sd, td) * -0.04
            a.add(loft([q, q + td * 0.07 + dn * 0.2, q + td * 0.12 + dn], [0.022, 0.018, 0.003], n=6, m=7), "dark", group=name + "c", line=False)

    if hero:
        for s in (-1, 1):
            leg(f"leg{s}h", V(s * 0.22, 0.52, -0.22), V(s * 0.36, 0.34, 0.10), V(s * 0.36, 0.075, -0.06), (s * 0.25, 0, 1), r=(0.24, 0.13, 0.085))
        # Front paws hang in front of the chest, one a little lower.
        leg("leg1f", V(0.20, 1.80, 0.12), V(0.27, 1.56, 0.38), V(0.22, 1.40, 0.50), (0.0, -1, 0.25), grounded=False)
        leg("leg-1f", V(-0.18, 1.80, 0.10), V(-0.26, 1.50, 0.34), V(-0.20, 1.28, 0.46), (0.05, -1, 0.2), grounded=False)
    else:
        for s in (-1, 1):
            dz = 0.10 if s > 0 else -0.08
            leg(f"leg{s}f", V(s * 0.19, 0.62, 0.50), V(s * 0.27, 0.34, 0.42 + dz), V(s * 0.27, 0.075, 0.52 + dz), (s * 0.12, 0, 1), r=(0.17, 0.11, 0.08))
            leg(f"leg{s}h", V(s * 0.20, 0.50, -0.80), V(s * 0.31, 0.34, -0.50 - dz), V(s * 0.29, 0.075, -0.72 - dz), (s * 0.15, 0, 1), r=(0.23, 0.12, 0.085))

    # Fur: dense short tufts lying back along the body, three sizes, a rough ridge on the hump.
    def fur(P):
        return P.pick(P.full("fur"), P.v > 0.86 + 0.1 * (P.tag - 0.5), "dusk")
    c = spline(sp, 40)
    tg = unit(np.gradient(c, axis=0))

    def flow(q, n):
        i = np.argmin(np.linalg.norm(c - q, axis=1))
        return -tg[i] + V(0, -0.35, 0)

    def keep(q):
        h = (q - HEAD) @ F
        return ((h[:, 2] < 0.02) | (np.linalg.norm(h, axis=1) > 0.62)) * 1.0
    for cnt, L, W, lift, sd in ((60, 0.24, 0.13, 0.26, 1), (130, 0.18, 0.095, 0.30, 2), (120, 0.13, 0.07, 0.34, 3)):
        p, nn = spread(body, cnt, keep, seed=sd)
        a.add(tufts(p, nn, flow, L, W, lift=lift, droop=0.05, seed=sd), fur, rough=0.04)
    p, nn = spread(tm, 46, seed=4)
    a.add(tufts(p, nn, lambda q, n: unit(tail[-1] - tail[0]) + V(0, -0.2, 0), 0.17, 0.10, lift=0.32, seed=5), fur, rough=0.04)
    # Cheek ruff and the crest along the hump.
    for s in (-1, 1):
        for j in range(4):
            p = HEAD + F @ V(s * 0.17, -0.06 - 0.03 * j, -0.02 - 0.04 * j)
            a.add(tongue(p, F @ V(s * 0.8, -0.5, -0.6), F @ V(s, 0, 0.5), 0.17 + 0.02 * j, 0.07, tag=rng.random()), fur)
    if not hero:
        for k, i in enumerate(range(9, 22, 2)):
            up_ = unit(V(0, 1, 0) - tg[i] * tg[i][1])
            r = np.interp(i / 39, np.linspace(0, 1, len(rad)), rad)
            L = (0.16, 0.22, 0.19, 0.09, 0.21, 0.17, 0.13)[k]
            a.add(tongue(c[i] + up_ * r * 0.9, up_ * 0.55 - tg[i], np.cross(tg[i], up_), L, 0.08, tag=rng.random()), fur)
    return a
