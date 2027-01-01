from ink import *
from cold import *

INFO = dict(
    name="Mittsy", rarity="gewöhnlich", kind="Läufer, flugloser Laufvogel mit Halskrause",
    air=("#cfd9de", "#9db0bb", "#63798a"),
    labels=dict(plum="Gefieder", breast="Brust", horn="Schnabel, Füße", ruff="Halskrause (Signal)", eye="Auge"),
    profile=["Ein flügelloser Nestbauer, der auf zwei festen Füßen durch den Schnee stapft.",
             "Um den Hals trägt er einen riesigen roten Kragen aus dichten Federn, darüber sitzt ein schmaler Kopf mit langem, gebogenem Schnabel.",
             "Mit dem Schnabel flicht er Zweige, Moos und verlorene Fäden zu Nestern und zupft zwischendurch den Kragen zurecht."],
    motion=[("Kragen, vorn und hinten", "Plustert über die Größe auf doppelte Breite auf, bei Scheu schließt er sich über dem Kopf."),
            ("Hals und Kopf", "Ruckt bei jedem Schritt vor und zurück, der Schnabel zupft und flicht."),
            ("Bein an der Hüfte", "Fester, kurzer Schritt, der Fuß setzt mit gespreizten Zehen auf.")],
    fit=(1, 1.8), sizes=[("Rumpf", "body"), ("Kragen, angelegt", "ruff"), ("Hals mit Kopf", "neck"), ("Schnabel", "beak"), ("Bein mit Fuß", "leg1"), ("Schwanzfedern", (0.50, 0.30, 0.45))],
    catch=dict(cover="schnee", text="Zwischen den jungen Fichten leuchtet etwas Rotes. Darüber ruckt ein schmaler Kopf mit einem Zweig im Schnabel.", yaw=32, pitch=5, size=0.88, sink=0.38, edge=0.40, at=0.5),
    hero=dict(yaw=38, pitch=8), headroom=380, floor=215)


def build(pose):
    a = Animal(dict(plum="#4E637D", breast="#9FB0BF", horn="#D3C5A8", ruff="#B03A38", eye="#AEB6BD"))
    hero = pose == "hero"
    rng = np.random.default_rng(6)
    puff = 1.32 if hero else 1.0
    C = V(0, 1.02, 0.06)                                   # middle of the collar
    HEAD = V(0.10, 1.74, 0.30) if hero else V(0, 1.62, 0.24)
    fwd = unit(V(0.45, -0.10, 1)) if hero else unit(V(0, -0.16, 1))
    side = unit(np.cross(V(0, 1, 0), fwd)); upv = np.cross(fwd, side)
    F = np.stack([side, upv, fwd], -1)

    # Body: a firm egg, tilted up in front.
    b = Blob(0.12)
    b.ell((0, 0.74, -0.10), (0.40, 0.36, 0.52), R=rot((1, 0, 0), -14))
    b.ell((0, 0.88, 0.10), (0.30, 0.30, 0.30))
    body = b.mesh(0.026)

    def coat(P):
        x, y, z = P.p.T
        n = noise(P.p, (8, 8, 5)) - 0.5
        out = P.full("plum")
        P.pick(out, (z > 0.02 + 0.5 * (y - 0.62) + 0.10 * n) & (y < 0.95), "breast")
        return out
    a.add(body, coat, name="body", rough=0.06, grain=(9, 9, 5))
    # Body feathers: broad scales lying back.
    p, nn = spread(body, 120, lambda q: (q[:, 1] < 0.98) * 1.0, seed=2)
    a.add(tufts(p, nn, lambda q, n: V(0, -0.45, -1), 0.20, 0.12, lift=0.16, seed=2, kink=0.08),
          lambda P: P.pick(P.pick(P.full("plum"), P.v > 0.84, "breast"), (P.p[:, 2] > 0.02 + 0.5 * (P.p[:, 1] - 0.62)) & (P.v <= 0.84), "breast"), rough=0.04)

    # Neck and narrow head.
    nk = Blob(0.06)
    nk.chain([C + V(0, 0.0, 0.0), C + V(0, 0.30, 0.04), lerp(C, HEAD, 0.75) + V(0, 0.02, -0.03), HEAD], [0.17, 0.115, 0.092, 0.10], k=0.06)
    nk.ell(HEAD + F @ V(0, 0.0, 0.02), (0.105, 0.105, 0.15), R=F, k=0.04)

    def neckp(P):
        h = (P.p - HEAD) @ F
        out = P.full("plum")
        return P.pick(out, (h[:, 1] < -0.02 - 0.25 * h[:, 2]) & (np.linalg.norm(h, axis=1) < 0.5), "breast")
    a.add(nk.mesh(0.018), neckp, name="neck", group="neck", rough=0.05)
    # Beak: long, bent down, a finer lower half.
    o = HEAD + F @ V(0, -0.015, 0.14)
    bk = [o, o + F @ V(0, -0.01, 0.16), o + F @ V(0, -0.07, 0.32), o + F @ V(0, -0.18, 0.45), o + F @ V(0, -0.29, 0.52)]
    a.add(loft(bk, [0.062, 0.050, 0.040, 0.028, 0.008], [0.050, 0.038, 0.030, 0.022, 0.008], up=upv, n=30, m=14),
          lambda P: P.pick(P.pick(P.full("horn"), P.v > 0.80, "plum"), (np.abs(np.cos(2 * np.pi * P.u)) > 0.55) & (np.abs(np.sin(2 * np.pi * P.u) + 0.55) < 0.12) & (P.v < 0.8) & (P.v > 0.05), "plum"), name="beak", group="beak", gloss=0.8)
    for s in (-1, 1):
        c = HEAD + F @ V(s * 0.082, 0.028, 0.075)
        R = look(F @ V(s * 0.93, 0.10, 0.36), up=upv)
        a.add(ball(c, 0.040, R), eye_ring("eye", pupil=0.60, rim_=0.38), gloss=1.2, group=f"eye{s}")
    # Three short crown feathers, swept back.
    for k, (dx, L) in enumerate(((-0.03, 0.13), (0.0, 0.19), (0.035, 0.11))):
        a.add(tongue(HEAD + F @ V(dx, 0.09, -0.04), F @ V(dx * 2, 0.55, -1), F @ V(0, 1, 0.5), L, 0.04, tag=0.3), "plum", group="crest")
    if hero:       # a found twig in the beak
        q = bk[3] + F @ V(0, 0.0, 0.0)
        tw = [q + F @ V(-0.26, 0.05, 0.02), q + F @ V(-0.08, 0.0, 0.0), q + F @ V(0.12, -0.02, 0.01), q + F @ V(0.30, 0.06, -0.04)]
        tw = [tw[0] + V(0, 0.10, 0), tw[1] + V(0, 0.07, 0)] + [tw[2]] + [q - V(0, 0.05 * (j + 1), 0) for j, q in enumerate(tw[3:])]      # lies at a slant: a sagging twig reads as a smile
        a.add(loft(tw, [0.014, 0.017, 0.016, 0.010], n=16, m=6), "plum", group="twig")
        a.add(loft([tw[2], tw[2] + F @ V(0.08, 0.09, 0.0), tw[2] + F @ V(0.11, 0.17, 0.02)], [0.012, 0.010, 0.004], n=6, m=6), "plum", group="twig")

    # The collar: rows of broad red feathers around the neck, a ball as wide as the whole bird.
    core = ball(C + V(0, 0.02 * puff, 0), (0.44 * puff, 0.36 * puff, 0.44 * puff), n=20)
    a.add(core, "ruff", group="ruffcore", rough=0.05)

    def feather(P):
        out = P.full("ruff")
        P.pick(out, (np.abs(np.cos(2 * np.pi * P.u)) < 0.10) & (P.v > 0.15) & (P.v < 0.8) & (P.tag > 0.35), "plum")      # dark shaft
        return out
    fe = []
    rows = ((0.95, 9, 0.30, 0.16), (0.55, 13, 0.36, 0.17), (0.15, 16, 0.40, 0.18), (-0.25, 15, 0.40, 0.18), (-0.62, 12, 0.34, 0.17))
    for ri, (el, cnt, L, W) in enumerate(rows):
        for i in range(cnt):
            if ri == 2 and i == 3:
                continue                                    # the planned gap: one feather is missing
            az = 2 * np.pi * (i + 0.5 * (ri % 2)) / cnt + rng.uniform(-0.07, 0.07)
            d = V(math.sin(az) * math.cos(el), math.sin(el), math.cos(az) * math.cos(el))
            if el > 0.8 and d[2] > 0.2:
                continue                                    # room for the neck in front
            p = C + V(0, 0.02 * puff, 0) + d * V(0.40, 0.32, 0.40) * puff
            out_ = unit(d + V(0, -0.28 if not hero else -0.10, 0))
            Lr = L * rng.uniform(0.82, 1.18) * (1.22 if hero else 1.0) * (0.55 if (ri == 1 and i == 9) else 1) * (0.7 if ri == 0 else 1)
            tang = unit(np.cross(d, V(0, 1, 0.01)))
            w = W * puff ** 0.5 * rng.uniform(0.9, 1.1)
            bend = V(0, -0.5 if not hero else -0.30, 0) * Lr
            m = loft([p, p + out_ * Lr * 0.45 + bend * 0.12, p + out_ * Lr * 0.86 + bend * 0.6, p + out_ * Lr + bend], [w * 0.55, w, w * 0.78, 0.0], [w * 0.22, w * 0.22, w * 0.16, 0.0], up=np.cross(tang, out_), n=12, shape="blade", tip=False)
            m.tag = np.full(len(m.v), rng.random())
            fe.append(m)
    a.add(fe, feather, rough=0.04, name="ruff")

    # Tail: a short fan.
    for i in range(5):
        t = (i - 2) / 2
        p = V(0.10 * t, 0.70, -0.52)
        a.add(tongue(p, (0.55 * t, 0.30, -1), (0, 1, 0.3), 0.36 - 0.07 * abs(t), 0.10, thick=0.2, tag=0.4), lambda P: P.pick(P.full("plum"), P.v > 0.78, "breast"), group=f"tail{i}")

    # Legs: feathered thigh, bare shank, three spread toes and a spur.
    for s in (-1, 1):
        step = hero and s > 0
        hip = V(s * 0.20, 0.62, -0.04)
        knee = V(s * 0.24, 0.36, 0.14) if step else V(s * 0.23, 0.34, -0.12)
        ank = V(s * 0.25, 0.10, 0.20) if step else V(s * 0.24, 0.065, -0.04)
        L = Blob(0.05).cone(hip, 0.17, knee + (hip - knee) * 0.12, 0.10).cone(knee, 0.066, ank, 0.058)
        a.add(L.mesh(0.018), lambda P, k=knee: P.pick(P.full("plum"), P.p[:, 1] < k[1] + 0.045 + 0.03 * np.sin(P.p[:, 0] * 60), "horn"), group=f"leg{s}", name=f"leg{s}", rough=0.06)
        ft = Blob(0.03)
        ft.ell(ank + V(0, -0.01, 0.02), (0.07, 0.055, 0.08))
        for sp_, Lt in ((-0.55, 0.26), (0.0, 0.31), (0.55, 0.26)):
            g = V(math.sin(sp_ + s * 0.12), 0, math.cos(sp_ + s * 0.12))
            ft.chain([ank + g * 0.04, ank + g * Lt * 0.55 + V(0, -0.015, 0), ank + g * Lt + V(0, -0.03, 0)], [0.05, 0.042, 0.034], k=0.02)
            q = ank + g * (Lt + 0.025) + V(0, -0.03, 0)
            a.add(loft([q, q + g * 0.05, q + g * 0.09 + V(0, -0.02, 0)], [0.026, 0.02, 0.004], n=6, m=7), "plum", group=f"cl{s}{sp_}", line=False)
        ft.chain([ank + V(0, 0, -0.03), ank + V(-s * 0.02, -0.02, -0.15)], [0.045, 0.028], k=0.02)
        ft.ground()
        a.add(ft.mesh(0.014), "horn", group=f"foot{s}", gloss=0.4, rough=0.05)
    return a
