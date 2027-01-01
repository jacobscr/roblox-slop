from ink import *
from cold import *

INFO = dict(
    name="Opalou", rarity="selten", kind="Krabbler, Kriecher mit Turmgehäuse", dark=True,
    air=("#4d5f74", "#27324a", "#10131f"), night=0.15,
    labels=dict(shell="Gehäuse", foot="Fuß", opal="Opalflecken", rim="Lippe, Saum", glow="Opalfeuer (Signal)"),
    profile=["Ein Kriecher der nassen Kristallgänge, der ein schief stehendes Turmgehäuse auf einem langen, gewellten Muskelfuß trägt.",
             "Jede jüngere Windung ist glatter und farbiger als die davor, die alte Spitze ist abgebrochen und verheilt.",
             "Es gleitet in einer einzigen langen Welle, der Turm neigt sich in Kurven etwas zu spät, und es kehrt um, wenn du nicht mitkommst."],
    mark="In der Mündung brennt Opalfeuer, und es wandert durch die Nähte Windung für Windung den Turm hinauf.",
    motion=[("Fuß, vorn und hinten", "Eine Welle läuft durch den Saum, der Kopf hebt sich und sucht."),
            ("Turm auf dem Fuß", "Neigt sich in der Kurve und pendelt langsam nach."),
            ("Vier Fühler", "Strecken sich bei Neugier, bei Scheu zieht sich alles ein und ein Deckel schließt die Mündung.")],
    fit=(1, 2.3), sizes=[("Fuß mit Kopf", "foot"), ("Gehäuse", "shell"), ("Mündung", "lip"), ("Stielauge", "stalk1"), ("Tastfühler", "feel1")],
    catch=dict(cover="kristall", text="Ein Kristall, der wandert. Erst glimmen seine Nähte auf, dann schieben sich zwei Stielaugen zwischen den Spitzen hervor.", yaw=34, pitch=8, size=1.02, sink=0.28, edge=0.34, gap=0.45, seed=6),
    hero=dict(yaw=38, pitch=9), headroom=330, floor=230)


def build(pose):
    a = Animal(dict(shell="#22505C", foot="#5C6374", opal="#7E6BC8", rim="#9FB3B8"), glow="#E08A5C")
    a.hot, a.hotc = 0.6, "#FFD9A0"
    hero = pose == "hero"
    rng = np.random.default_rng(5)
    bend = 1.0 if hero else 0.0

    # Long muscular foot with a frilled hem; the head lifts off the ground.
    spine = [(0.20 * bend, 0.12, -1.55), (0.04 * bend, 0.20, -0.95), (0, 0.30, -0.35), (-0.03, 0.33, 0.25), (-0.12, 0.36, 0.75), (-0.22, 0.52 + 0.08 * bend, 1.10)]
    c = spline(np.array(spine), 24)
    wid = np.interp(np.linspace(0, 1, 24), [0, 0.25, 0.5, 0.75, 1], [0.05, 0.30, 0.40, 0.34, 0.20])
    b = Blob(0.10)
    b.chain(list(c), list(wid * 0.85), k=0.08)
    H = V(-0.23, 0.60 + 0.10 * bend, 1.18)
    b.ell(H, (0.225, 0.175, 0.24))
    b.cone(H + V(0, -0.07, 0.14), 0.13, H + V(0, -0.13, 0.25), 0.095, k=0.06)
    b.cone((0, 0.40, -0.25), 0.30, (0, 0.62, -0.28), 0.24)
    b.ground()

    def slime(P):
        x, y, z = P.p.T
        out = P.full("foot")
        f1, f2, k = cells(P.p * V(1, 1, 0.55), 8, 2)
        P.pick(out, (f2 - f1 < 0.13) & (y > 0.16), "shell")
        P.pick(out, (y < 0.13), "rim")
        q = P.p - H
        return P.pick(out, (np.abs(q[:, 1] + 0.155) < 0.011) & (q[:, 2] > 0.12), "ink")
    a.add(b.mesh(0.024), slime, name="foot", gloss=1.6, rough=0.05)

    def hem(u, v):
        t = u * 2
        side = np.where(t < 1, 1.0, -1.0)
        q = np.where(t < 1, t, 2 - t)
        i = q * 23
        k = np.clip(i.astype(int), 0, 22)
        f = (i - k)[:, None]
        p = lerp(c[k], c[k + 1], f)
        w = lerp(wid[k], wid[k + 1], f[:, 0])
        d = unit(c[k + 1] - c[k])
        o = np.stack([d[:, 2], 0 * w, -d[:, 0]], -1) * side[:, None]
        wave = np.sin(q * 46 + side * 0.8)
        fade = smooth(1.0, 0.86, q)
        out = p + o * (w * 0.70 + v * (0.12 + 0.17 * smooth(0, 0.3, q) * fade + 0.03 * wave))[:, None]
        out[:, 1] = lerp(0.17, 0.030 + 0.045 * (wave + 1) * fade, v) + 0.16 * (1 - fade) * (1 + bend * 0.3)
        return out
    a.add(skin(hem, 320, 10), lambda P: P.pick(P.pick(P.full("foot"), P.v > 0.45, "opal"), P.v > 0.84, "rim"), gloss=1.0, group="hem")

    # Head: two long stalks with eyes, two short feelers.
    for s in (-1, 1):
        up = 0.08 if hero else 0
        p = [H + V(s * 0.10, 0.10, 0.02), H + V(s * 0.24, 0.27, 0.07), H + V(s * 0.42, 0.50 + up * (s > 0), 0.10 + up)]
        a.add(loft(p, [0.062, 0.044, 0.050], n=24, m=12), lambda P: P.pick(P.full("foot"), (P.v * 9 % 1) < 0.22, "shell"), name=f"stalk{s}", gloss=1.2)
        a.add(ball(p[2] + V(s * 0.005, 0.035, 0.01), 0.085, look((s * 0.35, 0.15, 1))), eye_bead)
        q = [H + V(s * 0.11, -0.05, 0.17), H + V(s * 0.20, -0.05, 0.33), H + V(s * 0.27, 0.03 + up, 0.46)]
        a.add(loft(q, [0.046, 0.034, 0.028], n=18, m=10), lambda P: P.pick(P.full("foot"), P.v > 0.82, "opal"), name=f"feel{s}", gloss=1.2)

    # Shell: a tube wound around a leaning axis, each turn smaller, with real seams.
    lean = V(0.30, 1, -0.30) if hero else V(0.26, 1, -0.34)
    ax = unit(lean)
    X = unit(np.cross(V(0, 0, 1), ax) * -1)
    X = unit(V(1, 0, 0) - ax * ax[0])
    Z = np.cross(X, ax)
    base = V(-0.02, 0.86, -0.34)
    TURNS, q1 = 5.3, 0.70
    th = np.linspace(-0.10, TURNS, 260)
    k = q1 ** th
    R0, r0, A = 0.345, 0.375, 1.98
    an = 2 * np.pi * th
    cen = base + X * (np.cos(an) * R0 * k)[:, None] - Z * (np.sin(an) * R0 * k)[:, None] + ax * (A * (1 - k))[:, None]
    rad = r0 * k * (1 + 0.14 * smooth(0.05, -0.10, th))

    def tubeskin(u, v):
        i = v * 259
        j = np.clip(i.astype(int), 0, 258)
        f = (i - j)[:, None]
        p = lerp(cen[j], cen[j + 1], f)
        r = lerp(rad[j], rad[j + 1], f[:, 0])
        d = unit(cen[j + 1] - cen[j])
        o = unit(p - base - ((p - base) @ ax)[:, None] * ax)
        o = unit(o - (o * d).sum(1)[:, None] * d)
        w = np.cross(d, o)
        t = u * 2 * np.pi
        old = smooth(0.45, 0.95, v)
        rib = 1 + 0.030 * np.sin(v * 330) * old + 0.02 * np.sin(v * 120)
        sq = (np.abs(np.cos(t)) ** 2.6 + np.abs(np.sin(t)) ** 2.6) ** (-1 / 2.6)        # whorls with a soft shoulder
        return p + o * (np.cos(t) * r * rib * sq)[:, None] + w * (np.sin(t) * r * rib * sq * 1.02)[:, None]
    sgn = 1

    def nacre(P):
        t, v = P.u * 2 * np.pi, P.v
        lo = np.sin(t)
        out = P.full("shell")
        w = P.v * 260
        f1, f2, kk = cells(P.p * V(1, 1.7, 1), 4.6, 3)
        young = 1 - smooth(0.30, 0.80, v)
        P.pick(out, (f1 < 0.26 + 0.22 * young) & (kk > 0.62 - 0.30 * young), "opal")
        P.pick(out, (f1 < 0.13 + 0.10 * young) & (kk > 0.62 - 0.30 * young), "rim")
        lines = np.abs((v * 70) % 1 - 0.5) < 0.05 + 0.05 * (1 - young)
        P.pick(out, lines & (kk < 0.5), "shell")
        s = np.abs(np.abs(lo) - 0.80)                                          # fire inside the seams, fading upward
        live = noise(P.p, 3.2, 7) > 0.18 + 0.75 * v
        P.pick(out, (np.cos(t) > 0) & (s < 0.085 * (1 - v)) & live & (v < 0.72), "glow")
        return P.pick(out, (np.abs(lo + 0.3) < 0.05 * (1 - v)) & (noise(P.p, 4.5, 3) > 0.60 + 0.2 * v), "glow")
    a.add(skin(tubeskin, 60, 900, closed=False), nacre, name="shell", gloss=1.9)
    # Healed tip.
    tp = cen[-1]
    a.add(gem(tp - ax * 0.10, tp + ax * 0.10 + X * 0.03, rad[-1] * 1.15, sides=6, shoulder=0.62, seed=3, foot=1.1), "rim", group="stump")
    # Mouth: thick pale lip, fire deep inside.
    d0 = unit(cen[0] - cen[3])
    o0 = unit(cen[0] - base - ((cen[0] - base) @ ax) * ax)
    o0 = unit(o0 - (o0 @ d0) * d0)
    w0 = np.cross(d0, o0)
    R = rad[0]

    def lip(u, v):
        t, q = u * 2 * np.pi, v * 2 * np.pi
        r = R * (1.02 + 0.03 * np.sin(5 * t)) + 0.060 * np.cos(q)
        return cen[0] + d0 * (0.03 + 0.055 * np.sin(q))[:, None] + o0 * (np.cos(t) * r)[:, None] + w0 * (np.sin(t) * r)[:, None]
    a.add(skin(lip, 90, 14, closed=True), lambda P: P.pick(P.full("rim"), np.cos(P.u * 2 * np.pi * 17) > 0.8, "opal"), name="lip", gloss=1.4)

    def fire(u, v):
        t = u * 2 * np.pi
        return cen[0] - d0 * (0.16 * (1 - v ** 2))[:, None] + o0 * (np.cos(t) * R * v)[:, None] + w0 * (np.sin(t) * R * v)[:, None]

    def flame(P):
        out = P.full("glow")
        f1, f2, kk = cells(np.stack([P.v * np.cos(P.u * 6.283), P.v * np.sin(P.u * 6.283), 0 * P.v], -1), 3.4, 4)
        P.pick(out, (f2 - f1 < 0.07) | (P.v > 0.90), "opal")
        return P.pick(out, P.v > 0.965, "shell")
    a.add(skin(fire, 70, 24, closed=True), flame, group="fire")
    a.lamp(cen[0] + d0 * 0.25 + V(0, -0.05, 0), 0.75, 0.9)
    return a
