from ink import *

INFO = dict(
    name="Mirajoo", rarity="legendär", kind="Läufer, hochbeiniger Wüstenläufer mit Segelhörnern",
    air=("#c48f74", "#7d4f5c", "#2c2238"),
    labels=dict(fur="Fell", scale="Spiegelschuppen", leg="Beine, Rückenlinie", glow="Hornsegel (Signal)"),
    profile=["Ein hohes, schmales Huftier der Dünen mit langem Hals und zwei nach hinten gebogenen Hörnern, an denen je ein Segel aus glasigen Schuppen hängt.",
             "Die Beine werden nach unten dünner und heller, bis sie im Sand verschwinden, und auf dem Rücken liegen kleine Spiegelschuppen, die den Himmel zurückwerfen.",
             "Es geht ohne Geräusch und ohne Staub, bleibt oft stehen wie ein Bild und prüft, ob du echt bist."],
    mark="Zwei Hornsegel aus glasigen Schuppen, die das Licht fangen und helle Flecken auf den Sand werfen.",
    motion=[("Hals in zwei Gelenken", "Senkt sich bei Neugier langsam, die Segel kippen dabei ins Licht."),
            ("Vier Beine, Hüfte, Knie, Fessel", "Schreiten im Kreuzgang, lange Pausen, die Hufe setzen ohne Staub auf."),
            ("Zwei Hornsegel", "Schwingen beim Gehen nach, bei Scheu dreht es sich schmal und sie legen sich an.")],
    fit=(1, 3.5), sizes=[("Rumpf", "trunk"), ("Hals mit Kopf", "neck"), ("Horn mit Segel", "sail1"), ("Vorderbein", "leg10"), ("Hinterbein", "leg11"), ("Schwanz", "tail")],
    catch=dict(cover="sand", text="Über dem Dünenkamm stehen zwei helle Segel in der Luft. Dann hebt sich darunter ein schmaler Kopf und sieht dich an.", yaw=38, pitch=3, size=1.35, sink=0.62, edge=0.40, gap=0.95, pose="rest"),
    hero=dict(yaw=50, pitch=6, eye=15), headroom=300, floor=170)


def build(pose):
    a = Animal(dict(fur="#DFC7A2", scale="#4A9A9C", leg="#BC6038"), glow="#BFF3EA")
    a.hot = 0.35
    hero = pose == "hero"
    rng = np.random.default_rng(21)

    # Trunk: deep chest, tucked waist, light haunch. Carried high.
    b = Blob(0.16)
    b.ell((0, 2.04, 0.50), (0.27, 0.40, 0.42))
    b.ell((0, 2.14, -0.08), (0.235, 0.29, 0.58))
    b.ell((0, 2.13, -0.78), (0.26, 0.33, 0.40))
    b.ell((0, 2.30, 0.42), (0.17, 0.24, 0.30))                 # withers
    b.cone((0, 2.20, -1.03), 0.16, (0, 2.22, -1.20), 0.08)
    trunk = b.mesh(0.026)

    def coat(P):
        x, y, z = P.p.T
        n = noise(P.p, (5, 9, 5)) - 0.5
        out = P.full("fur")
        P.pick(out, (np.abs(x) < 0.040 + 0.012 * np.sin(z * 19)) & (P.n[:, 1] > 0.5), "leg")
        return out
    a.add(trunk, coat, name="trunk", rough=0.10, grain=(9, 9, 3))

    # Neck and head.
    if hero:
        N = [V(0, 2.20, 0.74), V(0.03, 2.50, 1.08), V(0.10, 2.70, 1.30), V(0.16, 2.79, 1.45)]
        H, T = V(0.19, 2.82, 1.56), rot((0, 1, 0), 8) @ rot((1, 0, 0), 24) @ rot((0, 0, 1), -10)
    else:
        N = [V(0, 2.20, 0.74), V(0, 2.58, 0.98), V(0, 2.90, 1.04), V(0, 3.08, 1.12)]
        H, T = V(0.02, 3.14, 1.22), rot((0, 1, 0), 20) @ rot((1, 0, 0), 14)      # turned a little: the muzzle shows from the front
    h = lambda x, y, z: H + T @ V(x, y, z)
    k = Blob(0.08).chain(N, [0.25, 0.135, 0.100, 0.092])
    k.ell(h(0, 0, 0), (0.112, 0.122, 0.165), R=T)
    k.cone(h(0, -0.025, 0.12), 0.092, h(0, -0.085, 0.47), 0.054)
    k.ell(h(0, -0.085, 0.515), (0.060, 0.052, 0.050), R=T, k=0.04)
    k.ell(h(0.072, -0.075, 0.00), (0.050, 0.075, 0.090), R=T, k=0.05, both=False)
    k.ell(h(-0.072, -0.075, 0.00), (0.050, 0.075, 0.090), R=T, k=0.05)
    for s in (-1, 1):
        k.chain([h(s * 0.10, 0.060, 0.02), h(s * 0.085, 0.075, 0.13), h(s * 0.045, 0.030, 0.26)], [0.030, 0.030, 0.018], k=0.04)   # brow ridge
    k.cone(h(0, -0.125, 0.16), 0.045, h(0, -0.125, 0.44), 0.034, k=0.03)           # lower jaw

    def face(P):
        q = (P.p - H) @ T
        x, y, z = np.abs(q[:, 0]), q[:, 1], q[:, 2]
        out = P.full("fur")
        P.pick(out, (np.abs(y + 0.045 - 0.16 * (z - 0.10)) < 0.014 + 0.018 * smooth(0.40, 0.12, z)) & (z > 0.13) & (z < 0.44) & (x > 0.02), "leg")  # stripe from eye to nose
        P.pick(out, (z > 0.495) & (y > -0.125), "leg")
        P.pick(out, (((x - 0.030) / 0.013) ** 2 + ((y + 0.072) / 0.024) ** 2 < 1) & (z > 0.50), "ink")
        P.pick(out, (np.abs(y + 0.118 - 0.03 * (z - 0.3)) < 0.005) & (z > 0.25) & (z < 0.56) & (x > 0.015), "ink")
        # Dark line runs on along the back of the neck.
        back = (q[:, 2] < -0.05) & (x < 0.03) & (P.n @ (T @ V(0, 0.4, -1)) > 0.6)
        return P.pick(out, back, "leg")
    neck = k.mesh(0.018)
    a.add(neck, face, name="neck", rough=0.08, grain=(9, 9, 4))

    for s in (-1, 1):
        R = T @ look((s * 0.93, 0.08, 0.36))
        c = h(s * 0.094, 0.018, 0.105)
        a.add(ball(c, 0.040, R), eye_level("scale", size=0.22), gloss=0.8)
        a.add(lid(c, 0.040, R, tilt=24, open_=0.36), "fur")
        # Narrow leaf ears, held low and back so the horns stand free.
        e0 = h(s * 0.085, 0.045, -0.105)
        d = T @ V(s * 0.34, -0.10, -0.12)
        ear = loft([e0, e0 + d * 0.4 + T @ V(0, 0.03, 0), e0 + d * 0.85, e0 + d * 1.15 + T @ V(0, -0.03, 0)], [0.030, 0.062, 0.048, 0.0], [0.026, 0.020, 0.014, 0.0], up=T @ V(0, 0.3, 1), n=18, m=16)
        a.add(ear, lambda P: P.pick(P.pick(P.full("fur"), np.sin(2 * np.pi * P.u) > 0.5, "leg"), P.v > 0.90, "leg"), group=f"ear{s}")

    # Horns: ringed bows up, out and back. Under each hangs a sail of glassy scales between thin spars.
    for s in (-1, 1):
        loc = [V(s * 0.070, 0.105, -0.045), V(s * 0.25, 0.36, -0.15), V(s * 0.51, 0.55, -0.50), V(s * 0.72, 0.56, -0.98), V(s * 0.83, 0.40, -1.46), V(s * 0.87, 0.20, -1.76)]
        pts = [h(*p) for p in loc]
        rings = lambda v, u: 1 + 0.10 * (np.sin(v * 60) > 0.55) * (v < 0.72)
        horn = loft(pts, [0.050, 0.044, 0.036, 0.028, 0.018, 0.004], n=80, m=14, mod=rings)
        a.add(horn, lambda P: P.pick(P.pick(P.full("leg"), (np.sin(P.v * 60) > 0.55) & (P.v < 0.72), "fur"), P.v > 0.90, "scale"), group=f"horn{s}", name=f"sail{s}", gloss=0.6)
        c = spline(pts, 80)
        down = unit(T @ V(s * 0.10, -1, -0.16))
        U0, U1, NR = 0.14, 0.97, 6

        def depth(u):
            t = (u - U0) / (U1 - U0)
            env = 0.60 * np.sin(np.pi * np.clip(t, 0, 1) ** 0.80) ** 0.60 * (1 - 0.30 * t)
            scal = 1 - 0.10 * np.abs(np.sin(np.pi * t * NR)) ** 0.8       # bays between the spars
            return env * scal + 0.012

        def sail(u, v, c=c, down=down):
            uu = U0 + (U1 - U0) * u
            kk = uu * 79
            j = np.clip(kk.astype(int), 0, 78)
            f = (kk - j)[:, None]
            p = lerp(c[j], c[j + 1], f)
            dp = depth(uu)
            sweep = T @ V(0, 0, -1)
            bow = s * 0.05 * np.sin(np.pi * v) * np.sin(np.pi * u * NR) ** 2         # cloth bellies between spars
            return p + down * (v * dp)[:, None] + sweep * (0.10 * v ** 1.6 * dp)[:, None] + (T @ V(1, 0, 0)) * bow[:, None]

        def glass(P):
            t, v = P.u, P.v
            out = P.full("glow")
            dp = depth(U0 + (U1 - U0) * t)
            # Long scales in rows, each row shifted by half a scale.
            rowf = v * dp / 0.085
            r = np.floor(rowf)
            cf = t * 22 + 0.5 * (r % 2)
            edge = (np.abs(cf % 1 - 0.5) > 0.5 - 0.055) | ((rowf % 1) > 0.90 - 0.25 * np.abs(cf % 1 - 0.5))
            P.pick(out, edge & (v < 0.97), "scale")
            k2 = _h_arr(np.floor(cf), r)
            P.pick(out, (k2 > 0.86) & ~edge, "shine")
            P.pick(out, (k2 < 0.10) & ~edge, "scale")
            return P.pick(out, v < 0.035, "leg")
        a.add(skin(sail, 150, 40), glass, group=f"sl{s}", name=f"sail{s}", line=False)
        for i in range(NR + 1):
            t = i / NR
            uu = U0 + (U1 - U0) * t
            p0 = sail(np.array([t]), np.array([0.0]))[0]
            p1 = sail(np.array([t]), np.array([1.0]))[0]
            p1 = p1 + unit(p1 - p0) * 0.015
            if np.linalg.norm(p1 - p0) > 0.06:
                a.add(loft([p0, lerp(p0, p1, 0.5), p1], [0.016, 0.011, 0.004], n=10, m=7), "leg", group=f"sp{s}{i}", name=f"sail{s}")
        a.lamp(c[40] + down * 0.25, 0.75, 0.55)

    # Short crest along the neck and the withers, darker like the line on the back.
    cc = spline(np.array(N), 40)
    for i in range(15):
        j = 3 + int(i * 2.4)
        t = unit(cc[min(j + 1, 39)] - cc[max(j - 1, 0)])
        side = unit(np.cross(t, V(1, 0, 0.0)) if not hero else np.cross(t, unit(np.cross(V(0, 1, 0), t))))
        bk = side if side[2] < 0 else -side
        r = np.interp(j / 39, [0, 0.35, 0.7, 1], [0.25, 0.135, 0.10, 0.092])
        p = cc[j] + bk * r * 0.82
        L = rng.uniform(0.10, 0.15) * (1.2 - 0.5 * j / 39)
        a.add(loft([p, p + bk * L * 0.6 - t * L * 0.25, p + bk * L - t * L * 0.75], [0.030, 0.034, 0.0], [0.012, 0.012, 0.0], up=V(1, 0, 0), n=7, shape="blade", tip=False), "leg", group=f"cr{i}")

    # Mirror scales: small plates over the back in rows, a few catch the sky.
    pp, pn = [], []
    tv, tn = trunk.v, trunk.n
    for iz, z in enumerate(np.arange(-1.06, 0.60, 0.105)):
        near = np.abs(tv[:, 2] - z) < 0.02
        for sd in (-1, 1):
            for j, ang in enumerate((17, 36, 56)):
                if j == 2 and (iz % 3 == 0 or z > 0.25):
                    continue
                t = math.radians(ang + (6 if iz % 2 else -4))
                dirv = V(sd * math.sin(t), math.cos(t), 0)
                q = tv[near] - V(0, 2.12, z)
                i = np.argmax(unit(q) @ dirv)
                pp.append(tv[near][i]); pn.append(tn[near][i])
    p, nn = np.array(pp) + np.array(pn) * 0.022, np.array(pn)
    pl = tufts(p, nn, lambda q, m: V(0.35 * np.sign(q[0]), -0.45, -1), lambda q: 0.135 - 0.03 * (q[1] < 2.32), lambda q: 0.070 - 0.016 * (q[1] < 2.32), lift=0.30, thick=0.20, seed=4, kink=0.03, steps=4)
    a.add(pl, lambda P: P.pick(P.pick(P.full("scale"), P.tag > 0.80, "glow"), P.tag < 0.12, "fur"), gloss=1.0, name="scales")
    # A few more run up the base of the neck and down the thigh.
    p, nn = spread(neck, 26, lambda q: ((q[:, 1] < 2.62) & (q[:, 1] > 2.25) & ((q - N[1])[:, 2] < 0.0) & (np.abs(q[:, 0]) > 0.04)) * 1.0, seed=5)
    a.add(tufts(p, nn, V(0, -1, -0.5), 0.095, 0.042, lift=0.10, thick=0.22, seed=6, kink=0.06, steps=4), lambda P: P.pick(P.full("scale"), P.tag > 0.8, "glow"), gloss=1.0, name="scales")

    # Legs: muscle only at the top, then long thin cannon bones. Colour thins out in bands towards the sand.
    def bands(top):
        def f(P):
            y = P.p[:, 1]
            n = noise(P.p, (7, 3, 7), 2) - 0.5
            out = P.full("fur")
            up = smooth(top - 0.30, top + 0.12, y)           # 0 below, 1 at the top edge
            P.pick(out, (y < top + 0.12) & ~(((y + 0.05 * n) * 11.0) % 1 < up * 1.1), "leg")
            fade = smooth(1.02, 0.18, y)                    # 0 at the knee, 1 near the hoof
            stripe = ((y + 0.03 * n) * 9.0) % 1 < fade * 1.05
            P.pick(out, stripe & (y < 1.02), "fur")
            return P.pick(out, y < 0.17, "fur")
        return f
    for s in (-1, 1):
        for i in (0, 1):
            if i == 0:
                st = (0.10 if s > 0 else -0.06)
                J = [V(s * 0.17, 2.00, 0.54), V(s * 0.19, 1.50, 0.50 + st * 0.3), V(s * 0.185, 0.88, 0.57 + st * 0.7), V(s * 0.185, 0.17, 0.50 + st), V(s * 0.185, 0.045, 0.55 + st)]
                if hero and s > 0:       # lifted, folded at the knee
                    J = [V(s * 0.17, 2.00, 0.54), V(s * 0.19, 1.52, 0.66), V(s * 0.19, 1.00, 0.98), V(s * 0.19, 0.52, 0.66), V(s * 0.19, 0.40, 0.62)]
                rad = [0.165, 0.090, 0.054, 0.028, 0.034]
            else:
                st = (-0.12 if s > 0 else 0.08)
                J = [V(s * 0.19, 2.06, -0.78), V(s * 0.22, 1.58, -0.62 + st * 0.3), V(s * 0.21, 0.98, -1.04 + st * 0.7), V(s * 0.21, 0.18, -0.88 + st), V(s * 0.21, 0.045, -0.83 + st)]
                rad = [0.215, 0.104, 0.054, 0.028, 0.034]
            leg = Blob(0.05).chain(J, rad)
            leg.ell(J[2] + V(0, 0.01, 0.012 if i == 0 else -0.02), (0.066, 0.078, 0.070), k=0.03)          # knee or hock
            leg.ell(J[3], (0.038, 0.046, 0.042), k=0.02)
            if i == 1:
                leg.ell(J[0] + V(0, -0.08, -0.06), (0.15, 0.30, 0.26), k=0.10)
            m = leg.mesh(0.015)
            a.add(m, bands(1.62 if i == 0 else 1.74), group=f"leg{s}{i}", name=f"leg{s}{i}", rough=0.06, grain=(8, 4, 8))
            # Two narrow toes.
            f0 = J[4]
            dn = unit(J[4] - J[3])
            for j in (-1, 1):
                q = f0 + V(j * 0.020, 0, 0)
                tip = q + dn * 0.03 + V(j * 0.006, -0.040 if not (hero and s > 0 and i == 0) else -0.03, 0.055)
                a.add(loft([q - dn * 0.03, q + dn * 0.01 + V(0, 0, 0.02), tip], [0.026, 0.024, 0.006], n=8, m=8), "fur", group=f"toe{s}{i}{j}", name=f"leg{s}{i}")
            # Small spur tuft behind the knee.
            kq = J[2] + V(0, 0.02, -0.055)
            a.add(loft([kq, kq + V(0, -0.06, -0.06), kq + V(0, -0.16, -0.05)], [0.022, 0.028, 0.0], [0.012, 0.012, 0.0], up=V(1, 0, 0), n=7, shape="blade", tip=False), "leg", group=f"spur{s}{i}")

    # Tail: thin whip with a dark flag.
    sw = 0.16 if hero else -0.34
    tl = [V(0, 2.24, -1.16), V(sw * 0.3, 2.20, -1.42), V(sw * 0.8, 1.92, -1.66), V(sw * 1.5, 1.52, -1.72)]
    a.add(loft(tl, [0.050, 0.030, 0.022, 0.018], n=24, m=10), lambda P: P.pick(P.full("fur"), P.v > 0.62, "leg"), name="tail")
    for j in range(9):
        d = unit(V(rng.normal() * 0.22 + sw, -1, -0.12 + rng.normal() * 0.22))
        L = rng.uniform(0.26, 0.42)
        a.add(loft([tl[3], tl[3] + d * L * 0.5, tl[3] + d * L], [0.018, 0.036, 0.0], [0.010, 0.016, 0.0], n=7, shape="blade", tip=False), "leg", group=f"tt{j}", name="tail")

    if hero:
        for _ in range(22):
            s = rng.choice([-1, 1])
            q = h(s * rng.uniform(0.3, 1.0), rng.uniform(-0.9, 0.5), rng.uniform(-1.9, -0.2))
            a.motes.append((q, rng.uniform(0.007, 0.018)))
        for _ in range(8):       # light flecks the sails throw on the sand
            a.motes.append((V(rng.uniform(-0.2, 1.5), 0.02, rng.uniform(0.6, 2.2)), rng.uniform(0.010, 0.022)))
    return a


def _h_arr(i, j):
    """Steady random number per scale."""
    x = np.sin(i * 127.1 + j * 311.7) * 43758.5453
    return x - np.floor(x)
