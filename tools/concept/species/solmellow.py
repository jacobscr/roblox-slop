from ink import *

INFO = dict(
    name="Solmellow", rarity="legendär", kind="Schweber, Langarm mit Wärmekragen", dark=True,
    air=("#7a4c3c", "#3a2b3a", "#14131f"), float=0.9, night=0.35,
    labels=dict(fur="Fell", ray="Strahlen", tip="Strahlenspitzen", skin="Gesicht, Hände", glow="Glut, Adern (Signal)"),
    profile=["Ein schwebender Verwandter des Faultiers ohne Beine, dessen Kragen aus elf dicken Hautstrahlen tagsüber Sonne sammelt.",
             "Die warme Luft unter dem Kragen trägt ihn, der Körper läuft nach unten in einen Fellschweif aus, die Arme sind länger als der ganze Rumpf.",
             "Nichts an ihm ist hastig, und doch wird es still, wenn er kommt: Steine werden warm, die Luft flimmert."],
    mark="Ein Kranz aus elf rissigen Glutstrahlen, und in der offenen Brust brennt hinter Rippen aus Horn eine kleine Sonne.",
    motion=[("Elf Strahlen", "Atmen einzeln nacheinander: auf beim Einatmen, zu beim Ausatmen."),
            ("Arme: Schulter und Ellbogen", "Hängen und schwingen nach, breiten sich aus, wenn es neugierig wird."),
            ("Hornrippen", "Öffnen sich bei Zutrauen und geben die Sonne frei, bei Scheu schließen sie.")],
    fit=(1, 3.4), sizes=[("Rumpf ohne Fell", "body"), ("Kopf", "face"), ("Kragen", "collar"), ("Strahl, oben", "ray0"), ("Arm ohne Hand", "arm1"), ("Hand", "hand1"), ("Sonne in der Brust", "ember")],
    catch=dict(cover="geroell", text="Man sieht es nicht. Zwischen den Felsen glüht es, die Luft flimmert und kleine Steine steigen auf.", hidden=True, heat=True, at=0.5, gap=0.5),
    hero=dict(yaw=27, pitch=-7, eye=11), headroom=300, floor=190)


def build(pose):
    a = Animal(dict(fur="#6A3B20", ray="#D8902E", tip="#F3C566", skin="#35252A"), glow="#FFC65A")
    a.cast = "#F08A3A"
    hero = pose == "hero"
    rng = np.random.default_rng(3)
    H = V(0, 2.18, 0.30)            # head
    C = V(0, 1.50, 0.40)            # chest ember

    # Trunk running out into a tail.
    sway = 0.35 if hero else 0.0
    b = Blob(0.18)
    spine = [(0, 1.78, -0.02), (0, 1.42, -0.02), (0.05 * sway, 0.98, -0.08), (0.35 * sway, 0.55, -0.20), (0.9 * sway, 0.22, -0.34)]
    b.chain(spine, [0.44, 0.46, 0.33, 0.19, 0.07])
    b.ell((0.40, 1.78, 0.02), (0.30, 0.25, 0.27), both=True)
    b.cone((0, 1.9, 0.02), 0.30, H - V(0, 0, 0.1), 0.33)
    b.ell(C + V(0, 0, 0.08), (0.27, 0.31, 0.30), k=0.05, cut=True)
    body = b.mesh(0.035)

    def trunk(P):
        out = P.full("fur")
        d = np.linalg.norm((P.p - C) / V(1, 1.12, 1), axis=1)
        return P.pick(out, d < 0.37 + 0.05 * (noise(P.p, 12) - 0.5), "skin")
    a.add(body, trunk, name="body", rough=0.22, grain=(14, 4, 14))

    # The ember and the horn ribs that guard it.
    def ember(P):
        out = P.full("glow")
        f1, f2, _ = cells(P.rest, 2.6)
        return P.pick(out, (f2 - f1 < 0.10) & (P.rest[:, 2] < 0.75), "ray")
    a.add(ball(C - V(0, 0, 0.02), 0.235), ember, name="ember")
    for s in (-1, 1):
        for k, (y, L) in enumerate(((0.21, 0.27), (0.07, 0.25 if s < 0 else 0.17), (-0.07, 0.27), (-0.20, 0.25))):
            p = C + V(s * 0.37, y * 1.2 + 0.04, -0.08)
            a.add(loft([p, p + V(-s * 0.07, 0.01, 0.25), C + V(s * (0.31 - L), y * 0.85 - 0.02, 0.275 - 0.35 * abs(y))], [0.045, 0.05, 0.008], n=12, m=10), lambda P: P.pick(P.full("tip"), P.v < 0.30, "skin"), gloss=0.8)

    # Collar: eleven uneven rays, cracked like sun-baked hide.
    def ray(P):
        x, v = np.cos(2 * np.pi * P.u), P.v
        q = np.stack([x * 1.5, v * 1.3, P.tag * 31], -1)
        strand = noise(np.stack([x * 5.5, v * 2.2, P.tag * 31], -1))      # fibres run along the ray
        h = v + 0.34 * (strand - 0.5) + 0.05 * np.abs(x)
        out = P.full("ray")
        P.pick(out, h < 0.56, "fur")
        P.pick(out, h < 0.42, "skin")
        P.pick(out, h > 0.84, "tip")
        fibre = np.abs((x * 2.6 + 0.35 * np.sin(v * 7 + P.tag * 9)) % 1 - 0.5) < 0.035 + 0.03 * strand
        P.pick(out, fibre & (v > 0.42 + 0.3 * strand) & (v < 0.95), "fur")
        f1, f2, _ = cells(np.stack([x * 1.3, v * 4.6, P.tag * 31], -1))
        seam = np.abs(x + 0.16 * np.sin(v * 15 + P.tag * 9)) < 0.13 * np.clip(1 - v, 0, 1) ** 1.2 + 0.012
        return P.pick(out, (seam & (v < 0.80)) | ((f2 - f1 < 0.15 * (0.86 - v)) & (v < 0.76)), "glow")
    breathe = 1.06 if hero else 0.97
    rays = ((0, 1.16, 0.20, 0.10), (30, 0.94, 0.17, 0.16), (-27, 0.98, 0.18, -0.14), (57, 1.20, 0.20, 0.12), (-55, 1.24, 0.20, -0.08), (86, 0.90, 0.17, 0.18),
            (-83, 0.80, 0.17, -0.20), (114, 1.12, 0.19, 0.10), (-112, 1.10, 0.19, -0.16), (143, 0.78, 0.16, 0.14), (-141, 0.62, 0.17, -0.1))
    for k, (deg, L, w, bend) in enumerate(rays):
        t = math.radians(deg)
        o, q = V(math.sin(t), math.cos(t), 0), V(math.cos(t), -math.sin(t), 0)
        down = max(0, abs(deg) - 95) / 50
        L *= breathe
        z = -0.20 + 0.05 * (k % 2) + 0.16 * down
        root = H + V(0, 0.0, 0)
        pts = [root + o * 0.20 + V(0, 0, z), root + o * (0.24 + L * 0.35) + V(0, 0, z - 0.10 + 0.22 * down), root + o * (0.24 + L * 0.72) + q * bend * 1.1 + V(0, 0, z - 0.06 + 0.22 * down), root + o * (0.18 + L) + q * bend * 0.4 + V(0, 0, z + 0.14 + 0.16 * down)]
        rough = lambda v, u, k=k: 1 + 0.05 * np.sin(v * 13 + k * 2) + 0.16 * np.cos(6.28 * u * 6 + k) * (np.abs(np.sin(6.28 * u)) > 0.5) * (v < 0.92)
        m = loft(pts, [w * 1.05, w * 1.12, w * 0.66, 0.012], [0.12, 0.11, 0.075, 0.01], up=V(0, 0, 1) + o * 0.2, n=40, m=26, twist=10 * (-1) ** k, mod=rough)
        m.tag[:] = rng.random()
        a.add(m, ray, rough=0.10, grain=(5, 5, 5), gloss=0.0, group=f"ray{k}")
        if k in (3, 4):
            a.lamp(pts[2], 0.5, 0.35)

    # Head: broad mask, long calm muzzle, heavy brow.
    h = Blob(0.09)
    h.ell(H, (0.37, 0.34, 0.31))
    h.cone(H + V(0, -0.09, 0.17), 0.22, H + V(0, -0.14, 0.42), 0.150)
    h.ell(H + V(0, -0.065, 0.50), (0.135, 0.075, 0.075), k=0.04)
    h.chain([H + V(0.31, 0.10, 0.15), H + V(0.18, 0.160, 0.285), H + V(0.05, 0.125, 0.315)], [0.055, 0.062, 0.05], k=0.05, both=True)
    h.ell(H + V(0.225, -0.13, 0.20), (0.13, 0.10, 0.11), k=0.07, both=True)

    def face(P):
        q = P.p - H
        x, y, z = np.abs(q[:, 0]), q[:, 1], q[:, 2]
        fuzz = noise(P.p, (17, 5, 17)) - 0.5
        out = P.full("skin")
        P.pick(out, (y > 0.19 + 0.16 * fuzz - 0.25 * x) | (x > 0.32 + 0.06 * fuzz), "fur")
        P.pick(out, (y < -0.06 - 0.45 * x + 0.14 * fuzz) & (z < 0.36) & (y > -0.9), "fur")
        P.pick(out, (x < 0.035 + 0.05 * fuzz + 0.10 * np.clip(y, 0, 1)) & (y > 0.05), "fur")      # stripe down the brow
        P.pick(out, (((x - 0.058) / 0.030) ** 2 + ((y + 0.075) / 0.020) ** 2 < 1) & (z > 0.36), "ink")
        mouth = np.abs(y + 0.222 + 1.2 * x * x) < 0.0085
        return P.pick(out, mouth & (z > 0.20) & (x < 0.19), "ink")
    a.add(h.mesh(0.022), face, name="face", rough=0.12, grain=(12, 5, 12), gloss=0.2)
    for s in (-1, 1):
        R = look((s * 0.42, 0.0, 0.9))
        a.add(ball(H + V(s * 0.172, 0.030, 0.268), 0.082, R), eye_level("glow", 0.20), gloss=0)

    # Mane between face and collar, then layered fur over shoulders, back and tail.
    n = 30
    for ring, (r0, L, w, zz) in enumerate(((0.31, 0.34, 0.075, -0.04), (0.27, 0.25, 0.065, 0.05))):
        for i in range(n):
            t = 2 * math.pi * (i + 0.5 * ring) / n + rng.normal() * 0.04
            o = V(math.sin(t), math.cos(t), 0)
            if o[1] < -0.80:
                continue
            LL = L * rng.uniform(0.8, 1.2) * (1 + 0.35 * max(0, -o[1]))
            p = H + o * r0 * V(1.05, 0.95, 1) + V(0, 0, zz)
            m = loft([p, p + o * LL * 0.5 + V(0, 0, 0.05), p + o * LL + V(0, -0.05, -0.03)], [w * 0.7, w, 0], [0.03, 0.03, 0], up=(0, 0, 1), n=8, shape="blade", tip=False)
            m.tag[:] = rng.random()
            a.add(m, "fur", rough=0.05)

    def furtip(P):
        return P.pick(P.full("fur"), P.v > 1.03 - 0.16 * P.tag, "ray")
    away = lambda c: (np.linalg.norm((c - C) / V(1, 1.1, 1), axis=1) > 0.44) & ((np.linalg.norm(c - H, axis=1) > 0.42) | (c[:, 2] < H[2] - 0.12))
    p, nn = spread(body, 330, lambda c: away(c) * (c[:, 1] > 0.34), seed=2)
    flow = lambda q, m: V(0.45 * np.sign(q[0]) * (abs(q[0]) < 0.5) * (q[1] > 1.2), -1, -0.25) + (V(0.5, 0, -0.2) * sway * 2 if q[1] < 0.9 else 0)
    a.add(tufts(p, nn, flow, lambda q: 0.30 + 0.16 * smooth(1.3, 0.3, q[1]), lambda q: 0.062 - 0.012 * smooth(1.2, 0.2, q[1]), lift=0.20, seed=4), furtip, rough=0.05)
    # Loose ends of the tail, like a slow flame.
    for i in range(13):
        t = 2 * math.pi * i / 13
        y = rng.uniform(0.30, 0.75)
        c = spline(np.array(spine), 50)
        q = c[np.argmin(np.abs(c[:, 1] - y))]
        r = 0.05 + 0.16 * (y - 0.2)
        o = V(math.cos(t), 0, math.sin(t))
        L = rng.uniform(0.34, 0.52)
        tipv = q + o * (r + 0.12) + V(0.35 * sway * L * 2, -L, -0.14)
        a.add(loft([q + o * r, q + o * (r + 0.07) + V(0.1 * sway, -L * 0.5, -0.03), tipv], [0.06, 0.075, 0], [0.03, 0.03, 0], up=o, n=10, shape="blade", tip=False), furtip, rough=0.05)

    # Arms: longer than the trunk, heavy towards the hand, fur hanging like sleeves.
    for s in (-1, 1):
        if hero:
            J = [V(s * 0.46, 1.80, 0.02), V(s * 1.05, 1.60 + 0.10 * (s < 0), 0.02), V(s * 1.42, 1.38 + 0.16 * (s < 0), 0.30), V(s * 1.78, 1.52 + 0.20 * (s < 0), 0.78)]
            out = unit(V(s * 0.25, 0.45, 0.75)); palm = unit(V(-s * 0.25, 0.80, -0.35))
        else:
            J = [V(s * 0.46, 1.80, 0.02), V(s * 1.10, 1.48, -0.02), V(s * 1.52, 1.00, 0.10), V(s * 1.66, 0.50, 0.34)]
            out = unit(V(s * 0.10, -0.85, 0.42)); palm = unit(V(-s * 0.9, 0.0, 0.5))
        c = spline(np.array(J), 9)
        arm = Blob(0.10).chain(list(c), list(np.interp(np.linspace(0, 1, 9), [0, 0.35, 0.6, 0.85, 1], [0.235, 0.165, 0.185, 0.205, 0.15])))
        am = arm.mesh(0.035)
        a.add(am, "fur", rough=0.22, grain=(12, 5, 12), group=f"arm{s}")
        w, cross = J[3], np.cross(out, palm)
        hand = Blob(0.07).cone(w - out * 0.05, 0.145, w + out * 0.20, 0.165).ell(w + out * 0.16 - palm * 0.03, (0.19, 0.19, 0.13), R=np.stack([cross, out, palm], -1))
        for j, (off, spl, L) in enumerate(((-0.125, -0.34, 0.46), (0.0, 0.02, 0.54), (0.125, 0.36, 0.44))):
            f0 = w + out * 0.26 + cross * off
            d1 = unit(out + cross * spl)
            curl = palm * (0.16 if hero else 0.20)
            f1 = f0 + d1 * L * 0.5 - palm * 0.03
            f2 = f0 + d1 * L * 0.95 + curl
            hand.chain([f0, f1, f2], [0.088, 0.080, 0.066], k=0.05)
            dd = unit(f2 - f1)
            a.add(loft([f2 - dd * 0.02 - palm * 0.02, f2 + dd * 0.10, f2 + dd * 0.17 + palm * 0.05], [0.062, 0.050, 0.018], n=8, m=10), "tip", gloss=0.6, group=f"c{s}{j}")
        a.add(hand.mesh(0.024), "skin", rough=0.14, grain=(6, 6, 6), group=f"hand{s}", gloss=0.25)

        def sleeve(q, m, c=c):
            i = int(np.clip(np.argmin(np.linalg.norm(c - q, axis=1)), 0, 7))
            return unit(c[i + 1] - c[i]) * 0.9 + V(0, -0.85, 0)
        p, nn = spread(am, 170, seed=5 + s)
        a.add(tufts(p, nn, sleeve, 0.33, 0.050, lift=0.20, seed=6 + s), furtip, rough=0.05)
        # Long fringe under the forearm.
        cc = spline(np.array(J), 40)
        for i in range(13):
            k = 10 + int(i * 2.2)
            d = unit(cc[min(k + 1, 39)] - cc[k])
            g = unit(V(0, -1, -0.15) + d * 0.35) if hero else unit(d * 1.0 + V(s * 0.50, -0.3, -0.45))
            q = cc[k] + g * 0.10
            L = (0.42 + 0.20 * math.sin(i / 12 * math.pi)) * rng.uniform(0.8, 1.15) * (1 if hero else 0.75)
            a.add(loft([q, q + g * L * 0.5 + d * 0.03, q + g * L + V(0, -0.05, 0) - d * 0.03], [0.05, 0.072, 0], [0.03, 0.03, 0], up=np.cross(d, g), n=9, shape="blade", tip=False), furtip, rough=0.05)

    a.lamp(C + V(0, 0, 0.35), 1.15, 1.0)
    for k in range(26 if hero else 0):
        t, r = rng.uniform(0, 6.28), rng.uniform(0.9, 2.0)
        a.motes.append((V(math.cos(t) * r, 0.2 + rng.uniform(0, 3.1), 0.5 + math.sin(t) * r * 0.6), rng.uniform(0.008, 0.022)))
    return a.scaled(0.90)
