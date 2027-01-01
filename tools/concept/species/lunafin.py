from ink import *
from cold import *

INFO = dict(
    name="Lunafin", rarity="episch", kind="Schwimmer, Sichelfisch, nur nachts", dark=True, float=0.7,
    air=("#41598a", "#1d2a4f", "#0a0f20"), night=0.10,
    labels=dict(back="Rücken", side="Flanken", fin="Flossen", eye="Augenring", glow="Flossensaum (Signal)"),
    profile=["Ein schmaler Tiefenfisch mit silbernen Flanken, dessen Rückenflosse und Schwanz zu einer einzigen großen Sichel verwachsen sind.",
             "Zwei fadenlange Brustflossen tasten weit voraus, von vorn ist er kaum breiter als ein Strich.",
             "Nachts hebt er sich langsam aus dem Eisloch, zieht in der kalten Luft eine Schleife und hält auf dem Weg nach oben kurz an, um dich anzusehen."],
    mark="Die Schwanzflosse steht als leuchtende Mondsichel um den ganzen Körper, doppelt so hoch wie der Fisch selbst.",
    motion=[("Sichel am Schwanzstiel", "Schwingt langsam als Ganzes, die beiden Spitzen kommen zuletzt an."),
            ("Körper", "Nur eine flache Welle, der Kopf bleibt fast still."),
            ("Zwei Fadenflossen", "Tasten einzeln voraus, legen sich bei Scheu an den Bauch.")],
    fit=(1, 2.7), sizes=[("Körper", "body"), ("Sichel", "moon"), ("Fadenflosse", "thread1"), ("Brustflosse", "pec1"), ("Auge", "eye1")],
    catch=dict(cover="eisloch", text="Aus dem schwarzen Wasser steigt eine helle Sichel. Dann dreht sie sich, und davor schwimmt ein Fisch.", yaw=62, pitch=4, size=1.05, sink=0.30, edge=0.44),
    hero=dict(yaw=50, pitch=8, eye=11), headroom=400, floor=230)


def build(pose):
    a = Animal(dict(back="#1D2C54", side="#B4C6DC", fin="#4C648F", eye="#8FA9BF"), glow="#FFF0BA")
    a.hot, a.cast = 0.55, "#E8D08A"
    hero = pose == "hero"
    w = 1.0 if hero else 0.0
    rng = np.random.default_rng(3)
    bend = lambda z: w * 0.34 * np.clip((-z - 0.1) / 1.9, 0, 2) ** 1.6          # the tail swings to one side
    cy = lambda z: 1.36 + 0.05 * np.sin(z * 1.2)

    # Narrow, deep body.
    zs = np.array([2.18, 2.06, 1.82, 1.45, 0.95, 0.35, -0.30, -0.90, -1.35, -1.62])
    hw = [0.030, 0.075, 0.125, 0.165, 0.185, 0.175, 0.140, 0.095, 0.060, 0.048]
    hh = [0.045, 0.115, 0.215, 0.315, 0.370, 0.350, 0.265, 0.165, 0.105, 0.115]
    pts = [V(bend(z), cy(z), z) for z in zs]
    body = loft(pts, hw, hh, up=(0, 1, 0), n=180, m=64)

    def scales(P):
        t, v = P.u * 2 * np.pi, P.v
        s = np.sin(t)                   # 1 = back, -1 = belly
        z = P.p[:, 2]
        n = noise(P.p, (4, 4, 2.4), 2) - 0.5
        out = P.full("side")
        P.pick(out, s > 0.42 + 0.35 * n, "back")
        P.pick(out, (s > 0.10 + 0.5 * n) & (s <= 0.42 + 0.35 * n), "fin")
        # Rows of crescent scales, only on the flanks.
        r = (P.u * 26) % 1 - 0.5
        q = (v * 52 + 0.5 * (np.floor(P.u * 26) % 2)) % 1
        sc = np.abs(np.hypot(r * 1.5, q - 0.15) - 0.62) < 0.10
        P.pick(out, sc & (z < 1.18) & (z > -1.25) & (s < 0.30) & (s > -0.75), "fin")
        gill = np.abs(np.hypot(z - 1.62, (P.p[:, 1] - cy(z)) * 0.85) - 0.44) < 0.014
        P.pick(out, gill & (z < 1.45) & (s < 0.75), "back")
        line = np.abs(P.p[:, 1] - cy(z) - 0.06 - 0.06 * np.cos(z * 1.4)) < 0.016
        P.pick(out, line & (z < 1.15) & ((v * 44) % 1 < 0.55), "glow")
        mouth = np.abs(P.p[:, 1] - cy(2.0) + 0.02 - 0.28 * (z - 2.14)) < 0.011
        return P.pick(out, mouth & (z > 1.94), "ink")
    a.add(body, scales, name="body", gloss=1.8, rough=0.04)
    for s in (-1, 1):
        c = V(s * 0.108, cy(1.78) + 0.055, 1.78)
        a.add(ball(c, 0.105, look((s, 0.06, 0.34)), n=30), eye_ring("eye", 0.60, 0.24), name=f"eye{s}", gloss=1.5)

    # The crescent: back fin and tail grown into one half moon.
    M = V(0, 1.36, -0.72)
    R = 1.345
    def sickle(phi):
        """Outer and inner radius at an angle (0 = straight back, + = up)."""
        t = np.abs(phi) / math.radians(128)
        wd = 0.86 * np.cos(np.clip(t, 0, 1) * np.pi / 2) ** 0.85 * (1 - 0.10 * (phi < 0))
        return R * (1 + 0.03 * t), R * (1 + 0.03 * t) - wd
    def moon(u, v):
        phi = math.radians(128) * (u * 2 - 1)
        ro, ri = sickle(phi)
        r = lerp(ri, ro, v) + 0.020 * np.sin(u * 110) * v ** 2
        notch = np.exp(-((phi - 1.02) / 0.05) ** 2) * 0.16 * v             # one old bite in the upper edge
        r = r - notch
        z = M[2] - np.cos(phi) * r * 1.02
        y = M[1] + np.sin(phi) * r
        x = bend(np.minimum(z, 0.4)) + 0.045 * np.sin(phi * 7) * v + 0.22 * w * np.sin(phi) * (np.abs(phi) / 2.2) ** 1.5
        return np.stack([x, y, z], -1)

    def finpaint(P):
        phi = P.u * 2 - 1
        out = P.full("fin")
        ray = np.abs((P.u * 46 + 0.25 * np.sin(P.v * 4)) % 1 - 0.5) < 0.13 * (1.25 - P.v)
        P.pick(out, P.v < 0.34 + 0.08 * np.sin(P.u * 46 * 6.283), "back")
        P.pick(out, ray & (P.v < 0.80), "back")
        P.pick(out, ray & (P.v > 0.34) & (P.v < 0.80), "side")
        P.pick(out, (P.v > 0.80 + 0.03 * np.sin(P.u * 46 * 6.283)), "side")
        f1, _, k = cells(np.stack([P.u * 30, P.v * 3.2, 0 * P.u], -1), 1.0, 4)
        P.pick(out, (f1 < 0.16) & (k > 0.66) & (P.v > 0.25) & (P.v < 0.8), "glow")
        return P.pick(out, (P.v > 0.895) | (np.abs(phi) > 0.965), "glow")
    a.add(skin(moon, 300, 30), finpaint, name="moon", gloss=1.0)
    # Strong front edge where the fin leaves the tail stalk.
    for sg in (-1, 1):
        ph = np.linspace(0.02, 0.86, 9) * sg
        e = moon((ph / math.radians(128) * math.radians(128) + 1) / 2, np.zeros(9))
        a.add(loft([pts[-1]] + list(e), [0.070, 0.060, 0.045, 0.014], n=50, m=10), "back", group=f"edge{sg}", gloss=1)

    # Small fins: two paddles and two long feelers.
    for s in (-1, 1):
        r0 = V(s * 0.155, cy(1.2) - 0.10, 1.20)
        d = unit(V(s * (0.55 + 0.25 * w), -0.40, -0.75))
        e = unit(np.cross(d, V(s * 1.0, 0.5, 0)))

        def paddle(u, v, r0=r0, d=d, e=e):
            x = u * 2 - 1
            return r0 + d * (v * 0.50)[:, None] + e * (x * 0.16 * np.sin(np.pi * np.clip(0.12 + 0.80 * v, 0, 1)) ** 0.8)[:, None] + V(0, -0.04, 0) * (v ** 2)[:, None]
        a.add(skin(paddle, 26, 22), lambda P: P.pick(P.pick(P.full("fin"), np.abs((P.u * 7) % 1 - 0.5) < 0.10, "back"), P.v > 0.93, "glow"), name=f"pec{s}", group=f"pec{s}")
        q = [V(s * 0.13, cy(1.5) - 0.20, 1.50), V(s * 0.34, 0.90, 1.95), V(s * 0.46, 1.02 + 0.10 * w * s, 2.45), V(s * (0.40 + 0.06 * w), 1.36 + 0.16 * w * s, 2.80)]
        a.add(loft(q, [0.036, 0.028, 0.024, 0.018], n=50, m=10), lambda P: P.pick(P.full("fin"), (P.v * 11 % 1) < 0.25, "side"), name=f"thread{s}", group=f"thread{s}")
        a.add(ball(q[-1], 0.042, n=14), "glow", group=f"thread{s}")
    # Low back crest.
    def crest(u, v):
        z = lerp(1.35, -0.75, u)
        top = np.interp(z, zs[::-1], hh[::-1])
        return np.stack([bend(np.minimum(z, 0.4)) + 0 * z, cy(z) + top * 0.94 + v * 0.17 * np.sin(np.pi * u) ** 0.7 * (1 + 0.16 * np.sin(u * 70)), z - 0.16 * v], -1)
    a.add(skin(crest, 120, 8), lambda P: P.pick(P.pick(P.full("fin"), np.abs((P.u * 24) % 1 - 0.5) < 0.12, "back"), P.v > 0.86, "side"), group="crest")
    a.lamp(V(bend(-1.9), 2.1, -1.6) + V(0.4, 0, 0), 0.9, 0.22)
    for _ in range(20 if hero else 0):
        ph = rng.uniform(-2.0, 2.0)
        r = R + rng.uniform(-0.1, 0.5)
        a.motes.append((V(bend(-1.5) + rng.normal() * 0.25, M[1] + math.sin(ph) * r, M[2] - math.cos(ph) * r), rng.uniform(0.008, 0.018)))
    return a
