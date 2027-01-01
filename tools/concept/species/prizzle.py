from ink import *
from cold import *

INFO = dict(
    name="Prizzle", rarity="gewöhnlich", kind="Hüpfer, Schrecke mit Rückenprisma",
    air=("#8b95b4", "#56608a", "#2b3150"),
    labels=dict(shell="Panzer", leg="Beine", head="Kopf, Gelenke", prism="Prisma (Signal)"),
    profile=["Eine kräftige Höhlenschrecke, deren Knie im Sitzen höher stehen als der Rücken.",
             "Auf dem Rücken wächst ein Prisma aus klarem Chitin, das jedes Licht zerlegt, sie putzt es ständig mit den Vorderbeinen.",
             "Sie stellt sich ins Licht, lässt den Fleck über die Wand wandern und springt ihm ohne Anlauf hinterher."],
    motion=[("Prisma am Rücken", "Kippt zur Seite, bis der Lichtfleck auf dir liegt, bei Scheu klappt es flach nach hinten."),
            ("Sprungbein: Hüfte und Knie", "Zusammengefaltet im Sitzen, beim Sprung in einem Zug gestreckt."),
            ("Fühler", "Tasten einzeln, zucken bei Warnung steil nach oben.")],
    fit=(1, 1.8), sizes=[("Rumpf mit Kopf", "body"), ("Prisma", "prism"), ("Sprungbein", "jump1"), ("Laufbein", "walk11"), ("Fühler", "feel1")],
    catch=dict(cover="kristall", text="Ein Lichtfleck läuft über die Wand. Zwischen den Kristallen steht einer, der sich putzt.", yaw=38, pitch=8, size=0.88, sink=0.36, edge=0.36, gap=0.5),
    hero=dict(yaw=46, pitch=12), headroom=420, floor=230)


def build(pose):
    a = Animal(dict(shell="#434E68", leg="#8A93A8", head="#232A3C", prism="#C4EEF2"))
    hero = pose == "hero"

    # Body: ringed abdomen, saddle over the neck, steep face.
    b = Blob(0.08)
    b.chain([(0, 0.52, -1.02), (0, 0.60, -0.70), (0, 0.70, -0.30), (0, 0.78, 0.10), (0, 0.82, 0.42)], [0.10, 0.20, 0.27, 0.30, 0.25])
    b.ell((0, 0.84, 0.30), (0.31, 0.29, 0.30), k=0.05)
    b.ell((0, 0.84, 0.70), (0.215, 0.235, 0.18), R=rot((1, 0, 0), -12), k=0.05)
    b.cone((0, 0.74, 0.76), 0.15, (0, 0.55, 0.80), 0.095, k=0.05)
    b.bump = lambda p: 0.020 * np.abs(np.sin((p[..., 2] - 0.06) * 15)) * (p[..., 2] < 0.04) - 0.020 * np.exp(-((p[..., 2] - 0.555) / 0.022) ** 2) - 0.014 * np.exp(-((p[..., 2] - 0.05) / 0.018) ** 2)

    def shell(P):
        x, y, z = P.p.T
        out = P.full("shell")
        P.pick(out, (np.abs(np.sin((z - 0.06) * 15)) < 0.20) & (z < 0.03), "head")
        P.pick(out, (y < 0.60 + 0.16 * (z + 0.3)) & (z < 0.56), "leg")
        P.pick(out, z > 0.56 + 0.05 * np.abs(x), "head")
        n = noise(P.p, (16, 16, 7), 2)
        P.pick(out, (n > 0.70) & (z < 0.52) & (z > 0.06) & (y > 0.8), "leg")
        return P.pick(out, (z > 0.6) & (np.abs(x) < 0.018) & (y > 0.62), "leg")
    a.add(b.mesh(0.022), shell, name="body", gloss=1.2, rough=0.04)

    # Light cells: two bows of six points, no eyeballs.
    for s in (-1, 1):
        for i in range(6):
            t = -0.5 + i * 0.36
            q = V(s * (0.125 + 0.055 * math.sin(t * 1.5)), 0.84 + 0.145 * math.sin(t), 0.865 - 0.035 * abs(t))
            a.add(ball(q, 0.030 if i != 2 else 0.042, n=12), "prism", gloss=2, group=f"ey{s}{i}")
        # Jaws.
        j = loft([(s * 0.085, 0.56, 0.84), (s * 0.12, 0.46, 0.90), (s * 0.03, 0.40, 0.91)], [0.045, 0.045, 0.01], n=10, m=10)
        a.add(j, "leg", group=f"jaw{s}")
        up = 0.20 if hero else 0
        p = [(s * 0.07, 1.02, 0.78), (s * 0.15, 1.36 + up, 0.92), (s * 0.21, 1.62 + up, 1.02), (s * 0.34, 1.66 + up, 1.24 - up * 0.3), (s * 0.45, 1.50 + up, 1.42 - up * 0.5)]
        a.add(loft(p, [0.036, 0.030, 0.034, 0.022, 0.010], n=40, m=10), lambda P: P.pick(P.full("head"), (P.v * 9 % 1) < 0.35, "leg"), group=f"feel{s}")

    # Prism: one cut, clear body, like a small sail.
    lean = rot((0, 0, 1), -14 if hero else -4)
    pts = [(0, 0.98, 0.36), (0, 0.90, -0.52), (0.02, 1.86, -0.30), (0.03, 1.62, -0.52), (-0.25, 1.10, -0.10), (0.25, 1.10, -0.10), (0.02, 1.72, -0.06)]
    O = V(0, 0.95, -0.1)
    pts = [(lean @ (V(*p) - O)) + O for p in pts]
    tris = [(0, 6, 4), (6, 2, 4), (2, 3, 4), (3, 1, 4), (0, 5, 6), (6, 5, 2), (2, 5, 3), (3, 5, 1), (0, 4, 1), (0, 1, 5)]

    def clear(P):
        r = rim(P)
        out = P.full("prism")
        P.pick(out, (r > 0.10) & (r < 0.125) & (P.tag > 0.25), "leg")
        P.pick(out, (np.abs(P.u - P.v * 0.6 - 0.22) < 0.045) & (r > 0.13), "shine")
        return P.pick(out, r < 0.022, "shine")
    a.add(facets(pts, tris, 4), clear, name="prism")
    # Collar of shell that holds it.
    a.add(Blob(0.05).chain([(0.0, 0.99, 0.40), (0.19, 1.02, 0.12), (0.21, 1.01, -0.18), (0.0, 0.92, -0.56)], [0.05, 0.065, 0.065, 0.05], both=True).mesh(0.022), "head", group="collar", gloss=1)

    # Jumping legs: thick thigh, knee above the back, thin shin with spines.
    for s in (-1, 1):
        hip, knee = V(s * 0.26, 0.66, -0.12), V(s * 0.54, 1.40, -0.86)
        ank, toe = V(s * 0.60, 0.10, -1.12), V(s * 0.66, 0.05, -0.82)
        L = Blob(0.05).cone(hip, 0.12, lerp(hip, knee, 0.32), 0.185).cone(lerp(hip, knee, 0.32), 0.185, lerp(hip, knee, 0.8), 0.080).cone(lerp(hip, knee, 0.8), 0.08, knee, 0.105)
        L.cone(knee, 0.095, ank, 0.046).cone(ank, 0.05, toe, 0.042).ground()

        def paint(P, hip=hip, knee=knee, s=s):
            out = P.full("leg")
            d = np.linalg.norm(P.p - knee, axis=1)
            t = ((P.p - hip) @ (knee - hip)) / ((knee - hip) @ (knee - hip))
            P.pick(out, d < 0.135, "head")
            P.pick(out, (np.abs((t * 9) % 1 - 0.5 + 0.9 * (P.p[:, 2] + 0.25 + t * 0.7)) < 0.07) & (t > 0.1) & (t < 0.78) & (P.p[:, 1] > 0.5) & (P.p[:, 2] > -0.84), "shell")
            return P.pick(out, P.p[:, 1] < 0.17, "head")
        a.add(L.mesh(0.019), paint, gloss=0.8, group=f"jump{s}")
        for i in range(5):
            q = lerp(knee, ank, 0.34 + 0.13 * i)
            a.add(loft([q, q + V(s * 0.02, -0.02, -0.09), q + V(s * 0.03, -0.07, -0.13)], [0.028, 0.020, 0.003], n=6, m=7), "head", group=f"sp{s}{i}")
        # Walking legs; the front pair is often busy with the prism.
        for i, (z, kz, fz) in enumerate(((0.44, 0.62, 0.86), (0.16, 0.12, 0.10))):
            p0, p1, p2 = V(s * 0.20, 0.66, z), V(s * (0.40 + 0.04 * i), 0.80, kz), V(s * (0.34 + 0.10 * i), 0.04, fz)
            if hero and i == 0 and s > 0:
                p1, p2 = V(0.52, 0.94, 0.58), V(0.34, 1.34, 0.30)
            g = Blob(0.03).cone(p0, 0.082, p1, 0.056).cone(p1, 0.058, p2, 0.034).cone(p2, 0.036, p2 + (V(0, 0, 0.10) if p2[1] < 0.5 else V(-0.05, 0.08, -0.03)), 0.030).ground()
            a.add(g.mesh(0.017), lambda P, k=p1: P.pick(P.full("leg"), np.linalg.norm(P.p - k, axis=1) < 0.085, "head"), gloss=0.7, group=f"walk{s}{i}")
    return a
