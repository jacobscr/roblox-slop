from starsea_kit import *

INFO = dict(
    name="Flarepup", rarity="selten", kind="Schwimmer, Verfolger mit vier Paddeln", dark=True,
    air=("#86b9cf", "#2c4f6e", "#0b1428"),
    labels=dict(fur="Fell", chest="Brust, Paddelkanten", muzzle="Schnauze", ice="Kometeneis", glow="Mähne (Signal)"),
    profile=["Ein Jäger zwischen Seelöwe und Otter, mit langem Hals, spitzer Schnauze und vier kräftigen Paddeln.",
             "Vom Scheitel bis zum Rücken stehen Hautzungen mit dunkler Wurzel, unter ihnen tritt heißes Gas aus und schiebt.",
             "Es jagt Kometen in engen Bögen, bremst mit allen vier Paddeln und trägt in weichen Lippen einen Eisbrocken heran, den es erst beim dritten Mal hergibt."],
    mark="Die Mähne brennt: sechs glühende Hautzungen vom Scheitel bis zum Rücken, die man schon von weitem flackern sieht.",
    motion=[("Mähne aus sechs Zungen", "Flackert von vorn nach hinten, bei Neugier schneller, bei Scheu erlischt sie."),
            ("Vier Paddel", "Vorn rudern sie, hinten steuern sie. Zum Bremsen stellen sich alle vier quer."),
            ("Langer Hals, Unterkiefer", "Der Kopf legt sich schief, die Lippen halten das Eis, ohne es zu zerdrücken.")],
    fit=(2, 5.0),
    sizes=[("Rumpf mit Hals und Kopf", "body"), ("Kopf", (0.62, 0.60, 1.10)), ("Mähnenzunge, größte", "mane0"), ("Paddel vorn", "pf1"),
           ("Paddel hinten", "ph1"), ("Schwanz", "tail"), ("Eisbrocken", (0.48, 0.40, 0.44))],
    catch=dict(cover="eis", text="Zwischen den Eisbrocken flackert es rot. Ein spitzer Kopf taucht auf und legt dir ein Stück Eis hin.",
               yaw=36, pitch=6, size=1.1, sink=0.30, edge=0.30, gap=0.6, seed=7),
    hero=dict(yaw=42, pitch=8, eye=15))


def build(pose):
    a = Animal(dict(fur="#433532", chest="#A9805F", muzzle="#231B1C", ice="#BFE4F2"), glow="#FF5E3A")
    hero = pose == "hero"
    rng = np.random.default_rng(31)

    # Head frame: sits on the long neck, nose a little down. In the hero pose it tilts, curious.
    Hc = V(0.10, 2.42, 1.92) if hero else V(0, 2.40, 1.95)
    T = (rot((0, 1, 0), 20) @ rot((0, 0, 1), -16) @ rot((1, 0, 0), 6)) if hero else rot((1, 0, 0), 14)
    h = lambda x, y, z: Hc + T @ V(x, y, z)
    nb = h(0, -0.06, -0.26)
    neck = [V(0, 1.45, 0.85), V(0.03 if hero else 0, 1.86, 1.32), V(0.06 if hero else 0, 2.18, 1.58), nb]

    b = Blob(0.20)
    b.ell((0, 1.20, 0.10), (0.60, 0.56, 1.05))
    b.ell((0, 1.10, 0.62), (0.57, 0.56, 0.56))                                  # deep chest
    b.ell((0.40, 1.20, 0.58), (0.26, 0.30, 0.36), both=True)                    # shoulders
    b.cone((0, 1.16, -0.70), 0.48, (0, 1.10, -1.80), 0.20)
    b.ell((0.28, 1.12, -1.30), (0.20, 0.24, 0.30), both=True)                   # hips
    b.chain(neck, [0.47, 0.33, 0.265, 0.24], k=0.14)
    b.ell(h(0, 0, 0), (0.255, 0.235, 0.32), R=T, k=0.08)
    b.cone(h(0, -0.02, 0.20), 0.175, h(0, -0.075, 0.70), 0.060, k=0.07)         # pointed muzzle
    b.ell(h(0, -0.045, 0.74), (0.070, 0.055, 0.06), R=T, k=0.03)                # nose
    for s in (-1, 1):
        b.ell(h(s * 0.135, 0.115, 0.16), (0.085, 0.07, 0.11), R=T, k=0.05)      # brow
        b.cone(h(s * 0.21, 0.10, -0.12), 0.055, h(s * 0.30, 0.19 if s > 0 else 0.15, -0.22), 0.028 if s > 0 else 0.04, k=0.04)   # small ears, one with a piece missing

    def coat(P):
        x, y, z = P.rest.T
        q = (P.rest - Hc) @ T
        n = noise(P.rest, (7, 7, 3), 2) - 0.5
        head = np.linalg.norm(q, axis=1) < 0.95
        out = P.full("fur")
        P.pick(out, (y < 1.00 + 0.16 * n + 0.10 * np.clip(z, -2, 1)) & (z < 1.45), "chest")                   # belly
        ax = 0.85 + (y - 1.45) * 1.02
        P.pick(out, (z - ax > 0.14 + 0.12 * n) & (y > 1.0) & (y < 2.45) & ~(head & (q[:, 1] > -0.10)), "chest")   # chest and throat
        P.pick(out, head & (q[:, 2] > 0.34 + 0.10 * n) & (q[:, 1] > -0.13), "muzzle")
        P.pick(out, head & (q[:, 2] > 0.18) & (q[:, 1] < -0.105) & (q[:, 1] > -0.128), "ink")                  # lip line
        return out
    a.add(b.mesh(0.034), coat, name="body", group="body", rough=0.07, grain=(9, 9, 3), gloss=0.6)

    # Lower jaw with soft lips; it holds the ice without biting.
    gape = 15 if hero else 0
    J = rot(T @ V(1, 0, 0), gape)
    hinge = h(0, -0.10, 0.06)
    jw = lambda x, y, z: hinge + J @ (h(x, y, z) - hinge)
    jb = Blob(0.05).cone(jw(0, -0.135, 0.10), 0.115, jw(0, -0.155, 0.60), 0.050).ell(jw(0, -0.135, 0.60), (0.062, 0.035, 0.06), R=J @ T, k=0.03)
    a.add(jb.mesh(0.018), lambda P: P.pick(P.full("chest"), ((P.rest - Hc) @ T)[:, 2] > 0.46, "muzzle"), name="jaw", group="jaw", rough=0.05)
    if hero:
        ic = jw(0, -0.045, 0.80)
        ib = Blob(0.02).ell(ic, (0.27, 0.22, 0.25))
        for d_, k in (((1, 0.4, 0.2), 0.17), ((-1, 0.2, 0.3), 0.18), ((0.1, 1, 0.1), 0.15), ((0.2, -1, 0.1), 0.14), ((0.3, 0.2, 1), 0.17), ((-0.2, 0.3, -1), 0.16), ((0.8, -0.5, -0.6), 0.16), ((-0.7, 0.7, 0.5), 0.16)):
            dn = unit(V(*d_))
            cut(ib, dn, ic @ dn + k)
        a.add(ib.mesh(0.016), lambda P: P.pick(P.full("ice"), noise(P.rest, 14, 1) > 0.80, "shine"), name="ice", group="ice", gloss=2.0)

    for s in (-1, 1):
        c = h(s * 0.168, 0.065, 0.215)
        a.add(ball(c, 0.066, T @ look((s * 0.50, 0.12, 0.86)), n=16), eye_ring("chest", 0.50, 0.25), name=f"eye{s}", group=f"eye{s}")
        for j in range(3):                                                         # whiskers
            p0 = h(s * 0.11, -0.07 + 0.03 * j, 0.50 - 0.05 * j)
            d = T @ unit(V(s * 1.0, -0.25 + 0.22 * j, -0.15 - 0.1 * j))
            a.add(loft([p0, p0 + d * 0.20 + V(0, -0.02, 0), p0 + d * 0.40 + V(0, -0.07, 0)], [0.011, 0.008, 0.003], n=10, m=6), "chest", group=f"wh{s}{j}", line=False)

    # Four paddles: long blades with finger ridges, pale along the edge.
    def blade(P):
        cs = np.cos(2 * np.pi * P.u)
        out = P.full("fur")
        P.pick(out, (np.abs((cs * 1.9 + 0.5) % 1 - 0.5) < 0.07) & (P.v > 0.42) & (P.v < 0.93), "muzzle")
        return P.pick(out, (np.abs(cs) > 0.86 - 0.30 * smooth(0.7, 1.0, P.v)) & (P.v > 0.22), "chest")
    for s in (-1, 1):
        if hero:            # braking: all four set across the stream
            f = [V(s * 0.46, 1.08, 0.62), V(s * 0.98, 0.98, 0.78), V(s * 1.42, 0.70, 0.96), V(s * 1.66, 0.28 + 0.2 * s, 1.02)]
            r = [V(s * 0.30, 1.02, -1.34), V(s * 0.72, 0.86, -1.50), V(s * 1.10, 0.52, -1.52), V(s * 1.28, 0.16, -1.40)]
            upf, upr = (0, 0.25, 1), (0, 0.2, 1)
        else:
            f = [V(s * 0.46, 1.05, 0.62), V(s * 0.90, 0.80, 0.46), V(s * 1.20, 0.46, 0.02), V(s * 1.32, 0.14, -0.52)]
            r = [V(s * 0.30, 1.02, -1.34), V(s * 0.62, 0.84, -1.72), V(s * 0.86, 0.60, -2.20), V(s * 0.98, 0.40, -2.66)]
            upf, upr = (s * 0.5, 1, 0.3), (s * 0.35, 1, 0.1)
        a.add(loft(f, [0.17, 0.25, 0.31, 0.04], [0.14, 0.085, 0.05, 0.02], up=upf, n=40, m=26), blade, name=f"pf{s}", group=f"pf{s}", rough=0.05, gloss=0.6)
        a.add(loft(r, [0.14, 0.20, 0.25, 0.03], [0.12, 0.07, 0.045, 0.02], up=upr, n=36, m=26), blade, name=f"ph{s}", group=f"ph{s}", rough=0.05, gloss=0.6)

    # Tail: short and flat, an otter's rudder.
    sw = 0.45 if hero else 0.0
    tp = [V(0, 1.10, -1.70), V(0.10 * sw, 1.04, -2.10), V(0.40 * sw, 0.98, -2.50), V(0.85 * sw, 0.96, -2.82)]
    a.add(loft(tp, [0.20, 0.24, 0.19, 0.02], [0.17, 0.10, 0.06, 0.02], n=30, m=22), lambda P: P.pick(P.full("fur"), np.sin(2 * np.pi * P.u) < -0.55, "chest"), name="tail", group="tail", rough=0.06)

    # Mane: six tongues of skin, dark at the root, glowing where the gas runs under them.
    big = 1.22 if hero else 1.0
    seats = [(h(0, 0.19, 0.04), T @ unit(V(0, 0.80, -0.60)), 0.88, 0.10), (h(0, 0.16, -0.24), T @ unit(V(0, 0.64, -0.77)), 0.80, -0.14),
             (V(0, 2.20, 1.26), unit(V(0, 0.58, -0.81)), 0.72, 0.12), (V(0, 1.95, 0.84), unit(V(0, 0.60, -0.80)), 0.48, -0.16),
             (V(0, 1.80, 0.34), unit(V(0, 0.52, -0.85)), 0.62, 0.10), (V(0, 1.76, -0.22), unit(V(0, 0.44, -0.90)), 0.46, -0.08)]
    for i, (p0, d, L, lean) in enumerate(seats):
        L *= big
        sd = V(1, 0, 0) * lean * (1.5 if hero else 1.0)
        wob = (0.16 * math.sin(i * 2.1 + 1.0)) if hero else 0.08 * math.sin(i * 2.1)
        bk = -unit(np.cross(V(1, 0, 0), d))                                      # towards the rear, square to the tongue
        pts = [p0 - d * 0.10, p0 + d * L * 0.32 + sd * 0.25 - bk * 0.07 * L, p0 + d * L * 0.66 + sd * 0.8 - bk * (0.04 - wob) * L, p0 + d * L * 0.94 + sd * 1.1 + bk * (0.14 + wob) * L, p0 + d * L * 1.12 + sd * 0.8 + bk * (0.06 + 1.2 * wob) * L]
        w = 0.25 * (0.60 + 0.40 * L)

        def tongue(P, i=i):
            teeth = 0.15 + 0.07 * np.sin(2 * np.pi * P.u * 6 + i) + 0.05 * np.sin(2 * np.pi * P.u * 15)
            out = P.full("glow")
            P.pick(out, P.v < teeth + 0.06, "muzzle")
            return P.pick(out, P.v < teeth, "fur")
        a.add(loft(pts, [w * 0.70, w, w * 0.80, w * 0.42, 0.0], [w * 0.55, w * 0.62, w * 0.42, w * 0.20, 0.0], up=d + V(0, 0.3, 0.6), n=30, m=22), tongue, name=f"mane{i}", group=f"mane{i}")
        if i < 5:            # a small lick of skin between two tongues
            q0 = lerp(p0, seats[i + 1][0], 0.55) + V(-0.05 * np.sign(lean), -0.03, 0)
            dd = unit(lerp(d, seats[i + 1][1], 0.5) + V(-lean, 0, -0.25))
            l2 = 0.30 * big
            a.add(loft([q0 - dd * 0.08, q0 + dd * l2 * 0.5, q0 + dd * l2 + bk * 0.08], [0.075, 0.07, 0.0], [0.055, 0.04, 0.0], up=dd + V(0, 0.3, 0.6), n=14, m=14),
                  lambda P: P.pick(P.full("glow"), P.v < 0.30 + 0.1 * np.sin(2 * np.pi * P.u * 5), "fur"), name="lick", group=f"lick{i}")
    a.lamp(h(0, 0.75, -0.35), 1.0, 0.8)
    a.lamp(V(0, 2.55, 0.95), 1.0, 0.7)
    a.lamp(V(0, 2.25, -0.25), 0.9, 0.6)

    if hero:
        turn(a, rot((0, 0, 1), 7) @ rot((1, 0, 0), -12), about=(0, 1.2, 0))
        dust(a, rng, 30, (-0.6, 2.0, -1.8), (0.6, 3.8, 1.6), (0.007, 0.018))
    return settle(a)
