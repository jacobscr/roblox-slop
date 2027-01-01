from ink import *
from cold import *

INFO = dict(
    name="Glaskrag", rarity="mythisch", kind="Schweber, Splitterwesen ohne Beine, nur beim Polarlicht", dark=True,
    air=("#1f5560", "#0f2230", "#05080f"), float=0.5, night=0.10,
    labels=dict(ice="Schwarzes Eis", edge="Kanten, Kopf", frost="Reif", glow="Licht im Kragen, Augen (Signal)"),
    profile=["Eine hohe, vorgebeugte Gestalt aus schwarzem Eis, innen hohl, ohne Beine, unten läuft sie in eine Spitze aus.",
             "Der schmale Kopf gleicht dem eines Reihers und steckt tief in einem Kragen aus neun langen Glasklingen, die sich nie berühren.",
             "Es hängt still in der Luft, dreht sich, ohne sich zu bewegen, und der Schnee unter ihm bleibt unberührt."],
    mark="Neun Glasklingen stehen als Kragen um den Kopf, und zwischen ihnen steht Licht. Eine Klinge ist an der Spitze gebrochen.",
    motion=[("Neun Klingen am Kragenlicht", "Verschieben sich bei jedem Polarlichtwechsel mit leisem Klirren, bei Scheu schließen sie sich über dem Kopf."),
            ("Kopf am dünnen Hals", "Dreht sich allein zu dir. Die zwei Augenspalten blinzeln nie."),
            ("Zwei lange Arme, Splitter", "Die Arme hängen fast reglos, die losen Splitter unten kreisen langsam.")],
    fit=(1, 4.0), sizes=[("Körperzapfen", "body"), ("Kopf", "head"), ("Klinge, lang", "blade4"), ("Klinge, kurz", "blade3"), ("Kragenlicht", "core"), ("Arm mit Fingern", "arm1"), ("Splitter, größter", "chip0")],
    catch=dict(cover="schnee", text="Zwischen den Fichten stehen ein paar dunkle Klingen, und dazwischen ist Licht. Nichts bewegt sich, auch der Wind nicht.", yaw=18, pitch=2, size=1.0, sink=0.44, edge=0.44, gap=0.40),
    hero=dict(yaw=28, pitch=-5, eye=15), headroom=290, floor=170)


def stack(rings):
    """Broken, flat cut body from rings of points. A ring of one point is a tip."""
    pts, idx, tris = [], [], []
    for r in rings:
        r = np.atleast_2d(r)
        idx.append(list(range(len(pts), len(pts) + len(r))))
        pts += list(r)
    for a_, b_ in zip(idx[:-1], idx[1:]):
        if len(a_) == 1:
            tris += [(a_[0], b_[i], b_[(i + 1) % len(b_)]) for i in range(len(b_))]
        elif len(b_) == 1:
            tris += [(a_[i], a_[(i + 1) % len(a_)], b_[0]) for i in range(len(a_))]
        else:
            n, m = len(a_), len(b_)
            i = j = 0
            while i < n or j < m:       # walk round both rings, always stepping on the one that lags
                if j >= m or (i < n and (i + 1) / n <= (j + 1) / m):
                    tris.append((a_[i % n], a_[(i + 1) % n], b_[j % m])); i += 1
                else:
                    tris.append((a_[i % n], b_[(j + 1) % m], b_[j % m])); j += 1
    return pts, tris


def shard(root, tip, w, th, up, seed=0, waist=0.28, far=0.70, slim=0.55):
    """A splinter with two points: flat, four edges, cut twice."""
    root, tip = V(*root), V(*tip)
    rng = np.random.default_rng(seed)
    t = unit(tip - root)
    L = np.linalg.norm(tip - root)
    s = unit(np.cross(t, V(*up)))
    n = np.cross(s, t)
    ring = lambda f, k: [root + t * L * (f + rng.uniform(-0.05, 0.05)) + d * m * k * rng.uniform(0.85, 1.12) for d, m in ((s, w), (n, th), (-s, w), (-n, th))]
    pts, tris = stack([root, ring(waist, 1.0), ring(far, slim), tip])
    return facets(pts, tris, seed)


def build(pose):
    a = Animal(dict(ice="#121B2C", edge="#2F6678", frost="#5C7F8E"), glow="#6BFFD0")
    a.cast, a.hot, a.hotc = "#3FD9B4", 0.55, "#F1FFF8"
    hero = pose == "hero"
    rng = np.random.default_rng(31)

    def glass(frost=0.5, light=None, reach=0.9, line=0.030):
        """Dark and opaque, edges painted light, rime on a few faces. Close to the collar light the edges catch it."""
        def f(P):
            r = rim(P)
            out = P.full("ice")
            P.pick(out, (r < 0.10) & (P.tag > 1 - frost) & (P.n[:, 1] > -0.1), "frost")
            P.pick(out, (np.abs(P.u - 0.55 * P.v - 0.12) < 0.014) & (P.tag > 0.66), "edge")     # a crack inside the facet
            P.pick(out, r < line, "edge")
            if light is not None:
                d = np.linalg.norm(P.p - light, axis=1)
                P.pick(out, (r < line * 0.8) & (d < reach * (0.8 + 0.4 * P.tag)), "glow")
            return out
        return f

    # Body: a leaning cone of black ice, hollow, running out into a point.
    A = rot((1, 0, 0), 23 if hero else 19)       # the axis tips forward at the top
    foot = V(0, 0.42, -0.42)
    ax = lambda y, x=0.0, z=0.0: foot + A @ V(x, y, z)
    rings = [ax(0.0)]
    for y, r, m in ((0.50, 0.15, 5), (1.10, 0.29, 6), (1.70, 0.44, 7), (2.12, 0.56, 7), (2.40, 0.48, 7), (2.54, 0.24, 6)):
        t = np.linspace(0, 2 * np.pi, m, endpoint=False) + 0.3
        k = rng.uniform(0.86, 1.14, m)
        wide = 1.0 + 0.40 * smooth(1.3, 2.2, y)
        rings.append([ax(y + rng.uniform(-0.08, 0.08), math.cos(q) * r * kk * wide, math.sin(q) * r * kk * 0.9) for q, kk in zip(t, k)])
    rings.append(ax(2.62))
    pts, tris = stack(rings)
    Cn = ax(2.62)

    def split(P):
        out = glass(0.5)(P)
        q = (P.p - foot) @ A
        k = np.sin(np.pi * np.clip((q[:, 1] - 1.05) / 1.25, 0, 1))
        zig = 0.06 * np.sign(np.sin(q[:, 1] * 8.0)) * np.abs(np.sin(q[:, 1] * 8.0)) ** 0.4 + 0.02
        d = np.abs(q[:, 0] - zig)
        on = (q[:, 2] > 0) & (q[:, 1] > 1.05) & (q[:, 1] < 2.30)
        P.pick(out, on & (d < 0.060 * k + 0.012), "edge")
        return P.pick(out, on & (d < 0.034 * k), "glow")         # it is hollow: light shows through one split
    a.add(facets(pts, tris, 3), split, name="body", group="core0", gloss=1.0)
    a.lamp(ax(1.75, 0, 0.75), 0.70, 0.45)
    # Long slats of ice lie over the cone like a closed bud, each ends at its own height.
    slats = ((22, 2.36, 0.55, 0.22), (158, 2.40, 0.30, 0.22), (190, 2.44, 0.70, 0.24), (215, 2.38, 0.18, 0.20),
             (262, 2.30, 0.88, 0.20), (305, 2.36, 0.40, 0.22), (140, 1.50, 0.02, 0.15), (40, 1.40, -0.12, 0.14))
    for j, (deg, yt, yb, w) in enumerate(slats):
        q = math.radians(deg)
        o = V(math.cos(q), 0, math.sin(q))
        rt = np.interp(yt, [0.5, 1.1, 1.7, 2.12, 2.4], [0.15, 0.29, 0.44, 0.56, 0.48]) * (1 + 0.4 * abs(o[0]) * smooth(1.3, 2.2, yt))
        rb = np.interp(max(yb, 0.1), [0.0, 0.5, 1.1, 1.7], [0.02, 0.15, 0.29, 0.44])
        top = ax(yt, o[0] * (rt + 0.03), o[2] * (rt + 0.03))
        bot = ax(yb, o[0] * (rb + 0.07), o[2] * (rb + 0.07))
        a.add(shard(top, bot, w, 0.075, A @ o, seed=100 + j, waist=0.16, far=0.62, slim=0.72), glass(0.55), name="body", group=f"slat{j}", gloss=1.0)
    # Two hard shoulders the arms hang from.
    for s in (-1, 1):
        a.add(shard(ax(2.30, s * 0.30, 0.0), ax(2.70 + 0.06 * s, s * 1.16, -0.14), 0.21, 0.16, (0, 0.3, 1), seed=120 + s, waist=0.42, far=0.78, slim=0.5), glass(0.7), name="body", group=f"shoulder{s}", gloss=1.0)

    # Collar light: a jagged ring behind the head. The blades stand in it.
    tilt = rot((1, 0, 0), -14)                    # the fan leans back, the head stands free in front of it
    U, Rt, Fw = tilt @ V(0, 1, 0), V(1, 0, 0), tilt @ V(0, 0, 1)
    C = Cn + V(0, 0.20, -0.16)
    def hoop(u, v):
        q, w = u * 2 * np.pi, v * 2 * np.pi
        k = np.round(u * 9) / 9 * 2 * np.pi                    # nine straight pieces, not a smooth ring
        r = 0.42 + 0.075 * np.cos(w)
        return C + (Rt * np.cos(q)[:, None] + U * np.sin(q)[:, None]) * (r * (1 + 0.10 * np.cos(9 * q)))[:, None] + Fw * (0.075 * np.sin(w))[:, None]
    a.add(skin(hoop, 37, 5, closed=True).flat(), "glow", name="core", group="core", line=False)
    a.lamp(C + Fw * 0.5, 1.25, 0.85)
    a.lamp(C + U * 0.6 - Fw * 0.3, 1.1, 0.5)

    # Nine blades: five long, four short, none touches another. They open like a fan when it is curious.
    angs = np.array([-110, -82, -55, -29, -5, 22, 49, 78, 107]) * (1.07 if hero else 0.98)

    def ray(th, long_):
        f = abs(th) / 108
        t = math.radians(th)
        flat = U * math.cos(t) + Rt * math.sin(t)
        return flat, unit(flat + Fw * (0.85 * f ** 2 - (0.20 if long_ else -0.05)))
    for i, th in enumerate(angs):
        long_ = i % 2 == 0
        f = abs(th) / 108
        flat, d = ray(th, long_)
        L = (2.30 - 0.12 * f if long_ else 1.40 - 0.05 * f) * (1.0 + 0.05 * math.sin(i * 2.1)) * (1.04 if hero else 1.0) * (0.86 if i == 4 else 1.0)
        root = C + flat * 0.38
        w = 0.21 if long_ else 0.15
        if i == 6:      # the planned flaw: this long blade has lost its point
            s_ = unit(np.cross(d, Fw))
            n_ = np.cross(s_, d)
            ring = lambda fr, k, skew=0.0: [root + d * L * (fr + skew * m2) + dd * m * k for dd, m, m2 in ((s_, w, 1), (n_, 0.06, 0.3), (-s_, w, -1), (-n_, 0.06, -0.3))]
            pts, tris = stack([root, ring(0.24, 1.0), ring(0.64, 0.78, 0.10)])
            top = len(pts)
            tris += [(top - 4, top - 3, top - 2), (top - 4, top - 2, top - 1)]
            m = facets(pts, tris, 60)
        else:
            m = shard(root, root + d * L, w, 0.06, Fw, seed=40 + i, waist=0.24, far=0.66, slim=0.66)
        a.add(m, glass(0.35, C, 1.0, line=0.034), name=f"blade{i}", group=f"blade{i}", gloss=1.4)
        # light stands between the blades: a thin sliver of it in every gap
        if i < len(angs) - 1:
            flat2, d2 = ray((th + angs[i + 1]) / 2, False)
            r2 = C + flat2 * 0.40
            a.add(shard(r2 - d2 * 0.05, r2 + d2 * rng.uniform(0.40, 0.72), 0.05, 0.03, Fw, seed=80 + i, waist=0.3), "glow", name="light", group=f"li{i}", line=False)

    # Neck and head: narrow like a heron's, held forward and down, deep inside the collar.
    turn = rot((0, 1, 0), -40 if hero else 0) @ rot((0, 0, 1), 5 if hero else -3)
    Hc = Cn + V(-0.12 if hero else 0, 0.42, 0.62)
    a.add(shard(Cn - V(0, 0.22, 0.02), Cn + V(0, 0.34, 0.20), 0.10, 0.11, (0, 0, 1), seed=11, waist=0.35, far=0.75, slim=0.8), glass(0.3), name="neck", group="neck", gloss=1.0)
    a.add(shard(Cn + V(0, 0.22, 0.12), Hc + V(0, 0.02, -0.22), 0.09, 0.10, (0, 0, 1), seed=12, waist=0.3, far=0.75, slim=0.8), glass(0.3), name="neck", group="neck2", gloss=1.0)
    hT = turn @ rot((1, 0, 0), 48)
    K = 1.6
    hp = lambda x, y, z: Hc + hT @ (V(x, y, z) * K)
    rings = [hp(0, 0.08, -0.36),
             [hp(0.17, 0.02, -0.06), hp(0.0, 0.20, -0.10), hp(-0.17, 0.02, -0.06), hp(0, -0.15, -0.04)],
             [hp(0.125, 0.03, 0.22), hp(0.0, 0.14, 0.24), hp(-0.125, 0.03, 0.22), hp(0, -0.12, 0.20)],
             [hp(0.045, 0.0, 0.58), hp(0.0, 0.05, 0.60), hp(-0.045, 0.0, 0.58), hp(0, -0.045, 0.56)],
             hp(0, -0.03, 0.96)]
    pts, tris = stack(rings)
    def skull(P):                                  # paler than the body, so the head stands clear of the blades
        r = rim(P)
        out = P.full("edge")
        P.pick(out, (P.tag > 0.62) & (r > 0.05), "ice")
        return P.pick(out, r < 0.045, "frost")
    a.add(facets(pts, tris, 13), skull, name="head", group="head", gloss=1.2)
    for j, (dy, dz, L) in enumerate(((0.30, -0.66, 0.50), (0.08, -0.80, 0.36))):      # crest: two thin splinters
        a.add(shard(hp(0, 0.10 - 0.08 * j, -0.20), hp(0.03 * (-1) ** j, dy, dz), 0.04, 0.035, hT @ V(1, 0, 0), seed=15 + j), glass(0.2), name="head", group=f"crest{j}")
    for s in (-1, 1):   # two slits of light, never blinking
        p0, p1 = hp(s * 0.155, 0.070, -0.02), hp(s * 0.110, 0.100, 0.26)
        o = hT @ unit(V(s * 0.8, 0.6, 0.0))
        mid_ = lerp(p0, p1, 0.5) + o * 0.030
        a.add(loft([p0 + o * 0.010, mid_, p1 + o * 0.010], [0.005, 0.070, 0.005], [0.005, 0.034, 0.005], up=o, n=14, m=10), "glow", group=f"eye{s}", line=False)
    a.lamp(hp(0, 0.1, 0.2), 0.5, 0.30)

    # Arms: two joints, three long fingers, hanging almost still beside the body.
    for s in (-1, 1):
        sh = ax(2.54, s * 0.96, -0.10)
        if hero and s > 0:
            el, wr = sh + V(0.34, -0.96, -0.05), sh + V(0.50, -1.50, 0.72)
        else:
            el, wr = sh + V(s * 0.30, -1.10, -0.28), sh + V(s * (0.34 + 0.05 * s), -2.10 + 0.08 * s, 0.22)
        up = V(s, 0.2, 0.3)
        a.add(shard(sh - unit(el - sh) * 0.14, el + unit(el - sh) * 0.06, 0.085, 0.07, up, seed=20 + s, waist=0.2, far=0.8, slim=0.7), glass(0.5), name=f"arm{s}", group=f"ua{s}", gloss=1.0)
        a.add(shard(el - unit(wr - el) * 0.07, wr + unit(wr - el) * 0.05, 0.07, 0.06, up, seed=22 + s, waist=0.16, far=0.8, slim=0.6), glass(0.4), name=f"arm{s}", group=f"fa{s}", gloss=1.0)
        fd = unit(wr - el)
        side = unit(np.cross(fd, V(0, 0, 1)))
        for j, (o, L) in enumerate(((-0.30, 0.50), (0.02, 0.70), (0.32, 0.44))):
            d = unit(fd * 0.9 + side * o + V(0, -0.45, 0.10))
            a.add(shard(wr - d * 0.04, wr + d * L, 0.034, 0.030, up, seed=24 + j + s, waist=0.18, far=0.7, slim=0.7), glass(0.2), name=f"arm{s}", group=f"fg{s}{j}")

    # Loose splinters float around the lower point, each at its own height.
    chips = ((0.34, 0.52, -0.22, 0.46, 12), (-0.36, 0.30, -0.64, 0.36, -20), (0.12, 0.10, -0.16, 0.28, 30), (-0.22, 0.78, -0.06, 0.24, -8), (0.44, 0.16, -0.72, 0.20, 40), (-0.50, 0.70, -0.52, 0.18, 18))
    for j, (x, y, z, L, lean_) in enumerate(chips):
        c = V(x, y + (0.06 * math.sin(j * 1.7) if hero else 0), z)
        d = rot((0, 0, 1), lean_) @ V(0.05, 1, 0.12)
        a.add(shard(c - d * L * 0.5, c + d * L * 0.5, L * 0.24, L * 0.15, (0.4, 0, 1), seed=70 + j, waist=0.4, far=0.72), glass(0.5), name=f"chip{j}", group=f"chip{j}", gloss=1.0)
    y0 = min(q["mesh"].v[:, 1].min() for q in a.parts)
    for q in a.parts:
        q["mesh"].v[:, 1] -= y0
    a.lamps = [(p - V(0, y0, 0), r, w) for p, r, w in a.lamps]
    for _ in range(30 if hero else 0):
        t = rng.uniform(0, 6.28)
        r = rng.uniform(0.5, 2.0)
        a.motes.append((V(math.cos(t) * r, rng.uniform(0.1, 4.8), math.sin(t) * r * 0.7), rng.uniform(0.006, 0.018)))
    return a
