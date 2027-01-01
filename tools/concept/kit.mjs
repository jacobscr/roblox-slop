// Small solid kit for the concept sheets: every piece is described once as parts, draw.mjs inks it from any side as SVG.
// Axes: +X right hand side of the piece, +Y up, +Z front. Unit: 1 stud. Angles in degrees.
// A part = { v: [[x,y,z]], f: [{ i: [indices, counter-clockwise from outside], c: colour name }], crease, line? }

const R = Math.PI / 180
export const add = (a, b) => [a[0] + b[0], a[1] + b[1], a[2] + b[2]]
export const sub = (a, b) => [a[0] - b[0], a[1] - b[1], a[2] - b[2]]
export const mul = (a, s) => [a[0] * s, a[1] * s, a[2] * s]
export const dot = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2]
export const cross = (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]]
export const len = (a) => Math.hypot(a[0], a[1], a[2])
export const norm = (a) => mul(a, 1 / (len(a) || 1))
export const lerp = (a, b, t) => add(a, mul(sub(b, a), t))

const rotate = (p, [rx, ry, rz]) => {
  let [x, y, z] = p, c, s
  if (rx) { c = Math.cos(rx * R); s = Math.sin(rx * R); [y, z] = [y * c - z * s, y * s + z * c] }
  if (ry) { c = Math.cos(ry * R); s = Math.sin(ry * R); [x, z] = [x * c + z * s, -x * s + z * c] }
  if (rz) { c = Math.cos(rz * R); s = Math.sin(rz * R); [x, y] = [x * c - y * s, x * s + y * c] }
  return [x, y, z]
}

/** Moves parts: scale first, then rotate (x, y, z), then shift. */
export function put(parts, { at = [0, 0, 0], rot = [0, 0, 0], scale = 1 } = {}) {
  const s = typeof scale === 'number' ? [scale, scale, scale] : scale
  const flip = s[0] * s[1] * s[2] < 0
  return [parts].flat(Infinity).map((p) => ({
    ...p,
    v: p.v.map((q) => add(rotate([q[0] * s[0], q[1] * s[1], q[2] * s[2]], rot), at)),
    f: flip ? p.f.map((f) => ({ ...f, i: [...f.i].reverse() })) : p.f,
  }))
}
export const mirror = (parts, axis = 0) => put(parts, { scale: [0, 1, 2].map((i) => (i === axis ? -1 : 1)) })
export const both = (parts) => [[parts].flat(Infinity), mirror(parts)]
/** n copies around an axis (default Z, the one that looks forward). */
export const ring = (n, make, { axis = 2, from = 0, to = 360 } = {}) =>
  Array.from({ length: n }, (_, k) => {
    const a = from + ((to - from) * k) / (to - from >= 360 ? n : Math.max(1, n - 1))
    const rot = [0, 0, 0]
    rot[axis] = a
    return put(make(k, a), { rot })
  })

const finish = (v, f, o, crease) => put([{ v, f, crease: o.crease ?? crease, gloss: o.gloss, thin: o.thin }], o)

/** Box with chamfered edges. size [x, y, z]. faces: { top, bottom, left, right, front, back } colours that differ. */
export function box(size, color, o = {}) {
  const h = size.map((s) => s / 2), b = Math.min(o.bevel ?? 0.04, ...h.map((x) => x * 0.98))
  const v = [], f = [], id = new Map()
  const at = (x, y, z) => {
    const key = `${x.toFixed(5)},${y.toFixed(5)},${z.toFixed(5)}`
    if (!id.has(key)) { id.set(key, v.length); v.push([x, y, z]) }
    return id.get(key)
  }
  const face = (pts, c, n, edge) => {
    const a = cross(sub(pts[1], pts[0]), sub(pts[2], pts[0]))
    if (dot(a, n) < 0) pts.reverse()
    f.push({ i: pts.map((p) => at(...p)), c, edge })
  }
  const names = [['left', 'right'], ['bottom', 'top'], ['back', 'front']]
  for (let a = 0; a < 3; a++) for (const s of [-1, 1]) {
    const u = (a + 1) % 3, w = (a + 2) % 3
    const pts = [[-1, -1], [1, -1], [1, 1], [-1, 1]].map(([p, q]) => {
      const r = [0, 0, 0]; r[a] = s * h[a]; r[u] = p * (h[u] - b); r[w] = q * (h[w] - b); return r
    })
    const n = [0, 0, 0]; n[a] = s
    face(pts, o.faces?.[names[a][s > 0 ? 1 : 0]] ?? color, n)
  }
  if (b > 0) {
    for (let a = 0; a < 3; a++) for (const s of [-1, 1]) for (const t of [-1, 1]) {
      const u = (a + 1) % 3, w = (a + 2) % 3
      const p = (e, m) => { const r = [0, 0, 0]; r[a] = e * (h[a] - b); r[u] = s * (h[u] - (m ? b : 0)); r[w] = t * (h[w] - (m ? 0 : b)); return r }
      const n = [0, 0, 0]; n[u] = s; n[w] = t
      face([p(-1, 0), p(1, 0), p(1, 1), p(-1, 1)], color, n, true)
    }
    for (const x of [-1, 1]) for (const y of [-1, 1]) for (const z of [-1, 1])
      face([[x * h[0], y * (h[1] - b), z * (h[2] - b)], [x * (h[0] - b), y * h[1], z * (h[2] - b)], [x * (h[0] - b), y * (h[1] - b), z * h[2]]], color, [x, y, z], true)
  }
  return finish(v, f, o, 50)
}

/** Turned form around Z. profile: [[radius, z, colour from here on], ...] from back to front on the outside; may fold back inside.
 *  o.sides, o.from/o.to for a partial turn, o.axis 'x' | 'y' | 'z' lays it down. */
export function lathe(profile, color, o = {}) {
  const n = o.sides ?? 28, full = (o.to ?? 360) - (o.from ?? 0) >= 360, m = full ? n : n + 1
  const v = [], f = [], rows = []
  for (const [r, z] of profile) {
    if (r < 1e-6) { rows.push(Array(m).fill(v.length)); v.push([0, 0, z]); continue }
    rows.push(Array.from({ length: m }, (_, k) => {
      const a = ((o.from ?? 0) + (o.phase ?? 0) + (((o.to ?? 360) - (o.from ?? 0)) * k) / n) * R
      v.push([Math.cos(a) * r, Math.sin(a) * r, z]); return v.length - 1
    }))
  }
  let c = color
  for (let j = 0; j + 1 < rows.length; j++) {
    c = profile[j][2] ?? c
    for (let k = 0; k < n; k++) {
      const l = (k + 1) % m
      if (!full && k + 1 >= m) continue
      let q = [rows[j][k], rows[j][l], rows[j + 1][l], rows[j + 1][k]]
      q = q.filter((x, i) => q.indexOf(x) === i)
      if (q.length > 2) f.push({ i: q, c: typeof c === 'function' ? c(k, j) : c })
    }
  }
  const parts = [{ v, f, crease: o.crease ?? Math.max(28, 360 / n + 2), gloss: o.gloss, two: o.two || !full }]
  const turn = { x: [0, 90, 0], y: [-90, 0, 0], z: [0, 0, 0] }[o.axis ?? 'z']
  return put(put(parts, { rot: turn }), o)
}
export const cyl = (r, l, color, o = {}) => {
  const b = Math.min(o.bevel ?? 0.03, r * 0.5, l * 0.49), h = l / 2, e = o.cap
  return lathe([[0, -h, e], [r - b, -h, color], [r, -h + b], [r, h - b], [r - b, h, e], [0, h]], color, { crease: o.sides && o.sides < 14 ? 360 / o.sides - 4 : 50, ...o })
}
export const cone = (r0, r1, l, color, o = {}) => lathe([[0, -l / 2], [r0, -l / 2], [r1, l / 2], [0, l / 2]], color, o)
export const ball = (r, color, o = {}) => {
  const n = o.rings ?? 10, a0 = o.lat0 ?? -90, a1 = o.lat1 ?? 90
  return lathe(Array.from({ length: n + 1 }, (_, i) => { const a = (a0 + ((a1 - a0) * i) / n) * R; return [Math.max(0, Math.cos(a) * r), Math.sin(a) * r] }), color, { two: a0 > -90 || a1 < 90, ...o })
}
/** Hoop around Z: big radius, tube radius. */
export const hoop = (r, t, color, o = {}) => {
  const n = o.rings ?? 8
  return lathe(Array.from({ length: n + 1 }, (_, i) => { const a = (-i / n * 360 + 180 / n) * R; return [r + Math.cos(a) * t, Math.sin(a) * t * (o.flat ?? 1)] }).reverse(), color, { crease: 60, ...o })
}
/** Ring with a rectangular section. */
export const band = (r0, r1, l, color, o = {}) => lathe([[r0, -l / 2], [r1, -l / 2], [r1, l / 2], [r0, l / 2], [r0, -l / 2]], color, o)

/** Smooth path through points. */
export function smooth(pts, n = 6, closed = false) {
  const out = [], g = (i) => (closed ? pts[(i + pts.length) % pts.length] : pts[Math.max(0, Math.min(pts.length - 1, i))])
  for (let i = 0; i < pts.length - (closed ? 0 : 1); i++) for (let k = 0; k < n; k++) {
    const t = k / n, [a, b, c, d] = [g(i - 1), g(i), g(i + 1), g(i + 2)]
    out.push([0, 1, 2].map((q) => 0.5 * (2 * b[q] + (c[q] - a[q]) * t + (2 * a[q] - 5 * b[q] + 4 * c[q] - d[q]) * t * t + (3 * b[q] - a[q] - 3 * c[q] + d[q]) * t ** 3)))
  }
  if (!closed) out.push(pts.at(-1))
  return out
}
/** Round bar along points. r: number or (t) => radius. */
export function tube(pts, r, color, o = {}) {
  const n = o.sides ?? 8, v = [], f = [], R0 = typeof r === 'function' ? r : () => r, N = pts.length, closed = o.closed
  let up = null
  const rows = pts.map((p, i) => {
    const d = norm(sub(closed ? pts[(i + 1) % N] : pts[Math.min(N - 1, i + 1)], closed ? pts[(i - 1 + N) % N] : pts[Math.max(0, i - 1)]))
    if (!up) up = Math.abs(d[1]) < 0.9 ? [0, 1, 0] : [1, 0, 0]
    const a = norm(cross(up, d)), b = cross(d, a)
    up = b
    const rr = R0(i / (N - 1))
    return Array.from({ length: n }, (_, k) => {
      const t = ((k + 0.5) / n) * 2 * Math.PI
      v.push(add(p, add(mul(a, Math.cos(t) * rr * (o.wide ?? 1)), mul(b, Math.sin(t) * rr)))); return v.length - 1
    })
  })
  const c = (i, k) => (typeof color === 'function' ? color(i / (N - 1), k) : color)
  for (let i = 0; i < N - (closed ? 0 : 1); i++) for (let k = 0; k < n; k++) {
    const A = rows[i], B = rows[(i + 1) % N]
    f.push({ i: [A[k], A[(k + 1) % n], B[(k + 1) % n], B[k]], c: c(i, k) })
  }
  if (!closed) { f.push({ i: [...rows[0]].reverse(), c: o.cap ?? c(0, 0) }, { i: rows.at(-1), c: o.cap ?? c(N - 1, 0) }) }
  return finish(v, f, o, n <= 4 ? 50 : 360 / n + 12)
}
export const rod = (a, b, r, color, o) => tube([a, b], r, color, o)
/** Square bar between two points. */
export const beam = (a, b, w, color, o = {}) => tube([a, b], w * 0.7071, color, { sides: 4, ...o })
export const coil = (r, l, turns, t, color, o = {}) => {
  const n = Math.round(turns * 14)
  return tube(Array.from({ length: n + 1 }, (_, i) => { const a = (i / n) * turns * 2 * Math.PI; return [Math.cos(a) * r, Math.sin(a) * r, -l / 2 + (l * i) / n] }), t, color, { sides: 6, ...o })
}

const area2 = (p) => p.reduce((s, a, i) => { const b = p[(i + 1) % p.length]; return s + a[0] * b[1] - a[1] * b[0] }, 0)
function ears(p) { // triangles of a simple counter-clockwise outline
  const id = p.map((_, i) => i), out = []
  const side = (a, b, c) => (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
  let guard = 0
  while (id.length > 3 && guard++ < 2000) {
    let best = -1
    for (let i = 0; i < id.length; i++) {
      const a = id[(i + id.length - 1) % id.length], b = id[i], c = id[(i + 1) % id.length]
      if (side(p[a], p[b], p[c]) <= 1e-12) continue
      if (id.some((q) => q !== a && q !== b && q !== c && side(p[a], p[b], p[q]) >= -1e-12 && side(p[b], p[c], p[q]) >= -1e-12 && side(p[c], p[a], p[q]) >= -1e-12)) continue
      best = i; break
    }
    if (best < 0) best = 0
    out.push([id[(best + id.length - 1) % id.length], id[best], id[(best + 1) % id.length]])
    id.splice(best, 1)
  }
  out.push(id)
  return out
}
/** Plate: outline [[x, y]] in the XY plane, thickness along Z, chamfered rim. */
export function plate(outline, thick, color, o = {}) {
  let p = outline.map((q) => q.slice(0, 2))
  if (area2(p) < 0) p = p.reverse()
  const n = p.length, b = Math.min(o.bevel ?? 0.03, thick * 0.45), h = thick / 2
  const inner = b > 0 ? p.map((q, i) => {
    const a = p[(i + n - 1) % n], c = p[(i + 1) % n]
    const u = norm([q[0] - a[0], q[1] - a[1], 0]), w = norm([c[0] - q[0], c[1] - q[1], 0])
    const m = [-(u[1] + w[1]), u[0] + w[0]], k = Math.max(0.35, (m[0] * m[0] + m[1] * m[1]) / 2)
    return [q[0] + (m[0] * b) / k, q[1] + (m[1] * b) / k]
  }) : p
  const v = [], rows = [[inner, -h], [p, -h + b], [p, h - b], [inner, h]].filter((_, i) => b > 0 || i === 0 || i === 3).map(([q, z]) => q.map(([x, y]) => (v.push([x, y, z]), v.length - 1)))
  const f = [], top = rows.length - 1
  for (let j = 0; j < top; j++) for (let i = 0; i < n; i++) f.push({ i: [rows[j][i], rows[j][(i + 1) % n], rows[j + 1][(i + 1) % n], rows[j + 1][i]], c: o.rim ?? color, edge: b > 0 && j !== 1 })
  for (const t of ears(inner)) { f.push({ i: t.map((i) => rows[top][i]), c: o.front ?? color }, { i: t.map((i) => rows[0][i]).reverse(), c: o.back ?? color }) }
  return finish(v, f, o, 50)
}
/** Loft through outlines of equal count: sections [[[x,y,z],...], ...] back to front, each counter-clockwise seen from the front. */
export function loft(sections, color, o = {}) {
  const v = sections.flat(), n = sections[0].length, f = []
  for (let j = 0; j + 1 < sections.length; j++) for (let i = 0; i < n; i++) {
    const q = [j * n + i, j * n + ((i + 1) % n), (j + 1) * n + ((i + 1) % n), (j + 1) * n + i], c = typeof color === 'function' ? color(j, i) : color
    const nn = norm(cross(sub(v[q[1]], v[q[0]]), sub(v[q[2]], v[q[0]])))
    if (Math.abs(dot(nn, sub(v[q[3]], v[q[0]]))) < 1e-4) f.push({ i: q, c })
    else f.push({ i: [q[0], q[1], q[2]], c }, { i: [q[0], q[2], q[3]], c })
  }
  if (!o.open) f.push({ i: Array.from({ length: n }, (_, i) => n - 1 - i), c: o.backCap ?? o.cap ?? (typeof color === 'function' ? color(0, 0) : color) }, { i: Array.from({ length: n }, (_, i) => (sections.length - 1) * n + i), c: o.cap ?? (typeof color === 'function' ? color(sections.length - 2, 0) : color) })
  return finish(v, f, o, 24)
}
/** Rounded rectangle outline, k points per corner. */
export const rrect = (w, h, r, k = 4) => [[1, 1, 0], [-1, 1, 90], [-1, -1, 180], [1, -1, 270]].flatMap(([x, y, a]) => Array.from({ length: k + 1 }, (_, i) => { const t = (a + (90 * i) / k) * R; return [x * (w / 2 - r) + Math.cos(t) * r, y * (h / 2 - r) + Math.sin(t) * r] }))
export const ngon = (r, n, phase = 0) => Array.from({ length: n }, (_, i) => [Math.cos((phase + (i * 360) / n) * R) * r, Math.sin((phase + (i * 360) / n) * R) * r])

/** Flat paint on a surface: convex outline, faces +Z, lifted a hair. */
export const paint = (outline, color, o = {}) => {
  let p = outline; if (area2(p) < 0) p = [...p].reverse()
  return finish(p.map(([x, y]) => [x, y, 0.006]), ears(p).map((i) => ({ i, c: color })), { ...o, thin: true }, 50)
}
function clip(poly, a, b, c) { // keep a x + b y <= c
  const out = []
  poly.forEach((p, i) => {
    const q = poly[(i + 1) % poly.length], d = a * p[0] + b * p[1] - c, e = a * q[0] + b * q[1] - c
    if (d <= 0) out.push(p)
    if (d * e < 0) out.push([p[0] + ((q[0] - p[0]) * d) / (d - e), p[1] + ((q[1] - p[1]) * d) / (d - e)])
  })
  return out
}
/** Slanted warning stripes in a w x h field. */
export const hazard = (w, h, step, a, b, o = {}) => {
  const out = []
  for (let x = -w / 2 - h; x < w / 2 + h; x += step) for (const [k, col] of [[0, a], [1, b]]) {
    if (!col) continue
    const s = x + (k * step) / 2
    let p = [[-w / 2, -h / 2], [w / 2, -h / 2], [w / 2, h / 2], [-w / 2, h / 2]]
    p = clip(p, -1, 1, -s); p = clip(p, 1, -1, s + step / 2)
    if (p.length > 2) out.push(paint(p, col))
  }
  return put(out, o)
}
/** Ink line on a surface (seam, scratch, stitch, letter). */
export const line = (pts, o = {}) => put([{ v: pts, f: [], line: { w: o.w ?? 1.2, c: o.c ?? null, dash: o.dash, closed: o.closed } }], o)
const STROKES = { // 4 x 6 grid
  '0': [[0, 0, 4, 0, 4, 6, 0, 6, 0, 0]], '1': [[1, 5, 2, 6, 2, 0]], '2': [[0, 6, 4, 6, 4, 3, 0, 3, 0, 0, 4, 0]], '3': [[0, 6, 4, 6, 4, 0, 0, 0], [1, 3, 4, 3]],
  '4': [[0, 6, 0, 3, 4, 3], [4, 6, 4, 0]], '5': [[4, 6, 0, 6, 0, 3, 4, 3, 4, 0, 0, 0]], '6': [[4, 6, 0, 6, 0, 0, 4, 0, 4, 3, 0, 3]], '7': [[0, 6, 4, 6, 2, 0]],
  '8': [[0, 0, 4, 0, 4, 6, 0, 6, 0, 0], [0, 3, 4, 3]], '9': [[4, 3, 0, 3, 0, 6, 4, 6, 4, 0, 0, 0]], '-': [[1, 3, 3, 3]], B: [[0, 0, 0, 6, 3, 6, 4, 5, 3, 3, 0, 3], [3, 3, 4, 2, 4, 1, 3, 0, 0, 0]],
  S: [[4, 6, 0, 6, 0, 3, 4, 3, 4, 0, 0, 0]], P: [[0, 0, 0, 6, 4, 6, 4, 3, 0, 3]], R: [[0, 0, 0, 6, 4, 6, 4, 3, 0, 3], [2, 3, 4, 0]], H: [[0, 0, 0, 6], [4, 0, 4, 6], [0, 3, 4, 3]], A: [[0, 0, 0, 4, 2, 6, 4, 4, 4, 0], [0, 2, 4, 2]],
  E: [[4, 6, 0, 6, 0, 0, 4, 0], [0, 3, 3, 3]], X: [[0, 0, 4, 6], [0, 6, 4, 0]], L: [[0, 6, 0, 0, 4, 0]], O: [[0, 0, 4, 0, 4, 6, 0, 6, 0, 0]], U: [[0, 6, 0, 0, 4, 0, 4, 6]], T: [[0, 6, 4, 6], [2, 6, 2, 0]], N: [[0, 0, 0, 6, 4, 0, 4, 6]], I: [[2, 0, 2, 6]], C: [[4, 6, 0, 6, 0, 0, 4, 0]],
}
/** Stencil letters, height h, centred on the origin of the XY plane. */
export const stencil = (text, h, color, o = {}) => {
  const s = h / 6, wide = text.length * 5.6 - 1.6
  return put([...text].flatMap((ch, k) => (STROKES[ch] ?? []).map((q) => line(Array.from({ length: q.length / 2 }, (_, i) => [(q[2 * i] + k * 5.6 - wide / 2) * s, (q[2 * i + 1] - 3) * s, 0.012]), { w: o.w ?? 2.4, c: color }))), o)
}
/** Bolt heads on a circle or at points, facing +Z. */
export const bolt = (r, color, o = {}) => cyl(r, r * 0.9, color, { sides: 6, bevel: r * 0.2, ...o })
export const bolts = (n, radius, r, color, o = {}) => put(ring(n, () => bolt(r, color, { at: [radius, 0, 0] })), o)
