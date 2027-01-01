from ink import *
from cold import *

INFO = dict(
    name="Chillop", rarity="gewöhnlich", kind="Läufer, Dampfhocker mit langen Armen",
    air=("#d5dde0", "#a9b9bf", "#6d8088"),
    labels=dict(fur="Fell", tip="Reifspitzen", face="Gesicht, Füße", hand="Hände (Signal)"),
    profile=["Ein Quellenhocker, der den halben Tag bis zur Brust im warmen Wasser sitzt und die langen Arme um sich selbst schlingt.",
             "Das Deckfell hängt als Haube weit über das nackte dunkle Gesicht, an den Spitzen sitzt Reif, und die nackten Hände sind vom warmen Wasser rot.",
             "Er rutscht im Sitzen an alles heran, was warm ist, und macht anderen dabei Platz."],
    motion=[("Arme an Schulter und Ellbogen", "Liegen gekreuzt vor dem Bauch, bei Neugier strecken sich beide Hände flach nach vorn."),
            ("Fellhaube am Scheitel", "Hängt über die Brauen, bei Scheu zieht er sie mit einer Hand ganz über das Gesicht."),
            ("Rumpf", "Zittert in kurzen Wellen von unten nach oben, dabei fällt der Reif ab.")],
    fit=(1, 1.8), sizes=[("Rumpf mit Beinen", "body"), ("Kopf mit Haube", (0.80, 0.72, 0.85)), ("Arm, gestreckt", (0.24, 1.25, 0.24)), ("Hand", (0.26, 0.12, 0.34)), ("Fuß", (0.26, 0.16, 0.40))],
    catch=dict(cover="quelle", text="Im Dampf über dem warmen Becken sitzt ein Fellberg. Zwei rote Hände strecken sich dir entgegen wie zu einem Feuer.", yaw=26, pitch=6, size=0.92, sink=0.30, edge=0.40, at=0.5),
    hero=dict(yaw=36, pitch=9), headroom=420, floor=230)


def hand(B, wrist, d, up, spread_=0.55, curl=0.0):
    """Long bare hand: palm, four fingers, a short thumb. d = where the fingers point, up = back of the hand."""
    d, up = unit(V(*d)), unit(V(*up))
    side = unit(np.cross(up, d))
    palm = wrist + d * 0.13
    B.ell(palm, (0.105, 0.085, 0.13), R=np.stack([side, up, d], -1), k=0.04)
    for i in range(4):
        t = (i - 1.5) / 1.5
        k0 = palm + d * 0.09 + side * t * 0.075
        g = unit(d + side * t * spread_ * 0.5)
        L = 0.20 - 0.035 * abs(t) - (0.03 if i == 3 else 0)
        k1 = k0 + g * L * 0.55 - up * curl * 0.03
        k2 = k1 + unit(g - up * (0.25 + curl)) * L * 0.5
        B.chain([k0, k1, k2], [0.036, 0.031, 0.024], k=0.02)
    t0 = palm - side * 0.08 - d * 0.03
    B.chain([t0, t0 - side * 0.075 + d * 0.06, t0 - side * 0.10 + d * 0.14], [0.036, 0.030, 0.024], k=0.02)


def floor_(ms):
    for m in ms:
        m.v[:, 1] = np.maximum(m.v[:, 1], 0.012)
    return ms


def build(pose):
    a = Animal(dict(fur="#879DAD", tip="#DCE7EB", face="#5E4048", hand="#D4664A"))
    hero = pose == "hero"
    rng = np.random.default_rng(11)
    lean = 0.10 if hero else 0.0
    HEAD = V(0.05 if hero else -0.03, 1.47, 0.16 + lean)

    # Trunk: a sitting pear, narrow shoulders, a short neck that lets the head stand clear.
    b = Blob(0.16)
    b.ell((0, 0.46, -0.14), (0.56, 0.46, 0.56))
    b.ell((0, 0.86, -0.08 + lean * 0.5), (0.36, 0.40, 0.38))
    b.ell((0, 1.12, 0.00 + lean), (0.33, 0.20, 0.27))
    b.cone((0, 1.16, 0.02 + lean), 0.17, HEAD + V(0, -0.14, -0.08), 0.17, k=0.06)
    b.ell(HEAD, (0.31, 0.30, 0.31), k=0.05)
    b.ell(HEAD + V(0, 0.12, -0.12), (0.31, 0.27, 0.30), k=0.05)
    # Brow roll and short bare muzzle.
    b.chain([HEAD + V(-0.21, 0.10, 0.22), HEAD + V(0, 0.14, 0.30), HEAD + V(0.21, 0.10, 0.22)], [0.07, 0.085, 0.07], k=0.05)
    b.ell(HEAD + V(0, -0.10, 0.27), (0.125, 0.105, 0.12), k=0.05)
    # Short thighs, knees up and out, feet flat in front.
    legs = []
    for s in (-1, 1):
        hip, knee = V(s * 0.38, 0.36, 0.14), V(s * 0.52, 0.46, 0.50)
        ank = V(s * (0.47 if s > 0 else 0.50), 0.13, 0.66 + (0.06 if s < 0 else 0))
        b.cone(hip, 0.25, knee, 0.17, k=0.10)
        b.cone(knee, 0.15, ank, 0.105, k=0.06)
        legs.append((s, ank))
    b.ground()
    fz = HEAD[2]

    def coat(P):
        out = P.full("fur")
        h = P.p - HEAD
        n = noise(P.p, 11) - 0.5
        face = ((h[:, 0] / 0.25) ** 2 + ((h[:, 1] + 0.05) / 0.23) ** 2 < 1 + 0.12 * n) & (h[:, 2] > 0.06)
        P.pick(out, face, "face")
        for s in (-1, 1):                                                    # nostrils: two small slits
            P.pick(out, (((h[:, 0] - s * 0.038) / 0.017) ** 2 + ((h[:, 1] + 0.085 + 0.25 * s * (h[:, 0] - s * 0.038)) / 0.030) ** 2 < 1) & (h[:, 2] > 0.3), "ink")
        P.pick(out, (np.abs(h[:, 1] + 0.165 + 0.9 * h[:, 0] ** 2) < 0.009) & (np.abs(h[:, 0]) < 0.10) & (h[:, 2] > 0.25), "ink")   # mouth: one fold
        return out
    body = b.mesh(0.028)
    a.add(body, coat, name="body", rough=0.08, grain=(8, 8, 8))

    # Feet: bare, dark, long toes that grip.
    for s, ank in legs:
        f = Blob(0.05)
        toe = ank + V(s * 0.04, -0.05, 0.20)
        f.cone(ank + V(0, -0.02, -0.02), 0.10, toe, 0.085)
        for j in (-1, 0, 1):
            f.chain([toe + V(j * 0.055, 0, 0.02), toe + V(j * 0.085 + s * 0.01, -0.01, 0.14), toe + V(j * 0.10 + s * 0.015, -0.045, 0.21)], [0.045, 0.038, 0.028], k=0.02)
        f.chain([ank + V(-s * 0.07, -0.03, 0.04), ank + V(-s * 0.16, -0.06, 0.12)], [0.045, 0.032], k=0.02)
        f.ground()
        a.add(f.mesh(0.016), "face", group=f"foot{s}", rough=0.05, gloss=0.3)

    # Eyes: two wet beads, close together, in the shade of the brow.
    for s in (-1, 1):
        c = HEAD + V(s * 0.095, 0.015, 0.285)
        a.add(ball(c, 0.044, look((s * 0.30, 0.02, 1))), eye_bead, gloss=1.5, group=f"eye{s}")
        a.add(lid(c, 0.044, look((s * 0.30, 0.02, 1)), tilt=-18, open_=0.58, thick=1.18), "face", group=f"lid{s}")

    # Arms: long, elbow clear of the trunk. Resting they cross in front of the belly, one above the other.
    if hero:
        arms = [(1, V(0.40, 1.12, 0.06 + lean), V(0.70, 0.74, 0.40), V(0.50, 0.98, 0.96), (0.08, 0.80, 0.60), (0, -0.55, 0.85)),
                (-1, V(-0.40, 1.12, 0.06 + lean), V(-0.74, 0.64, 0.34), V(-0.56, 0.74, 0.92), (-0.10, 0.70, 0.72), (0, -0.70, 0.72))]
    else:
        arms = [(1, V(0.38, 1.12, 0.02), V(0.80, 0.76, 0.16), V(-0.30, 0.98, 0.40), (-0.75, 0.45, -0.45), (-0.3, 0.3, 1)),
                (-1, V(-0.38, 1.12, 0.02), V(-0.70, 0.50, 0.24), V(0.34, 0.66, 0.50), (0.80, 0.25, -0.50), (0.3, 0.3, 1))]
    armm = []
    for s, sh, el, wr, hd, hu in arms:
        A = Blob(0.07).cone(sh, 0.15, el, 0.12).cone(el, 0.12, wr + unit(el - wr) * 0.06, 0.08)
        m = A.mesh(0.024)
        a.add(m, "fur", group=f"arm{s}", rough=0.08)
        armm.append((s, m, sh, el, wr))
        H = Blob(0.03)
        H.cone(wr + unit(el - wr) * 0.05, 0.062, wr, 0.058)
        hand(H, wr, hd, hu, curl=0.0 if hero else 0.5, spread_=0.8 if hero else 0.45)
        a.add(H.mesh(0.013), "hand", group=f"hand{s}", rough=0.05, gloss=0.4)

    # Fur: three sizes of broad tufts, hanging, rime on the tips.
    def fur(P):
        edge = 0.80 + 0.16 * (P.tag - 0.5)
        return P.pick(P.full("fur"), P.v > edge, "tip")

    def keep(q):
        h = q - HEAD
        face = ((h[:, 0] / 0.27) ** 2 + ((h[:, 1] + 0.05) / 0.26) ** 2 < 1) & (h[:, 2] > 0.02)
        return (~face & (q[:, 1] > 0.10)) * 1.0
    flow = lambda q, n: V(q[0] * 0.25, -1.0, 0.10 * q[2])
    for cnt, L, W, lift, sd in ((70, 0.30, 0.17, 0.22, 1), (150, 0.23, 0.125, 0.26, 2), (150, 0.17, 0.09, 0.30, 3)):
        p, nn = spread(body, cnt, lambda q: keep(q) * (q[:, 1] < 1.30), seed=sd)
        a.add(floor_(tufts(p, nn, flow, L, W, lift=lift, droop=0.10, seed=sd, kink=0.12)), fur, rough=0.04)
    for s, m, sh, el, wr in armm:
        p, nn = spread(m, 44, seed=5 + s)

        def aflow(q, n, sh=sh, el=el, wr=wr):
            along = unit(wr - el) if np.linalg.norm(q - el) + np.linalg.norm(q - wr) < np.linalg.norm(q - sh) + np.linalg.norm(q - el) else unit(el - sh)
            return along * 0.8 + V(0, -0.6, 0)
        a.add(tufts(p, nn, aflow, 0.19, 0.10, lift=0.25, droop=0.08, seed=7 + s), fur, rough=0.04)
        # Elbow fringe: long tongues that hang off the elbow.
        for i in range(5):
            q = el + V(s * 0.06, -0.07, -0.10 + 0.05 * i)
            a.add(tongue(q, (s * 0.25, -1, -0.1 + 0.08 * i), (s, 0.3, 0), 0.17 + 0.04 * (i % 2), 0.085, bend=(-s * 0.1, -0.1, 0), tag=rng.random()), fur)

    # Hood: long tongues from the crown, parted off-centre, hanging far over the brow and down the cheeks.
    crown = HEAD + V(0.03, 0.30, -0.10)
    for layer in range(3):
        cnt = (13, 11, 8)[layer]
        for i in range(cnt):
            ang = lerp(-2.45, 2.45, (i + 0.5 * (layer % 2)) / (cnt - 0.5)) + rng.uniform(-0.06, 0.06)
            sx, cz = math.sin(ang), math.cos(ang)
            R = 0.34 + 0.03 * layer
            front = max(cz, 0) ** 0.7
            start = crown + V(sx * 0.10 * (1 + layer), 0.02 - 0.045 * layer, cz * 0.08 * (1 + layer))
            midp = HEAD + V(sx * (R + 0.02), 0.27 - 0.09 * layer * (1 - front), 0.0 + cz * (R + 0.02) + 0.16 * front)
            drop = (0.30 * (1 - front) + 0.10 + 0.10 * layer * (1 - front)) * rng.uniform(0.85, 1.12)
            end = midp + V(sx * 0.06, -drop, cz * 0.04 + 0.07 * front)
            w = rng.uniform(0.10, 0.14)
            m = loft([start, midp, end], [w * 0.7, w, 0.0], [0.045, 0.04, 0.0], up=(sx, 0.6, cz), n=12, shape="blade", tip=False)
            m.tag[:] = rng.random()
            a.add(m, fur, rough=0.04)
    # Back of the head and nape: tufts fall backwards.
    p, nn = spread(body, 60, lambda q: ((q[:, 1] > 1.25) & (q[:, 2] < HEAD[2] - 0.05)) * 1.0, seed=9)
    a.add(tufts(p, nn, lambda q, n: V(q[0] * 0.3, -1, -0.5), 0.30, 0.11, lift=0.30, droop=0.1, seed=9), fur, rough=0.04)
    # The planned flaw: one stiff frozen tuft that stands up beside the parting.
    for dx, L, lz in ((0.10, 0.26, -0.3), (0.17, 0.17, -0.1)):
        a.add(tongue(crown + V(dx, -0.02, 0.0), (0.45, 1, lz), (0, 0, 1), L, 0.075, bend=(0.5, -0.1, 0), tag=0.1), lambda P: P.pick(P.full("fur"), P.v > 0.45, "tip"))
    return a
