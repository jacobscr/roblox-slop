from ink import *

INFO = dict(
    name="Breezlo", rarity="gewöhnlich", kind="Schweber, Schirmflieger", float=0.45,
    air=("#f0dcc0", "#d8ab88", "#8f6354"),
    labels=dict(vane="Speichen", body="Körper", hook="Haken", tip="Speichenspitzen (Signal)"),
    profile=["Ein federleichter Schirmflieger: zwölf steife, gefiederte Speichen stehen aus einem Knopf, darunter hängt an einem Stiel der kleine, hohle Körper.",
             "Mit vier Hakenfüßen hält er sich an Gras und Fels fest und wartet auf die nächste Böe, einen Hals hat er nicht.",
             "Er niest, und davon fliegt er weg, danach kommt er zu Fuß zurück."],
    motion=[("Zwölf Speichen am Knopf", "Klappen auf und zu wie ein Schirm, im Wind federn sie nach."),
            ("Stiel", "Pendelt, der Körper schwingt später als der Schirm."),
            ("Vier Hakenfüße", "Greifen zuerst zu, dann klappt der Schirm ein.")],
    fit=(1, 1.8), sizes=[("Schirm", "canopy"), ("Eine Speiche", "sp0"), ("Stiel mit Knopf", "stalk"), ("Körper", "body"), ("Hakenfuß", "leg11")],
    catch=dict(cover="trockengras", text="Eine Blüte zu viel im trockenen Gras. Es niest darunter, und der Schirm hebt sich mit einem Ruck.", yaw=26, pitch=-2, size=0.86, sink=0.28, edge=0.36, gap=0.5),
    hero=dict(yaw=30, pitch=-6), headroom=330, floor=170)


def build(pose):
    a = Animal(dict(vane="#E6D8BF", body="#9E5843", hook="#5B3A35", tip="#F26A2A"))
    hero = pose == "hero"
    rng = np.random.default_rng(10)
    lean = rot((0, 0, 1), -13) @ rot((1, 0, 0), 10) if hero else np.eye(3)
    B = V(0, 0.56, 0)                       # body
    K = V(0, 1.27, -0.10)                   # knob
    if hero:
        K = B + lean @ (K - B)

    # Thin stalk that grows out of the seed shaped body, small knob.
    st = [B + lean @ V(0, 0.40, -0.09), B + lean @ V(0.01, 0.56, -0.11), lerp(B, K, 0.86), K]
    a.add(loft(st, [0.050, 0.026, 0.020, 0.028], n=30, m=12), "vane", name="stalk")
    a.add(ball(K, (0.062, 0.045, 0.062), lean), lambda P: P.pick(P.full("hook"), P.rest[:, 1] > 0.72, "tip"), name="stalk", gloss=0.8)

    # Twelve stiff quills spring from the knob and flare like a shallow bowl, as on a flying seed.
    # Fine barbs to both sides reach almost to the next quill: one light, open disc.
    for i in range(12):
        t = math.radians(30 * i + 15 + rng.uniform(-2, 2))
        o, q = V(math.sin(t), 0, math.cos(t)), V(math.cos(t), 0, -math.sin(t))
        L = rng.uniform(0.97, 1.04)
        G = 1.22 - 0.42 * abs(math.sin(t))        # steeper in front and behind: a rounded crown, not a flat rim
        prof = [V(0, 0.01, 0), o * 0.24 * L + V(0, 0.13 * G, 0), o * 0.52 * L + V(0, 0.25 * G, 0), o * (0.80 - 0.10 * (G - 1)) * L + V(0, 0.42 * G, 0)]
        prof = [K + lean @ p for p in prof]
        cen = spline(prof, 30)
        nm = "canopy" if i else "sp0"
        a.add(loft(prof, [0.016, 0.014, 0.012, 0.007], n=26, m=8, up=lean @ V(0, 1, 0)), lambda P: P.pick(P.full("hook"), P.v > 0.92, "tip"), group=f"sh{i}", name=nm)
        sd, up_ = lean @ q, lean @ V(0, 1, 0)

        def vane(u, v, cen=cen, sd=sd, up_=up_):
            x = u * 2 - 1
            k = (0.30 + 0.70 * v) * 29
            j = np.clip(k.astype(int), 0, 28)
            c = lerp(cen[j], cen[j + 1], (k - j)[:, None])
            tooth = ((v * 12 + 0.55 * np.abs(x)) % 1)
            w = (0.020 + 0.185 * v ** 0.85) * (1 - 0.55 * smooth(0.80, 1.0, v)) * (1 - 0.22 * tooth * np.abs(x))
            d = unit(cen[29] - cen[9])
            return c + sd * (x * w)[:, None] + (d * 0.50 + up_ * 0.10) * (np.abs(x) * w)[:, None]

        def feather(P):
            x = np.abs(P.u * 2 - 1)
            out = P.full("vane")
            P.pick(out, P.v > 0.74 - 0.10 * x, "tip")
            return P.pick(out, ((P.v * 12 + 0.55 * x) % 1 > 0.90) & (x > 0.18) & (P.v < 0.97), "body")
        a.add(skin(vane, 41, 150), feather, group=f"vane{i}", name=nm)
        a.add(ball(cen[-1], 0.026, n=10), "tip", group=f"sh{i}", name=nm)

    # Hollow seed of a body: runs up into the stalk, ends below in a blunt snout, no neck.
    T = rot((0, 1, 0), 14) if hero else np.eye(3)
    b = Blob(0.08)
    b.chain([B + lean @ V(0, 0.46, -0.10), B + lean @ V(0, 0.31, -0.09), B + lean @ V(0, 0.20, -0.07)], [0.040, 0.115, 0.160], k=0.05)
    b.cone(B + lean @ V(0, 0.20, -0.07), 0.160, B + V(0, 0.02, 0.0), 0.200, k=0.05)
    b.ell(B + V(0, -0.02, -0.07), (0.20, 0.18, 0.20))
    b.cone(B + T @ V(0, 0.01, 0.12), 0.145, B + T @ V(0, -0.045, 0.33), 0.078)
    for s in (-1, 1):
        b.ell(B + T @ V(s * 0.190, 0.080, 0.10), 0.088, k=0.05)
    b.cone(B + V(0, -0.02, -0.22), 0.080, B + V(0, 0.00, -0.38), 0.016, k=0.07)

    def hide(P):
        q = (P.p - B) @ T
        out = P.full("body")
        ang = np.arctan2(q[:, 0], -(q[:, 2] + 0.05))
        rib = np.abs((ang * 2.55 + 0.5) % 1 - 0.5) < 0.085
        P.pick(out, rib & (np.abs(ang) < 2.3) & (q[:, 1] > -0.06), "hook")
        P.pick(out, q[:, 1] > 0.33 + 0.05 * np.cos(ang * 16), "vane")
        P.pick(out, (q[:, 1] < -0.085 + 0.05 * (noise(P.p, 12) - 0.5)) & (q[:, 2] > -0.25), "vane")
        return P.pick(out, (((np.abs(q[:, 0]) - 0.032) / 0.015) ** 2 + ((q[:, 1] + 0.030) / 0.015) ** 2 < 1) & (q[:, 2] > 0.34), "ink")
    a.add(b.mesh(0.017), hide, name="body", rough=0.08, grain=(14, 14, 14))
    for s in (-1, 1):                  # eyes look down and out
        R = T @ look((s * 0.80, -0.05, 0.60))
        c = B + T @ V(s * 0.222, 0.090, 0.130)
        a.add(ball(c, 0.063, R), eye_bead)
        a.add(lid(c, 0.063, R, tilt=24, open_=0.66), "body")
    # Four thin legs with hooks, held well apart.
    for s in (-1, 1):
        for i, z in enumerate((0.10, -0.13)):
            d = V(s * (0.30 - 0.03 * i), 0, 0.22 if i == 0 else -0.20)
            sway = V(-0.10, 0, -0.06) if hero else V(0, 0, 0)
            p = [B + V(s * 0.13, -0.11, z), B + V(s * 0.24, -0.13, z * 1.3) + d * 0.35, B + V(s * 0.25, -0.34, z * 1.2) + d * 0.55 + sway * 0.6, B + V(s * 0.17, -0.48, z) + d * 0.62 + sway, B + V(s * 0.12, -0.55, z) + d * 0.80 + sway, B + V(s * 0.15, -0.47, z) + d * 1.10 + sway]
            a.add(loft(p, [0.046, 0.036, 0.028, 0.032, 0.026, 0.004], n=40, m=10), lambda P: P.pick(P.full("hook"), P.v < 0.30, "body"), group=f"leg{s}{i}", gloss=0.8)
            a.add(loft([p[3], p[3] + V(-s * 0.05, -0.04, -0.03), p[3] + V(-s * 0.09, 0.01, -0.05)], [0.024, 0.018, 0.003], n=8, m=8), "hook", group=f"th{s}{i}")
    return a
