from ink import *
from cold import *

INFO = dict(
    name="Plungo", rarity="ungewöhnlich", kind="Schwimmer, Stoßtaucher mit Helmplatte",
    air=("#c9dbe4", "#94b3c4", "#4f7790"),
    labels=dict(back="Rücken", belly="Bauch", fin="Flossen", helm="Helmplatte (Signal)"),
    profile=["Ein fester, runder Stoßtaucher, der an Land auf zwei kräftigen Armflossen robbt.",
             "Auf der Stirn sitzt eine harte Platte, mit der er dünnes Eis von oben durchschlägt, und am Schwanz stehen vier Flossen über Kreuz.",
             "Er schiebt sich an den Rand, zählt sichtbar an und wirft sich ins Loch, und dass es kalt ist, merkt er jedes Mal neu."],
    motion=[("Rumpf auf den Armflossen", "Stemmt sich vorn hoch, wippt dreimal und kippt dann kopfüber nach vorn."),
            ("Helmplatte mit Kopf", "Senkt sich vor dem Sprung, bei Scheu zeigt nur noch die Platte zu dir."),
            ("Schwanzkreuz", "Die vier Flossen spreizen sich beim Anzählen und legen sich im Sprung an.")],
    fit=(1, 2.1), sizes=[("Rumpf mit Kopf", "body"), ("Helmplatte", "helm"), ("Armflosse", "arm1"), ("Schwanzflosse", "fin0"), ("Schwanzkreuz, ganz", (1.30, 1.20, 0.75))],
    catch=dict(cover="eisloch", pose="peek", text="Im Eisloch schnaubt es. Ein runder Kopf mit gelber Stirnplatte legt sich auf die Kante, die Augen schauen unter dem Rand hervor.", yaw=30, pitch=10, size=1.0, sink=0.52, edge=0.42, hole=0.34),
    hero=dict(yaw=40, pitch=10), headroom=360, floor=215)


def build(pose):
    a = Animal(dict(back="#244F78", belly="#C9D7DC", fin="#13304D", helm="#DCA23A"))
    hero, peek = pose == "hero", pose == "peek"
    rng = np.random.default_rng(2)
    pitch = 74 if peek else 42 if hero else 29
    R = rot((1, 0, 0), -pitch) @ rot((0, 1, 0), 14 if hero else 0)
    piv = V(0, 0.0, -0.55)
    HC = V(0, 0.80, 1.02)

    # Body: one thick bullet. The tail stalk bends up so the fins clear the ground.
    b = Blob(0.16)
    b.chain([(0, 1.00, -1.40), (0, 0.80, -1.05), (0, 0.72, -0.50), (0, 0.72, 0.15), (0, 0.76, 0.62)], [0.13, 0.36, 0.69, 0.72, 0.62])
    b.ell(HC, (0.50, 0.47, 0.50), k=0.10)
    b.cone(HC + V(0, -0.12, 0.30), 0.30, HC + V(0, -0.17, 0.56), 0.19, k=0.08)          # short blunt muzzle
    b.ell(HC + V(0.17, -0.22, 0.52), (0.14, 0.11, 0.12), k=0.04, both=True)             # whisker pads
    roll = [(0, 0.17, 0.47), (0.22, 0.13, 0.46), (0.45, 0.12, 0.20), (0.47, 0.15, -0.14), (0.28, 0.17, -0.46), (0, 0.20, -0.48)]      # a roll of skin grows over the rim of the plate
    roll = [HC + unit(V(*p) / V(0.50, 0.47, 0.50)) * V(0.50, 0.47, 0.50) * 1.01 for p in roll]
    for s in (-1, 1):
        b.chain([p * V(s, 1, 1) for p in roll], [0.075, 0.07, 0.075, 0.08, 0.075, 0.07], k=0.04)
    b.bump = lambda p: -0.018 * np.exp(-((p[..., 2] - 0.50) / 0.03) ** 2) * (p[..., 1] > 0.8) - 0.014 * np.exp(-((p[..., 2] - 0.38) / 0.03) ** 2) * (p[..., 1] > 0.9)   # neck folds
    body = b.mesh(0.03)

    def coat(P):
        x, y, z = P.rest.T
        n = noise(P.rest, (4, 4, 2.5)) - 0.5
        out = P.full("back")
        line = np.interp(z, [-1.6, -1.0, 0.0, 0.7, 1.2, 1.6], [0.95, 0.66, 0.50, 0.56, 0.62, 0.66])
        P.pick(out, y < line + 0.10 * n, "belly")
        f1, _, k = cells(P.rest, (3.6, 3.6, 2.4), 4)                                       # a few pale flecks along the flank
        P.pick(out, (f1 < 0.10 + 0.10 * k) & (k > 0.55) & (y > line + 0.08) & (y < line + 0.42) & (z < 0.6), "belly")
        P.pick(out, z < -1.10 + 0.1 * n, "fin")
        h = P.rest - HC
        for s in (-1, 1):                                                                 # nostrils
            P.pick(out, (((h[:, 0] - s * 0.055) / 0.022) ** 2 + ((h[:, 1] + 0.10 - 0.3 * s * (h[:, 0] - s * 0.055)) / 0.040) ** 2 < 1) & (h[:, 2] > 0.6), "ink")
        P.pick(out, (np.abs(h[:, 1] + 0.31 + 0.12 * h[:, 0] ** 2) < 0.009) & (np.abs(h[:, 0]) < 0.17) & (h[:, 2] > 0.35), "fin")      # mouth: one fold
        return out
    lo = (body.v - piv) @ R.T + piv
    shift = V(0, -lo[:, 1].min(), 0)
    T = lambda p: (np.asarray(p, float) - piv) @ R.T + piv + shift
    put = lambda m: m.move(t=shift, r=R, about=piv)
    a.add(put(body), coat, name="body", rough=0.05, grain=(5, 5, 3), gloss=0.7)

    # Helmet plate: thick horn over brow and crown, cut in hard flat faces. Its rim overhangs the eyes. A keel, scratches, one notch.
    sk = V(0.50, 0.47, 0.50)                                          # the skull: every point of the plate is a direction and a height above it
    on = lambda x, y, z, k: unit(V(x, y, z) / sk) * sk * k
    half = [on(0, 0.30, 0.44, 1.10), on(0, 0.50, 0.24, 1.25), on(0, 0.56, -0.14, 1.25), on(0, 0.40, -0.46, 1.10),      # 0-3 keel
            on(0.24, 0.40, 0.34, 1.13), on(0.34, 0.42, 0.04, 1.17), on(0.27, 0.42, -0.30, 1.13),                         # 4-6 shoulder of the plate
            on(0.22, 0.19, 0.46, 1.05), on(0.45, 0.19, 0.20, 1.06), on(0.47, 0.22, -0.14, 1.06), on(0.28, 0.24, -0.46, 1.05),   # 7-10 rim
            on(0.22, 0.13, 0.46, 0.94), on(0.45, 0.13, 0.20, 0.94), on(0.47, 0.16, -0.14, 0.94), on(0.28, 0.18, -0.46, 0.94)]  # 11-14 inside the skin
    tri = [(0, 4, 1), (1, 4, 5), (1, 5, 2), (2, 5, 6), (2, 6, 3), (0, 7, 4), (7, 8, 4), (4, 8, 5), (8, 9, 5), (5, 9, 6), (9, 10, 6), (6, 10, 3),
           (7, 11, 8), (11, 12, 8), (8, 12, 9), (12, 13, 9), (9, 13, 10), (13, 14, 10), (0, 11, 7)]
    pts = [HC + V(*p) for p in half] + [HC + V(-p[0], p[1], p[2]) for p in half]
    pts[15 + 8] = HC + on(-0.40, 0.33, 0.20, 1.08)                                                      # the notch: a piece of the left rim is gone
    pts[15 + 12] = HC + on(-0.40, 0.28, 0.20, 0.94)
    tris = tri + [(i + 15, k + 15, j + 15) for i, j, k in tri]

    def plate(P):
        r = rim(P)
        out = P.full("helm")
        P.pick(out, (np.abs(P.u - 0.30 - 0.25 * P.tag) < 0.016) & (P.v > 0.12) & (P.v < 0.45 + 0.3 * P.tag) & (P.tag > 0.40) & (r > 0.03), "fin")     # scratches from the ice
        P.pick(out, (np.abs(P.u - 0.42 - 0.2 * P.tag) < 0.012) & (P.v > 0.2) & (P.v < 0.42) & (P.tag > 0.62) & (r > 0.03), "fin")
        return out
    a.add(put(facets(pts, tris, 7)), plate, name="helm", group="helm", gloss=1.0, rough=0.04, grain=(6, 6, 6))

    # Eyes: at the side, just under the rim.
    for s in (-1, 1):
        c = HC + V(s * 0.420, -0.135, 0.32)
        Re = R @ look((s * 0.92, -0.05, 0.38))
        a.add(ball(T(c), 0.088, Re), eye_ring("helm", pupil=0.50, rim_=0.32), gloss=1.3, group=f"eye{s}")
        # Whiskers: stiff, in one fan a side; one is broken short.
        for j in range(5):
            p = HC + V(s * 0.25, -0.21 - 0.02 * j, 0.55 - 0.03 * j)
            L = 0.42 - 0.03 * j
            if s > 0 and j == 1:
                L = 0.17
            m = tongue(p, (s * 1.0, 0.18 - 0.16 * j, 0.25 - 0.08 * j), (0, 1, 0), L, 0.02, thick=0.7, bend=(0, -0.15, 0))
            a.add(put(m), "belly", group=f"wh{s}", line=False)

    # Tail cross: the same fin four times.
    for k, (dx, dy) in enumerate(((0.78, 0.85), (-0.78, 0.85), (0.95, -0.42), (-0.95, -0.42))):
        sp = 1.18 if hero else 1.0
        d = unit(V(dx * sp, dy * (sp if dy > 0 else 1), -0.55))
        o = V(0, 1.00, -1.33)
        L = 0.86 if dy > 0 else 0.66
        m = loft([o, o + d * L * 0.5 + V(0, 0, -0.06), o + d * L + V(0, 0, -0.26)], [0.12, 0.27, 0.05], [0.07, 0.04, 0.012], up=np.cross(d, V(0, 0, 1)), n=20, m=14)
        a.add(put(m), lambda P: P.pick(P.full("fin"), (np.abs(np.cos(2 * np.pi * P.u)) > 0.55) & (np.abs((P.v * 5 + np.cos(2 * np.pi * P.u)) % 1 - 0.5) < 0.07) & (P.v > 0.25), "back"), name=f"fin{k}", group=f"fin{k}", gloss=0.6)

    # Arm flippers: strong paddles it props itself on.
    for s in (-1, 1):
        sh = T(V(s * 0.50, 0.50, 0.40))
        lift = hero and s > 0
        if peek:
            tip = sh + V(s * 0.55, 0.25, 0.75)
            el = lerp(sh, tip, 0.5) + V(s * 0.2, 0.12, 0)
        else:
            tip = V(s * (0.92 if not lift else 1.10), 0.045 if not lift else 0.50, sh[2] + (0.46 if not lift else 0.55))
            el = V(s * 0.80, max(0.30, sh[1] * 0.50), sh[2] + 0.02)
        m = loft([sh, el, lerp(el, tip, 0.6) + V(0, 0.02, 0), tip], [0.20, 0.22, 0.27, 0.09], [0.16, 0.10, 0.05, 0.03], up=(s * 0.55, 0.2, 1) if not peek else (0, 1, -0.3), n=26, m=16)

        def paddle(P):
            c = np.cos(2 * np.pi * P.u)
            out = P.full("fin")
            P.pick(out, (np.abs((c * 2.2 + 0.5) % 1 - 0.5) < 0.06) & (P.v > 0.45) & (P.v < 0.93), "back")     # finger bones under the skin
            return P.pick(out, P.v < 0.16, "back")
        a.add(m, paddle, name=f"arm{s}", group=f"arm{s}", gloss=0.6, rough=0.04)
    return a
