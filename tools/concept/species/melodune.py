from ink import *

INFO = dict(
    name="Melodune", rarity="episch", kind="Läufer, Sandskink mit sechs Beinen und Rückenpfeifen",
    air=("#f0d3ac", "#cf9b73", "#6e4840"),
    labels=dict(scale="Schuppen", pipe="Röhren, Bauch", flank="Flanke", glow="Glut in den Röhren (Signal)"),
    profile=["Ein langer, niedriger Sandskink mit sechs kurzen Beinen und glatten Schuppen, der mehr durch den Sand schwimmt, als dass er läuft.",
             "Auf dem Rücken stehen sieben hohle Stacheln, zur Mitte hin höher, er drückt Luft hindurch, und jeder hat seinen eigenen Ton.",
             "Zum Singen bleibt er stehen und wiegt sich, und nach jedem Lied wartet er auf die Antwort der Düne."],
    mark="Sieben hohle Pfeifen stehen wie eine Orgel auf dem Rücken. Beim Singen glimmt in jeder türkises Licht, eine nach der anderen.",
    motion=[("Sieben Röhren am Rücken", "Richten sich zum Singen auf, bei Scheu klappen sie nach hinten."),
            ("Rumpf in zwei Teilen", "Schlängelt flach, die Welle läuft vom Hals bis zur Schwanzspitze."),
            ("Kopf am tiefen Hals", "Spürt dicht über dem Sand, hebt sich nach dem Lied und horcht.")],
    fit=(1, 2.6), sizes=[("Körper mit Schwanz", "body"), ("Kopf", "head"), ("Röhre, groß", "p3"), ("Röhre, klein", "p0"), ("Röhrenglut", "core3"), ("Bein", "leg10")],
    catch=dict(cover="sand", text="Aus der Düne ragen sieben helle Röhren, und der Wind klingt auf einmal wie ein Akkord. Dann taucht davor ein flacher Kopf auf.", yaw=38, pitch=6, size=0.86, sink=0.42, edge=0.42, gap=1.0, seed=4),
    hero=dict(yaw=44, pitch=13, eye=15), headroom=400, floor=250)


def build(pose):
    a = Animal(dict(scale="#BD7466", pipe="#E3CFB0", flank="#6F3F40"), glow="#56C9BD")
    hero = pose == "hero"
    rng = np.random.default_rng(31)
    b_ = 1.0 if hero else 0.0
    # Spine from the neck to the tip of the tail.
    if hero:
        sp = [(0.16, 0.98, 1.66), (0.10, 0.84, 1.36), (0.0, 0.72, 0.90), (-0.10, 0.70, 0.35), (-0.08, 0.70, -0.25), (0.06, 0.68, -0.80), (0.16, 0.60, -1.25), (0.10, 0.36, -1.70), (-0.22, 0.14, -2.15), (-0.62, 0.07, -2.45)]
        H, T = V(0.24, 1.06, 1.92), rot((0, 1, 0), 24) @ rot((0, 0, 1), -8) @ rot((1, 0, 0), 8)
    else:
        sp = [(0, 0.44, 1.72), (0, 0.58, 1.38), (0, 0.72, 0.90), (0.03, 0.74, 0.35), (0.0, 0.74, -0.25), (-0.03, 0.71, -0.80), (0, 0.60, -1.25), (0.02, 0.36, -1.72), (0.03, 0.14, -2.20), (0.02, 0.06, -2.62)]
        H, T = V(0, 0.30, 1.98), rot((1, 0, 0), 12)
    rx = [0.14, 0.16, 0.30, 0.41, 0.42, 0.39, 0.30, 0.18, 0.09, 0.012]
    ry = [0.16, 0.19, 0.28, 0.33, 0.34, 0.31, 0.25, 0.155, 0.08, 0.012]
    N, M = 150, 48
    cen, RX, RY = spline(np.array(sp, float), N), spline(rx, N)[:, 0], spline(ry, N)[:, 0]
    a.add(loft(sp, ry, rx, up=(1, 0, 0), n=N, m=M), lambda P: coat(P), name="body", gloss=1.3, rough=0.03)

    def coat(P):
        out = P.full("scale")
        x, y = P.u * 22, P.v * 62
        g = np.minimum(np.abs((x + y) % 2 - 1), np.abs((x - y) % 2 - 1))           # smooth lozenge scales
        low = P.n[:, 1] + 0.10 * np.sin(P.v * 62 * np.pi)
        P.pick(out, (g < 0.13), "flank")
        P.pick(out, (low < 0.02) & (g > 0.13), "flank")
        P.pick(out, (low < 0.02) & (low > -0.06), "pipe")
        P.pick(out, low < -0.50, "pipe")
        band = (np.abs((P.v * 9.5 + 0.2) % 1 - 0.5) < 0.085 + 0.05 * np.abs(P.n[:, 0])) & (P.v > 0.50)
        P.pick(out, band & (low > 0.02), "flank")
        spot = (np.round((x + y) / 2) * 7 + np.round((x - y) / 2) * 13) % 11
        return P.pick(out, (spot == 3) & (g > 0.24) & (low > 0.10), "pipe")

    # Head: flat keeled wedge that dives into sand.
    h = lambda x, y, z: H + T @ V(x, y, z)
    k = Blob(0.09)
    k.ell(h(0, 0.01, -0.04), (0.285, 0.165, 0.26), R=T)
    k.cone(h(0, -0.01, 0.12), 0.165, h(0, -0.055, 0.50), 0.060)
    k.cone(h(-0.09, -0.06, 0.30), 0.065, h(0.09, -0.06, 0.30), 0.065)
    k.cone(h(0, 0.01, -0.12), 0.14, cen[4], 0.14, k=0.05)
    for s in (-1, 1):
        k.ell(h(s * 0.205, 0.085, 0.045), (0.080, 0.065, 0.105), k=0.06)

    def face(P):
        q = (P.p - H) @ T
        out = P.full("scale")
        f1, f2, c = cells(np.abs(q), (7.5, 9, 6.5), 4)            # large shields on the skull
        P.pick(out, (f2 - f1 < 0.06) & (q[:, 1] > 0.0), "flank")
        P.pick(out, q[:, 1] < -0.060 - 0.05 * q[:, 2], "pipe")
        mouth = np.abs(q[:, 1] + 0.060 + 0.05 * q[:, 2] - 0.02 * np.sin(q[:, 2] * 12)) < 0.010
        P.pick(out, mouth & (q[:, 2] > -0.10), "ink")
        stripe = (np.abs(q[:, 1] - 0.05 + 0.12 * (q[:, 2] - 0.05)) < 0.030) & (np.abs(q[:, 0]) > 0.10)
        P.pick(out, stripe & ((q[:, 2] > 0.13) | (q[:, 2] < -0.05)), "flank")
        return P.pick(out, (((np.abs(q[:, 0]) - 0.050) / 0.014) ** 2 + ((q[:, 2] - 0.475) / 0.022) ** 2 < 1) & (q[:, 1] > -0.06), "ink")
    a.add(k.mesh(0.018), face, name="head", gloss=1.2, rough=0.03)

    def slit(P):
        x, y, z = P.rest.T
        out = P.full("pipe")
        P.pick(out, z < 0.28, "ink")
        P.pick(out, (np.abs(x) / 0.17) ** 1.6 + (np.abs(y) / 0.72) ** 2.4 < 1, "ink")
        return P.pick(out, (x + 0.32) ** 2 + (y - 0.36) ** 2 < 0.016, "shine")
    for s in (-1, 1):
        R = T @ look((s * 0.88, 0.22, 0.42))
        c = h(s * 0.235, 0.100, 0.055)
        a.add(ball(c, 0.070, R), slit, gloss=1.2)
        a.add(lid(c, 0.070, R, tilt=22, open_=0.46), "flank")
    # Folds of the throat.
    _, sd, tp = frames(cen, (1, 0, 0))
    for j in range(3):
        i = 5 + 4 * j
        ring = [cen[i] + tp[i] * math.cos(w) * RX[i] * 1.01 + sd[i] * math.sin(w) * RY[i] * 1.01 for w in np.linspace(0.5, 2.64, 18) + (math.pi if (sd[i][1] > 0) else 0)]
        a.add(loft(ring, [0.004, 0.022, 0.026, 0.022, 0.004], n=40, m=8), "flank", group=f"gular{j}", name="body")

    # Seven hollow pipes. They fan out to both sides, so that the row also reads from the front.
    spec = [(0.98, -50, 0.66, 0.105), (0.66, 33, 0.98, 0.120), (0.32, -16, 1.30, 0.140), (-0.04, 1, 1.56, 0.155), (-0.40, 17, 1.28, 0.140), (-0.76, -33, 0.96, 0.120), (-1.08, 50, 0.64, 0.105)]
    for i, (z, ang, L, r) in enumerate(spec):
        j = int(np.argmin(np.abs(cen[:, 2] - z)))
        g = math.radians(ang)
        d = unit(V(math.sin(g), math.cos(g), -0.16 - 0.10 * (z < -0.3) + (0.10 if z > 0.5 else 0)))
        p0 = cen[j] + V(math.sin(g) * RX[j] * 0.62, RY[j] * 0.70 * math.cos(g), 0)
        R = look(V(0, 0, 1) - d * d[2], d)              # local y along the pipe, local z to the front
        cap = 0.16 * r / 0.15

        def tube(u, v, p0=p0, R=R, L=L, r=r, i=i, cap=cap):
            t = u * 2 * np.pi
            up_ = np.where(v < 0.70, v / 0.70 * L, np.where(v < 0.76, L, L - (v - 0.76) / 0.24 * 0.34))
            f = np.clip(v / 0.70, 0, 1)
            out_ = r * (1.28 - 0.42 * smooth(0, 0.22, f) + 0.20 * smooth(0.55, 1, f))
            ridge = 1 + 0.030 * np.sin(f * L * 46) * (v < 0.68)
            w = np.where(v < 0.70, out_ * ridge, np.where(v < 0.76, lerp(out_, r * 0.78, np.clip((v - 0.70) / 0.06, 0, 1)), r * 0.76))
            lip = np.where(v > 0.55, cap * np.cos(t) * -0.55 * smooth(0.55, 0.70, v), 0) + 0.020 * np.sin(5 * t + i) * (np.abs(v - 0.72) < 0.06)
            return p0 + np.stack([np.sin(t) * w, up_ + lip, np.cos(t) * w], -1) @ R.T
        def horn(P, i=i, L=L):
            f = P.v / 0.70
            a_ = np.minimum(P.u, 1 - P.u)                     # 0 at the front
            out = P.full("pipe")
            P.pick(out, (f < 0.20 + 0.05 * np.sin(P.u * 31)), "scale")
            P.pick(out, (f < 0.09), "flank")
            P.pick(out, (np.abs((f * L * 5.2) % 1 - 0.5) < 0.05) & (f < 0.96) & (f > 0.2), "scale")
            P.pick(out, P.v > 0.77, "flank")
            # Sounding mouth: a slanted window with a sharp upper lip.
            y0 = 0.40 if i != 3 else 0.42
            dy = (f - y0) * L
            win = (dy > -0.07) & (dy < 0.13) & (a_ < 0.115 * np.sqrt(np.clip(1 - np.maximum(0, dy) / 0.13, 0, 1)))
            P.pick(out, (dy > -0.105) & (dy < 0.18) & (a_ < 0.150 * np.sqrt(np.clip(1 - np.maximum(0, dy) / 0.18, 0, 1))) & (f < 1), "flank")
            return P.pick(out, win, "glow")
        a.add(skin(tube, 64, 90, closed=True), horn, name=f"p{i}", group=f"p{i}", gloss=0.5, rough=0.05)
        a.add(loft([p0 + d * (L - 0.27), p0 + d * (L - 0.24)], [r * 0.77, r * 0.77], n=4, m=20, tip=False), "glow", group=f"core{i}", name=f"core{i}")
        a.lamp(p0 + d * (L * 0.40) + R @ V(0, 0, r + 0.16), 0.42, 0.40)
        # Collar of raised scales where the pipe grows out.
        for w in range(9):
            t = 2 * math.pi * w / 9
            o = R @ V(math.sin(t), 0, math.cos(t))
            q = p0 + d * 0.03 + o * r * 1.05
            a.add(loft([q, q + o * 0.05 + d * 0.07, q + o * 0.045 + d * 0.16], [0.040, 0.046, 0.0], [0.020, 0.018, 0.0], up=o, n=7, shape="blade", tip=False), "scale" if w % 2 else "flank", group=f"col{i}", name="body")
        if hero:
            for m in range(3):
                a.motes.append((p0 + d * (L + 0.18 + 0.22 * m + 0.1 * rng.random()) + V(rng.normal() * 0.07, 0, rng.normal() * 0.07), 0.030 - 0.007 * m))

    # Six short legs, elbows out, feet far from the head.
    for s in (-1, 1):
        for i, z in enumerate((1.00, -0.10, -1.16)):
            j = int(np.argmin(np.abs(cen[:, 2] - z)))
            st = (0.20 if (i + (s > 0)) % 2 else -0.14) if hero else (0.05 if i == 0 else -0.04)
            lift = 0.12 if (hero and (i + (s > 0)) % 2 and i < 2) else 0
            c = cen[j]
            sh = c + V(s * RX[j] * 0.72, -0.04, 0)
            el = V(s * 0.66 + c[0] * 0.5, 0.64 + lift * 0.5, z - 0.04 + st * 0.5)
            wr = V(s * 0.72 + c[0] * 0.5, 0.13 + lift, z + 0.08 + st)
            leg = Blob(0.04).cone(sh, 0.165, el, 0.105).cone(el, 0.108, wr, 0.066)
            leg.ell(wr + V(s * 0.02, -0.06, 0.03), (0.088, 0.050, 0.095), k=0.03)
            for m, sp_ in enumerate((-0.35, 0.10, 0.55, 1.0)):
                e = wr + V(s * math.sin(sp_) * 0.20, -0.085, math.cos(sp_) * 0.22 + 0.02)
                leg.cone(wr + V(0, -0.06, 0.03), 0.038, e, 0.028, k=0.02)
                a.add(loft([e, e + V(s * math.sin(sp_), 0, math.cos(sp_)) * 0.06, e + V(s * math.sin(sp_), -0.25, math.cos(sp_)) * 0.11], [0.028, 0.020, 0.003], n=6, m=8), "pipe", group=f"cl{s}{i}{m}")
            if not lift:
                leg.ground()
            a.add(leg.mesh(0.019), lambda P, el=el: P.pick(P.pick(P.full("scale"), (cells(P.p, 11, 3)[0] > 0.56), "flank"), P.p[:, 1] < 0.20 + (0.1 if hero else 0), "flank"), group=f"leg{s}{i}", gloss=0.8, rough=0.04)
    return a
