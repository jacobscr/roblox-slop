from ink import *

INFO = dict(
    name="Tuftle", rarity="gewöhnlich", kind="Läufer, flacher Weidegänger",
    air=("#c9cfae", "#9aa982", "#5f7358"),
    labels=dict(hair="Borsten", tip="Borstenspitzen", skin="Haut, Beine", lip="Lippe (Signal)", eye="Auge"),
    profile=["Ein Weidegänger des Hochlands, der unter seinen langen Borsten aussieht wie ein Grasbüschel.",
             "Der Rücken ist höher als der Kopf, die Borsten fallen vom Scheitel breit nach beiden Seiten, vorn schaut nur die stumpfe Schaufellippe heraus.",
             "Er rupft Gras, zwei Schritte, Pause, und vergisst beim Kauen, dass er sich verstecken wollte."],
    motion=[("Borstenmatte, links und rechts", "Dreht am Scheitel: liegt beim Grasen, stellt sich bei Warnung halb auf."),
            ("Lippe", "Tastet nach vorn und rupft, sie allein macht das Tier neugierig."),
            ("Kopf am Hals", "Kommt unter den Borsten hervor oder zieht sich ganz darunter.")],
    fit=(1, 1.8), sizes=[("Rumpf mit Beinen", "body"), ("Kopf ohne Borsten", (0.75, 0.72, 0.75)), ("Lippe", "lip"), ("Bein", (0.47, 0.6, 0.52)), ("Borste, lang", "strip")],
    catch=dict(cover="gras", text="Ein Grasbüschel, das kaut. Zuerst rupft nur die rosa Lippe, dann hebt sich der Kopf aus dem hohen Gras.", yaw=34, size=1.0, sink=0.42, edge=0.44, at=0.5),
    hero=dict(yaw=38, pitch=13), headroom=520, floor=250)


def build(pose):
    a = Animal(dict(hair="#6B7A3C", tip="#A8AE62", skin="#5B4936", lip="#C08A97", eye="#D9A441"))
    up = 1.0 if pose == "hero" else 0.0
    top = lambda z: 1.44 - 0.34 * ((z + 0.25) / 1.25) ** 2        # line of the back
    wid = lambda z: 0.74 - 0.20 * ((z + 0.15) / 1.25) ** 2
    hx, hy, hz = 0.10 * up, 0.70 + 0.05 * up, 0.90 + 0.08 * up     # head

    b = Blob(0.16)
    b.ell((0, 0.86, -0.20), (0.70, 0.62, 1.00))
    b.ell((0, 0.92, -0.62), (0.62, 0.54, 0.62))
    b.cone((0, 0.88, 0.55), 0.50, (hx, hy, hz), 0.38)
    b.cone((hx, hy - 0.06, hz + 0.05), 0.34, (hx * 1.3, hy - 0.18, hz + 0.36), 0.25, k=0.10)
    for x, z, dz in ((0.44, 0.52, 0.10 * up), (-0.44, 0.60, -0.06), (0.46, -0.78, -0.08 * up), (-0.46, -0.72, 0.05)):
        b.cone((x, 0.62, z), 0.25, (x * 1.06, 0.20, z + dz), 0.20, k=0.1)
        b.ell((x * 1.06, 0.13, z + dz + 0.05), (0.235, 0.135, 0.26), k=0.06)
    b.ground()

    a.add(b.mesh(0.033), "skin", name="body", rough=0.10, grain=(3, 9, 9))

    # Shovel lip: broad upper lip that hangs over the lower one.
    lx, ly, lz = hx * 1.35, hy - 0.16, hz + 0.44
    lip = Blob(0.07)
    for i in range(7):
        t = (i - 3) / 3
        x = 0.30 * t
        lip.cone((lx + x * 0.8, ly + 0.09 - 0.05 * t * t, lz + 0.02 - 0.16 * t * t), 0.115, (lx + x * 1.12, ly - 0.15 + 0.022 * (i % 2), lz + 0.16 - 0.17 * t * t + 0.06 * up), 0.082)
    lip.ell((lx, ly + 0.03, lz - 0.06), (0.30, 0.17, 0.18))

    def lippaint(P):
        out = P.full("lip")
        q = P.p - V(lx, ly + 0.13, lz)
        for s in (-1, 1):
            P.pick(out, ((q[:, 0] - s * 0.10) / 0.042) ** 2 + ((q[:, 1] + 0.01) / 0.026) ** 2 < 1, "ink")
        P.pick(out, q[:, 1] * 0.8 - q[:, 2] * 0.75 > 0.075 + 0.07 * (noise(P.p, 9) - 0.5), "skin")
        return out
    a.add(lip.mesh(0.022), lippaint, name="lip", rough=0.10, grain=(14, 4, 14), gloss=0.5)
    jaw = Blob(0.06).cone((lx - 0.15, ly - 0.17, lz - 0.02), 0.085, (lx + 0.15, ly - 0.17, lz - 0.02), 0.085).ell((lx, ly - 0.15, lz - 0.16), (0.24, 0.11, 0.2))
    a.add(jaw.mesh(0.025), "skin")

    # Eyes: amber with a level pupil, half under the fringe.
    for s in (-1, 1):
        R = look((s * 0.93, 0.10, 0.40))
        c = V(hx + s * 0.315, hy + 0.07, hz + 0.16)
        a.add(ball(c, 0.095, R), eye_level(), gloss=1.0)
        lid = Blob(0.03).chain([c + R @ V(-0.11 * s, 0.062, 0.0), c + R @ V(-0.02 * s, 0.085, 0.045), c + R @ V(0.07 * s, 0.05, 0.035), c + R @ V(0.13 * s, -0.02, 0.0)], [0.016, 0.032, 0.03, 0.02])
        a.add(lid.mesh(0.018), "skin")

    # Claws.
    for x, z, dz in ((0.44, 0.52, 0.10 * up), (-0.44, 0.60, -0.06), (0.46, -0.78, -0.08 * up), (-0.46, -0.72, 0.05)):
        for j in (-1, 0, 1):
            p = V(x * 1.06 + j * 0.115, 0.10, z + dz + 0.25 - 0.04 * abs(j))
            a.add(loft([p, p + V(j * 0.012, -0.015, 0.07), p + V(j * 0.02, -0.065, 0.115)], [0.052, 0.045, 0.012], [0.045, 0.036, 0.01], n=6, m=8), "tip", group=f"claw{x}{j}{z}")

    # Bristle mat: long strips from the parting, in layers, like tall grass that has been combed once.
    rng = np.random.default_rng(5)

    def strip(P):
        out = P.full("hair")
        edge = 0.70 + 0.16 * np.abs(P.u * 2 % 1 - 0.5) + 0.16 * (P.tag - 0.5)
        return P.pick(out, P.v > edge, "tip")

    def hang(x0, z, s, reach, push, w, sweep):
        T, Wd, pts = top(z), wid(z), []
        for i in range(9):
            t = i / 8 * reach
            ang = min(t * 1.72, 1.60)
            x = s * (x0 + (Wd + 0.06 + push) * np.sin(ang) + 0.05 * max(0, t - 0.7) * (1 + np.sin(z * 9)))
            y = 0.84 + (T - 0.84 + push) * np.cos(ang) - max(0, t - 0.55) * 1.22
            pts.append((x, max(y, 0.10), z + sweep * t ** 1.6))
        m = loft(pts, [w * 0.35, w * 0.95, w * 1.05, w * 0.85, 0.0], [0.04, 0.05, 0.05, 0.035, 0.0], up=(s * 0.6, 1, 0), n=16, shape="blade", tip=False)
        m.tag[:] = rng.random()
        return m
    for layer, cnt in ((0, 15), (1, 14), (2, 12), (3, 9)):
        for s in (-1, 1):
            for i in range(cnt):
                z = lerp(0.74 - 0.05 * layer, -1.04 + 0.05 * layer, (i + 0.25 * (s > 0)) / (cnt - 0.75)) + rng.uniform(-0.03, 0.03)
                reach = [1.0, 0.86, 0.66, 0.42][layer] * rng.uniform(0.84, 1.08)
                sweep = 0.16 * (z + 0.15) + rng.uniform(-0.12, 0.05)
                a.add(hang(0.02, z, s, reach, 0.02 + 0.05 * layer, rng.uniform(0.085, 0.125), sweep), strip, rough=0.05, name="strip" if (layer, s, i) == (0, 1, 6) else None)
    # Rump: strips fall backwards.
    for layer in (0, 1):
        for i in range(11 - 2 * layer):
            t = (i - 5 + layer) / 5
            x, y, L = 0.50 * t, top(-0.92) - 0.02 + 0.05 * layer, (1 - 0.18 * abs(t)) * (1 - 0.4 * layer) * rng.uniform(0.85, 1.1)
            zb = -1.24 - 0.05 * layer
            m = loft([(x * 0.35, y + 0.03, -0.72), (x * 0.9, y - 0.05, -1.08), (x * 1.2, y - 0.5 * L, zb + 0.10 * t * t), (x * 1.3, y - 1.08 * L, zb + 0.05 + 0.1 * t * t)], [0.07, 0.12, 0.11, 0.0], [0.05, 0.05, 0.04, 0.0], up=(0, 1, -0.5), n=13, shape="blade", tip=False)
            m.tag[:] = rng.random()
            a.add(m, strip)
    # Fringe: falls over brow and cheeks, parted so that one eye looks out.
    for x, dx, L, y, w in ((-0.06, -0.20, 0.44, 0.02, 0.10), (0.06, 0.02, 0.34, 0.03, 0.09), (-0.16, -0.20, 0.50, 0.0, 0.10), (0.16, 0.20, 0.36, 0.0, 0.09), (0.26, 0.18, 0.56, -0.03, 0.10), (-0.26, -0.14, 0.60, -0.03, 0.10),
                           (0.36, 0.22, 0.62, -0.08, 0.10), (-0.36, -0.20, 0.66, -0.08, 0.10), (0.44, 0.26, 0.66, -0.14, 0.10), (-0.44, -0.24, 0.66, -0.14, 0.10), (0.0, -0.08, 0.28, 0.06, 0.08), (0.11, 0.13, 0.26, 0.05, 0.08)):
        far = abs(x) > 0.3
        p = V(hx * 0.5 + x, 1.33 + y, 0.50)
        f = 0.20 if far else 0.30
        m = loft([p, p + V(dx * 0.35 + hx * 0.3, 0.03 + 0.03 * up, f), p + V(dx * 0.9 + hx * 0.8, -0.14 - 0.3 * L * far, f + L * (0.25 if far else 0.62)), p + V(dx * 1.2 + hx, -0.34 - 0.75 * L * far, f - 0.02 + L * (0.22 if far else 0.80))],
                 [w * 0.7, w, w * 0.95, 0.0], [0.05, 0.05, 0.04, 0], up=(0, 1, 0.3), n=13, shape="blade", tip=False)
        m.tag[:] = rng.random()
        a.add(m, strip)
    # The ruff on the shoulders never lies flat: a fan of stiff strips, one of them snapped over.
    for k, (x, z, lean, back, L) in enumerate(((-0.10, 0.10, -0.42, 0.10, 0.46), (0.08, 0.02, 0.34, 0.02, 0.50), (0.0, -0.08, -0.06, -0.10, 0.60), (-0.10, -0.22, -0.34, -0.22, 0.56), (0.10, -0.26, 0.36, -0.30, 0.52),
                                               (0.0, -0.40, 0.10, -0.50, 0.56), (-0.08, -0.56, -0.26, -0.62, 0.50), (0.09, -0.62, 0.28, -0.70, 0.46))):
        d = unit(V(lean, 1.0, back))
        p = V(x, top(z) - 0.02, z)
        tipv = p + d * L * 0.86 + V(lean * 0.5, -0.10, back * 0.55 - 0.03) * L
        if k == 4:
            tipv = p + d * L * 0.62 + V(0.30, -0.10, -0.05)
        m = loft([p, p + d * L * 0.5, tipv], [0.055, 0.085, 0.0], [0.045, 0.035, 0], up=(0, 0.3, 1), n=10, shape="blade", tip=False)
        m.tag[:] = rng.random()
        a.add(m, strip)
    return a
