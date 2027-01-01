from ink import *
from cold import *

INFO = dict(
    name="Sealumi", rarity="selten", kind="Schwimmer, Robbe mit Leuchtreihen",
    air=("#b9cbd8", "#7f9db3", "#3d5a75"),
    labels=dict(fur="Fell", spot="Flecken, Tasthaare", fin="Flossen", glow="Leuchtreihen (Signal)"),
    profile=["Eine schwere Tiefenrobbe, die sich an Land auf zwei langen Vorderflossen aufrichtet.",
             "Von den Backen bis zur Flanke laufen auf jeder Seite zwei Reihen Leuchtorgane, und um die Schnauze stehen dicke Tasthaare in zwei breiten Fächern.",
             "Unter dem Eis spricht sie mit Licht, und wer sie streichelt, sieht an den Reihen, wo sie es mag."],
    mark="Zwei Lichtreihen je Seite laufen von den Backen über den Hals bis zur Flanke und antworten dir wie eine Lichterkette.",
    motion=[("Leuchtreihe, links und rechts", "Das Licht läuft Punkt für Punkt von hinten nach vorn zu den Backen, bei Scheu geht es aus."),
            ("Rumpf, Hinterkörper", "Robbt in Wellen, wirft sich auf die Seite und hebt beim Horchen die Schwanzflossen."),
            ("Vorderflosse", "Stützt die Brust, klatscht flach aufs Eis und rudert im Wasser weit aus.")],
    fit=(1, 2.4), sizes=[("Rumpf mit Hinterkörper", "body"), ("Kopf", (0.78, 0.70, 0.95)), ("Vorderflosse", "flip1"), ("Schwanzflosse", "tailfin1"), ("Tasthaar-Fächer", (0.75, 0.50, 0.40)), ("Leuchtpunkt, groß", (0.12, 0.12, 0.06))],
    catch=dict(cover="eisloch", text="Unter dem Eis wandert eine Lichterkette. Dann steht sie aufrecht im Loch, die Tasthaare gespreizt, und die Reihen leuchten bis zu den Backen.", yaw=28, pitch=8, size=1.08, sink=0.50, edge=0.42, hole=0.36),
    hero=dict(yaw=38, pitch=10), headroom=420, floor=225)


def build(pose):
    a = Animal(dict(fur="#364A64", spot="#93A6B6", fin="#1C2A3D"), glow="#62E8CB")
    a.hot = 0.5
    hero = pose == "hero"
    rng = np.random.default_rng(9)
    if hero:       # listening: chest high, head turned to you, tail flippers lifted
        sp = [V(0.18, 0.95, -1.95), V(0.10, 0.52, -1.45), V(0, 0.60, -0.55), V(0, 1.12, 0.35), V(0.04, 1.76, 0.76), V(0.16, 2.20, 0.86)]
        HEAD, fwd = V(0.30, 2.42, 0.98), unit(V(0.62, -0.02, 1))
    else:
        sp = [V(0, 0.30, -2.05), V(0, 0.42, -1.45), V(0, 0.62, -0.55), V(0, 1.10, 0.35), V(0, 1.68, 0.80), V(0, 2.04, 0.98)]
        HEAD, fwd = V(0, 2.20, 1.16), unit(V(0, -0.10, 1))
    rad = [0.13, 0.36, 0.66, 0.62, 0.40, 0.33]
    c = spline(sp, 60)
    tg, sd, tp = frames(c, (0, 0, -1))          # tp = the back of the animal
    if sd[30][0] < 0:
        sd = -sd
    rr = spline(rad, 60)[:, 0]
    at = lambda t: int(round(t * 59))
    side = unit(np.cross(V(0, 1, 0), fwd)); upv = np.cross(fwd, side)
    F = np.stack([side, upv, fwd], -1)

    b = Blob(0.16)
    b.chain(sp, rad)
    b.ell(c[at(0.40)] + V(0, -0.10, 0), (0.72, 0.48, 0.74), k=0.2)                    # heavy belly that spreads on the ice
    b.cone(sp[-1], 0.33, HEAD - fwd * 0.04, 0.33, k=0.08)
    b.ell(HEAD, (0.36, 0.33, 0.38), R=F, k=0.08)
    b.cone(HEAD + fwd * 0.22 - upv * 0.08, 0.22, HEAD + fwd * 0.46 - upv * 0.12, 0.16, k=0.07)
    for s in (-1, 1):
        b.ell(HEAD + F @ V(s * 0.14, -0.17, 0.50), (0.14, 0.11, 0.12), R=F, k=0.04)  # whisker pads
    nk = at(0.80)
    fold = lambda p: -0.022 * (np.exp(-(((p - c[nk]) @ tg[nk]) / 0.035) ** 2) + np.exp(-(((p - c[nk - 4]) @ tg[nk - 4]) / 0.035) ** 2) + 0.8 * np.exp(-(((p - c[nk + 4]) @ tg[nk + 4]) / 0.03) ** 2)) * (((p - c[nk]) @ tp[nk]) > -0.05) * (np.linalg.norm(p - c[nk], axis=-1) < 0.8)
    b.bump = fold
    b.ground()
    body = b.mesh(0.032)

    def near(p):
        i = np.argmin(np.linalg.norm(p[:, None, :] - c[None, ::2, :], axis=2), 1) * 2
        q = p - c[i]
        return i, (q * sd[i]).sum(1), (q * tp[i]).sum(1)

    def coat(P):
        out = P.full("fur")
        i, lat, hgt = near(P.p)
        h = (P.p - HEAD) @ F
        hd = np.linalg.norm(h, axis=1) < 0.75
        f1, _, k = cells(P.p, (2.6, 2.6, 2.6), 3)
        n = noise(P.p, (5, 5, 5)) - 0.5
        P.pick(out, (f1 < 0.13 + 0.17 * k) & (k > 0.35) & (hgt > 0.30 + 0.2 * n) & ~hd, "spot")          # pale rings of the deep-water coat, on the back only
        P.pick(out, (f1 < 0.05 + 0.08 * k) & (k > 0.35) & (hgt > 0.30 + 0.2 * n) & ~hd, "fur")
        P.pick(out, i < at(0.10), "fin")
        P.pick(out, (h[:, 2] > 0.36 + 0.04 * n) & (h[:, 1] < 0.02) & hd, "spot")                         # pale muzzle pads
        for s in (-1, 1):
            P.pick(out, (((h[:, 0] - s * 0.05) / 0.020) ** 2 + ((h[:, 1] + 0.055 - 0.5 * s * (h[:, 0] - s * 0.05)) / 0.036) ** 2 < 1) & (h[:, 2] > 0.5), "ink")
        # an old scar across the left shoulder
        q = P.p - c[at(0.62)]
        P.pick(out, (np.abs(q @ unit(V(0.2, 0.75, 0.6)) - 0.05) < 0.013) & (np.abs(q @ unit(V(0, -0.6, 0.75))) < 0.26) & (q[:, 0] < -0.35), "spot")
        return out
    a.add(body, coat, name="body", rough=0.05, grain=(5, 5, 5), gloss=0.55)
    a.add(ball(HEAD + fwd * 0.615 - upv * 0.10, (0.075, 0.055, 0.05), R=F, n=12), "ink", gloss=2, group="nose")

    def surf(o, d, far=1.6):
        """Where a ray from inside first leaves the body."""
        lo_, hi_ = 0.0, far
        for _ in range(22):
            m = (lo_ + hi_) / 2
            if b.d((o + d * m)[None])[0] < 0:
                lo_ = m
            else:
                hi_ = m
        return o + d * lo_

    # Eyes: big, dark, for the deep. Only a narrow light edge.
    for s in (-1, 1):
        ce = HEAD + F @ V(s * 0.235, 0.075, 0.22)
        Re = look(F @ V(s * 0.72, 0.12, 0.68), up=upv)
        a.add(ball(ce, 0.105, Re), eye_bead, gloss=1.6, group=f"eye{s}")
        a.add(lid(ce, 0.105, Re, tilt=-30, open_=0.80, thick=1.10), "fur", group=f"lid{s}")
        # Whisker fan: thick, stiff, spread wide and down. One is snapped.
        for j in range(8):
            ang = -0.55 + 0.27 * j
            p = HEAD + F @ V(s * (0.16 + 0.012 * j), -0.15 - 0.012 * j, 0.55 - 0.018 * j)
            d = F @ V(s * math.cos(ang), -math.sin(ang), 0.30 - 0.05 * j)
            L = (0.50 + 0.22 * math.sin(j / 7 * np.pi)) * (0.45 if (s < 0 and j == 2) else 1)
            a.add(tongue(p, d, F @ V(0, 0, 1), L, 0.026, thick=0.75, bend=(0, -0.16, 0), n=8), "spot", group=f"wh{s}", line=j % 2 == 0)

    # Light rows: two a side, from the cheek along the neck to the flank. Sunk a little into the skin.
    for s in (-1, 1):
        for row, (a0, cnt, t0, t1) in enumerate(((0.52, 9, 0.44, 0.93), (0.02, 8, 0.50, 0.91))):
            for j in range(cnt):
                t = lerp(t0, t1, j / (cnt - 1))
                i = at(t)
                ang = a0 + 0.04 * math.sin(j * 1.3)
                d = unit(sd[i] * s * math.cos(ang) + tp[i] * math.sin(ang))
                p = surf(c[i], d)
                r = 0.050 + 0.040 * (j / (cnt - 1)) ** 1.5
                a.add(ball(p - d * r * 0.55, r, n=12), "glow", group=f"dot{s}{row}{j}", line=False)
        # the rows end in one big cheek light
        d = unit(F @ V(s * 1.0, -0.22, 0.12))
        p = surf(HEAD, d)
        a.add(ball(p - d * 0.06, (0.105, 0.105, 0.105), n=14), "glow", group=f"cheek{s}", line=False)
        a.lamp(p + d * 0.25, 0.55, 0.30)
        a.lamp(surf(c[at(0.66)], unit(sd[at(0.66)] * s + tp[at(0.66)] * 0.2)) + sd[at(0.66)] * s * 0.25, 0.6, 0.26)

    # Front flippers: long props, elbow out, clear of the chest.
    for s in (-1, 1):
        i = at(0.60)
        sh = c[i] + sd[i] * s * 0.48 + V(0, -0.02, 0.10)
        lift = hero and s < 0
        el = sh + V(s * 0.46, -0.40, 0.10)
        wr = V(sh[0] + s * 0.50, 0.17, sh[2] + 0.42) if not lift else sh + V(s * 0.62, -0.42, 0.50)
        tip = wr + (V(s * 0.50, -0.12, 0.62) if not lift else V(s * 0.40, 0.16, 0.62))

        def flipper(P):
            x = np.cos(2 * np.pi * P.u)
            out = P.full("fin")
            P.pick(out, (np.abs((x * 2.3 + 0.5) % 1 - 0.5) < 0.055) & (P.v > 0.52) & (P.v < 0.95), "fur")      # five long finger bones
            P.pick(out, P.v < 0.20, "fur")
            return out
        a.add(loft([sh, el, wr, lerp(wr, tip, 0.55) + V(0, 0.015, 0), tip], [0.22, 0.17, 0.18, 0.28, 0.09], [0.19, 0.12, 0.08, 0.05, 0.025], up=(s * 0.4, 0.35, 1) if not lift else (0, 1, 0), n=34, m=18), flipper, name=f"flip{s}", group=f"flip{s}", gloss=0.6, rough=0.04)

    # Tail flippers: two fans.
    e, d0 = c[1], -tg[1]
    for s in (-1, 1):
        d = unit(d0 + sd[1] * s * 0.50 + (V(0, 0.25, 0) if hero else V(0, 0, 0)))
        base = e + sd[1] * s * 0.08
        pts = [base, base + d * 0.34, base + d * 0.66 + sd[1] * s * 0.08]
        m = loft(pts, [0.12, 0.26, 0.10], [0.09, 0.05, 0.02], up=tp[1], n=20, m=16)
        if not hero:
            m.v[:, 1] = np.maximum(m.v[:, 1], 0.03)
        a.add(m, lambda P: P.pick(P.full("fin"), (np.abs((np.cos(2 * np.pi * P.u) * 2.0 + 0.5) % 1 - 0.5) < 0.06) & (P.v > 0.35) & (P.v < 0.92), "fur"), name=f"tailfin{s}", group=f"tf{s}", gloss=0.6)
    return a
