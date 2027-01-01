from ink import *
from cold import *

INFO = dict(
    name="Auroo", rarity="episch", kind="Läufer, hochbeiniger Rudelläufer", dark=True,
    air=("#3f6a70", "#1c3340", "#0a1219"), night=0.10,
    labels=dict(fur="Fell", light="Bauch, Beine", dark="Gesicht", violet="Schleier innen", glow="Schleiersaum (Signal)"),
    profile=["Ein schlanker Läufer der Schneehänge mit hohen Beinen, langem Hals und gespreizten Zehen, die auf dem Schnee nicht einsinken.",
             "Vom Nacken bis zum Schwanz tragen acht dünne Hautbänder Leuchtzellen, sie wehen ihm nach wie ein Stück Himmel.",
             "Zum Heulen legt er den Kopf zurück, der Kehlsack leuchtet, und danach schaut er nach oben, ob es gewirkt hat."],
    mark="Acht leuchtende Bänder wehen vom Nacken bis zum Schwanz hinter ihm her wie ein Polarlicht, das mitläuft.",
    motion=[("Acht Schleierbänder am Rückgrat", "Laufen jedem Schritt einen Takt hinterher, breiten sich bei Neugier aus, liegen bei Scheu eng an."),
            ("Hals und Kopf", "Hoch beim Traben, senkt sich auf deine Höhe, wenn er dich prüft."),
            ("Kehlsack", "Füllt sich beim Heulen und leuchtet im Takt des Tons.")],
    fit=(1, 2.7), sizes=[("Rumpf mit Hals", "body"), ("Kopf", (0.36, 0.42, 0.80)), ("Kehlsack", (0.30, 0.42, 0.30)), ("Schleierband", "veil1"), ("Vorderbein", "fl1"), ("Hinterbein", "hl1"), ("Pfote", (0.26, 0.12, 0.32))],
    catch=dict(cover="schnee", text="Über der Wehe weht ein grünes Band, obwohl kein Wind geht. Davor hebt sich ein schmaler, dunkler Kopf.", yaw=34, pitch=4, size=0.84, sink=0.30, edge=0.34, gap=0.4, seed=7),
    hero=dict(yaw=52, pitch=3), headroom=330, floor=210)


def build(pose):
    a = Animal(dict(fur="#35505A", light="#8FA8A8", dark="#1B2E36", violet="#6A5AB0"), glow="#5ADB9E")
    a.hot, a.hotc = 0.45, "#D8FFE6"
    hero = pose == "hero"
    w = 1.0 if hero else 0.0
    rng = np.random.default_rng(4)
    yaw = rot((0, 1, 0), 24 * w)
    H = V(0.06 * w, 2.20, 1.10)
    Rh = yaw @ rot((1, 0, 0), 9)
    h = lambda x, y, z: H + Rh @ V(x, y, z)

    b = Blob(0.12)
    b.ell((0, 1.34, 0.38), (0.235, 0.345, 0.36))
    b.cone((0, 1.34, 0.30), 0.255, (0, 1.40, -0.34), 0.185)
    b.ell((0, 1.38, -0.58), (0.205, 0.255, 0.30))
    neck = [V(0, 1.44, 0.52), V(0, 1.74, 0.80), V(0.02 * w, 2.00, 0.94), h(0, -0.02, -0.06)]
    b.chain(neck, [0.235, 0.165, 0.140, 0.145], k=0.10)
    b.ell(V(0.01 * w, 1.80, 0.99), (0.125, 0.20, 0.115), R=rot((1, 0, 0), 24), k=0.05)           # throat sac
    b.ell(h(0, 0.02, 0.02), (0.155, 0.150, 0.19), R=Rh)
    b.cone(h(0, -0.01, 0.16), 0.110, h(0, -0.055, 0.47), 0.066, k=0.06)
    b.ell(h(0, -0.045, 0.50), (0.066, 0.056, 0.055), R=Rh, k=0.03)
    b.cone(h(0, -0.105, 0.10), 0.075, h(0, -0.115, 0.40), 0.042, k=0.03)
    b.ell(h(0.085, 0.085, 0.13), (0.055, 0.035, 0.08), k=0.04); b.ell(h(-0.085, 0.085, 0.13), (0.055, 0.035, 0.08), k=0.04)

    def coat(P):
        x, y, z = P.p.T
        q = (P.p - H) @ Rh
        n = noise(P.p, (8, 8, 5)) - 0.5
        out = P.full("fur")
        P.pick(out, (y < 1.17 + 0.10 * n + 0.12 * (z < -0.1)) & (z < 0.66), "light")
        sac = np.hypot((x - 0.01 * w) / 0.13, (y - 1.80) / 0.22) + 0.3 * n
        front = z > 0.90 + (y - 1.70) * 0.42
        P.pick(out, (sac < 1.15) & front & (q[:, 1] < -0.1), "light")
        P.pick(out, (sac < 0.90) & front & (q[:, 1] < -0.1) & (np.abs((y * 15 + 2.0 * np.abs(x)) % 1 - 0.5) < (0.34 if hero else 0.16)), "glow")
        hd = (q[:, 2] > -0.06) & (q[:, 1] > -0.20)
        mask = (q[:, 2] > 0.06 + 0.10 * n) & (q[:, 1] < 0.115)
        P.pick(out, hd & mask, "dark")
        P.pick(out, hd & (q[:, 1] < -0.085) & (q[:, 2] < 0.34), "light")
        P.pick(out, hd & (q[:, 2] > 0.505) & (q[:, 1] > -0.06), "ink")
        return P.pick(out, hd & (np.abs(q[:, 1] + 0.088) < 0.007) & (q[:, 2] > 0.16), "ink")
    body = b.mesh(0.018)
    a.add(body, coat, name="body", rough=0.12, grain=(12, 5, 12))
    for s in (-1, 1):
        R = Rh @ look((s * 0.72, 0.14, 0.66)) @ rot((0, 0, 1), -s * 20)
        a.add(ball(h(s * 0.112, 0.048, 0.150), 0.040, R, n=26), eye_ring("glow", 0.62, 0.25))
        # Tall ears with a notch in the left one.
        d = Rh @ unit(V(s * 0.40, 1, -0.30 - 0.15 * (s < 0)))
        f = Rh @ unit(V(s * 0.45, 0.15, 1))
        sd = np.cross(d, f)

        def ear(u, v, d=d, f=f, sd=sd, s=s):
            x = u * 2 - 1
            wd = 0.085 * np.sin(np.pi * np.clip(0.24 + 0.755 * v, 0, 1)) ** 0.8
            wd = wd - (0.040 * np.exp(-((v - 0.60) / 0.06) ** 2) * (x * s > 0.2) if s < 0 else 0)
            return h(s * 0.095, 0.10, -0.03) + d * (v * 0.40)[:, None] + sd * (x * wd)[:, None] - f * (0.055 * np.sin(np.pi * np.clip(0.1 + 0.8 * v, 0, 1)) * (1 - x * x))[:, None]
        a.add(skin(ear, 24, 30), lambda P: P.pick(P.pick(P.full("fur"), ~P.back & (np.abs(P.u - 0.5) < 0.36) & (P.v < 0.88), "dark"), P.v > 0.90, "dark"), group=f"ear{s}")

    # Long legs. Front: shoulder, elbow, wrist. Back: knee forward, heel backward.
    for s in (-1, 1):
        for kind in ("f", "h"):
            if kind == "f":
                lift = hero and s < 0
                dz = 0.16 * w
                J = [V(s * 0.15, 1.28, 0.40), V(s * 0.19, 1.00, 0.30), V(s * 0.17, 0.52, 0.36 + dz * 0.5), V(s * 0.17, 0.12, 0.34 + dz)]
                if lift:
                    J = [V(-0.15, 1.28, 0.42), V(-0.19, 1.02, 0.52), V(-0.17, 0.80, 0.94), V(-0.17, 0.44, 0.82)]
                r = [0.160, 0.105, 0.062, 0.056]
            else:
                dz = (0.20 if s > 0 else -0.24) * w
                J = [V(s * 0.14, 1.34, -0.60), V(s * 0.19, 0.96, -0.44 + dz * 0.5), V(s * 0.17, 0.52, -0.82 + dz), V(s * 0.17, 0.12, -0.72 + dz * 1.2)]
                r = [0.225, 0.130, 0.064, 0.056]
            g = Blob(0.06).cone(J[0], r[0], J[1], r[1]).cone(J[1], r[1], J[2], r[2]).cone(J[2], r[2], J[3], r[3])
            f = J[3]
            drop = 0.30 if (kind == "f" and hero and s < 0) else 0.0
            for j in range(4):
                t = (j - 1.5) * 0.40
                e = f + V(math.sin(t) * 0.20, -0.055 - drop * 0.35, math.cos(t) * 0.19)
                g.cone(f + V(0, -0.02, 0.02), 0.052, e, 0.036, k=0.025).ell(e, (0.044, 0.036, 0.055), k=0.02)
            if f[1] < 0.2:
                g.ground()
            kn = J[1][1]
            a.add(g.mesh(0.016), lambda P, kn=kn, f=f: P.pick(P.pick(P.full("fur"), P.p[:, 1] < kn - 0.10 + 0.18 * (noise(P.p, 8) - 0.5), "light"), P.p[:, 1] < f[1] + 0.03 + 0.05 * (noise(P.p, 12) - 0.5), "dark"), rough=0.12, grain=(12, 4, 12), name=f"{kind}l{s}", group=f"{kind}l{s}")
            for j in range(4):
                t = (j - 1.5) * 0.40
                e = f + V(math.sin(t) * 0.20, -0.055 - drop * 0.35, math.cos(t) * 0.19)
                q = e + V(math.sin(t) * 0.04, 0.005, 0.045)
                a.add(loft([q, q + V(math.sin(t) * 0.02, -0.008, 0.045), q + V(math.sin(t) * 0.03, -0.035, 0.07)], [0.020, 0.015, 0.003], n=6, m=7), "ink", group=f"cl{kind}{s}{j}", line=False)
            # Feathering behind the leg.
            for j in range(6):
                q = lerp(J[1], J[2], 0.10 + 0.15 * j) + V(0, 0, -r[1] * (0.85 - 0.09 * j))
                a.add(tongue(q, (0.03 * (-1) ** j, -0.9, -0.55), (1, 0, 0), 0.20 - 0.015 * j, 0.045, 0.4, n=7), "fur" if j < 3 else "light", group=f"fe{kind}{s}{j}", line=j % 2 == 0)

    # Coat: chest ruff, haunch and belly tufts.
    for i in range(22):
        t = i / 21
        p = lerp(V(0, 1.62, 0.92), V(0, 1.12, 0.66), t) + V(rng.uniform(-0.12, 0.12) * (0.6 + t), 0, 0)
        a.add(tongue(p, (rng.uniform(-0.3, 0.3), -1, 0.15), (0, 0, 1), rng.uniform(0.20, 0.30), 0.055, 0.35, (0, -0.1, -0.15)), "light" if i % 3 else "fur", group=f"ru{i}")
    p, nn = spread(body, 110, lambda c: (c[:, 1] < 1.72) & (c[:, 2] < 0.62), seed=5)
    a.add(tufts(p, nn, V(0, -0.45, -1), 0.19, 0.055, lift=0.14, seed=5), lambda P: P.pick(P.full("fur"), P.v > 0.86, "light"), rough=0.05)

    # Tail: thin, carries the last two bands.
    tail = [V(0, 1.50, -0.80), V(0.04 * w, 1.46, -1.08), V(0.10 * w, 1.30, -1.34), V(0.18 * w, 1.24, -1.62)]
    a.add(loft(tail, [0.095, 0.070, 0.055, 0.014], n=30, m=12), "fur", name="tail", rough=0.1)
    for i in range(9):
        q = spline(tail, 12)[2 + i]
        a.add(tongue(q, (0.05 * (-1) ** i, -0.6, -0.8), (1, 0, 0), 0.20, 0.05, 0.4, n=7), "fur" if i % 2 else "dark", group=f"ta{i}")

    # The veil: eight ribbons from nape to tail, streaming back. Dark at the root, violet body, glowing hem.
    roots = [V(0.02 * w, 2.13, 0.90), V(0, 1.96, 0.76), V(0, 1.78, 0.62), V(0, 1.66, 0.34), V(0, 1.60, 0.02), V(0, 1.60, -0.30), V(0, 1.60, -0.58), V(0.04 * w, 1.50, -1.02)]
    lens = [1.75, 2.00, 2.00, 1.92, 1.80, 1.65, 1.45, 1.15]
    for i, (r0, L) in enumerate(zip(roots, lens)):
        s = (-1) ** i
        spreadx = (0.34 + 0.10 * w) * s
        ph = i * 0.9 + 0.4
        L *= 0.94 + 0.08 * w

        def ribbon(u, v, r0=r0, L=L, s=s, spreadx=spreadx, ph=ph, i=i):
            x = u - 0.25
            back = v * L
            c = np.stack([spreadx * np.sin(np.pi * v * 0.62) + 0.13 * np.sin(v * 7.5 + ph) * v, ((0.50, 0.60, 0.58, 0.54, 0.50, 0.44, 0.38, 0.30)[i]) * np.sin(np.pi * np.clip(v * 0.66, 0, 1)) + 0.10 * np.sin(v * 8.2 + ph) * v, -back * (0.90 - 0.1 * v)], -1)
            wd = (0.30 - 0.012 * i) * np.sin(np.pi * np.clip(0.10 + 0.86 * v ** 0.8, 0, 1)) ** 0.8 + 0.01
            twist = 0.35 * np.sin(v * 6 + ph) * np.clip(v * 2, 0, 1)
            up = np.stack([s * 0.38 + twist * 0.6, 0.92 + 0 * v, 0.20 + 0.25 * v], -1)
            return r0 + c + up * (x * wd)[:, None]

        def aurora(P, i=i):
            out = P.full("violet")
            strand = noise(np.stack([P.v * 26, P.u * 1.6, 0 * P.u + i], -1), 1.0, 3)
            P.pick(out, (strand > 0.60) & (P.u > 0.25), "fur")
            P.pick(out, P.u > 0.66 + 0.42 * (strand - 0.5), "glow")
            P.pick(out, (strand > 0.72) & (P.u > 0.38) & (P.v > 0.10), "glow")
            P.pick(out, P.v < 0.05 + 0.06 * P.u, "dark")
            return P.pick(out, P.u < 0.05, "dark")
        a.add(skin(ribbon, 22, 110), aurora, name=f"veil{i}", group=f"veil{i}")
    a.lamp(V(0, 2.15, 0.2), 0.95, 0.35); a.lamp(V(0, 1.95, -0.6), 0.95, 0.35)
    if hero:
        a.lamp(V(0.02, 1.78, 1.28), 0.45, 0.55)
    for _ in range(22 if hero else 0):
        a.motes.append((V(rng.normal() * 0.45, rng.uniform(1.5, 2.9), rng.uniform(-2.2, 0.8)), rng.uniform(0.007, 0.017)))
    return a
