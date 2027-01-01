from ink import *

INFO = dict(
    name="Lillop", rarity="ungewöhnlich", kind="Krabbler, Schildträger mit vier Ruderbeinen",
    air=("#b9cfc4", "#7da49a", "#41645f"),
    labels=dict(shield="Schild", edge="Schildrand, Adern", body="Körper", under="Unterseite (Signal)"),
    profile=["Ein flacher Wasserkrabbler, der seinen lebenden Rückenschild wie ein schiefes Seerosenblatt über sich trägt.",
             "Der Schild hat Blattadern, einen hochgebogenen Rand und hinten eine Kerbe, durch die das Atemrohr ragt, darunter sitzen vier Augen in einer Reihe.",
             "Es rudert in ruhigen Zügen und lässt kleine Tiere mitfahren, dann fährt es vorsichtiger."],
    motion=[("Schild am hinteren Gelenk", "Kippt wie ein Deckel hoch, bis man die Augenreihe sieht, klappt bei Scheu flach auf den Boden."),
            ("Vier Ruderbeine", "Ziehen paarweise durch, treiben dann. An Land hüpft es mit allen vieren zugleich."),
            ("Atemrohr", "Dreht sich und bleibt als Letztes draußen.")],
    fit=(1, 2.0), sizes=[("Schild", "shield"), ("Körper mit Kopf", "body"), ("Ruderbein", "leg10"), ("Atemrohr", "tube"), ("Auge", "eye")],
    catch=dict(cover="wasser", text="Ein Seerosenblatt treibt gegen den Wind. Der Rand hebt sich, darunter glänzt eine Reihe dunkler Augen.", yaw=36, pitch=17, size=0.80, sink=0.27, edge=0.40),
    hero=dict(yaw=40, pitch=21), headroom=420, floor=225)


def build(pose):
    a = Animal(dict(shield="#2F664C", edge="#93A65A", body="#7A5A4A", under="#B8486A"))
    hero = pose == "hero"
    rng = np.random.default_rng(2)
    tilt = math.radians(8 if hero else 7)
    hinge = V(0, 0.95, -0.52)
    Q = rot((0, 0, 1), -17 if hero else -4) @ rot((1, 0, 0), -math.degrees(tilt))

    # Living shield: one closed piece, arched unevenly, three waves in the rim, notch at the back.
    def shield(u, v):
        t = np.pi + 0.15 + u * (2 * np.pi - 0.30)          # starts and ends at the notch behind
        top = v < 0.5
        r = np.where(top, v * 2, (1 - v) * 2)
        R = 1.16 * (1 + 0.035 * np.sin(3 * t + 0.6) + 0.02 * np.sin(7 * t))
        lip = smooth(0.0, 0.12, u) * smooth(0.0, 0.12, 1 - u)
        rr = r * R * lerp(0.90, 1.0, lip)
        h = 0.30 * (1 - r ** 2) + 0.17 * smooth(0.74, 1.0, r) + 0.085 * np.sin(3 * t + 1.0) * r ** 3 + 0.05 * np.sin(2 * t) * r
        h = h + 0.012 * np.cos(13 * t) * r * (r < 0.93)
        h = np.where(top, h, h - 0.07 * (1 - r ** 6))
        p = np.stack([np.sin(t) * rr, h, np.cos(t) * rr + 0.54], -1)
        return p @ Q.T + hinge

    def leaf(P):
        v, u = P.v, P.u
        r = np.where(v < 0.5, v * 2, (1 - v) * 2)
        out = P.full("shield")
        k = u * 13
        f = np.abs(k % 1 - 0.5) * 2                        # 1 on the main veins
        main = (1 - f) * r < 0.060 * (1.15 - 0.5 * r)
        fork = (np.abs((1 - f) - 0.55 * np.clip((r - 0.50) / 0.42, 0, 1)) * r < 0.040) & (r > 0.50)
        side = (np.abs((r * 7.5 - (1 - f) * 1.5) % 1 - 0.5) < 0.055) & (r > 0.2) & (r < 0.9)
        up = v < 0.5
        P.pick(out, up & (main | fork) & (r < 0.95), "edge")
        P.pick(out, up & side & ~main, "edge")
        P.pick(out, up & (r > 0.90 + 0.03 * np.sin(k * 2.2)), "edge")
        P.pick(out, ~up, "under")
        P.pick(out, ~up & main, "body")
        P.pick(out, ~up & (r < 0.70 + 0.05 * np.sin(k * 6.283)), "body")
        return out
    m = skin(shield, 150, 70)
    a.add(m, leaf, rough=0.05, gloss=0.7, group="shield")
    
    # Flat bug body, pointed head.
    b = Blob(0.10)
    b.ell((0, 0.60, -0.10), (0.44, 0.20, 0.72))
    b.ell((0, 0.64, 0.45), (0.34, 0.17, 0.36))
    b.cone((0, 0.62, 0.62), 0.20, (0, 0.50, 1.04), 0.065)
    b.cone((0, 0.74, -0.45), 0.16, hinge + V(0, 0.12, 0.16), 0.13)
    b.chain([(0.17, 0.52, 0.88), (0.13, 0.43, 1.06), (0.05, 0.40, 1.15)], [0.036, 0.026, 0.012], k=0.03, both=True)   # mouth feelers

    def shell(P):
        x, y, z = P.p.T
        out = P.full("body")
        seg = np.abs(((z + 0.05 * np.abs(x)) * 4.6) % 1 - 0.5) < 0.06
        P.pick(out, seg & (z < 0.30) & (z > -0.72), "ink")
        P.pick(out, (y < 0.50 - 0.04 * np.cos(x * 9)) & (z < 0.7), "edge")
        return P.pick(out, seg & (z < 0.30) & (y < 0.50), "body")
    a.add(b.mesh(0.026), shell, name="body", gloss=0.9, rough=0.05, grain=(9, 9, 9))
    # Four eyes in a row under the rim.
    for x, y, z, r in ((0.085, 0.745, 0.76, 0.088), (0.255, 0.705, 0.68, 0.070)):
        for s in (-1, 1):
            R = look((s * (0.25 if x < 0.2 else 0.75), 0.25, 1))
            a.add(ball((s * x, y, z), r, R), eye_bead, name="eye" if (s, r) == (1, 0.088) else None)

    # Rowing legs ending in fringed paddles.
    stroke = (0.25, -0.15) if hero else (0, 0)
    for s in (-1, 1):
        for i, (z0, z1, zf) in enumerate(((0.28, 0.62, 0.86), (-0.42, -0.62, -0.92))):
            dz = stroke[i] * s
            hip = V(s * 0.34, 0.58, z0)
            knee = V(s * 0.80, 0.74, z1 + dz * 0.5)
            ank = V(s * 1.00, 0.26, zf + dz)
            end = V(s * 1.16, 0.05, zf + dz + (0.20 if i == 0 else -0.12))
            leg = Blob(0.04).cone(hip, 0.115, knee, 0.075).ell(knee, 0.078).cone(knee, 0.068, ank, 0.05).cone(ank, 0.05, end, 0.035)
            a.add(leg.mesh(0.022), lambda P, k=knee: P.pick(P.full("body"), np.abs(np.linalg.norm(P.p - k, axis=1) - 0.13) < 0.016, "ink"), gloss=0.6, group=f"leg{s}{i}")
            d = unit(end - ank)
            for j in range(6):
                t = j / 5
                q = lerp(ank, end, 0.15 + 0.85 * t)
                side = unit(V(s * (0.9 - 0.9 * t), -0.16, (1 if i == 0 else -1) * (0.15 + 0.9 * t)))
                e = q + side * (0.20 + 0.07 * math.sin(math.pi * t))
                e[1] = max(e[1], 0.03)
                a.add(loft([q, lerp(q, e, 0.5) + V(0, 0.015, 0), e], [0.036, 0.046, 0.012], [0.016, 0.014, 0.006], up=(0, 1, 0), n=8, shape="blade", tip=False), "under" if t > 0.9 else "edge", group=f"leg{s}{i}f{j}")
    # Breathing tube through the notch.
    tube = [V(0, 0.74, -0.62), V(0.02, 1.02, -0.90), V(0.05, 1.32, -1.00), V(0.10, 1.66, -0.96), V(0.17, 1.90, -0.84)]
    a.add(loft(tube, [0.10, 0.075, 0.062, 0.06, 0.082], n=60, m=16, mod=lambda v, u: 1 + 0.10 * (np.cos(v * 2 * np.pi * 11) > 0.5), tip=False),
          lambda P: P.pick(P.pick(P.full("body"), np.cos(P.v * 2 * np.pi * 11) < -0.85, "ink"), P.v > 0.93, "under"), gloss=0.5, name="tube")
    return a
