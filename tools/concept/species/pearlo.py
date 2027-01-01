from ink import *

INFO = dict(
    name="Pearlo", rarity="episch", kind="Krabbler, Muschelträger, vier Beine, zwei Putzarme", dark=True,
    air=("#4c6470", "#25323e", "#0f151d"), night=0.25,
    labels=dict(shell="Schale außen", inner="Schale innen", nacre="Perlmuttrand", body="Körper, Beine", glow="Perle (Signal)"),
    profile=["Ein Krebstier, das mit einer großen, schief getragenen Doppelschale verwachsen ist.",
             "Innen überzieht es ein Leuchtorgan mit Kalk, das ist die Perle, zwei lange Stielaugen spähen über den Schalenrand.",
             "Es geht seitlich, setzt die Beine sehr genau und putzt die Perle mit zwei Bürstenarmen. Sein Stolz: Du sollst sie gut sehen."],
    mark="In der aufgeklappten Schale liegt eine Perle, groß wie ein Kopf, und ihr warmes Licht streift über Rippen aus Perlmutt.",
    motion=[("Obere Schale am Schloss hinten", "Geht bei Neugier weiter auf, das Licht fällt auf dich. Bei Scheu klappt sie zu."),
            ("Zwei Bürstenarme", "Putzen die Perle in kleinen Kreisen, auch im Stehen."),
            ("Stielaugen", "Drehen einzeln und rutschen beim Schließen als Letztes hinein.")],
    fit=(1, 2.4), sizes=[("Obere Schale, offen", "upp"), ("Untere Schale", "low"), ("Perle", "pearl"), ("Bein", "leg0"), ("Bürstenarm", "arm-1"), ("Stielauge", "st1")],
    catch=dict(cover="hoehle", text="Zwischen den Steinen der Höhle steht ein warmer Lichtspalt. Die Schale geht auf, und zwei Stielaugen schieben sich hoch.", yaw=22, pitch=6, size=1.0, sink=0.34, edge=0.34, gap=0.35),
    hero=dict(yaw=30, pitch=7, eye=10), floor=190)


def build(pose):
    a = Animal(dict(shell="#5C5A45", inner="#E2D6BF", nacre="#6E9FA3", body="#9A5F4B"), glow="#FFE9B0")
    a.cast = "#FFD48A"
    hero = pose == "hero"
    rng = np.random.default_rng(7)
    lean = rot((0, 0, 1), 9 if hero else 7)
    hinge = V(0, 1.02, -0.66)
    openup = 66 if hero else 54

    def half(sign, chip):
        def f(u, v):
            # v: 0..0.5 outside from the hinge to the rim, 0.5..1 back along the inside. u: across the fan.
            ph = (u - 0.5) * 2 * 1.42
            out = v < 0.5
            r = np.where(out, v * 2, (1 - v) * 2)
            R = 1.62 * np.cos(ph * 0.60) ** 0.75
            edge = 1 + 0.035 * np.cos(ph * 15) + 0.02 * np.sin(ph * 5 + 1)
            if chip:
                edge = edge - 0.24 * np.exp(-((ph - 0.62) / 0.13) ** 2) - 0.10 * np.exp(-((ph - 0.80) / 0.06) ** 2)
            rho = r * R * (1 + (edge - 1) * smooth(0.55, 1, r))
            x, z = np.sin(ph) * rho * 1.02, np.cos(ph) * rho
            deep = 0.50 * np.sin(np.pi * np.clip(r, 0, 1) ** 0.72 * 0.86) * np.cos(ph * 0.72)
            ring = 0.030 * ((r * 7.0) % 1) * (r > 0.12)
            rib = 0.030 * np.cos(ph * 15) * r
            y = -(deep + np.where(out, ring + rib + 0.05 * (1 - r ** 8), rib * 0.5))
            return np.stack([x, y * sign, z], -1)
        return f

    def shellpaint(chip):
        def f(P):
            out_ = P.v < 0.5
            r = np.where(out_, P.v * 2, (1 - P.v) * 2)
            ph = (P.u - 0.5) * 2 * 1.42
            out = P.full("shell")
            k = (r * 7.0) % 1
            n = noise(P.rest, 7, 1)
            P.pick(out, out_ & (k > 0.84) & (r > 0.12), "ink")
            P.pick(out, out_ & (n > 0.66) & (r > 0.3), "nacre")
            P.pick(out, out_ & (r > 0.945), "nacre")
            P.pick(out, ~out_, "inner")
            P.pick(out, ~out_ & (r > 0.82 + 0.05 * np.cos(ph * 15)), "nacre")
            P.pick(out, ~out_ & (np.cos(ph * 15) > 0.93) & (r > 0.35) & (r < 0.83), "nacre")
            P.pick(out, ~out_ & (r > 0.955), "shell")
            return out
        return f
    low = skin(half(1, False), 150, 130)
    upp = skin(half(-1, True), 150, 130)
    tl = lean @ rot((1, 0, 0), 2)
    tu = lean @ rot((0, 0, 1), 5) @ rot((1, 0, 0), -openup)
    place = lambda R: (lambda p: R @ V(*p) + hinge)
    L_, U_ = place(tl), place(tu)
    for m, R, chip, g in ((low, tl, False, "low"), (upp, tu, True, "upp")):
        q = m.move(r=R)
        q.v = q.v + hinge
        a.add(q, shellpaint(chip), gloss=0.5, rough=0.07, grain=(7, 7, 7), group=g)
    # Lock at the back and growth on the old shell.
    lock = Blob(0.05).cone(L_((-0.22, 0, -0.02)), 0.085, L_((0.22, 0, -0.02)), 0.085)
    a.add(lock.mesh(0.022), "body")
    barn = half(-1, True)
    for u, r, s in ((0.27, 0.62, 0.10), (0.33, 0.70, 0.075), (0.24, 0.74, 0.06), (0.64, 0.45, 0.09), (0.70, 0.52, 0.06)):
        p, p2 = barn(np.array([u]), np.array([r / 2]))[0], barn(np.array([u + 0.004]), np.array([r / 2]))[0]
        n = unit(V(p[0] * 0.5, 1, (p[2] - 0.7) * 0.5))
        p, n = tu @ p + hinge, tu @ n
        a.add(loft([p - n * 0.02, p + n * s * 0.6, p + n * s * 1.05], [s, s * 0.78, s * 0.52], n=8, m=12, tip=False, mod=lambda v, w: 1 + 0.12 * np.cos(w * 2 * np.pi * 6)), lambda P: P.pick(P.full("inner"), P.v > 0.985, "ink"), group=f"b{u}")

    # Soft mantle with a wavy edge, and the pearl bedded in it.
    PC = L_((0.0, 0.10, 0.84))
    def mantle(u, v):
        t = u * 2 * np.pi
        r = 0.30 + v * (0.40 + 0.05 * np.sin(t * 3))
        w = 0.085 * np.sin(t * 11 + 2 * np.sin(t * 2)) * v ** 2
        x, z = np.sin(t) * r * 1.22, 0.82 + np.cos(t) * r * 0.86
        y = -0.25 + 0.30 * v ** 1.7 + w - 0.06 * np.cos(t) * v
        return np.stack([x, y, z], -1) @ tl.T + hinge
    a.add(skin(mantle, 220, 22, closed=True), lambda P: P.pick(P.pick(P.full("body"), P.v > 0.84, "nacre"), (np.abs((P.u * 44) % 1 - 0.5) < 0.09) & (P.v < 0.84), "ink"), gloss=1.1, group="mantle")
    cush = Blob(0.06).ell(L_((0, -0.24, 0.84)), (0.44, 0.16, 0.38), R=tl)
    a.add(cush.mesh(0.03), "body", gloss=1.0)
    # The pearl shines all over, darker swirls keep it round.
    def pearl(P):
        q = P.rest
        sw = noise(q * 1.0 + 0.5 * np.stack([noise(q, 2.2, 1), noise(q, 2.2, 2), noise(q, 2.2, 3)], -1), (1.5, 5.0, 1.5), 4)
        out = P.full("glow")
        fade = P.n @ tl @ V(0.55, -0.72, 0.12)
        P.pick(out, (fade > 0.48 + 0.5 * (sw - 0.5)), "inner")
        return out
    a.add(ball(PC, 0.345, R=tl, n=40), pearl, gloss=3, group="pearl")
    a.lamp(PC + V(0, 0.1, 0.1), 1.45, 1.05)

    # Long eye stalks that look over the rim.
    for s in (-1, 1):
        p0 = L_((s * 0.46, -0.05, 0.62))
        e = p0 + V(s * 0.20, 0.66 if s > 0 else 0.56, 0.42)
        pts = [p0, p0 + V(s * 0.16, 0.20, 0.20), p0 + V(s * 0.26, 0.45, 0.34), e]
        a.add(loft(pts, [0.075, 0.052, 0.044, 0.058], n=40, m=12, mod=lambda v, u: 1 + 0.08 * (np.cos(v * 2 * np.pi * 9) > 0.6)), lambda P: P.pick(P.full("body"), np.cos(P.v * 2 * np.pi * 9) < -0.9, "ink"), gloss=0.8, group=f"st{s}")
        R = look((s * 0.25, 0.05, 1))
        c = e + V(0, 0.06, 0.02)
        a.add(ball(c, 0.105, R), eye_bead)
        a.add(lid(c, 0.105, R, tilt=28, open_=0.45), "body")

    # Brush arms polishing the pearl.
    for s in (-1, 1):
        p0 = L_((s * 0.66, -0.08, 0.70))
        el = p0 + V(s * 0.24, 0.02, 0.62)
        w = PC + (V(-0.30, 0.13, 0.42) if s < 0 else V(0.33, -0.02, 0.40))
        arm = Blob(0.03).cone(p0, 0.085, el, 0.070).ell(el, 0.085).cone(el, 0.066, w, 0.052).ell(w, (0.075, 0.075, 0.06))
        a.add(arm.mesh(0.018), lambda P, e=el: P.pick(P.full("body"), np.abs(np.linalg.norm(P.p - e, axis=1) - 0.12) < 0.014, "ink"), gloss=0.9, group=f"arm{s}")
        d = unit(PC - w)
        fr = look(d)
        for i in range(15):
            t = 2.4 * i
            r = 0.028 * math.sqrt(i)
            o = fr @ V(math.cos(t) * r, math.sin(t) * r, 0)
            gap = np.linalg.norm(PC - w) - 0.36
            e = w + d * max(0.07, gap) + o * 2.1
            a.add(loft([w + o * 0.6, lerp(w + o, e, 0.6) + o * 0.3, e], [0.016, 0.017, 0.010], n=6, m=6), "inner", group=f"br{s}{i % 3}")

    # Four thin legs, sharp feet, placed with care.
    for i, (s, z0, fz, up) in enumerate(((-1, -0.02, 0.62, 0), (1, 0.02, 0.60, 1), (-1, -0.34, -0.72, 0), (1, -0.30, -0.66, 0))):
        hip = V(s * 0.36, 0.66 - s * 0.03, z0)
        kn = V(s * 0.98, 0.84 - s * 0.05, lerp(z0, fz, 0.62))
        sh = V(s * 1.16, 0.36, fz * 0.94)
        ft = V(s * (1.06 if i != 1 else 1.10), 0.0, fz * 1.08)
        if hero and up:
            kn, sh, ft = V(0.98, 0.94, 0.56), V(1.26, 0.56, 0.86), V(1.16, 0.20, 1.04)
        leg = Blob(0.03).cone(hip, 0.115, kn, 0.080).ell(kn, 0.100).cone(kn, 0.072, sh, 0.052).ell(sh, 0.066).cone(sh, 0.050, ft, 0.010)
        if not (hero and up):
            leg.ground(k=0.01)
        a.add(leg.mesh(0.018), lambda P, k=kn, h=sh: P.pick(P.pick(P.pick(P.full("body"), P.p[:, 1] < h[1] - 0.14, "shell"), np.abs(np.linalg.norm(P.p - k, axis=1) - 0.135) < 0.014, "ink"), np.abs(np.linalg.norm(P.p - h, axis=1) - 0.095) < 0.012, "ink"), gloss=0.9, rough=0.05, group=f"leg{i}")
        for j in range(3):
            q = lerp(hip, kn, 0.45 + 0.2 * j) + V(0, 0.08, 0)
            a.add(loft([q, q + V(s * 0.03, 0.05, 0), q + V(s * 0.06, 0.085, 0)], [0.03, 0.02, 0.003], n=5, m=7), "inner", group=f"sp{i}{j}")
    belly = Blob(0.08).ell((0, 0.68, -0.10), (0.46, 0.16, 0.42))
    a.add(belly.mesh(0.03), "body", gloss=0.5)
    for _ in range(12 if hero else 0):
        a.motes.append((PC + V(rng.uniform(-1, 1), rng.uniform(0, 1.0), rng.uniform(0.1, 0.9)), rng.uniform(0.006, 0.012)))
    return a
