from starsea_kit import *

INFO = dict(
    name="Wispern", rarity="selten", kind="Schweber, Seefeder mit Laterne", dark=True,
    air=("#5a4676", "#221f44", "#080914"),
    labels=dict(shaft="Schaft, Stiel", rib="Rippen", tip="Spitzen, Haut", glow="Laterne (Signal)"),
    profile=["Eine Verwandte der Seefedern, die aufrecht und vorgebeugt durch das Dunkel schwebt, unten ein eingerolltes Greifende.",
             "An beiden Seiten des Schafts sitzen zehn geschwungene Rippenkämme mit kleinen Filterarmen, die sich langsam wellen.",
             "Es hält seine Laterne immer dorthin, wo es dunkel ist, und wartet, wenn jemand langsamer ist."],
    mark="Vor sich trägt es an einem gebogenen Stiel eine Laterne: ein Licht in einer Kokonhaut mit Schlitzen, das Streifen auf die eigenen Rippen wirft.",
    motion=[("Laternenstiel", "Schwenkt die Laterne ins Dunkle, neben dich und nie vor deine Augen."),
            ("Zehn Rippenkämme", "Wellen sich von unten nach oben. Bei Scheu legen sie sich um die Laterne, das Licht wird klein."),
            ("Schaft und Greifende", "Der Schaft wiegt sich, das Greifende rollt sich ein und hält sich zum Ruhen fest.")],
    fit=(1, 3.0), sizes=[("Schaft mit Greifende", "shaft"), ("Laternenstiel", "stalk"), ("Laternenhaut", "cocoon"), ("Licht", "light"), ("Rippe, oben", "rib14"), ("Rippe, unten", "rib10"), ("Augenpunkte", (0.22, 0.14, 0.08))],
    catch=dict(cover="tiefe", text="Im Schwarzen hängt ein warmes Licht, wo keines sein kann. Es kommt näher, und dahinter wellen sich blasse Kämme.", yaw=32, pitch=4, size=1.0, sink=0.38, edge=0.40, gap=0.5, seed=4),
    hero=dict(yaw=40, pitch=4, eye=10))

SLITS = 8


def build(pose):
    a = Animal(dict(shaft="#2E4A62", rib="#5B89A0", tip="#B5CBD2"), glow="#FFC369")
    a.hot, a.hotc = 0.55, "#FFF3D2"
    hero = pose == "hero"
    rng = np.random.default_rng(5)
    sw = 1.0 if hero else 0.0

    # Shaft: rolled gripping end below, then rising and stooping forward.
    sp = [V(0.02, 0.44, 0.10), V(0, 0.38, 0.27), V(0, 0.16, 0.30), V(0, 0.02, 0.10), V(0, 0.14, -0.14), V(0.03 * sw, 0.55, -0.30), V(0.08 * sw, 1.10, -0.34),
          V(0.06 * sw, 1.65, -0.26), V(-0.02 * sw, 2.10, -0.05), V(-0.06 * sw, 2.36, 0.26), V(-0.06 * sw, 2.42, 0.50)]
    rad = [0.028, 0.045, 0.062, 0.080, 0.100, 0.125, 0.140, 0.135, 0.120, 0.105, 0.085]
    seg = rings(26, depth=0.16, sharp=0.8)
    a.add(loft(sp, rad, n=150, m=20, mod=seg), lambda P: P.pick(P.pick(P.full("shaft"), ((P.v * 26) % 1 > 0.88) & (P.v > 0.30), "rib"), (np.abs(np.cos(2 * np.pi * P.u)) > 0.93) & (P.v < 0.34) & ((P.v * 26) % 1 < 0.5), "tip"),
          name="shaft", group="shaft", rough=0.08, gloss=0.4)
    # Small hooks on the inside of the gripping end.
    for t in (0.03, 0.075, 0.12, 0.165, 0.21):
        p, d = along(sp, t)
        inn = unit(np.cross(d, V(1, 0, 0)))
        inn = inn if inn @ (V(0, 0.25, 0.10) - p) > 0 else -inn
        a.add(loft([p, p + inn * 0.07 + d * 0.01, p + inn * 0.10 - d * 0.035], [0.022, 0.018, 0.003], n=6, m=6), "tip", group="hook", line=False)

    # Lantern stalk: up and over from the stooped top, the lantern hangs clear above the ribs.
    top, _ = along(sp, 1.0)
    L0 = V(0.42 * sw, 2.92 + 0.04 * sw, 1.02 - 0.10 * sw)                 # centre of the lantern
    st = [top - V(0, 0.02, 0.06), top + V(0.02 * sw, 0.30, 0.12), top + V(0.10 * sw, 0.72, 0.22), L0 + V(-0.10 * sw, 0.44, -0.20), L0 + V(0, 0.27, 0)]
    a.add(loft(st, [0.075, 0.055, 0.040, 0.032, 0.030], n=50, m=12, mod=rings(14, depth=0.12)), lambda P: P.pick(P.full("shaft"), (P.v * 14) % 1 > 0.85, "rib"), name="stalk", group="stalk", gloss=0.4)

    # Lantern: the light organ, and around it a cocoon skin of eight twisted staves with open slits between.
    a.add(ball(L0, (0.165, 0.235, 0.165)), "glow", name="light", group="light", line=False)
    rx, ry = 0.235, 0.325
    for i in range(SLITS):
        def stave(u, v, i=i):
            b = 0.04 + 0.92 * v
            az = 2 * np.pi * (i + (u - 0.5) * (0.60 + 0.30 * np.abs(2 * v - 1) ** 2)) / SLITS + 0.9 * (v - 0.5)
            r = np.sin(np.pi * b) ** 0.8 * (1 + 0.05 * np.sin(np.pi * u))
            return L0 + np.stack([np.sin(az) * r * rx, np.cos(np.pi * b) * ry, np.cos(az) * r * rx], -1)
        a.add(skin(stave, 8, 40), lambda P: P.pick(P.pick(P.full("tip"), P.back, "rib"), (np.abs(P.u - 0.5) > 0.40) & ~P.back, "rib"), group=f"co{i}", name="cocoon", line=True)
    for y, r in ((ry * 0.985, 0.060), (-ry * 0.985, 0.050)):
        a.add(ball(L0 + V(0, y, 0), (r, r * 0.6, r)), "shaft", name="cocoon", group="cap")
    a.add(loft([L0 - V(0, ry, 0), L0 - V(0.01, ry + 0.08, 0), L0 - V(0.03, ry + 0.15, -0.01)], [0.022, 0.014, 0.003], n=6, m=6), "shaft", name="cocoon", group="cap")
    a.lamp(L0, 2.3, 1.0)
    a.lamp(L0 + V(0, 0, 0.1), 0.6, 0.5)

    def striped(P, base):
        """Light from the slits falls in stripes on whatever is near the lantern."""
        d = P.rest - L0
        r = np.linalg.norm(d, axis=1)
        az = np.arctan2(d[:, 0], d[:, 2]) - 0.9 * (np.clip(d[:, 1] / ry, -1, 1) * 0.5)
        return (np.abs((az * SLITS / (2 * np.pi)) % 1 - 0.5) < 0.11) & (r < 1.7) & (r > 0.3)

    # Four eye points under the base of the stalk.
    e0, ed = along(sp, 0.93)
    for s in (-1, 1):
        for j in (0, 1):
            p, d = along(sp, 0.905 + 0.045 * j)
            fw = unit(np.cross(V(1, 0, 0), d))
            fw = fw if fw[1] < 0 or fw[2] > 0 else -fw
            c = p + fw * 0.105 * (1 - 0.1 * j) + V(s * (0.055 - 0.012 * j), 0, 0)
            a.add(ball(c, 0.030 - 0.005 * j, look(unit(fw + V(s * 0.4, 0, 0)))), eye_bead, gloss=2.0, group=f"eye{s}{j}")
            a.add(skin(lambda u, v, c=c, r=0.040 - 0.005 * j, fw=fw: c - fw * 0.012 + (look(fw) @ np.stack([np.cos(2 * np.pi * u) * r * (1 + 0.25 * v), np.sin(2 * np.pi * u) * r * (1 + 0.25 * v), -0.02 * v], 0)).T, 16, 3), "rib", group=f"eyr{s}{j}", line=False)

    # Ten rib combs: curved blades, smaller below, each with a row of filter arms tipped pale.
    for s in (-1, 1):
        for i in range(5):
            t = 0.36 + 0.118 * i
            p, d = along(sp, t)
            L = (0.50, 0.70, 0.88, 0.84, 0.56)[i]
            wave = 0.30 * math.sin(i * 1.25 + (0.4 if s > 0 else 2.2)) * sw
            out = unit(V(s * 0.86, 0.30 - 0.07 * i + 0.5 * wave, -0.42 + 0.10 * i + 0.25 * wave))
            upv = unit(d + V(0, 0.2, 0))
            pts = [p + out * 0.05, p + out * L * 0.40 + upv * L * 0.06, p + out * L * 0.78 + upv * L * 0.26 - V(0, 0, 0.05 * L), p + out * L * 0.96 + upv * L * 0.60 - V(0, 0, 0.12 * L), p + out * L * 0.90 + upv * L * 0.88 - V(0, 0, 0.16 * L)]
            wid = [0.060, 0.085, 0.070, 0.045, 0.012]
            nrm = unit(np.cross(out, upv)) * s

            def rib(P, i=i):
                out_ = P.full("rib")
                P.pick(out_, np.abs(np.sin(2 * np.pi * P.u)) < 0.22, "shaft")          # keel line
                P.pick(out_, P.v > 0.90, "tip")
                return P.pick(out_, striped(P, "rib") & (P.v > 0.1), "tip")
            m = loft(pts, wid, [w * 0.42 for w in wid], up=upv, n=40, m=14, mod=lambda v, u: 1 + 0.10 * np.cos(v * 70))
            m.rest = m.v.copy()
            a.add(m, rib, name=f"rib{s}{i}", group=f"rib{s}{i}", rough=0.05, gloss=0.3)
            cc = spline(pts, 40)
            nt = int(11 + 13 * L)
            for j in range(nt):
                q = 0.10 + 0.86 * j / (nt - 1)
                k = int(q * 39)
                td = unit(cc[min(k + 1, 39)] - cc[k - 1])
                g = unit(np.cross(td, nrm)) * s
                g = g if g[1] > 0 else -g
                g = unit(g + td * 0.35 + nrm * 0.25 * math.sin(j * 1.7 + i) * (0.3 + sw))
                ln = L * 0.26 * math.sin(np.pi * (0.12 + 0.80 * q)) ** 0.7 * (1 + 0.15 * math.sin(j * 2.3))
                b0 = cc[k] + g * 0.03
                arm = loft([b0, b0 + g * ln * 0.55 + td * ln * 0.05, b0 + g * ln + td * ln * 0.22], [0.013, 0.011, 0.016], [0.009, 0.008, 0.011], up=nrm, n=8, m=6)
                arm.rest = arm.v.copy()
                a.add(arm, lambda P: P.pick(P.pick(P.full("rib"), P.v > 0.62, "tip"), striped(P, "rib") & (P.v < 0.62), "tip"), name=f"rib{s}{i}", group=f"rib{s}{i}", line=False)

    if hero:
        turn(a, rot((0, 0, 1), 5) @ rot((1, 0, 0), 4))
        dust(a, rng, 22, (-1.2, 0.2, -0.6), (1.4, 3.0, 1.8))
    return settle(a)
