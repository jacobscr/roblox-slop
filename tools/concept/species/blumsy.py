from ink import *

INFO = dict(
    name="Blumsy", rarity="ungewöhnlich", kind="Läufer, Dreibeiner auf Stelzen",
    air=("#dad6a8", "#a9a873", "#656c4a"),
    labels=dict(body="Körper", fan="Fächer", vein="Adern, Rand", tipc="Rüsselspitze (Signal)"),
    profile=["Ein kleiner Körper hoch oben auf drei zu langen Beinen, um den Hals ein Fächer aus sieben Hautlappen wie ein Blütenkranz.",
             "Der Fächer lockt Bestäuber an, von denen es mit dem langen Rüssel lebt, zwei kurze Stielaugen schauen darüber.",
             "Es setzt immer nur ein Bein um, verheddert sich dabei und steht danach betont gerade."],
    motion=[("Drei Beine mit je zwei Gelenken", "Immer nur ein Bein in der Luft, ein weiter Ausfallschritt fängt den Sturz ab."),
            ("Sieben Fächerlappen", "Öffnen sich zu dir, bei Scheu klappen sie als Tüte über den Kopf."),
            ("Rüssel", "Tastet, rollt sich ein und richtet umgeknickte Blumen wieder auf.")],
    fit=(1, 2.1), sizes=[("Rumpf mit Kopf", "trunk0"), ("Rüssel", "trunk"), ("Fächer, offen", "fan"), ("Bein (vorn)", "leg1"), ("Stielauge", "st1")],
    catch=dict(cover="bluete", text="Eine Blüte zu viel im Feld. Erst wenn sie sich dreht und zwei Stielaugen darüber auftauchen, ist es ein Tier.", yaw=24, size=1.0, sink=0.52, edge=0.40, gap=0.5),
    hero=dict(yaw=33, pitch=5), headroom=330, floor=215)


def build(pose):
    a = Animal(dict(body="#8A9468", fan="#E0AE3C", vein="#8C5A22", tipc="#8E3F73"))
    hero = pose == "hero"
    rng = np.random.default_rng(6)
    N = V(0, 1.47, 0.26)
    b = Blob(0.10)
    b.ell((0, 1.28, -0.12), (0.25, 0.235, 0.33), R=rot((1, 0, 0), -18))
    b.cone((0, 1.34, 0.05), 0.19, N, 0.15)
    b.ell(N + V(0, 0.02, 0.10), (0.165, 0.155, 0.17))
    b.cone((0, 1.20, -0.38), 0.10, (0, 1.24, -0.56), 0.035)

    # Long trunk, curled at the end.
    if hero:
        tr = [N + V(0, -0.02, 0.18), N + V(0.02, -0.10, 0.40), N + V(0.07, -0.38, 0.55), N + V(0.10, -0.66, 0.56), N + V(0.12, -0.82, 0.70), N + V(0.12, -0.74, 0.86), N + V(0.12, -0.60, 0.82)]
    else:
        tr = [N + V(0, -0.02, 0.18), N + V(0, -0.12, 0.36), N + V(0, -0.40, 0.43), N + V(0, -0.70, 0.38), N + V(0, -0.92, 0.42), N + V(0, -0.96, 0.56), N + V(0, -0.85, 0.62)]
    ringed = lambda v, u: 1 + 0.10 * (np.cos(v * 2 * np.pi * 21) > 0.35)
    def trunk(P):
        out = P.full("body")
        P.pick(out, np.cos(P.v * 2 * np.pi * 21) < -0.72, "vein")
        return P.pick(out, P.v > 0.80, "tipc")
    a.add(loft(tr, [0.125, 0.095, 0.075, 0.065, 0.06, 0.06, 0.066], n=90, m=18, mod=ringed), trunk, gloss=0.3, group="body", name="trunk")

    def coat(P):
        out = P.full("body")
        x, y, z = P.p.T
        f1, _, k = cells(P.p, 6.5, 4)
        P.pick(out, (f1 < 0.30 * k) & (y > 1.25) & (z < 0.15), "vein")
        return out
    a.add(b.mesh(0.024), coat, rough=0.10, grain=(10, 4, 10), group="body", name="trunk0")

    # Eyes on short stalks above the fan.
    for s in (-1, 1):
        p = N + V(s * 0.075, 0.10, 0.10)
        e = N + V(s * (0.17 if s > 0 or not hero else 0.24), 0.50 if s > 0 else 0.44, 0.20)
        a.add(loft([p, lerp(p, e, 0.5) + V(s * 0.025, 0, 0.05), e], [0.055, 0.040, 0.05], n=14, m=12), "body", group=f"st{s}")
        R = look((s * 0.35, 0.05, 1))
        a.add(ball(e + V(0, 0.03, 0.01), 0.088, R), eye_bead)
        a.add(lid(e + V(0, 0.03, 0.01), 0.088, R, tilt=24, open_=0.42), "body")

    # Seven lobes of skin, all the same piece, one of them torn.
    O = look((0.0, 0.16, 1.0))
    for i in range(7):
        ang = math.radians(-154 + 51.4 * i) + rng.uniform(-0.05, 0.05)
        L = (0.56, 0.60, 0.53, 0.62, 0.55, 0.60, 0.52)[i]
        torn = i == 5
        o, q = O @ V(math.sin(ang), math.cos(ang), 0), O @ V(math.cos(ang), -math.sin(ang), 0)
        fwd = O @ V(0, 0, 1)
        cup = 0.20 if hero else 0.13

        def lobe(u, v, o=o, q=q, L=L, i=i, torn=torn):
            x = u * 2 - 1
            w = 0.235 * np.sin(np.pi * np.clip(0.16 + 0.76 * v, 0, 1)) ** 0.8 * (1 + 0.05 * np.sin(v * 15 + i))
            reach = v * L * (1 - 0.34 * np.abs(x) ** 2 * smooth(0.5, 1, v)) * (1 + 0.022 * np.cos(x * 15 + i) * smooth(0.7, 1, v))
            if torn:
                reach = reach * (1 - 0.42 * np.exp(-((x - 0.35) / 0.11) ** 2) * smooth(0.45, 1, v))
            out = N + (o * (0.10 + reach)[:, None]) + q * (x * w)[:, None]
            return out + fwd * (0.02 + 0.03 * (i % 2) + cup * v ** 1.6 - 0.10 * v ** 4 + 0.06 * (x * x) * np.sin(np.pi * v) + 0.018 * np.sin(x * 8 + v * 4))[:, None]

        def petal(P):
            x = np.abs(P.u * 2 - 1)
            v = P.v
            out = P.full("fan")
            thin = 0.055 * (1.25 - v)
            vein = (x < thin) | ((np.abs(x - 0.36) < thin * 0.8) & (v > 0.20)) | ((np.abs(x - 0.70) < thin * 0.7) & (v > 0.38))
            vein |= (np.abs(x - 0.18 - 0.16 * (v - 0.62)) < thin * 0.6) & (v > 0.62)
            P.pick(out, vein, "vein")
            P.pick(out, (v > 0.90 + 0.05 * noise(P.p, 9)) | (x > 0.93), "vein")
            return P.pick(out, v < 0.17 + 0.05 * np.cos(x * 9), "tipc")
        a.add(skin(lobe, 34, 34), petal, rough=0.05, group=f"lobe{i}", name="fan")

    # Three stilts: thigh up and out, long shank, small pad.
    legs = [(66, 0.62, 0.0), (-70, 0.64, 0.0), (180, 0.66, 0.0)]
    for i, (deg, r, up) in enumerate(legs):
        t = math.radians(deg)
        o = V(math.sin(t), 0, math.cos(t))
        hip = V(0, 1.20, -0.12) + o * 0.15
        knee = V(0, 1.30, -0.10) + o * 0.52
        ank = V(0, 0.52, -0.08) + o * 0.60
        foot = V(0, 0.05, -0.06) + o * (r + 0.10)
        if hero and i == 0:            # the leg that got in the way
            knee, ank, foot = V(0.50, 1.20, 0.02), V(0.34, 0.66, 0.44), V(-0.10, 0.32, 0.62)
        if hero and i == 1:
            foot, ank = V(-0.80, 0.05, 0.36), V(-0.60, 0.56, 0.22)
        leg = Blob(0.035).cone(hip, 0.105, knee, 0.058).ell(knee, 0.082).cone(knee, 0.052, ank, 0.042).ell(ank, 0.066).cone(ank, 0.046, foot, 0.040)
        d = unit((foot - ank) * V(1, 0.15, 1) + 1e-6)
        for sp in (-0.6, 0.0, 0.6):
            leg.cone(foot, 0.042, foot + rot((0, 1, 0), math.degrees(sp)) @ d * 0.15 + V(0, -0.012, 0), 0.034, k=0.02)
        leg.ground()

        def bark(P, k=knee, an=ank):
            out = P.full("body")
            near = np.minimum(np.linalg.norm(P.p - k, axis=1), np.linalg.norm(P.p - an, axis=1))
            P.pick(out, near < 0.072, "vein")
            return P.pick(out, (np.abs(near - 0.125) < 0.013) | (np.abs(near - 0.165) < 0.009), "vein")
        a.add(leg.mesh(0.017), bark, rough=0.08, group=f"leg{i}")
    return a
