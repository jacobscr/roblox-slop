from ink import *
from cold import *

INFO = dict(
    name="Starloom", rarity="episch", kind="Krabbler, Fadenweber mit acht Beinen, nur nachts", dark=True,
    air=("#3c4677", "#1c2145", "#0a0c1a"), night=0.20,
    labels=dict(body="Körper", ring="Beinringe", pad="Tastpolster", glow="Faden, Netz (Signal)"),
    profile=["Ein Weber der tiefen Höhlen: ein kleiner, pelziger Spindelkörper, getragen von acht hohen Beinbögen mit weichen Tastpolstern.",
             "Sein Faden speichert Sternenlicht, zwischen den Hinterbeinen spannt er daraus ein Netz wie ein Segel.",
             "Er geht sehr langsam, setzt jedes Bein einzeln ab und legt nachts Decken aus Licht über kleine schlafende Tiere."],
    mark="Zwischen den Hinterbeinen steht ein leuchtendes Netz wie ein Segel, das man durch die ganze Höhle sieht.",
    motion=[("Acht Beine, je Hüfte und Knie", "Immer nur ein Bein in der Luft, das Polster tastet, bevor es steht."),
            ("Zwei Taster vorn", "Arbeiten wie Hände und spannen einen Faden, den sie dir zeigen."),
            ("Netzsegel", "Spannt sich beim Weben, fällt bei Scheu zusammen, das Licht geht aus.")],
    fit=(1, 2.8), sizes=[("Körper mit Kopf", "body"), ("Bein, ganz", "leg12"), ("Netzsegel", "net"), ("Taster", "palp1"), ("Tastpolster", (0.26, 0.16, 0.28))],
    catch=dict(cover="pilz", text="Über den schlafenden Pilzen hängt auf einmal ein Netz aus Licht. Zwei kleine Hände ziehen den Faden nach.", yaw=12, pitch=4, size=0.70, sink=0.30, edge=0.36, gap=0.45, seed=12),
    hero=dict(yaw=22, pitch=6), headroom=330, floor=330)


def build(pose):
    a = Animal(dict(body="#2B3468", ring="#5364A6", pad="#9DA8D2"), glow="#FFEFAE")
    a.hot, a.cast = 0.5, "#E9C979"
    hero = pose == "hero"
    w = 1.0 if hero else 0.0
    rng = np.random.default_rng(7)
    # Spindle body: small head, waist, long abdomen that points up and back.
    b = Blob(0.09)
    b.ell((0, 1.34, 0.18), (0.29, 0.26, 0.32))
    b.ell((0, 1.37, 0.54), (0.225, 0.20, 0.20), k=0.07)
    b.chain([(0, 1.38, 0.0), (0, 1.47, -0.22), (0, 1.64, -0.58), (0, 1.84, -0.92), (0, 1.99, -1.14)], [0.14, 0.27, 0.34, 0.21, 0.065])

    def coat(P):
        x, y, z = P.p.T
        out = P.full("body")
        P.pick(out, (noise(P.p, (5, 5, 9), 3) > 0.60) & (z < -0.1), "ring")
        return P.pick(out, (np.abs(np.abs(x) - 0.05 - 0.03 * np.sin(z * 16)) < 0.020) & (z < -0.15) & (y > 1.5), "pad")
    body = b.mesh(0.020)
    a.add(body, coat, name="body", rough=0.15, grain=(14, 14, 6))
    p, nn = spread(body, 260, lambda c: (c[:, 2] < 0.46) * 1.0, seed=3)
    a.add(tufts(p, nn, V(0, 0.15, -1), 0.17, 0.038, lift=0.36, seed=3), lambda P: P.pick(P.full("body"), P.v > 0.70, "ring"), rough=0.05)
    # Six warm points in a half circle, none of them a staring eye.
    for i in range(6):
        t = math.radians(lerp(-74, 74, i / 5))
        q = V(math.sin(t) * 0.18, 1.40 + 0.11 * math.cos(t), 0.695 - 0.055 * abs(math.sin(t)))
        a.add(ball(q, 0.038 if i in (2, 3) else 0.030, n=12), "glow", group=f"ey{i}")
        a.add(loft([q + V(-0.035, 0.028, -0.004), q + V(0, 0.044, 0.004), q + V(0.035, 0.028, -0.004)], [0.010, 0.016, 0.010], n=8, m=8), "ring", group=f"br{i}")

    # Legs: high arches, thicker than a spider's, soft pad on the ground.
    knees, feet = {}, {}
    spec = ((38, 1.02, 2.42, 1.66, 0.34), (70, 1.02, 2.58, 1.74, 0.18), (106, 1.02, 2.56, 1.76, -0.02), (146, 0.94, 2.62, 1.52, -0.20))
    for s in (-1, 1):
        for i, (az, kr, ky, fr, z0) in enumerate(spec):
            t = math.radians(az + (3 if s > 0 else -2))
            o = V(s * math.sin(t), 0, math.cos(t))
            hip = V(s * 0.17, 1.32, z0)
            kn = V(0, ky, 0) + V(hip[0], 0, hip[2]) * V(1, 0, 1) + o * kr * 0.92
            ft = V(hip[0], 0.10, hip[2]) + o * fr
            if hero and i == 1 and s > 0:           # one leg feels its way
                kn, ft = kn + V(0.08, 0.16, 0.10), ft + V(0.10, 0.62, 0.34)
            mid = lerp(hip, kn, 0.5) + o * 0.05 + V(0, 0.14, 0)
            low = lerp(kn, ft, 0.55) + o * 0.13
            pts = [hip, mid, kn, low, ft]
            knees[s, i], feet[s, i] = kn, ft
            m = loft(pts, [0.085, 0.070, 0.092, 0.066, 0.058], n=70, m=14)

            def paint(P):
                out = P.full("body")
                P.pick(out, (np.abs((P.v * 6.5 + 0.1) % 1 - 0.5) < 0.17) & (P.v > 0.10), "ring")
                return P.pick(out, np.abs(P.v - 0.5) < 0.028, "pad")
            a.add(m, paint, name=f"leg{s}{i}", group=f"leg{s}{i}", rough=0.06, gloss=0.5)
            # Soft hairs along the leg, pad with three lobes.
            cc = spline(pts, 40)
            for j in range(13):
                q = cc[6 + int(j * 2.4)]
                d = unit(cc[min(39, 7 + int(j * 2.4))] - cc[5 + int(j * 2.4)])
                sd = unit(np.cross(d, V(math.cos(j * 2.2), 0.3, math.sin(j * 2.2))))
                a.add(tongue(q + sd * 0.05, d * 0.9 + sd * 0.7, sd, 0.16, 0.026, 0.6, n=6), "ring", group=f"leg{s}{i}", line=False)
            g = Blob(0.04).ell(ft + V(0, -0.01, 0), (0.105, 0.085, 0.105))
            for j in range(3):
                an = math.atan2(o[0], o[2]) + (j - 1) * 0.85
                g.ell(ft + V(math.sin(an) * 0.10, -0.045, math.cos(an) * 0.10), (0.072, 0.050, 0.072))
            if ft[1] < 0.3:
                g.ground()
            a.add(g.mesh(0.016), "pad", group=f"pad{s}{i}", rough=0.05)

    # The sail: a web of light between the two hind legs.
    hub = V(0.05, 1.42, -1.62)
    def on_leg(s, t):
        kn, ft = knees[s, 3], feet[s, 3]
        low = lerp(kn, ft, 0.55) + unit((ft - kn) * V(1, 0, 1)) * 0.13
        return spline([kn, low, ft], 30)[int(t * 29)]
    anchors = [on_leg(1, t) for t in (0.0, 0.24, 0.50, 0.78)] + [V(0.34, 0.34, -1.72), V(-0.30, 0.40, -1.74)] + [on_leg(-1, t) for t in (0.78, 0.50, 0.24, 0.0)] + [V(-0.34, 2.36, -1.20), V(0.32, 2.32, -1.20)]
    n = len(anchors)
    for i, q in enumerate(anchors):
        a.add(loft([hub, lerp(hub, q, 0.5) + V(0, -0.03, -0.03), q], [0.020, 0.022, 0.028], n=12, m=8), "glow", name="net", group="net", line=False)
        r = anchors[(i + 1) % n]
        if (i, n) != (4, 12):
            a.add(loft([q, lerp(lerp(q, r, 0.5), hub, 0.13), r], [0.026, 0.022, 0.026], n=10, m=8), "glow", name="net", group="net", line=False)
        for k, f in enumerate((0.20, 0.36, 0.53, 0.70, 0.86)):
            if (i * 5 + k * 3) % 17 == 4:             # a few cells are still open
                continue
            A, B = lerp(hub, q, f) + V(0, -0.03, -0.03) * 4 * f * (1 - f), lerp(hub, r, f) + V(0, -0.03, -0.03) * 4 * f * (1 - f)
            a.add(loft([A, lerp(lerp(A, B, 0.5), hub, 0.10), B], [0.017, 0.014, 0.017], n=8, m=7), "glow", name="net", group="net", line=False)
    for i in (1, 3, 5, 8, 10):          # caught light where threads cross
        a.add(ball(lerp(hub, anchors[i], 0.53), 0.042, n=10), "glow", group="net", line=False)
    a.add(loft([V(0, 2.03, -1.18), V(0.02, 1.86, -1.44), hub], [0.022, 0.016, 0.020], n=14, m=8), "glow", group="net", line=False)

    # Two short feelers that work like hands, with a thread between them.
    tips = []
    for s in (-1, 1):
        out = V(-0.46 * w, -0.10 * w, 0)            # held up to one side, clear of the eyes
        q = [V(s * 0.12, 1.28, 0.58), V(s * 0.40, 1.08, 0.80) + out * 0.7, V(s * 0.31, 0.96, 1.06) + out]
        g = Blob(0.03).chain(q, [0.072, 0.056, 0.050])
        for j in range(3):
            e = q[2] + V(s * (0.02 + 0.05 * (j - 1)), 0.055 * (j - 0.5), 0.13 - 0.02 * abs(j - 1))
            g.cone(q[2], 0.046, e, 0.026, k=0.02)
        a.add(g.mesh(0.014), lambda P, e=q[2]: P.pick(P.full("ring"), P.p[:, 2] > e[2] - 0.03, "pad"), name=f"palp{s}", group=f"palp{s}", rough=0.05)
        tips.append(q[2] + V(s * 0.0, 0.03, 0.12))
    L, R = tips
    up, mid_ = V(0, 0.085, 0), lerp(L, R, 0.5)
    strands = [(L + up, R - up), (L - up, R + up), (L + up, L - up), (R + up, R - up), (L + up, mid_ + V(0, 0.17, 0.02)), (R + up, mid_ + V(0, 0.17, 0.02)), (L - up, mid_ - V(0, 0.17, -0.02)), (R - up, mid_ - V(0, 0.17, -0.02))]
    for k, (A, B) in enumerate(strands):      # a taut star of thread, held up to show it
        a.add(loft([A, lerp(A, B, 0.5), B], [0.013, 0.012, 0.013], n=8, m=7), "glow", group=f"th{k}", line=False)
    a.lamp(hub + V(0, 0.2, 0.25), 1.15, 0.55)
    a.lamp(lerp(L, R, 0.5) + V(0, 0.15, 0.20), 0.85, 0.75)
    for _ in range(18 if hero else 0):
        a.motes.append((hub + V(rng.normal() * 0.8, rng.uniform(-1.0, 1.1), rng.uniform(-0.3, 0.9)), rng.uniform(0.008, 0.018)))
    return a
