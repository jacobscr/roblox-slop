from ink import *
from cold import *

INFO = dict(
    name="Polaroo", rarity="legendär", kind="Läufer, schwerer Eisgänger", dark=True,
    air=("#6f93ad", "#2f4660", "#10182a"), night=0.12,
    labels=dict(fur="Fell", shade="Fellschatten", face="Gesicht, Tatzen", antler="Geweih (Signal)", ice="Eis, Reif", glow="Geweihspitzen, Atem"),
    profile=["Ein schwerer Eisgänger zwischen Bär und Moschusochse, mit hohen Schultern und einem Kopf, der tief davor hängt.",
             "Sein Fell hängt in dicken Platten bis zu den Knien, am Kinn wächst ein Bart aus Eiszapfen, das Geweih friert jeden Winter aus seinem Atem neu.",
             "Er geht langsam, der Schnee sackt unter ihm, und dann schiebt er dir mit der Schnauze vorsichtig eine Schneekugel zu."],
    mark="Ein breites, schiefes Geweih aus blauem Eis, gewachsen aus gefrorenem Atem. Links ist eine Stange abgebrochen.",
    motion=[("Kopf am tiefen Hals", "Senkt das Geweih zur Seite und schiebt die Schneekugel an, bei Scheu dreht er dir den Rücken zu."),
            ("Fellplatten", "Schwingen bei jedem Schritt einzeln nach, das macht das Gewicht."),
            ("Vier Beine mit breiten Tatzen", "Schwerer Schritt, jede Tatze wird erst aufgesetzt, dann belastet.")],
    fit=(1, 3.6), sizes=[("Rumpf ohne Fell", "trunk"), ("Kopf", "head"), ("Geweih, ganz", "antler"), ("Bart", "beard"), ("Fellplatte, Flanke", "plate"), ("Vorderbein", "fl1"), ("Hinterbein", "hl1")],
    catch=dict(cover="schnee", text="Über den jungen Fichten steht ein blaues Geweih. Dann hebt sich darunter ein breiter Kopf, und der Schnee sackt.", pose="rest", yaw=24, pitch=3, size=0.92, sink=0.30, edge=0.40, gap=0.45),
    hero=dict(yaw=33, pitch=2, eye=16), headroom=300, floor=210)


def build(pose):
    a = Animal(dict(fur="#C9D5DE", shade="#768DA4", face="#3B4757", antler="#1F9BD1", ice="#BFE6F4"), glow="#8FE9FF")
    a.cast, a.hot, a.hotc = "#5CC6F0", 0.55, "#F2FDFF"
    hero = pose == "hero"
    rng = np.random.default_rng(12)

    # Trunk: a wall of shoulders, the back falls away to lower hips.
    b = Blob(0.32)
    b.ell((0, 2.12, 0.55), (1.08, 0.92, 1.00))
    b.ell((0, 2.62, 0.42), (0.74, 0.50, 0.70))
    b.cone((0, 1.98, 0.2), 0.95, (0, 1.78, -1.35), 0.86)
    b.ell((0, 1.72, -1.45), (0.92, 0.80, 0.74))
    b.cone((0, 2.05, 1.05), 0.66, (0, 1.80, 1.62), 0.50)
    trunk = b.mesh(0.05)

    def hide(P):
        out = P.full("fur")
        return P.pick(out, P.p[:, 1] < 1.85, "shade")
    a.add(trunk, hide, group="trunk", rough=0.16, grain=(5, 2, 5))

    # Legs: thick columns, broad dark paws, a clear gap between each pair.
    legs = {}
    for s in (-1, 1):
        for nm, z, x, top, r in (("fl", 0.82, 0.86, 1.75, 0.36), ("hl", -1.50, 0.80, 1.55, 0.38)):
            dz = 0.0
            if hero:
                dz = {("fl", 1): 0.42, ("fl", -1): -0.18, ("hl", 1): -0.22, ("hl", -1): 0.25}[(nm, s)]
            knee = V(s * (x + 0.06), 0.88, z + dz * 0.6 + (0.10 if nm == "fl" else -0.12))
            foot = V(s * (x + 0.04), 0.22, z + dz + 0.06)
            L = Blob(0.16).cone((s * x, top, z), r + 0.08, knee, r * 0.86).cone(knee, r * 0.86, foot + V(0, 0.16, -0.06), r * 0.74)
            L.ell(foot + V(0, 0, 0.12), (0.44, 0.24, 0.52), k=0.10)
            for j in range(4):      # four blunt toes
                L.ell(foot + V((j - 1.5) * 0.20, -0.06, 0.58 - 0.07 * abs(j - 1.5)), (0.115, 0.13, 0.15), k=0.035)
            L.ground()
            m = L.mesh(0.04)
            legs[(nm, s)] = (m, foot)

            def paw(P, foot=foot):
                out = P.full("shade")
                n = noise(P.p, (7, 2, 7), 5) - 0.5
                P.pick(out, P.p[:, 1] < 0.40 + 0.16 * n, "face")
                return P.pick(out, (P.p[:, 1] < 0.30) & (P.p[:, 2] > foot[2] + 0.55) & (np.abs(((P.p[:, 0] - foot[0]) / 0.20) % 1 - 0.5) > 0.42), "ink")
            a.add(m, paw, group=f"{nm}{s}", rough=0.14, grain=(6, 3, 6))
            for j in range(4):      # claws of pale ice horn
                c = foot + V((j - 1.5) * 0.20, 0.10, 0.70 - 0.07 * abs(j - 1.5))
                a.add(loft([c + V(0, 0.02, -0.05), c + V(0, 0.0, 0.10), c + V(0, -0.09, 0.19)], [0.055, 0.045, 0.008], n=7, m=8), "ice", gloss=0.8, group=f"cl{nm}{s}{j}")

    # Head: hangs low in front of the chest. Broad skull, long heavy muzzle, deep brow.
    if hero:
        H = V(0.55, 1.42, 2.16)
        T = rot((0, 1, 0), 26) @ rot((0, 0, 1), -13) @ rot((1, 0, 0), 17)
    else:
        H = V(0.0, 1.62, 2.12)
        T = rot((0, 0, 1), -3) @ rot((1, 0, 0), 20)
    h = lambda x, y, z: H + T @ V(x, y, z)
    nk = Blob(0.25).cone((0, 2.00, 1.25), 0.68, H + T @ V(0, 0.08, -0.35), 0.56)
    neck = nk.mesh(0.05)
    a.add(neck, "fur", group="neck", rough=0.16, grain=(5, 2, 5))
    k = Blob(0.10)
    k.ell(h(0, 0.08, -0.05), (0.58, 0.50, 0.56), R=T)
    k.cone(h(0, -0.04, 0.22), 0.40, h(0, -0.16, 0.80), 0.30)
    k.ell(h(0, -0.14, 0.92), (0.30, 0.22, 0.20), R=T, k=0.07)
    k.ell(h(0, -0.36, 0.52), (0.26, 0.14, 0.40), R=T, k=0.05)                      # lower jaw
    k.chain([h(0.50, 0.26, 0.16), h(0.30, 0.34, 0.40), h(0.06, 0.26, 0.50)], [0.13, 0.15, 0.11], k=0.06)
    k.chain([h(-0.50, 0.26, 0.16), h(-0.30, 0.34, 0.40), h(-0.06, 0.26, 0.50)], [0.13, 0.15, 0.11], k=0.06)
    k.ell(h(0.40, -0.12, 0.22), (0.20, 0.22, 0.26), R=T, k=0.09); k.ell(h(-0.40, -0.12, 0.22), (0.20, 0.22, 0.26), R=T, k=0.09)

    def face(P):
        q = (P.p - H) @ T
        x, y, z = np.abs(q[:, 0]), q[:, 1], q[:, 2]
        fz = noise(P.p, (9, 4, 9), 3) - 0.5
        out = P.full("face")
        P.pick(out, (z < 0.30 + 0.16 * fz - 0.25 * (y < -0.1)) | (y > 0.40 + 0.10 * fz) | (x > 0.47 + 0.08 * fz), "fur")
        P.pick(out, (x < 0.05 + 0.05 * fz + 0.10 * np.clip(y - 0.1, 0, 1)) & (y > 0.12) & (z < 0.62), "fur")       # blaze up the brow
        P.pick(out, (((x - 0.12) / 0.075) ** 2 + ((y + 0.08) / 0.05) ** 2 < 1) & (z > 0.96), "ink")                # nostrils
        P.pick(out, (np.abs(y + 0.285 + 0.10 * x) < 0.012) & (z > 0.30) & (z < 1.02), "ink")                       # the mouth is one fold
        return out
    a.add(k.mesh(0.026), face, group="head", rough=0.12, grain=(8, 4, 8), gloss=0.15)
    for s in (-1, 1):
        c = h(s * 0.315, 0.135, 0.435)
        R = T @ look((s * 0.55, 0.22, 0.85))
        a.add(ball(c, 0.095, R), eye_level("ice", 0.24, 0.02), gloss=0, group=f"eye{s}")
        # small round ears, set wide
        e0 = h(s * 0.52, 0.34, -0.12)
        d = T @ unit(V(s * 0.85, 0.55, -0.1))
        a.add(Blob(0.05).cone(e0, 0.15, e0 + d * 0.24, 0.13).mesh(0.03), lambda P, e0=e0, d=d: P.pick(P.full("fur"), ((P.p - e0) @ d > 0.20) & ((P.p - e0) @ (T @ V(0, 0, 1)) > 0.02), "face"), group=f"ear{s}")

    # Antlers of ice: two broad shovels, not alike. Each is a beam and a fan of grown crystals.
    ice_ = icy("antler", "ice", "glow", tip=1.42, line=0.06)
    dull = icy("antler", "ice", None, line=0.06)
    fans = {
        1: dict(el=(1.02, 0.80, -0.06), tines=[((0.55, 1.28, -0.02), 0.17), ((1.16, 1.78, -0.16), 0.19), ((1.62, 1.50, -0.26), 0.17), ((2.02, 1.06, -0.22), 0.15), ((1.92, 0.56, -0.12), 0.13)], brow=((0.60, 0.78, 0.66), 0.12)),
        -1: dict(el=(0.96, 0.70, -0.02), tines=[((0.52, 1.10, 0.04), 0.15), ((1.00, 1.52, -0.14), 0.18), ((1.50, 1.24, -0.20), 0.17), ((1.86, 0.76, -0.16), 0.14)], brow=((0.48, 0.62, 0.72), 0.11)),
    }
    n = 0
    for s in (-1, 1):
        F = fans[s]
        root = h(s * 0.30, 0.44, 0.02)
        el = h(s * F["el"][0], F["el"][1] + 0.30, F["el"][2])
        a.add(gem(root - (el - root) * 0.12, el + (el - root) * 0.22, 0.21, sides=6, shoulder=0.80, seed=20 + n, foot=0.9), dull, gloss=1.2, name="antler", group=f"an{n}"); n += 1
        # the shovel: a flat web of ice between beam and tines
        web = [el] + [h(s * t[0][0] * 1.05 * 0.72, 0.30 + t[0][1] * 1.42 * 0.72, (t[0][2] - 0.30 * t[0][1] + 0.22 * (-1) ** i) * 0.72) for i, t in enumerate(F["tines"])]
        for i in range(1, len(web) - 1):
            P3 = [web[0], web[i], web[i + 1]]
            nrm = unit(np.cross(P3[1] - P3[0], P3[2] - P3[0])) * 0.05
            pts = [p + nrm for p in P3] + [p - nrm for p in P3]
            a.add(facets(pts, [(0, 1, 2), (3, 5, 4), (0, 3, 4), (0, 4, 1), (1, 4, 5), (1, 5, 2), (2, 5, 3), (2, 3, 0)], seed=n),
                  lambda P: P.pick(P.pick(P.full("antler"), rim(P) < 0.035, "ice"), (np.abs(P.u - 0.6 * P.v - 0.15) < 0.02) & (P.tag > 0.5), "ice"), gloss=1.2, name="antler", group=f"web{s}")
        for i, (tp, r) in enumerate(F["tines"]):
            tip = h(s * tp[0] * 1.05, 0.30 + tp[1] * 1.42, tp[2] - 0.30 * tp[1] + 0.22 * (-1) ** i)
            base = lerp(el, tip, 0.14)
            if s < 0 and i == 2:      # the planned flaw: one tine snapped off, the stump is a clean break
                st = lerp(base, tip, 0.52)
                a.add(prism(base, st, r * 1.0, sides=6, cap=0.10, taper=0.86, seed=7), lambda P: P.pick(P.pick(P.full("antler"), np.abs(P.u * 6 % 1 - 0.5) > 0.44, "ice"), P.v > 0.999, "glow"), gloss=1.2, name="antler", group=f"an{n}")
            else:
                a.add(gem(base, tip, r, sides=6, shoulder=0.62, seed=30 + n, foot=1.0, lean=0.5), ice_, gloss=1.2, name="antler", group=f"an{n}")
                if i in (1, 2):
                    a.lamp(lerp(base, tip, 0.8), 0.75, 0.40)
            n += 1
        bt = h(s * F["brow"][0][0], 0.30 + F["brow"][0][1], F["brow"][0][2])
        a.add(gem(lerp(root, el, 0.40), bt, F["brow"][1], sides=5, shoulder=0.60, seed=50 + n), ice_, gloss=1.2, name="antler", group=f"an{n}"); n += 1
        # small crystals budding along the beam
        for j in range(3):
            q = lerp(root, el, 0.25 + 0.27 * j)
            d = T @ unit(V(s * (0.1 - 0.3 * j), 1, -0.5 + 0.3 * j))
            a.add(gem(q, q + d * rng.uniform(0.30, 0.44), 0.075, sides=5, seed=70 + n), dull, name="antler", group=f"an{n}"); n += 1

    # Beard of icicles: hangs straight down from the chin, the middle ones longest.
    chin = [(-0.24, 0.50), (-0.15, 0.78), (-0.05, 1.18), (0.05, 0.86), (0.13, 1.02), (0.22, 0.60), (0.0, 0.66), (-0.12, 0.52), (0.12, 0.46)]
    for j, (x, L) in enumerate(chin):
        z = 0.56 - 0.5 * abs(x) + (0.0 if j < 6 else -0.24)
        p = h(x, -0.42, z)
        L *= 0.78 if hero else 1.0
        tip = p + V(rng.uniform(-0.04, 0.04), -L, rng.uniform(-0.05, 0.03) - 0.10 * L)
        tip[1] = max(tip[1], 0.12)
        a.add(gem(p + V(0, 0.10, 0), tip, 0.105 - 0.03 * (j > 5), sides=5, shoulder=0.30, seed=90 + j, foot=1.0, lean=0.1),
              lambda P: P.pick(P.pick(P.full("ice"), (P.u % 1 < 0.07) | (P.u % 1 > 0.93), "fur"), (P.v > 1.55), "glow"), gloss=1.5, name="beard", group=f"bd{j}")
    a.lamp(h(0, -0.8, 0.5), 0.8, 0.30)

    # Fur in heavy hanging plates. Three sizes: long skirt plates, broad shingles on shoulder and back, short fur on neck and legs.
    def plate(P):
        out = P.full("fur")
        P.pick(out, P.v > 0.90 - 0.10 * P.tag, "shade")
        return P.pick(out, (np.abs(P.u - 0.5) < 0.018) & (P.v > 0.35) & (P.tag > 0.5), "shade")

    def mid(P):
        out = P.full("fur")
        P.pick(out, P.v > 0.66 - 0.10 * P.tag + 0.16 * np.abs(P.u * 2 % 1 - 0.5), "shade")
        return P.pick(out, (np.abs(P.u - 0.5) < 0.02) & (P.v > 0.30), "shade")

    def dusk(P):
        """Lower plates lie in their own shadow: blue grey, light where they leave the back, rime on the ends."""
        out = P.full("shade")
        P.pick(out, P.v < 0.30 + 0.12 * np.abs(P.u * 2 % 1 - 0.5) + 0.1 * P.tag, "fur")
        P.pick(out, (np.abs(P.u - 0.5) < 0.02) & (P.v > 0.45), "face")
        return P.pick(out, P.v > 0.93 - 0.05 * P.tag, "ice")

    def slab(p, d, up, L, w, tag, bend=(0, 0, 0)):
        """One heavy plate of matted fur: three thick locks grown together, ragged at the lower end."""
        p, d, up = V(*p), unit(V(*d)), unit(V(*up))
        side = unit(np.cross(d, up))
        r = np.random.default_rng(int(tag * 1e6))
        out = []
        for i, (o, k, lift) in enumerate(((-0.62, r.uniform(0.70, 0.92), 0.0), (0.62, r.uniform(0.66, 0.95), 0.0), (r.uniform(-0.15, 0.15), 1.0, 0.05))):
            q = p + side * o * w * 0.62 + up * lift
            LL = L * k
            m = loft([q, q + d * LL * 0.45 + V(*bend) * LL * 0.2 + up * 0.04, q + d * LL * 0.86 + V(*bend) * LL + side * o * 0.05, q + d * LL + V(*bend) * LL * 1.1 + side * o * 0.09],
                     [w * 0.42, w * 0.62, w * 0.46, 0.0], [0.11, 0.15, 0.11, 0.0], up=up, n=12, shape="blade", tip=False)
            m.tag[:] = tag
            out.append(m)
        return out

    sway = 0.10 if hero else 0.0

    def surf(y, z, s):
        """Where the flank of the trunk is at this height and place along the back."""
        x = np.linspace(1.6, 0.0, 90)
        d = b.d(np.stack([s * x, np.full(90, y), np.full(90, z)], -1))
        i = int(np.argmax(d < 0))
        return s * x[max(i - 1, 0)]

    # Three tiers like roof slates: mantle, flank, and a skirt that hangs to the knees.
    tiers = ((2.52, 0.74, 0.30, plate, "mantle", 0.00), (2.04, 0.64, 0.33, mid, "flank", 0.26), (1.56, 0.86, 0.36, dusk, "skirt", 0.0))
    for s in (-1, 1):
        for ti, (y0, L0, w0, pf, nm, off) in enumerate(tiers):
            zs = np.arange(1.30 - off, -1.95, -0.52)
            for j, z in enumerate(zs):
                y = y0 - 0.16 * smooth(0.2, -1.6, z) + rng.uniform(-0.05, 0.05)
                x = surf(y, z, s)
                if abs(x) < 0.25:
                    continue
                L = L0 * rng.uniform(0.88, 1.12)
                if s > 0 and ti == 2 and j == 2:
                    L *= 0.62         # one skirt plate is torn short
                lean = 0.30 if ti == 0 else 0.14
                a.add(slab((x + s * (0.03 + 0.04 * ti), y, z), (s * lean, -1, -0.10 - sway * (ti + 1) + 0.05 * (j % 2)), (s, 0.25, 0), L, w0 * rng.uniform(0.92, 1.08), rng.random(), bend=(s * (0.16 - 0.05 * ti), 0, 0)),
                      pf, rough=0.06, grain=(4, 1, 4), name="plate" if (s > 0 and ti == 2 and j == 1) else nm, group=f"t{s}{ti}{j}")
    # chest apron between the front legs, and the rump
    for j, (x, y, L, w) in enumerate(((-0.42, 1.55, 0.62, 0.30), (0.0, 1.42, 0.50, 0.32), (0.40, 1.55, 0.66, 0.30))):
        a.add(slab((x, y, 1.42), (x * 0.1, -1, 0.10), (0, 0, 1), L, w, 0.5 + 0.1 * j), dusk, rough=0.06, name="skirt", group=f"ap{j}")
    for j, (x, y, L, w) in enumerate(((-0.40, 2.30, 0.70, 0.34), (0.40, 2.30, 0.66, 0.34), (-0.68, 1.72, 0.80, 0.34), (0.0, 1.86, 0.95, 0.36), (0.66, 1.72, 0.76, 0.34))):
        zz = -2.10 if j > 1 else -1.98
        a.add(slab((x, y, zz), (x * 0.1, -1, -0.22), (0, 0.3, -1), L, w, 0.3 + 0.1 * j), dusk if j > 1 else mid, rough=0.06, name="skirt", group=f"rp{j}")
    # hump and neck: shorter, thick tongues combed back and down
    p, nn = spread(trunk, 150, lambda c: (c[:, 1] > 2.40) * 1.0, seed=5)
    a.add(tufts(p, nn, lambda q, m: V(np.sign(q[0]) * 0.75 * min(1, abs(q[0]) * 2), -0.35, -0.75), 0.52, 0.15, lift=0.22, thick=0.34, seed=6, kink=0.10), plate, rough=0.05)
    p, nn = spread(neck, 90, lambda c: (np.linalg.norm(c - H, axis=1) > 0.62) * 1.0, seed=7)
    a.add(tufts(p, nn, lambda q, m: V(np.sign(q[0]) * 0.3, -0.9, -0.25), 0.50, 0.14, lift=0.20, thick=0.34, seed=8, kink=0.10), plate, rough=0.05)
    for (nm, s), (m, foot) in legs.items():
        p, nn = spread(m, 34, lambda c: (c[:, 1] > 0.46) * (c[:, 1] < 1.6), seed=9 + s)
        a.add(tufts(p, nn, V(0, -1, -0.05), 0.46, 0.15, lift=0.16, thick=0.34, seed=10, kink=0.08), mid, rough=0.05, group=f"{nm}{s}")
    # ruff under the jaw line
    for s in (-1, 1):
        for j in range(4):
            q = h(s * (0.50 + 0.03 * j), -0.02 - 0.10 * j, -0.10 + 0.10 * j)
            a.add(slab(q, V(s * 0.25, -1, -0.15), T @ V(s, 0, 0.2), 0.42 + 0.06 * (j % 2), 0.16, 0.3 + 0.2 * j), plate, rough=0.05, group=f"rf{s}{j}")

    # Short tail under the rump plates.
    a.add(Blob(0.1).cone((0, 1.85, -2.05), 0.22, (0, 1.40, -2.32), 0.12).mesh(0.04), "shade", group="tail")

    if hero:
        # The snowball it has just pushed towards you.
        c = V(-0.25, 0.46, 3.70)
        sb = Blob(0.06).ell(c, (0.47, 0.46, 0.47))
        sb.bump = lambda p_: 0.035 * (noise(p_.reshape(-1, 3), 3.2, 4).reshape(p_.shape[:-1]) - 0.5)
        sb.ground()
        a.add(sb.mesh(0.04), lambda P: P.pick(P.pick(P.full("fur"), noise(P.p, (2.5, 6, 2.5), 8) > 0.62, "ice"), P.p[:, 1] < 0.16, "shade"), group="ball", rough=0.10, grain=(6, 6, 6))
        for _ in range(30):
            t = rng.uniform(0, 6.28)
            a.motes.append((V(0.5 + math.cos(t) * rng.uniform(0.5, 2.4), rng.uniform(2.3, 4.6), 1.4 + math.sin(t) * rng.uniform(0.3, 1.6)), rng.uniform(0.008, 0.022)))
    return a
