from ink import *
from cold import *

INFO = dict(
    name="Chimbo", rarity="ungewöhnlich", kind="Schweber, Glasglocke mit Klangstäben", float=0.8,
    air=("#8fa3bd", "#4d5f85", "#232a47"),
    labels=dict(shell="Schale", rib="Rippen", rod="Stäbe", core="Innenkörper (Signal)"),
    profile=["Ein Schweber mit harter, hoher Glocke, in der geschützt der weiche Körper sitzt, durch fünf Schlitze sieht man ihn arbeiten.",
             "Darunter hängen fünf steife Kalknadeln in verschiedener Länge, und ein Klöppel, der zugleich Greifarm ist.",
             "Er steigt mit einem Stoß, sinkt langsam, und wo zwei sich treffen, stimmen sie sich aufeinander ein."],
    motion=[("Glocke", "Zieht sich beim Stoß kurz zusammen, kippt leicht in die Flugrichtung."),
            ("Fünf Stäbe am Rand", "Schwingen einzeln nach und schlagen an. Bei Scheu verschwinden sie in der Glocke."),
            ("Klöppel", "Greift, tastet und schlägt den nächsten Ton an.")],
    fit=(1, 2.1), sizes=[("Glocke", "bell"), ("Innenkörper", "core"), ("Stab, lang", "rod0"), ("Stab, kurz", "rod2"), ("Klöppel", "clap")],
    catch=dict(cover="kristall", text="Ein Ton, dann noch einer. Zwischen den Kristallen steigt eine Glocke auf und sinkt langsam zurück.", yaw=20, pitch=-2, size=0.95, sink=0.30, edge=0.34, gap=0.5, seed=5),
    hero=dict(yaw=30, pitch=-6), headroom=300, floor=170)


def build(pose):
    a = Animal(dict(shell="#647D9C", rib="#3C4A66", rod="#D0E5EC", core="#8E68D6"))
    hero = pose == "hero"
    T = rot((0, 0, 1), 9 if hero else 0) @ rot((1, 0, 0), -6 if hero else 0)
    O = V(0, 1.5, 0)
    at = lambda q: (np.asarray(q, float) - O) @ T.T + O
    N = 5

    def prof(v):
        """Radius and height of the bell, top to rim."""
        r = np.interp(v, [0, 0.06, 0.16, 0.34, 0.55, 0.78, 0.92, 1.0], [0.02, 0.13, 0.27, 0.40, 0.47, 0.52, 0.60, 0.66])
        return r, 2.08 - 1.16 * v

    def bell(u, v, th=0.0):
        t = u * 2 * np.pi
        r, y = prof(v)
        fl = 1 + 0.035 * np.cos(N * t) * smooth(0.1, 0.5, v)
        y = y - 0.055 * np.cos(N * t) * smooth(0.80, 1.0, v)
        return np.stack([np.sin(t) * (r * fl - th), y - th * 0.6, np.cos(t) * (r * fl - th)], -1)
    off = 0.5 / N

    def slit(u, v):
        x = np.abs(((u * N + 0.5 + 0.5) % 1) - 0.5) * 2          # 0 in the middle of a slit
        return (v > 0.22) & (v < 0.80) & (x < 0.50 * np.sin(np.pi * np.clip((v - 0.20) / 0.62, 0, 1)) ** 0.6)
    keep = lambda u, v: ~slit(u, v)

    def glass(P):
        u, v = P.u, P.v
        x = ((u * N + 1.0) % 1 - 0.5)
        out = P.full("shell")
        P.pick(out, np.abs(x * 2) > 0.90 - 0.04 * np.sin(v * 50), "rib")             # main rib between slits
        edge = slit(u, np.clip(v, 0, 1)) | slit((u + 0.010) % 1, v) | slit((u - 0.010) % 1, v) | slit(u, v + 0.018) | slit(u, v - 0.018)
        P.pick(out, edge, "rib")
        P.pick(out, (np.abs((v * 15) % 1 - 0.5) < 0.05) & (np.abs(x) > 0.27) & (v > 0.24) & (v < 0.80), "rib")
        P.pick(out, (np.abs(v - 0.845) < 0.010) | (np.abs(v - 0.945) < 0.010), "rib")
        P.pick(out, (v > 0.855) & (v < 0.935), "rod")
        return P.pick(out, (v > 0.965) | (np.abs(v - 0.14) < 0.012), "rod")
    for th, name in ((0.0, "bell"), (0.045, "inner")):
        m = cut(skin(lambda u, v: at(bell(u, v, th)), 260, 130, closed=True), keep)
        a.add(m, glass if th == 0 else "rib", name=name, group=name, gloss=1.6 if th == 0 else 0)
    # Knob at the crown.
    a.add(Blob(0.04).cone(at((0, 2.06, 0)), 0.10, at((0, 2.16, 0)), 0.075).ell(at((0.01, 2.21, 0)), 0.095).mesh(0.018), "rib", gloss=1.2, group="knob")

    # Soft body inside: a folded bag with a slow pulse.
    b = Blob(0.10).ell(at((0, 1.62, 0)), (0.34, 0.36, 0.34)).ell(at((0, 1.28, 0)), (0.38, 0.26, 0.38)).cone(at((0, 1.14, 0)), 0.22, at((0, 0.98, 0)), 0.11)
    b.bump = lambda p: 0.030 * np.cos(np.arctan2(p[..., 0], p[..., 2]) * 10 + 3 * np.sin(p[..., 1] * 6))

    def soft(P):
        an = np.arctan2(P.p[:, 0], P.p[:, 2])
        out = P.full("core")
        P.pick(out, np.cos(an * 10 + 3 * np.sin(P.p[:, 1] * 6)) < -0.80, "rib")
        return P.pick(out, noise(P.p, 8, 2) > 0.80, "rod")
    a.add(b.mesh(0.022), soft, name="core", gloss=1.5)
    # Eight light cells around the rim.
    for i in range(8):
        t = 2 * math.pi * (i + 0.5) / 8
        r, y = prof(0.895)
        a.add(ball(at((math.sin(t) * (r + 0.02), y, math.cos(t) * (r + 0.02))), 0.056, look((math.sin(t), 0, math.cos(t))), n=14), eye_bead, group=f"eye{i}")

    # Five limestone needles on short cords.
    Ls = (1.02, 0.66, 0.50, 0.90, 0.58)
    for i, L in enumerate(Ls):
        t = 2 * math.pi * (i + 0.5) / N
        o = V(math.sin(t), 0, math.cos(t))
        p = at(V(0, 0.99, 0) + o * 0.45)
        sw = V(0.16, 0, 0.05) * (1 + 0.4 * math.sin(i * 2)) if hero else V(0, 0, 0)
        d = unit(V(0, -1, 0) + o * (0.07 if not hero else 0.16) + sw)
        q = p + d * 0.14
        a.add(loft([p, q + d * 0.03], [0.030, 0.026], n=8, m=8), "core", group=f"cord{i}")
        m = gem(q, q + d * L, 0.075 if L > 0.8 else 0.066, sides=5, shoulder=0.90, seed=i, foot=0.75)
        a.add(m, lambda P: P.pick(P.pick(P.full("rod"), (P.v * 9 % 1 < 0.10) & (P.v < 1), "shell"), P.v < 0.10, "rib"), name=f"rod{i}", group=f"rod{i}", gloss=0.6)
    # Clapper: short arm with a three-fingered knob.
    tipv = at((0.10 if hero else 0, 0.60, 0.16 if hero else 0))
    cl = Blob(0.04).chain([at((0, 1.02, 0)), at((0.02, 0.80, 0.04 if hero else 0)), tipv], [0.085, 0.060, 0.085])
    for k in range(3):
        t = 2 * math.pi * k / 3 + 0.5
        o = V(math.sin(t), 0, math.cos(t))
        cl.chain([tipv, tipv + o * 0.10 + V(0, -0.06, 0), tipv + o * 0.085 + V(0, -0.17, 0)], [0.06, 0.046, 0.022], k=0.02)
    a.add(cl.mesh(0.016), "core", name="clap", gloss=1)
    return a
