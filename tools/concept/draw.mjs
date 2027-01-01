// Inks parts from kit.mjs as SVG: hidden surfaces by BSP (fills) and depth test (lines), cel shading, contour traced once.
import { add, sub, mul, dot, cross, len, norm, lerp } from './kit.mjs'

const INK = '#15181d'
const hex = (c) => [1, 3, 5].map((i) => parseInt(c.slice(i, i + 2), 16))
const toHex = (c) => '#' + c.map((x) => Math.max(0, Math.min(255, Math.round(x))).toString(16).padStart(2, '0')).join('')
const mix = (a, b, t) => a.map((x, i) => x + (b[i] - x) * t)

/** Parts -> polygons with plane, neighbours and smoothness. */
export function prepare(parts, glowNames = ['glow']) {
  const polys = [], edges = [], lines = []
  ;[parts].flat(Infinity).forEach((part, pi) => {
    if (part.line) { lines.push(part); return }
    const id = new Map(), v = []
    const weld = part.v.map((p) => { const k = p.map((x) => Math.round(x * 2e4)).join(); if (!id.has(k)) { id.set(k, v.length); v.push(p) } return id.get(k) })
    const map = new Map()
    for (const f of part.f) {
      let i = f.i.map((q) => weld[q]); i = i.filter((q, k) => q !== i[(k + 1) % i.length])
      if (i.length < 3) continue
      let n = [0, 0, 0]
      for (let k = 0; k < i.length; k++) n = add(n, cross(v[i[k]], v[i[(k + 1) % i.length]]))
      if (len(n) < 1e-9) continue
      n = norm(n)
      const p = { p: i.map((q) => v[q]), n, d: dot(n, v[i[0]]), c: f.c, part: pi, edge: f.edge, gloss: part.gloss, thin: part.thin, two: part.two, glow: glowNames.includes(f.c), id: polys.length }
      polys.push(p)
      i.forEach((a, k) => { const b = i[(k + 1) % i.length], key = a < b ? a + '_' + b : b + '_' + a; if (!map.has(key)) map.set(key, { a: v[a], b: v[b], f: [] }); map.get(key).f.push(p) })
    }
    const cos = Math.cos(((part.crease ?? 30) * Math.PI) / 180)
    for (const e of map.values()) { e.crease = e.f.length === 1 || dot(e.f[0].n, e.f[1].n) < cos || e.f[0].c !== e.f[1].c; e.thin = part.thin; edges.push(e) }
  })
  return { polys, edges, lines, cuts: cuts(polys) }
}

/** Seams where two parts run into each other. */
function cuts(polys) {
  const out = [], bb = polys.map((q) => [0, 1, 2].map((a) => [Math.min(...q.p.map((p) => p[a])), Math.max(...q.p.map((p) => p[a]))]))
  const order = polys.map((_, i) => i).sort((a, b) => bb[a][0][0] - bb[b][0][0])
  const span = (q, o, dir, e) => { // where polygon q crosses plane o, as an interval along dir
    const t = []
    q.p.forEach((p, i) => { const r = q.p[(i + 1) % q.p.length], a = dot(o.n, p) - o.d, b = dot(o.n, r) - o.d; if ((a > 0) !== (b > 0)) t.push(lerp(p, r, a / (a - b))) })
    if (t.length < 2) return null
    t.sort((a, b) => dot(a, dir) - dot(b, dir)); return [t[0], t.at(-1)]
  }
  for (let x = 0; x < order.length; x++) for (let y = x + 1; y < order.length; y++) {
    const i = order[x], j = order[y], A = bb[i], B = bb[j]
    if (B[0][0] > A[0][1]) break
    if (B[1][0] > A[1][1] || A[1][0] > B[1][1] || B[2][0] > A[2][1] || A[2][0] > B[2][1]) continue
    const p = polys[i], q = polys[j]
    if (p.part === q.part || p.thin || q.thin || p.c === 'glass' || q.c === 'glass' || Math.abs(dot(p.n, q.n)) > 0.985) continue
    const dir = norm(cross(p.n, q.n)), s = span(p, q, dir), t = s && span(q, p, dir)
    if (!t) continue
    const a = dot(s[0], dir) > dot(t[0], dir) ? s[0] : t[0], b = dot(s[1], dir) < dot(t[1], dir) ? s[1] : t[1]
    if (dot(sub(b, a), dir) > 1e-4) out.push({ a, b })
  }
  return out
}

/** Light that reaches each polygon from around: depth maps from many sides, compared at the polygon. */
function ambient(polys) {
  const dirs = []
  for (let i = 0; i < 26; i++) { const y = 1 - (1.55 * (i + 0.5)) / 26, r = Math.sqrt(1 - y * y), a = i * 2.39996; dirs.push([Math.cos(a) * r, y, Math.sin(a) * r]) }
  const all = polys.flatMap((q) => q.p), c = mul([0, 1, 2].reduce((s, a) => { s[a] = Math.min(...all.map((p) => p[a])) + Math.max(...all.map((p) => p[a])); return s }, [0, 0, 0]), 0.5)
  const rad = Math.max(...all.map((p) => len(sub(p, c)))) * 1.01, N = 220
  const sum = polys.map(() => [0, 0])
  const spots = polys.map((q) => { const m = mul(q.p.reduce(add), 1 / q.p.length); return [m, ...q.p.map((p) => lerp(m, p, 0.6))].map((p) => add(p, mul(q.n, rad * 0.012))) })
  for (const d of dirs) {
    const u = norm(cross(Math.abs(d[1]) < 0.9 ? [0, 1, 0] : [1, 0, 0], d)), w = cross(d, u), buf = new Float32Array(N * N).fill(-1e9)
    const P = (p) => { const q = sub(p, c); return [((dot(q, u) / rad + 1) / 2) * N, ((dot(q, w) / rad + 1) / 2) * N, dot(q, d)] }
    polys.forEach((q) => { if (q.c !== 'glass') raster(q.p.map(P), N, N, (i, k) => { if (k > buf[i]) buf[i] = k }) })
    polys.forEach((q, i) => { const f = dot(q.n, d); if (f <= 0.05) return; for (const s of spots[i]) { const [x, y, k] = P(s), b = buf[(y | 0) * N + (x | 0)]; sum[i][1] += f; if (!(b > k + rad * 0.01)) sum[i][0] += f } })
  }
  polys.forEach((q, i) => { q.ao = sum[i][1] ? sum[i][0] / sum[i][1] : 0.3 })
}

function raster(p, W, H, hit) {
  for (let t = 1; t + 1 < p.length; t++) {
    const a = p[0], b = p[t], c = p[t + 1], D = (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
    if (Math.abs(D) < 1e-9) continue
    const x0 = Math.max(0, Math.ceil(Math.min(a[0], b[0], c[0]) - 0.5)), x1 = Math.min(W - 1, Math.floor(Math.max(a[0], b[0], c[0]) - 0.5))
    const y0 = Math.max(0, Math.ceil(Math.min(a[1], b[1], c[1]) - 0.5)), y1 = Math.min(H - 1, Math.floor(Math.max(a[1], b[1], c[1]) - 0.5))
    for (let y = y0; y <= y1; y++) for (let x = x0; x <= x1; x++) {
      const X = x + 0.5 - a[0], Y = y + 0.5 - a[1], s = (X * (c[1] - a[1]) - Y * (c[0] - a[0])) / D, r = ((b[0] - a[0]) * Y - (b[1] - a[1]) * X) / D
      if (s < -1e-6 || r < -1e-6 || s + r > 1 + 1e-6) continue
      hit(y * W + x, a[2] + s * (b[2] - a[2]) + r * (c[2] - a[2]))
    }
  }
}

function bsp(polys) { // iterative build; polygons are split at the chosen planes
  const E = 1e-4
  let seed = 7; const rnd = () => (seed = (seed * 16807) % 2147483647) / 2147483647
  const sides = (q, n, d) => { let f = 0, b = 0; for (const p of q.p) { const s = dot(n, p) - d; if (s > E) f = 1; else if (s < -E) b = 1 } return f | (b << 1) }
  const build = (list) => {
    if (!list.length) return null
    let best = list[0], score = 1e9
    const sample = list.length > 60 ? Array.from({ length: 50 }, () => list[(rnd() * list.length) | 0]) : list
    for (let k = 0; k < Math.min(list.length, 14); k++) {
      const c = list[(rnd() * list.length) | 0]; let cut = 0, f = 0, b = 0
      for (const q of sample) { const s = sides(q, c.n, c.d); if (s === 3) cut++; else if (s === 1) f++; else if (s === 2) b++ }
      const v = cut * 5 + Math.abs(f - b); if (v < score) { score = v; best = c }
    }
    const on = [], front = [], back = []
    for (const q of list) {
      const s = q.n === best.n ? 0 : sides(q, best.n, best.d)
      if (s === 0) on.push(q); else if (s === 1) front.push(q); else if (s === 2) back.push(q)
      else {
        const A = [], B = []
        q.p.forEach((p, i) => {
          const r = q.p[(i + 1) % q.p.length], a = dot(best.n, p) - best.d, b = dot(best.n, r) - best.d
          if (a >= -E) A.push(p); if (a <= E) B.push(p)
          if ((a > E && b < -E) || (a < -E && b > E)) { const m = lerp(p, r, a / (a - b)); A.push(m); B.push(m) }
        })
        if (A.length > 2) front.push({ ...q, p: A }); if (B.length > 2) back.push({ ...q, p: B })
      }
    }
    return { n: best.n, d: best.d, on, front: build(front), back: build(back) }
  }
  return build(polys)
}

/** Camera: yaw 0 looks at the front, 90 at the right hand side (+X); pitch > 0 looks from above. dist 0 = no perspective. */
export function camera({ yaw = 0, pitch = 0, dist = 0 }) {
  const a = (yaw * Math.PI) / 180, b = (pitch * Math.PI) / 180
  const e = [Math.sin(a) * Math.cos(b), Math.sin(b), Math.cos(a) * Math.cos(b)], r = [Math.cos(a), 0, -Math.sin(a)]
  return { e, r, u: cross(e, r), dist }
}

function trace(mask, W, H) { // outlines of the mask as closed paths, simplified
  const on = (x, y) => x >= 0 && y >= 0 && x < W && y < H && mask[y * W + x], next = new Map(), key = (x, y) => y * (W + 1) + x
  const push = (x0, y0, x1, y1) => { const k = key(x0, y0); if (!next.has(k)) next.set(k, []); next.get(k).push([x1, y1]) }
  for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) if (on(x, y)) {
    if (!on(x, y - 1)) push(x, y, x + 1, y); if (!on(x + 1, y)) push(x + 1, y, x + 1, y + 1)
    if (!on(x, y + 1)) push(x + 1, y + 1, x, y + 1); if (!on(x - 1, y)) push(x, y + 1, x, y)
  }
  const loops = []
  for (const [k, list] of next) while (list.length) {
    const start = [k % (W + 1), Math.floor(k / (W + 1))], loop = [start]; let p = list.pop()
    while (p[0] !== start[0] || p[1] !== start[1]) { loop.push(p); const l = next.get(key(...p)); if (!l?.length) break; p = l.pop() }
    if (loop.length < 14) continue
    const mid = loop.map((a, i) => { const b = loop[(i + 1) % loop.length]; return [(a[0] + b[0]) / 2, (a[1] + b[1]) / 2] })
    const half = mid.length >> 1, s = [...rdp(mid.slice(0, half + 1), 0.55), ...rdp([...mid.slice(half), mid[0]], 0.55).slice(1, -1)]
    loops.push(s)
  }
  return loops
}
function rdp(p, e) {
  const keep = new Uint8Array(p.length); keep[0] = keep[p.length - 1] = 1
  const st = [[0, p.length - 1]]
  while (st.length) {
    const [a, b] = st.pop(), A = p[a], B = p[b], L = Math.hypot(B[0] - A[0], B[1] - A[1]) || 1e-9; let m = e, k = -1
    for (let i = a + 1; i < b; i++) { const d = Math.hypot(B[0] - A[0], B[1] - A[1]) < 1e-6 ? Math.hypot(p[i][0] - A[0], p[i][1] - A[1]) : Math.abs((B[0] - A[0]) * (A[1] - p[i][1]) - (A[0] - p[i][0]) * (B[1] - A[1])) / L; if (d > m) { m = d; k = i } }
    if (k > 0) { keep[k] = 1; st.push([a, k], [k, b]) }
  }
  return p.filter((_, i) => keep[i])
}

const n1 = (x) => (Math.round(x * 10) / 10).toString()

/** Draws a model into a w x h field. Returns { svg, outline (path), anchors(fn), scale }. */
export function draw(model, view, w, h, palette, o = {}) {
  if (!model.tree) { ambient(model.polys); model.tree = bsp(model.polys) }
  const cam = camera(view), all = model.polys.flatMap((q) => q.p), c = o.centre ?? [0, 1, 2].map((a) => (Math.min(...all.map((p) => p[a])) + Math.max(...all.map((p) => p[a]))) / 2)
  const raw = (p) => { const q = sub(p, c), z = dot(q, cam.e), k = cam.dist ? cam.dist / (cam.dist - z) : 1; return [dot(q, cam.r) * k, -dot(q, cam.u) * k, cam.dist ? k : z] }
  const ps = all.map(raw), x0 = Math.min(...ps.map((p) => p[0])), x1 = Math.max(...ps.map((p) => p[0])), y0 = Math.min(...ps.map((p) => p[1])), y1 = Math.max(...ps.map((p) => p[1]))
  const pad = o.pad ?? 24, scale = o.scale ?? Math.min((w - 2 * pad) / (x1 - x0), (h - 2 * pad) / (y1 - y0))
  const ox = w / 2 - (scale * (x0 + x1)) / 2, oy = o.ground != null ? h - o.ground - scale * y1 : h / 2 - (scale * (y0 + y1)) / 2
  const P = (p) => { const q = raw(p); return [q[0] * scale + ox, q[1] * scale + oy, q[2]] }
  const facing = (n, p) => (cam.dist ? dot(n, sub(add(c, mul(cam.e, cam.dist)), p)) : dot(n, cam.e))
  const S = 1.5, W = Math.ceil(w * S), H = Math.ceil(h * S), depth = new Float32Array(W * H).fill(-1e9), big = (p) => { const q = P(p); return [q[0] * S, q[1] * S, q[2]] }

  // light is fixed to the viewer so that every view reads the same
  const L = norm(add(add(mul(cam.r, -0.5), mul(cam.u, 0.75)), mul(cam.e, 0.62))), Hv = norm(add(L, cam.e)), rim = norm(add(mul(cam.r, 0.9), mul(cam.e, -0.35)))
  const cold = [28, 34, 58], warm = [255, 246, 226]
  const shade = (q, n) => {
    if (q.glow) return palette[q.c]
    const base = hex(palette[q.c] ?? '#ff00ff'), l = dot(n, L), lit = Math.max(0, Math.min(1, l * 0.5 + 0.5)), ao = 0.42 + 0.6 * Math.pow(q.ao, 0.8)
    let v = 0.36 + 0.88 * Math.pow(lit, 1.5); v *= ao
    let col = v < 1 ? mix(base.map((x) => x * v), cold, (1 - Math.min(1, v)) * 0.28) : mix(base, warm, (v - 1) * 1.5)
    const g = q.gloss ?? 0.35, s = Math.pow(Math.max(0, dot(n, Hv)), 26) * g; col = mix(col, warm, s * 0.75 * ao)
    col = mix(col, [150, 190, 230], Math.max(0, dot(n, rim)) ** 2 * 0.22)
    if (q.edge) col = mix(col, [235, 235, 228], 0.2 * ao)
    return toHex(col)
  }
  // fills, far to near
  const frags = [], walk = (t) => {
    if (!t) return
    const s = cam.dist ? dot(t.n, add(c, mul(cam.e, cam.dist))) - t.d : dot(t.n, cam.e)
    walk(s > 0 ? t.back : t.front)
    for (const pass of [false, true]) for (const q of t.on) if (!!q.thin === pass) { const f = facing(q.n, q.p[0]); if (f > 1e-5) frags.push([q, q.n]); else if (q.two && f < -1e-5) frags.push([q, mul(q.n, -1)]) }
    walk(s > 0 ? t.front : t.back)
  }
  walk(model.tree)
  const ids = new Int32Array(W * H).fill(-1), solid = new Int32Array(W * H).fill(-1), seen = new Uint8Array(frags.length) // glass lets through what is behind it
  frags.forEach(([q], k) => raster(q.p.map(big), W, H, (i, z) => { ids[i] = k; if (q.c === 'glass') return; solid[i] = k; if (z > depth[i]) depth[i] = z }))
  for (const i of solid) if (i >= 0) seen[i] = 1
  frags.forEach(([q], k) => { if (q.c === 'glass') raster(q.p.map(big), W, H, (i) => { if (solid[i] < k) seen[k] = 1 }) })
  const path = (q) => 'M' + q.p.map((p) => { const a = P(p); return n1(a[0]) + ' ' + n1(a[1]) }).join('L') + 'Z'
  const fills = []; let glow = '', last = null
  frags.forEach(([q, n], k) => { if (!seen[k]) return; const col = shade(q, n), d = path(q); if (q.glow) glow += `<path d="${d}" fill="${col}"/>`; const gl = q.c === 'glass'; if (last && last[0] === col && !gl && !last[2]) last[1] += d; else fills.push((last = [col, d, gl])) })

  // lines
  const eps = (cam.dist || 1) * 0 + (o.bias ?? 0.005) * Math.max(x1 - x0, y1 - y0)
  const near = (p) => { const q = big(add(p, mul(cam.e, eps))), x = q[0] | 0, y = q[1] | 0; let m = 1e9; for (let j = -1; j <= 1; j++) for (let i = -1; i <= 1; i++) { const X = x + i, Y = y + j; m = Math.min(m, X < 0 || Y < 0 || X >= W || Y >= H ? -1e9 : depth[Y * W + X]) } return q[2] >= m }
  const ink = new Map(), stroke = (a, b, wd, col, dash) => {
    const A = P(a), B = P(b), L = Math.hypot(A[0] - B[0], A[1] - B[1]), n = Math.max(1, Math.ceil(L / 3)); if (L < 0.4) return
    let run = null; const key = `${wd}|${col}|${dash ?? ''}`; if (!ink.has(key)) ink.set(key, [])
    for (let i = 0; i <= n; i++) {
      const ok = i < n && near(lerp(a, b, (i + 0.5) / n))
      if (ok && run == null) run = i
      if (!ok && run != null) { const s = P(lerp(a, b, run / n)), e = P(lerp(a, b, i / n)); ink.get(key).push([[n1(s[0]), n1(s[1])], [n1(e[0]), n1(e[1])]]); run = null }
    }
  }
  const k = o.ink ?? 1
  for (const e of model.edges) {
    const f = e.f.map((q) => facing(q.n, e.a) > 0), any = f.some(Boolean) || e.f.some((q) => q.two); if (!any) continue
    const sil = e.f.length === 1 ? !e.thin : f[0] !== f[1]
    if (e.thin) { if (e.crease && e.f[0].c !== 'glow') stroke(e.a, e.b, 0.7 * k, INK); continue }
    if (sil) stroke(e.a, e.b, 2 * k, INK); else if (e.crease) stroke(e.a, e.b, 1.15 * k, INK)
  }
  for (const e of model.cuts) stroke(e.a, e.b, 1.5 * k, INK)
  for (const l of model.lines) { const p = l.v; for (let i = 0; i + 1 < p.length + (l.line.closed ? 1 : 0); i++) stroke(p[i], p[(i + 1) % p.length], l.line.w * k, l.line.c ? palette[l.line.c] ?? l.line.c : INK, l.line.dash) }
  let lines = ''
  for (const [key, segs] of ink) {
    const [wd, col, dash] = key.split('|'), at = new Map(); segs.forEach((s, i) => { const q = s[0].join(); if (!at.has(q)) at.set(q, []); at.get(q).push(i) })
    const used = new Uint8Array(segs.length); let d = ''
    segs.forEach((s, i) => { if (used[i]) return; used[i] = 1; d += `M${s[0].join(' ')}L${s[1].join(' ')}`; let e = s[1].join(); for (;;) { const nx = (at.get(e) ?? []).find((j) => !used[j]); if (nx == null) break; used[nx] = 1; d += `L${segs[nx][1].join(' ')}`; e = segs[nx][1].join() } })
    if (d) lines += `<path d="${d}" stroke="${col}" stroke-width="${wd}"${dash ? ` stroke-dasharray="${dash}"` : ''}/>`
  }
  const mask = Uint8Array.from(ids, (i) => (i >= 0 ? 1 : 0)), loops = trace(mask, W, H), outline = loops.map((l) => 'M' + l.map((p) => n1(p[0] / S) + ' ' + n1(p[1] / S)).join('L') + 'Z').join('')
  const body = `<path d="${outline}" fill="${INK}" stroke="${INK}" stroke-width="${5.5 * k}" stroke-linejoin="round" fill-rule="evenodd"/>` +
    `<g stroke-width="1.1" stroke-linejoin="round">${fills.map(([col, d, gl]) => gl ? `<path d="${d}" fill="${col}" fill-opacity=".3"/>` : `<path d="${d}" fill="${col}" stroke="${col}"/>`).join('')}</g>` +
    `<g fill="none" stroke-linecap="round" stroke-linejoin="round">${lines}</g>` +
    (glow ? `<g filter="url(#halo)" style="mix-blend-mode:screen" opacity=".9">${glow}</g><g filter="url(#halo2)" style="mix-blend-mode:screen" opacity=".55">${glow}</g>` : '')
  return { svg: body, outline, at: P, scale, box: [x0 * scale + ox, y0 * scale + oy, x1 * scale + ox, y1 * scale + oy] }
}
