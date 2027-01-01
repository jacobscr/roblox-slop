from starsea_kit import *

INFO = dict(
    name="Twinkip", rarity="gewöhnlich", kind="Schweber, Schlangenstern", dark=True,
    air=("#4a5a86", "#232f54", "#0c1228"),
    labels=dict(disc="Scheibe", ring="Armringe", under="Stacheln, Unterseite", glow="Armspitzen (Signal)"),
    profile=["Ein Verwandter der Schlangensterne: kleine gepanzerte Scheibe, daran fünf lange, dünne Arme aus Wirbeln, jeder anders gebogen.",
             "Mit den Stachelkämmen an den Armen fischt er Staub aus dem All, an jeder Armspitze sitzt eine Leuchtdrüse.",
             "Abends übt er ein Blinkmuster, macht Fehler und fängt von vorn an."],
    motion=[("Fünf Arme in je drei Gelenken", "Zwei rudern, drei schleppen nach. Bei Scheu rollen sich alle zu Spiralen ein."),
            ("Leuchtspitzen", "Blinken nacheinander, bei Neugier in deinem Tempo."),
            ("Scheibe", "Bleibt ruhig, kippt nur langsam dem ausgestreckten Arm nach.")],
    fit=(1, 1.8), sizes=[("Scheibe", "disc"), ("Längster Arm", "arm3"), ("Kürzester Arm", "arm2"), ("Leuchtspitze", "tip0")],
    catch=dict(cover="hafen", text="Zwischen den Laternen blinkt ein Licht zu viel. Dann greift ein dünner Arm um die Strebe.", yaw=18, pitch=4, size=1.0, sink=0.24, edge=0.30, gap=0.5),
    hero=dict(yaw=24, pitch=6, eye=8))


def build(pose):
    a = Animal(dict(disc="#8F5E3C", ring="#5C3A2A", under="#D8BC82"), glow="#FFE08C")
    hero = pose == "hero"
    rng = np.random.default_rng(6)
    b = Blob(0.10)
    b.ell((0, 0, 0), (0.33, 0.33, 0.17))
    arms = ((10, 1.42, (0.10, 0.34, -0.10), 0.10), (78, 1.28, (-0.14, -0.10, 0.42), 0.16), (146, 0.98, (0.16, 0.34, 0.50), -0.10), (222, 1.50, (-0.16, -0.52, -0.16), 0.05), (297, 1.22, (0.14, 0.02, -0.46), 0.22))
    for deg, *_ in arms:
        t = math.radians(deg)
        b.cone(V(math.sin(t), math.cos(t), 0) * 0.20, 0.135, V(math.sin(t), math.cos(t), 0) * 0.43, 0.105, k=0.07)

    def plates(P):
        x, y, z = P.rest.T
        r, t = np.hypot(x, y), np.degrees(np.arctan2(x, y))
        out = P.full("disc")
        f1, f2, k = cells(P.rest, 7.5, 2)
        P.pick(out, k > 0.70, "ring")
        near = np.min([np.abs((t - d + 180) % 360 - 180) for d, *_ in arms], axis=0)
        shield = (near < 21) & (r > 0.155) & (r < 0.37) & (z > 0)          # paired shields at each arm
        P.pick(out, shield, "under")
        P.pick(out, shield & (near * r < 0.55), "ring")
        P.pick(out, (np.abs(r - 0.145) < 0.012) & (z > 0), "ring")
        P.pick(out, (f2 - f1 < 0.045) & ~shield, "ring")
        mouth = (z < 0) & (r < 0.20 * (0.62 + 0.38 * np.cos(np.radians(t) * 5 - 0.9)))
        return P.pick(P.pick(out, (z < 0) & (r < 0.26) & ~mouth, "under"), mouth, "ink")
    a.add(b.mesh(0.018), plates, name="disc", rough=0.10, grain=(16, 16, 16), gloss=0.3)

    for i, (deg, L, bend, lift) in enumerate(arms):
        t = math.radians(deg)
        o, q, f = V(math.sin(t), math.cos(t), 0), V(math.cos(t), -math.sin(t), 0), V(0, 0, 1)
        if hero and i == 1:       # held out to you
            pts = [o * 0.36, o * 0.62 + f * 0.16 - q * 0.10, o * 0.86 + f * 0.52 - q * 0.02, o * 0.98 + f * 0.90 - q * 0.22, o * 0.88 + f * 1.02 - q * 0.46]
        else:
            pts = [o * 0.36, o * (0.30 + L * 0.28) + q * bend[0] + f * lift, o * (0.30 + L * 0.58) + q * bend[1] * 0.75 + f * lift * 0.3, o * (0.28 + L * 0.84) + q * bend[1] * 1.15 + f * lift * 1.5]
            e = pts[-1]
            s = math.copysign(1, bend[2])
            pts += [e + o * 0.17 + q * bend[2] * 0.45, e + o * 0.20 + q * (bend[2] * 0.45 + 0.22 * s), e + o * 0.03 + q * (bend[2] * 0.45 + 0.27 * s)]
        n = 20
        m = loft(pts, [0.112, 0.100, 0.082, 0.062, 0.044, 0.036], [0.095, 0.085, 0.070, 0.055, 0.040, 0.034], up=f, n=180, m=14, mod=rings(n, 0.20, 0.80))

        def skin_(P, n=n):
            x = (P.v * n) % 1
            out = P.full("disc")
            P.pick(out, np.floor(P.v * n + 1e-6) % 3 == 1, "ring")
            P.pick(out, x > 0.84, "ring")
            return P.pick(out, (np.sin(2 * np.pi * P.u) < -0.55), "under")
        a.add(m, skin_, name=f"arm{i}", group=f"arm{i}", gloss=0.5, line=True)
        c = spline(pts, 180)
        rr = spline([0.112, 0.100, 0.082, 0.062, 0.044, 0.036], 180)[:, 0]
        tt, side, top = frames(c, f)
        for j in range(1, n - 1):       # combs of spines, two per vertebra and side
            k = int((j + 0.4) * 180 / n)
            for s in (-1, 1):
                for w, z in ((1.0, 0.25), (0.8, -0.35)):
                    d = unit(side[k] * s + tt[k] * 0.62 + top[k] * z)
                    l = (0.05 + 1.15 * rr[k]) * w * rng.uniform(0.9, 1.15)
                    p = c[k] + side[k] * s * rr[k] * 0.8 + top[k] * z * rr[k] * 0.6
                    a.add(loft([p, p + d * l * 0.6, p + d * l + tt[k] * 0.02], [0.016, 0.014, 0.003], n=5, m=6), "under", group=f"sp{i}", line=False)
        for s in (-1, 1):         # two light sensing points per arm
            p = o * 0.300 + q * s * 0.052 + f * 0.142
            a.add(ball(p, 0.026, n=12), "ink", group=f"ey{i}{s}", gloss=2)
        tipc, d = c[-1], tt[-1]
        bulb = Blob(0.02).cone(tipc - d * 0.01, 0.046, tipc + d * 0.06, 0.070).cone(tipc + d * 0.06, 0.066, tipc + d * 0.15, 0.022)
        a.add(bulb.mesh(0.012), "glow", name=f"tip{i}", group=f"tip{i}")
        a.lamp(tipc, 0.42, 0.7)
    if hero:
        turn(a, rot((0, 0, 1), 7))
        dust(a, rng, 22, (-1.3, -0.9, -0.4), (1.4, 1.3, 1.0), (0.005, 0.012))
    return settle(a)
