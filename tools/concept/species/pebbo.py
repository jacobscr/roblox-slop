from ink import *

INFO = dict(
    name="Pebbo", rarity="gewöhnlich", kind="Krabbler, Kugelassel mit sechs Beinen",
    air=("#e6cdb0", "#b99880", "#6a5550"),
    labels=dict(plate="Platten", edge="Plattenkanten", skin="Haut", joint="Haut dazwischen (Signal)"),
    profile=["Eine große Assel mit fünf breiten Rückenplatten, die aussehen wie Kiesel, aber weich sind wie dickes Leder.",
             "Vorn schaut ein kurzer, stumpfer Kopf mit zwei Fühlern heraus, die wirken wie aufgereihter Kies.",
             "Bei Gefahr klappt sie zu, kullert den Hang hinab und glaubt dann, man sehe sie nicht, auch mitten auf dem Weg."],
    motion=[("Fünf Rückenplatten", "Schieben sich übereinander, beim Einrollen entsteht ein geschlossener Kiesel."),
            ("Zwei Fühler", "Tasten abwechselnd vor, sie kommen beim Öffnen zuerst heraus."),
            ("Sechs Beine", "Trippeln in zwei Dreiergruppen, kurze Stöße und viele Stopps.")],
    fit=(1, 1.7), sizes=[("Panzer, offen", "shell"), ("Platte, größte", "pl2"), ("Kopf", "head"), ("Fühler", "fe1"), ("Bein", "leg11")],
    catch=dict(cover="sandfels", text="Ein Kiesel, der nicht ganz stillliegt. Eine Platte hebt sich, zwei Fühler tasten heraus.", yaw=32, pitch=8, size=0.84, sink=0.26, edge=0.36, gap=0.5, pose="ball"),
    hero=dict(yaw=40, pitch=10), headroom=430, floor=250)


def build(pose):
    a = Animal(dict(plate="#6E6661", edge="#8F857C", skin="#DDBB9F", joint="#D8963A"))
    hero, ball_ = pose == "hero", pose == "ball"
    rng = np.random.default_rng(14)
    n = 5
    C = V(0, 0.80, -0.06) if ball_ else V(0, 0.56, -0.08)
    RX, RY, RZ = (0.80, 0.80, 0.92) if ball_ else (0.76, 1.10, 1.00)
    start, span = (-52, 306) if ball_ else (4, 176)

    def on(phi, psi, k=1.0):
        """Point of the back: phi runs from the nose over the back to the rump, psi to the side."""
        c = np.cos(psi) ** 0.80
        if not ball_:       # bands run straight down the flanks, they do not fan out from one point
            sx = RX * np.sin(psi) * k * (0.74 + 0.26 * np.sin(np.clip(phi, 0, np.pi)))
            low = -0.16 * (1 - c) * np.sin(np.clip(phi, 0, np.pi))
            return C + np.stack([sx + 0.05 * np.sin(phi), RY * np.sin(phi) * c * k + low, RZ * np.cos(phi) * k * (0.90 + 0.10 * c)], -1)
        r = k * (1 + 0.045 * np.sin(phi * 2.3 + 0.8) * (0 if ball_ else 1))
        return C + np.stack([RX * np.sin(psi) * k * (0.80 + 0.20 * np.sin(np.clip(phi, 0, np.pi))) + 0.05 * np.sin(phi), RY * np.sin(phi) * c * r, RZ * np.cos(phi) * c * r], -1)
    for i in range(n):
        pitch = span / n
        f0 = math.radians(start + i * pitch - (4 if ball_ else 1))
        f1 = math.radians(start + (i + (1.06 if ball_ else 0.80)) * pitch)
        if ball_ and i == 1:            # the gap through which it looks out
            f0 += math.radians(20)
        gape = 0.26 if (ball_ and i == 0) else 0
        raise_ = 0.16 if (i == 0 and hero) else (0.07 if i == 0 else 0)
        size = [0.93, 1.02, 1.07, 1.02, 0.92][i] if not ball_ else 1.0
        ps = [0.96, 1.06, 1.10, 1.06, 0.96][i] * 1.25 if not ball_ else 1.53
        sd = i * 3.7

        def plate(u, v, f0=f0, f1=f1, size=size, ps=ps, raise_=raise_, sd=sd, gape=gape):
            w = np.where(u < 0.46, u / 0.46, np.where(u < 0.54, 1, (1 - u) / 0.46))     # outside to the rear edge, back on the inside
            inner = smooth(0.46, 0.54, u)
            x = v * 2 - 1
            psi = np.sign(x) * np.abs(x) ** 0.92 * ps * (1 - 0.10 * np.abs(2 * w - 1) ** 2)
            th = 0.115 * np.sqrt(np.clip(1 - np.abs(x) ** 6, 0, 1)) * np.sqrt(np.clip(1 - (2 * w - 1) ** 8, 0, 1))
            k = size + (0.085 + gape) * w + raise_ * (1 - w) + th * (1 - inner) - 0.02 * inner
            p = on(lerp(f0, f1, w), psi, k)
            lump = (noise(p * V(1, 1, 1), 3.2, int(sd) + 1) - 0.5) * 0.085 + (noise(p, 9, 2) - 0.5) * 0.022
            return p + unit(p - C) * (lump * (1 - inner))[:, None]

        def stone(P, sd=sd):
            x = np.abs(P.v * 2 - 1)
            w = np.where(P.u < 0.46, P.u / 0.46, 1)
            out = P.full("plate")
            P.pick(out, P.u > 0.56, "skin")
            m = noise(P.p, (4, 4, 9), 7)
            P.pick(out, (P.u < 0.54) & ((w > 0.84 + 0.10 * (m - 0.5)) | (x > 0.93) | (w < 0.07)), "edge")
            P.pick(out, (P.u < 0.50) & (noise(P.p, 12, 5) > 0.73), "edge")
            f1_, f2_, k = cells(P.p, (2.6, 2.6, 2.6), 4)
            return P.pick(out, (P.u < 0.46) & (f2_ - f1_ < 0.016) & (w < 0.83) & (m > 0.48), "ink")
        a.add(skin(plate, 70, 60, closed=True), stone, name="shell" if i != 2 else "pl2", group=f"pl{i}", rough=0.16, grain=(9, 9, 9))
    for q in a.parts:       # one name for the whole shell, one for the largest plate
        q["name"] = "shell" if q["name"] != "pl2" else "pl2"

    if not ball_:
        # Soft body under the plates, amber where it shows between them.
        b = Blob(0.16)
        for k in range(9):
            phi = math.radians(lerp(14, 166, k / 8))
            b.ell(C + V(0.05 * math.sin(phi), 0.16 + RY * math.sin(phi) * 0.44, RZ * math.cos(phi) * 0.66), (0.60 - 0.08 * abs(k - 4) / 4, 0.24 + 0.20 * math.sin(phi), 0.32))
        b.ell((0, 0.68, -0.05), (0.54, 0.16, 0.84))

        def under(P):
            out = P.full("joint")
            P.pick(out, P.p[:, 1] < 0.84, "skin")
            return P.pick(out, (P.p[:, 1] < 0.84) & (np.abs((P.p[:, 2] * 3.2) % 1 - 0.5) < 0.04), "joint")
        a.add(b.mesh(0.040), under, rough=0.06, name="belly")
        def skin_(u, v):
            p = on(np.radians(lerp(6., 174., u)), (v * 2 - 1) * 1.30, 1.035)
            return p
        a.add(skin(skin_, 90, 50), lambda P: P.pick(P.full("joint"), np.abs((P.u * 40) % 1 - 0.5) < 0.10, "skin"), group="jt")
    # Head hangs low between the front legs, free of the shell.
    H = V(0.06, 0.36, 1.06) if hero else V(0, 0.30, 1.02)
    T = rot((0, 1, 0), 10) @ rot((1, 0, 0), 8) if hero else rot((1, 0, 0), 10)
    if ball_:
        H, T = V(0, 1.00, 0.72), np.eye(3)
    h = lambda x, y, z: H + T @ V(x, y, z)
    if not ball_:
        k = Blob(0.07)
        k.cone((0, 0.64, 0.66), 0.19, h(0, 0.04, -0.05), 0.20)
        k.ell(h(0, 0.02, 0.04), (0.255, 0.205, 0.22), R=T)
        k.ell(h(0, -0.06, 0.17), (0.19, 0.125, 0.12), R=T)
        for s in (-1, 1):
            k.ell(h(s * 0.10, -0.155, 0.18), (0.055, 0.045, 0.06), k=0.03)

        def face(P):
            q = (P.p - H) @ T
            out = P.full("skin")
            P.pick(out, (q[:, 2] < -0.04) & (np.abs((q[:, 2] * 11) % 1 - 0.5) < 0.10), "joint")
            P.pick(out, (((np.abs(q[:, 0]) - 0.05) / 0.017) ** 2 + ((q[:, 1] + 0.03) / 0.015) ** 2 < 1) & (q[:, 2] > 0.2), "ink")
            return P.pick(out, (q[:, 1] > 0.165 + 0.03 * noise(P.p, 12)) & (q[:, 2] > -0.06), "edge")
        a.add(k.mesh(0.020), face, name="head", rough=0.08, grain=(12, 6, 12), gloss=0.4)
        for s in (-1, 1):
            R = T @ look((s * 0.72, 0.28, 0.66))
            a.add(ball(h(s * 0.185, 0.085, 0.170), 0.050, R), eye_bead)
    else:
        for s in (-1, 1):
            a.add(ball(H + V(s * 0.15, 0.06, 0.13), 0.055, look((s * 0.4, 0.2, 1))), eye_bead)
        a.add(Blob(0.1).ell(H + V(0, 0.05, -0.06), (0.30, 0.20, 0.20)).mesh(0.025), "skin")
    # Feelers: strings of gravel that reach out past the shell on both sides.
    for s in (-1, 1):
        up = 0.16 if (hero and s > 0) else 0
        o = h(s * 0.13, 0.16, 0.10)
        p = [o, o + V(s * 0.26, 0.26 + up, 0.20), o + V(s * 0.66, 0.50 + up * 1.4, 0.18), o + V(s * 1.08, 0.80 + up * 1.4, 0.04)]
        if ball_:
            o = H + V(s * 0.24, 0.10, 0.10)
            p = [o, o + V(s * 0.16, 0.22, 0.20), o + V(s * 0.42, 0.44, 0.30), o + V(s * 0.72, 0.48, 0.26)]
        c = spline(p, 11)
        a.add(loft(p, [0.030, 0.028, 0.026, 0.020], n=24, m=8), "skin", group=f"fe{s}", name=f"fe{s}")
        for i in range(11):
            r = 0.066 * (1 - 0.035 * i) * (1.0 if i % 2 else 0.84)
            R = rot(rng.normal(size=3), 40)
            a.add(ball(c[i], (r * 1.12, r * 0.92, r), R, n=12), "edge" if i % 3 == 0 else ("plate" if i % 3 == 1 else "skin"), group=f"fe{s}", line=True, name=f"fe{s}")
            a.parts[-1]["group"] += i
    if ball_:
        return a
    # Six short legs, splayed so that light shows between them and the head.
    for s in (-1, 1):
        for i, (z, dz) in enumerate(((0.52, 0.16), (-0.06, 0.02), (-0.62, -0.16))):
            lift = 0.14 if (hero and (i + (s > 0)) % 2 == 0) else 0
            p0, p1 = V(s * 0.44, 0.62, z), V(s * 0.74, 0.60 + lift, z + dz * 0.7)
            p2, p3 = V(s * 0.86, 0.26 + lift, z + dz * 1.2), V(s * 0.82, 0.045 + lift, z + dz * 1.2 + 0.06)
            leg = Blob(0.03).cone(p0, 0.13, p1, 0.100).cone(p1, 0.105, p2, 0.068).cone(p2, 0.080, p3, 0.048, k=0.02)
            a.add(leg.mesh(0.020), lambda P, k=p1, m=p2: P.pick(P.pick(P.full("skin"), np.abs(np.linalg.norm(P.p - k, axis=1) - 0.12) < 0.018, "joint"), np.abs(P.p[:, 1] - m[1]) < 0.018, "joint"), group=f"leg{s}{i}", rough=0.08)
            for j in (-1, 1):
                q = p3 + V(s * 0.03 + j * 0.03, -0.01, 0.05)
                a.add(loft([q, q + V(s * 0.02 + j * 0.02, 0, 0.055), q + V(s * 0.03 + j * 0.03, -0.035, 0.085)], [0.036, 0.028, 0.005], n=6, m=8), "plate", group=f"cw{s}{i}{j}")
    return a
