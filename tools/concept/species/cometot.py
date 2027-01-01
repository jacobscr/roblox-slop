from starsea_kit import *

INFO = dict(
    name="Cometot", rarity="ungewöhnlich", kind="Schwimmer, Kometenlarve", dark=True,
    air=("#3f6f86", "#1e3550", "#0a1226"),
    labels=dict(head="Kopf", veil="Schleier vorn", tail="Schleier hinten", glow="Kern in der Kehle"),
    profile=["Eine Larve mit festem, heißem Kopf und vier Hautschleiern, die dreimal so lang sind wie der Körper.",
             "Durch die dünne Kehlhaut scheint der Kern, zwei Knospen an den Seiten zeigen, wo später Flossen wachsen.",
             "Die Schleier sind löchrig und ausgefranst und verlieren ständig Staub. In jeder Kurve überholen sie den Kopf und ziehen ihn herum."],
    motion=[("Vier Schleier, je drei Gelenke", "Laufen dem Kopf nach, jeder schwingt in eigenem Takt."),
            ("Kern in der Kehle", "Glimmt ruhig, wird bei Neugier heller."),
            ("Zwei Flossenknospen", "Rudern eifrig und bewirken fast nichts.")],
    fit=(2, 5.4), ship=True,
    sizes=[("Kopf", "head"), ("Kehle mit Kern", (0.62, 0.40, 0.72)), ("Schwanzwurzel", (0.60, 0.60, 0.95)), ("Schleier oben", "veil0"),
           ("Schleier unten", "veil2"), ("Flossenknospe", "bud1"), ("Auge", "eye1")],
    catch=dict(cover="eis", text="Hinter dem Eis glimmt ein kleines Licht. Erst kommt der runde Kopf hervor, viel später der Rest der Schleier.",
               yaw=34, pitch=6, size=1.2, sink=0.20, edge=0.26, gap=0.8, seed=4),
    hero=dict(yaw=40, pitch=12, eye=15))

# Four veils: angle around the tail root, length, width, own beat.
VEILS = [(78, 4.15, 0.40, 0.0, 11), (168, 3.35, 0.32, 1.9, 23), (252, 3.95, 0.38, 3.4, 37), (338, 3.10, 0.31, 5.0, 41)]
ROOT = -0.66


def build(pose):
    a = Animal(dict(head="#7E3539", veil="#C9683A", tail="#E6C07F"), glow="#FFF0C4")
    hero = pose == "hero"
    rng = np.random.default_rng(5)

    # Head: a firm round capsule, brow over the eyes, a thin skinned throat pouch below.
    b = Blob(0.16)
    b.ell((0, 0.02, 0.02), (0.50, 0.49, 0.55))
    b.ell((0, 0.20, 0.30), (0.36, 0.20, 0.22), k=0.12)                    # brow
    b.ell((0, -0.10, 0.40), (0.27, 0.19, 0.18), k=0.10)                   # blunt lips
    b.ell((0, -0.36, 0.02), (0.29, 0.24, 0.36), k=0.08)                   # throat pouch
    b.cone((0, 0.02, -0.25), 0.42, (0, 0.02, ROOT), 0.27, k=0.12)
    b.ell((0, 0.02, ROOT), (0.31, 0.31, 0.085), k=0.035)                  # collar the veils grow from
    b.chain([(0, 0.02, ROOT), (0, 0.03, -1.05), (0, 0.02, -1.50)], [0.24, 0.13, 0.05], k=0.08)

    def skull(P):
        x, y, z = P.rest.T
        n = noise(P.rest, 7, 3) - 0.5
        out = P.full("head")
        P.pick(out, z < -0.40 + 0.10 * n - 0.10 * np.cos(np.arctan2(y, x) * 4), "veil")      # hot towards the tail
        P.pick(out, (np.abs(z - ROOT) < 0.035), "head")
        P.pick(out, z < -1.12 + 0.1 * n, "tail")
        # Throat: the core shines through between ribs of skin.
        e = (x / 0.27) ** 2 + ((z - 0.03) / 0.36) ** 2
        low = y < -0.335
        P.pick(out, low & (e < 1.0), "veil")
        rib = np.abs(((z + 0.02) * 6.2) % 1 - 0.5) < 0.17
        P.pick(out, low & (e < 0.72) & ~rib & (np.abs(x) > 0.016), "glow")
        # Mouth: a short fold, no smile. Skull seam over the top.
        P.pick(out, (np.abs(y + 0.135 + 0.15 * x * x) < 0.011) & (z > 0.30) & (np.abs(x) < 0.19), "ink")
        seam = np.abs(x - 0.022 * np.sin(z * 17)) < 0.009
        P.pick(out, seam & (y > 0.25) & (z < 0.30) & (z > -0.36), "ink")
        return out
    a.add(b.mesh(0.022), skull, name="head", group="head", gloss=0.9, rough=0.05)
    a.lamp(V(0, -0.72, 0.05), 0.75, 0.9)
    a.lamp(V(0, -0.50, 0.55), 0.45, 0.6)

    for s in (-1, 1):
        c = V(s * 0.262, 0.105, 0.405)
        a.add(ball(c, 0.088, look((s * 0.45, 0.10, 0.9)), n=16), eye_bead, name=f"eye{s}", group=f"eye{s}")
        # Fin buds: two stubs that paddle to no effect.
        sw = (0.16 if s > 0 else -0.10) if hero else 0.0
        p = [V(s * 0.40, -0.17, -0.12), V(s * 0.58, -0.27 + sw, -0.22), V(s * 0.70, -0.33 + 2 * sw, -0.40)]
        a.add(loft(p, [0.10, 0.125, 0.03], [0.075, 0.05, 0.02], up=(0, 1, 0.3), n=16, m=14),
              lambda P: P.pick(P.full("head"), P.v > 0.62, "veil"), name=f"bud{s}", group=f"bud{s}", gloss=0.6)

    # Veils: cupped bands of skin with holes and torn ends.
    for i, (deg, L, W, ph, seed) in enumerate(VEILS):
        r = np.random.default_rng(seed)
        t = math.radians(deg)
        o, q = V(math.cos(t), math.sin(t), 0), V(-math.sin(t), math.cos(t), 0)
        bend = ((0.34, 0.27, 0.40, 0.21)[i] if hero else (0.012, -0.02, 0.016, -0.014)[i])
        n = 9
        pts = []
        for j in range(n):
            f = j / (n - 1)
            d = f * L
            rad = 0.24 + 0.40 * smooth(0.0, 0.22, f) + 0.17 * math.sin(f * (5.2 + i * 0.7) + ph) * f
            drift = 0.30 * math.sin(f * (4.1 - 0.5 * i) + ph * 1.7) * f
            off = o * rad + q * drift
            off = V(off[0] * 0.70, off[1] * (1.0 if off[1] > 0 else 0.85), 0)
            # The whole train swings round in an arc.
            if abs(bend) > 1e-6:
                phi = bend * d
                cx, cz = (1 - math.cos(phi)) / bend, -math.sin(phi) / bend
                ox = off[0]
                p = V(cx + ox * math.cos(phi), off[1] + (0.10 * d * math.sin(d * 0.8 + ph) if hero else 0), ROOT + cz - ox * math.sin(phi))
            else:
                p = V(off[0], off[1], ROOT - d)
            if hero:                                  # the arc rises, so that it reads from the side
                p = V(0, 0.02, ROOT) + rot((0, 0, 1), 62) @ (p - V(0, 0.02, ROOT))
            pts.append(p)
        NC = 160
        c = spline(pts, NC)
        _, side, top = frames(c, rot((0, 0, 1), 62) @ o if hero else o)
        kn = 11
        knots = np.linspace(0, 1, kn)
        ends = np.where(np.arange(kn) % 2 == 1, r.uniform(0.86, 1.0, kn), r.uniform(0.50, 0.80, kn))
        ends[0], ends[-1] = 0.62, 0.58
        tw0, fq = r.uniform(-0.5, 0.5), r.uniform(2.1, 3.0)

        def band(u, v, c=c, side=side, top=top, W=W, ends=ends, knots=knots, ph=ph, tw0=tw0, fq=fq):
            ue = u * np.interp(v, knots, ends)
            k = ue * (NC - 1)
            at = lambda arr: np.stack([np.interp(k, np.arange(NC), arr[:, m]) for m in range(3)], -1)
            x = 2 * v - 1
            w = W * (0.30 + 0.70 * smooth(0.0, 0.16, ue)) * (1 + 0.22 * np.sin(ue * 7 + ph))
            tw = tw0 + 1.5 * np.sin(ue * fq + ph)                                            # the band rolls as it trails
            cup = 0.30 * W * (1 - x * x) * (1 - 0.5 * ue)
            rip = W * (0.10 + 0.30 * ue) * np.sin(ue * 21 + ph * 3 + 1.4 * x) * (0.35 + 0.65 * x * x)
            return at(c) + at(side) * (x * w * np.cos(tw))[:, None] + at(top) * (x * w * np.sin(tw) + cup + rip)[:, None]
        m = skin(band, 170, 34)
        # Holes: eaten through by dust, more towards the end.
        u, v = m.uv.T
        f1, f2, cid = cells(np.stack([u * 6.5, v * 1.9, np.full(len(u), i * 3.3)], -1), 1.0, seed)
        hole = (f1 < 0.33 + 0.20 * cid * smooth(0.22, 0.9, u)) & (u > 0.24) & (u < 0.95) & (np.abs(v - 0.5) < 0.40) & (cid > 0.30)
        m.f = m.f[~hole[m.f].all(1)]

        def cloth(P, i=i, ph=ph):
            n = noise(np.stack([P.v * 16, P.u * 2.2, np.full(len(P.u), i * 5.0)], -1), 1.0, 4)
            out = P.full("veil")
            P.pick(out, P.u + 0.34 * (n - 0.5) > 0.50, "tail")                               # pale streaks run forward
            ray = np.abs((P.v * 7 + 0.5) % 1 - 0.5) < 0.055
            P.pick(out, ray & (P.u < 0.30 + 0.25 * n), "head")                               # fin rays near the root
            P.pick(out, ray & (P.u > 0.55) & (P.u < 0.80 + 0.2 * n), "veil")
            return P.pick(out, P.u < 0.035, "head")
        a.add(m, cloth, name=f"veil{i}", group=f"veil{i}", rough=0.04)

    if hero:
        turn(a, rot((0, 1, 0), -14) @ rot((0, 0, 1), 10) @ rot((1, 0, 0), -8))
        lo, hi = a.bounds()
        dust(a, rng, 46, (lo[0], lo[1], lo[2]), (hi[0], hi[1], hi[2] - 1.6), (0.007, 0.02))
    return settle(a)
