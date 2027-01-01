from ink import *
from cold import *

INFO = dict(
    name="Glissy", rarity="ungewöhnlich", kind="Schwimmer, Bauchgleiter mit Kufen",
    air=("#d3e0dc", "#a3bdb6", "#5f857c"),
    labels=dict(fur="Fell", horn="Hornbauch, Kufen", mask="Maske, Pfoten", line="Rückenlinie, Kufenrand (Signal)", eye="Auge"),
    profile=["Ein otterlanger Gleiter, der auf seinem glatt verhornten Bauch über Eis und Schnee rutscht.",
             "An beiden Seiten laufen zwei Hautkufen entlang, die vorn hochgebogen sind wie bei einem Schlitten, mit ihnen lenkt er, der flache Schwanz bremst.",
             "Er nimmt zwei Schritte Anlauf, legt sich in die Kurve und schaut nach jeder Drehung, ob jemand zugesehen hat."],
    motion=[("Kufe an der Bauchkante", "Dreht sich flach zum Gleiten, stellt sich zum Lenken schräg und bei Scheu hoch wie ein Schild."),
            ("Hals und Kopf", "Liegt beim Gleiten flach nach vorn, hebt sich danach und schaut über die Schulter zurück."),
            ("Schwanz", "Drückt zum Bremsen flach in den Schnee und schlägt die Drehung am Ende.")],
    fit=(1, 2.1), sizes=[("Rumpf mit Hals", "body"), ("Kopf", (0.52, 0.42, 0.75)), ("Kufe", "run1"), ("Schwanz", "tail"), ("Bein mit Pfote", (0.22, 0.30, 0.45))],
    catch=dict(cover="schnee", text="Eine frische Spur endet an der Wehe. Dahinter hebt sich ein Kopf mit dunkler Maske, daneben stehen zwei hochgebogene Kufen.", yaw=28, pitch=5, size=1.25, sink=0.52, edge=0.40, at=0.5),
    hero=dict(yaw=36, pitch=12), headroom=470, floor=250)


def build(pose):
    a = Animal(dict(fur="#4B9382", horn="#E0EAE3", mask="#25504A", line="#8A4E9C", eye="#D8B454"))
    hero = pose == "hero"
    rng = np.random.default_rng(5)
    if hero:       # end of a turn: the body lies in a curve, the head looks back over the shoulder
        sp = [V(-1.05, 0.46, -1.55), V(-0.55, 0.30, -1.20), V(-0.12, 0.40, -0.62), V(0.10, 0.44, 0.10), V(0.02, 0.58, 0.82), V(-0.12, 1.10, 1.28), V(0.02, 1.62, 1.30)]
        HEAD, fwd = V(0.22, 1.86, 1.22), unit(V(0.95, -0.12, -0.38))
    else:
        sp = [V(0, 0.62, -2.05), V(0, 0.28, -1.55), V(0, 0.40, -0.80), V(0, 0.44, 0.00), V(0, 0.56, 0.80), V(0, 1.02, 1.34), V(0.0, 1.55, 1.56)]
        HEAD, fwd = V(0.0, 1.80, 1.70), unit(V(0.0, -0.14, 1))
    rad = [0.05, 0.16, 0.36, 0.40, 0.37, 0.25, 0.20]
    c = spline(sp, 70)
    tg, sd, tp = frames(c, (0, 1, 0))
    rr = spline(rad, 70)[:, 0]
    at = lambda t: int(round(t * 69))
    side = unit(np.cross(V(0, 1, 0), fwd)); upv = np.cross(fwd, side)
    F = np.stack([side, upv, fwd], -1)

    # Body: a low, broad tube from hips to chest, a long neck, a flat wedge of a head.
    b = Blob(0.12)
    for i in range(at(0.30), 69, 3):
        j = min(i + 3, 69)
        w = 0.42 * smooth(0.98, 0.72, i / 69)
        w2 = 0.42 * smooth(0.98, 0.72, j / 69)
        for s in (-1, 1):
            b.cone(c[i] + sd[i] * s * rr[i] * w, rr[i], c[j] + sd[j] * s * rr[j] * w2, rr[j])
    b.cone(sp[-1], 0.20, HEAD - fwd * 0.05, 0.21, k=0.07)
    b.ell(HEAD, (0.25, 0.185, 0.26), R=F, k=0.06)
    b.cone(HEAD + fwd * 0.16 - upv * 0.04, 0.165, HEAD + fwd * 0.44 - upv * 0.085, 0.105, k=0.06)
    b.ell(HEAD + F @ V(0.10, -0.10, 0.42), (0.085, 0.07, 0.09), R=F, k=0.03)
    b.ell(HEAD + F @ V(-0.10, -0.10, 0.42), (0.085, 0.07, 0.09), R=F, k=0.03)
    b.ground()
    NOSE = HEAD + fwd * 0.535 - upv * 0.075

    def near(p):
        i = np.argmin(np.linalg.norm(p[:, None, :] - c[None, ::2, :], axis=2), 1) * 2
        q = p - c[i]
        return i, (q * sd[i]).sum(1), (q * tp[i]).sum(1)

    def coat(P):
        out = P.full("fur")
        i, lat, hgt = near(P.p)
        n = noise(P.p, (6, 6, 6)) - 0.5
        h = (P.p - HEAD) @ F
        hd = np.linalg.norm(h, axis=1) < 0.62
        nf = unit(unit(tg[at(0.70)] * V(1, 0, 1)) + V(0, -0.25, 0))
        neck = i > at(0.80)
        P.pick(out, (hgt < -0.10 + 0.05 * n) & ~hd & ~neck, "horn")
        P.pick(out, (((P.p - c[i]) @ nf) > 0.05 + 0.05 * n) & ~hd & neck, "horn")
        P.pick(out, (h[:, 1] < -0.07 - 0.25 * h[:, 2] + 0.03 * n) & hd, "horn")                   # pale chin and throat
        P.pick(out, (np.abs(lat) < 0.050 + 0.018 * np.sin(i * 0.9)) & (hgt > 0.05) & ~hd & (i > 14) & ~neck, "line")
        P.pick(out, (np.abs(lat) < 0.045) & (((P.p - c[i]) @ nf) < -0.05) & ~hd & neck, "line")   # line down the back
        m = (((np.abs(h[:, 0]) - 0.15) / 0.135) ** 2 + ((h[:, 1] - 0.045 - 0.25 * (h[:, 2] - 0.1)) / 0.085) ** 2 < 1 + 0.25 * n) & (h[:, 2] > -0.12) & (h[:, 2] < 0.40)
        P.pick(out, m & hd, "mask")
        return out
    body = b.mesh(0.026)
    a.add(body, coat, name="body", rough=0.06, grain=(7, 7, 7), gloss=0.3)
    a.add(ball(NOSE, (0.062, 0.05, 0.045), R=F, n=12), "ink", gloss=2, group="nose")

    # Tail: a flat brake.
    ti = at(0.33)
    tail = [c[ti], c[at(0.22)], c[at(0.10)], c[0] + (c[0] - c[4]) * 0.8]
    a.add(loft(tail, [0.30, 0.33, 0.30, 0.10], [0.20, 0.10, 0.06, 0.03], up=(0, 1, 0), n=30, m=18),
          lambda P: P.pick(P.pick(P.full("fur"), np.sin(2 * np.pi * P.u) < -0.25, "horn"), (np.abs(np.cos(2 * np.pi * P.u)) < 0.10) & (np.sin(2 * np.pi * P.u) > 0), "line"), name="tail", group="tail", rough=0.05)

    # Eyes: slanted, upright pupil, inside the dark mask. Small round ears, one torn.
    for s in (-1, 1):
        ce = HEAD + F @ V(s * 0.185, 0.060, 0.15)
        Re = look(F @ V(s * 0.80, 0.22, 0.56), up=upv)
        a.add(ball(ce, 0.058, Re), eye_slit("eye", w=0.20, tilt=-s * 0.35), gloss=1.3, group=f"eye{s}")
        a.add(lid(ce, 0.058, Re @ rot((0, 0, 1), -s * 22), tilt=-12, open_=0.50, thick=1.16), "mask", group=f"lid{s}")
        e0 = HEAD + F @ V(s * 0.20, 0.10, -0.12)

        def ear(u, v, s=s, e0=e0):
            x = (u - 0.5) * 2
            w = 0.075 * np.sqrt(np.clip(1 - v ** 2.4, 0, 1))
            tear = 0.05 * np.exp(-((x + 0.3) / 0.2) ** 2) * (v > 0.6) if s > 0 else 0
            p = np.stack([s * 0.05 * v + x * w, 0.11 * v - tear, -0.05 * v], -1)
            return e0 + p @ (F @ rot((0, 0, 1), -s * 35)).T
        a.add(skin(ear, 12, 8), "fur", group=f"ear{s}")
        for j in range(4):
            p = HEAD + F @ V(s * 0.16, -0.10 - 0.012 * j, 0.44 - 0.02 * j)
            a.add(tongue(p, F @ V(s, 0.16 - 0.12 * j, -0.05 - 0.1 * j), upv, 0.36 - 0.04 * j, 0.010, thick=0.8, bend=(0, -0.05, 0)), "horn", group=f"wh{s}", line=False)

    # Runners: two long flaps of horny skin, flat under the flank, bent up in front like a sled.
    for s in (-1, 1):
        up_ = 0.42 if hero else 0.0                                   # in a turn they stand steeper
        pts, wid = [], []
        for t, lat, hgt, w in ((0.36, 0.40, 0.10, 0.06), (0.44, 0.58, 0.045, 0.17), (0.56, 0.68, 0.04, 0.20), (0.68, 0.70, 0.045, 0.21)):
            i = at(t)
            pts.append(c[i] * V(1, 0, 1) + sd[i] * s * lat + V(0, hgt, 0))
            wid.append(w)
        i = at(0.70)
        g = unit(tg[i] * V(1, 0, 1))
        base = c[i] * V(1, 0, 1) + sd[i] * s * 0.70
        k_ = 0.86 if (s < 0) else 1.0                                 # the left one is a little shorter
        for f_, lat, hgt, w in ((0.40, 0.02, 0.07, 0.21), (0.80, 0.08, 0.24, 0.20), (1.06, 0.16, 0.60, 0.18), (1.04, 0.22, 0.98, 0.15), (0.86, 0.25, 1.22, 0.11), (0.68, 0.25, 1.20, 0.04)):
            pts.append(base + g * f_ * k_ + sd[i] * s * lat + V(0, hgt * k_, 0))
            wid.append(w)

        def runner(P, s=s):
            x = np.cos(2 * np.pi * P.u)
            out = P.full("horn")
            P.pick(out, (x * s > 0.72 - 0.25 * smooth(0.80, 1.0, P.v)) | (P.v > 0.965), "line")
            P.pick(out, (np.abs((P.v * 18) % 1 - 0.5) < 0.05) & (np.abs(x) < 0.55) & (P.v > 0.10) & (P.v < 0.62), "fur")     # growth lines
            if s < 0:
                P.pick(out, (np.abs(P.v - 0.93 - 0.05 * x) < 0.012) & (x < 0.2), "ink")      # a crack in the left tip
            return out
        a.add(loft(pts, wid, [0.045] * len(pts), up=(s * up_, 1, 0), n=70, m=18), runner, name=f"run{s}", group=f"run{s}", gloss=0.9, rough=0.03)

    # Short legs lie along the body; broad webbed paws.
    for s in (-1, 1):
        for k, (t, back) in enumerate(((0.70, False), (0.42, True))):
            i = at(t)
            hip = c[i] + sd[i] * s * 0.40 + V(0, -0.10, 0)
            dz = (0.10 if s > 0 else -0.06) if hero else 0
            ank = c[i] * V(1, 0, 1) + sd[i] * s * 0.50 + tg[i] * ((-0.26 if back else 0.28) + dz) + V(0, 0.07, 0)
            L = Blob(0.05).cone(hip, 0.15, lerp(hip, ank, 0.6) + V(0, 0.08, 0), 0.10).cone(lerp(hip, ank, 0.6) + V(0, 0.08, 0), 0.10, ank, 0.075)
            g = unit(tg[i] * (1 if not back else 0.6) + sd[i] * s * 0.45)
            for j in (-1, 0, 1):
                gg = unit(g + np.cross(V(0, 1, 0), g) * j * 0.45)
                L.cone(ank, 0.06, ank + gg * 0.19 + V(0, -0.03, 0), 0.04, k=0.04)
            L.ground()
            a.add(L.mesh(0.018), lambda P, k_=ank: P.pick(P.full("fur"), np.linalg.norm(P.p - k_, axis=1) < 0.17, "mask"), group=f"leg{s}{k}", rough=0.05)

    # Fur: short, sleek, lying back. Longer on the nape.
    def fur(P):
        return P.pick(P.full("fur"), P.v > 0.86 + 0.1 * (P.tag - 0.5), "mask")

    def keep(q):
        i, lat, hgt = near(q)
        h = (q - HEAD) @ F
        return ((hgt > 0.0) & (np.abs(lat) > 0.09) & (np.linalg.norm(h, axis=1) > 0.50) & (q[:, 1] > 0.3)) * 1.0

    def flow(q, n):
        i = np.argmin(np.linalg.norm(c - q, axis=1))
        return -tg[i] + V(0, -0.25, 0)
    for cnt, L, W, lift, sd_ in ((70, 0.22, 0.12, 0.16, 1), (110, 0.16, 0.085, 0.20, 2)):
        p, nn = spread(body, cnt, keep, seed=sd_)
        a.add(tufts(p, nn, flow, L, W, lift=lift, seed=sd_, kink=0.08), fur, rough=0.04)
    return a
