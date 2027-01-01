// Ships: one-seat, flown lying down, same make as tools/model/glider.py (light plates on a dark frame, orange bands, outside tanks).
// Kept in all four so that Config/Flight and FlightService go on working: origin = middle of the physics box (6 x 5 x 12), ground at y = -3.4,
// seat at [0, 1.1, -0.5], legs are their own group (hidden in flight). +Z is the nose here; in Roblox the nose is -Z.
import { put, both, mirror, ring, box, lathe, cyl, cone, ball, hoop, band, smooth, tube, rod, beam, coil, plate, loft, rrect, ngon, paint, hazard, line, stencil, bolt, bolts } from './kit.mjs'

const P = { white: ['#d9d6ca', 'Weißblech'], steel: ['#8f979a', 'Graublech'], dark: ['#3a4046', 'Dunkelmetall'], orange: ['#cf6a2c', 'Warnorange'], glass: ['#a9d3dc', 'Glas'], glow: ['#ffc26e', 'Triebwerk, Lampen'] }
const rad = Math.PI / 180
const GROUND = -3.4

/** Hull out of eight-sided frames. rows: [z, half widths floor, side, deck, heights floor, lower edge, upper edge, deck], stern to nose. */
const frame = ([z, fl, side, deck, y0, y1, y2, y3], k = 0) => [[fl + k, y0 - k, z], [side + k, y1, z], [side + k, y2, z], [deck + k, y3 + k, z], [-deck - k, y3 + k, z], [-side - k, y2, z], [-side - k, y1, z], [-fl - k, y0 - k, z]]
const hull = (rows, colors, o = {}) => [
  ...rows.slice(0, -1).map((a, i) => loft([frame(a), frame(rows[i + 1])], (j, f) => (f === 7 || f === 0 || f === 6 ? (colors[i] === 'dark' ? 'dark' : 'steel') : colors[i]), { crease: 20, cap: 'dark', backCap: 'dark' })),
  ...rows.map((a, i) => (o.ribs?.[i] === 0 ? [] : loft([[-0.1, 0], [-0.07, 0.1], [0.07, 0.1], [0.1, 0]].map(([dz, k]) => frame([a[0] + dz, ...a.slice(1)], k)), 'dark', { crease: 24 }))),
]
/** Lies along Z, mouth of the bell to the stern. Returns nacelle, ring, bell with a hot core. */
const engine = (r, l, at, o = {}) => put([
  lathe([[0, 0, 'dark'], [r * 0.72, 0, 'dark'], [r * 0.9, l * 0.06, 'orange'], [r, l * 0.22, 'dark'], [r, l * 0.27], [r * 1.14, l * 0.29], [r * 1.14, l * 0.37], [r, l * 0.39, 'white'], [r, l * 0.9, 'dark'], [r * 0.8, l, 'dark'], [0, l]], 'white', { sides: 12, crease: 16 }),
  lathe([[0, 0.1], [r * 0.62, 0.1], [r * 0.56, -r * 0.16, 'steel'], [r * 0.7, -r * 0.55, 'steel'], [r * 0.9, -r * 1.22, 'dark'], [r * 0.92, -r * 1.3], [r * 0.84, -r * 1.3, 'dark'], [r * 0.6, -r * 0.6, 'dark'], [r * 0.5, -r * 0.3, 'glow'], [0, -r * 0.34]], 'dark', { sides: 22, crease: 24 }),
  ring(6, () => beam([r * 0.62, 0, -r * 0.3], [r * 0.95, 0, -r * 1.18], r * 0.09, 'dark'), { from: 30, to: 390 }), lathe([[0, -r * 0.3], [r * 0.24, -r * 0.3, 'dark'], [r * 0.24, -r * 0.62], [0, -r * 0.95]].reverse(), 'dark', { sides: 8 }),
], { at, ...o })
/** Round tank with an orange band and two dark hoops, along Z. */
const tank = (r, l, at, o = {}) => put([
  lathe([[0, -l / 2, 'dark'], [r * 0.3, -l / 2, 'dark'], [r * 0.3, -l / 2 + r * 0.16, 'white'], [r * 0.62, -l / 2 + r * 0.24], [r * 0.9, -l / 2 + r * 0.56], [r, -l / 2 + r, 'white'], [r, l * 0.06, 'orange'], [r, l * 0.2, 'white'], [r, l / 2 - r], [r * 0.9, l / 2 - r * 0.56], [r * 0.62, l / 2 - r * 0.2], [0, l / 2]], 'white', { sides: 18, crease: 20 }),
  ...[-0.24, 0.3].map((t) => band(r * 0.98, r * 1.1, r * 0.26, 'dark', { at: [0, 0, l * t], sides: 18 })),
], { at, ...o })
/** Flat wing between two outlines [[x, y, z] ...] (root, tip), front edge orange if wanted. */
const wing = (root, tip, color = 'white') => loft([tip, root], (j, f) => (typeof color === 'function' ? color(f) : color), { crease: 20 })
const leg = (x, z, reach = 0.95, l = 1.42) => {
  const top = [x, -l, z], foot = [x + reach, GROUND + 0.34, z + (z > 0 ? 0.35 : -0.35)], mid = top.map((q, i) => (q + foot[i]) / 2)
  return [box([0.95, 0.5, 1.2], 'dark', { at: [x, -l - 0.05, z], bevel: 0.1 }), rod(top, mid, 0.27, 'white', { sides: 8 }), rod([0, 1, 2].map((i) => mid[i] + (top[i] - mid[i]) * 0.16), [0, 1, 2].map((i) => mid[i] - (top[i] - mid[i]) * 0.12), 0.34, 'orange', { sides: 8 }), rod(mid, foot, 0.15, 'steel', { sides: 8 }), rod([x, -l, z + (z > 0 ? -0.9 : 0.9)], [0, 1, 2].map((i) => mid[i] + (foot[i] - mid[i]) * 0.3), 0.09, 'dark', { sides: 6 }),
    lathe([[0, 0, 'dark'], [0.72, 0, 'steel'], [0.72, 0.13], [0.26, 0.38, 'dark'], [0, 0.46]], 'steel', { axis: 'y', sides: 10, at: [foot[0], GROUND, foot[2]] })]
}
const legs = (x, front, back, reach, l) => both([leg(x, front, reach, l), leg(x + 0.2, back, reach, l)])
/** Open seat with screen, windscreen and roll bar. w = half width at the rim, y = height of the rim, from z0 (stern) to z1 (bow). */
const cockpit = (w, y, z0, z1, o = {}) => {
  const c = 0.42, h = o.high ?? 1.25, t = [[w - c, z0], [w, z0 + c], [w, z1 - c], [w - c, z1], [c - w, z1], [-w, z1 - c], [-w, z0 + c], [c - w, z0]]
  const low = [[-w, y + 0.1, z1 - 1.1], [-w * 0.62, y + 0.08, z1 + 0.05], [w * 0.62, y + 0.08, z1 + 0.05], [w, y + 0.1, z1 - 1.1]], up = [[-w * 0.94, y + h * 0.72, z1 - 1.66], [-w * 0.54, y + h, z1 - 0.72], [w * 0.54, y + h, z1 - 0.72], [w * 0.94, y + h * 0.72, z1 - 1.66]]
  return [
    plate(t.map(([x, z]) => [x * 0.97, -z * 0.985]), 0.06, 'dark', { rot: [-90, 0, 0], at: [0, y + 0.03, 0], bevel: 0 }), tube(t.map(([x, z]) => [x, y + 0.06, z]), 0.15, 'dark', { closed: true, sides: 8 }),
    box([1.5, 1.5, 0.34], 'dark', { at: [0, y + 0.62, z0 + 0.62], rot: [-8, 0, 0], bevel: 0.1 }), box([1.16, 1.2, 0.2], 'orange', { at: [0, y + 0.6, z0 + 0.84], rot: [-8, 0, 0], bevel: 0.07 }), box([1.4, 0.3, 1.2], 'orange', { at: [0, y + 0.14, z0 + 1.36], bevel: 0.08 }),
    box([w * 1.5, 0.5, 0.5], 'dark', { at: [0, y + 0.28, z1 - 0.34], rot: [24, 0, 0], bevel: 0.08 }), box([0.9, 0.26, 0.06], 'glow', { at: [0, y + 0.42, z1 - 0.58], rot: [24, 0, 0], bevel: 0.01 }),
    ...[0, 1, 2].map((i) => ({ v: [low[i], low[i + 1], up[i + 1], up[i]], f: [{ i: [0, 1, 2], c: 'glass' }, { i: [0, 2, 3], c: 'glass' }], crease: 90, two: true })),
    ...low.map((p, i) => rod(p, up[i], 0.07, 'dark', { sides: 6 })), ...[0, 1, 2].flatMap((i) => [rod(up[i], up[i + 1], 0.08, 'dark', { sides: 6 }), rod(low[i], low[i + 1], 0.1, 'dark', { sides: 6 })]),
    line([[w * 0.3, y + 0.5, z1 - 0.2], [w * 0.06, y + 0.95, z1 - 0.55]], { w: 3, c: '#f2fbfd' }), line([[w * 0.42, y + 0.55, z1 - 0.24], [w * 0.28, y + 0.82, z1 - 0.46]], { w: 3, c: '#f2fbfd' }),
    tube([[-w * 0.88, y, z0 - 0.1], [-w * 0.82, y + 0.95, z0 - 0.14], [-w * 0.5, y + 1.42, z0 - 0.16], [w * 0.5, y + 1.42, z0 - 0.16], [w * 0.82, y + 0.95, z0 - 0.14], [w * 0.88, y, z0 - 0.1]], 0.13, 'orange', { sides: 8 }), both(rod([w * 0.4, y + 1.36, z0 - 0.16], [w * 0.5, y + 0.1, z0 - 1.1], 0.07, 'steel', { sides: 6 })),
  ]
}
const lamp = (r, at, o = {}) => put([cyl(r * 1.24, 0.3, 'dark', { sides: 18 }), cyl(r, 0.06, 'glow', { at: [0, 0, 0.16], sides: 18 }), ...[-0.35, 0.35].map((x) => box([0.07, r * 2, 0.06], 'dark', { at: [x * r * 1.2, 0, 0.2], bevel: 0.01 }))], { at, ...o })
const aerial = (x, y, z) => [box([0.3, 0.36, 0.3], 'dark', { at: [x, y, z], bevel: 0.05 }), tube(smooth([[x, y + 0.1, z], [x + 0.05, y + 1.1, z - 0.3], [x + 0.12, y + 2.1, z - 1.0]], 5), (t) => 0.05 - 0.03 * t, 'dark', { sides: 6 })]
const hatch = (x, y, z, o = {}) => put([plate(rrect(1.15, 0.96, 0.12, 2), 0.1, 'steel', { bevel: 0.03 }), box([0.09, 0.38, 0.12], 'orange', { at: [-0.36, 0, 0.08], bevel: 0.02 }), ...[-0.26, 0.26].map((q) => box([0.16, 0.18, 0.12], 'dark', { at: [0.54, q, 0.04], bevel: 0.02 }))], { rot: [0, 90, 0], at: [x, y, z], ...o })
const scrapes = (pts) => pts.map(([x, y, z, dx, dy, dz]) => line([[x, y, z], [x + dx, y + dy, z + dz]], { w: 1.3 }))

const hopper = () => {
  // A short capsule on an open frame: one engine, two ball tanks, a ladder. The rocket everybody starts with.
  const body = hull([[-1.9, 1.35, 1.9, 1.5, -1.3, -0.75, 0.8, 1.3], [1.2, 1.5, 2.15, 1.7, -1.45, -0.8, 0.8, 1.35], [2.9, 1.2, 1.8, 1.3, -1.3, -0.75, 0.45, 0.9], [3.9, 0.75, 1.1, 0.75, -1.0, -0.6, 0.1, 0.32]], ['white', 'white', 'orange'])
  const truss = []
  const q = [[1.15, 0.9], [1.15, -0.95], [-1.15, -0.95], [-1.15, 0.9]], A = -2.0, B = -3.3, D = -4.5
  q.forEach(([x, y], i) => { const [u, v] = q[(i + 1) % 4]; truss.push(rod([x, y, A], [x * 0.9, y * 0.9, D], 0.1, 'steel', { sides: 6 }), rod([x, y, A], [u * 0.95, v * 0.95, B], 0.065, 'dark', { sides: 6 }), rod([x * 0.95, y * 0.95, B], [u * 0.9, v * 0.9, D], 0.065, 'dark', { sides: 6 }), rod([x * 0.95, y * 0.95, B], [u * 0.95, v * 0.95, B], 0.08, 'steel', { sides: 6 }), rod([x * 0.9, y * 0.9, D], [u * 0.9, v * 0.9, D], 0.1, 'orange', { sides: 6 })) })
  const balls = both([ball(0.88, 'white', { at: [1.72, 0.05, -3.2], rings: 10, sides: 18, crease: 24 }), hoop(0.89, 0.07, 'orange', { axis: 'x', at: [1.72, 0.05, -3.2], rings: 6, sides: 24 }), cyl(0.16, 0.3, 'dark', { axis: 'y', at: [1.72, 0.95, -3.2] }), tube(smooth([[1.72, 1.06, -3.2], [1.6, 1.3, -2.8], [1.3, 1.2, -2.0]], 5), 0.07, 'steel', { sides: 6 }), beam([0.9, -0.5, -3.2], [1.5, -0.4, -3.2], 0.16, 'dark')])
  const motor = [engine(0.95, 1.9, [0, 0, -4.9]), cyl(0.5, 1.2, 'dark', { at: [0, 0, -2.6] })]
  const more = [
    lamp(0.4, [0, -0.34, 3.96]), both(hatch(2.12, 0.02, 0.2)), aerial(1.3, 1.5, -1.5), stencil('S-0', 0.62, 'dark', { at: [2.04, 0.05, -1.1], rot: [0, 84, 0] }), stencil('S-0', 0.62, 'dark', { at: [-2.04, 0.05, -1.1], rot: [0, -84, 0] }),
    plate([[-0.3, -0.28], [0.34, -0.3], [0.3, 0.3], [-0.26, 0.26]], 0.05, 'steel', { rot: [-68, 0, 8], at: [-0.55, 1.13, 2.1] }), // a patch
    ...[-0.4, 0.4].flatMap((x) => [rod([x + 2.9, -0.7, 0.2], [x + 3.2, -3.3, 0.2], 0.055, 'orange', { sides: 6 })]), ...[0, 1, 2, 3, 4].map((i) => { const t = 0.08 + i * 0.2; return rod([2.5 + 0.3 * t, -0.7 - 2.6 * t, 0.2], [3.3 + 0.3 * t, -0.7 - 2.6 * t, 0.2], 0.045, 'steel', { sides: 6 }) }), beam([2.0, -0.72, 0.2], [3.35, -0.72, 0.2], 0.16, 'dark'),
  ]
  return [body, truss, balls, motor, cockpit(1.55, 1.34, -1.7, 1.5, { high: 1.15 }), more, legs(1.3, 1.9, -1.3, 1.1)]
}

const HULL = [[-3.1, 1.5, 2.4, 1.7, -1.35, -0.8, 0.85, 1.6], [-1.45, 1.7, 2.7, 2.25, -1.6, -0.88, 0.92, 2.0], [2.45, 1.65, 2.5, 2.08, -1.55, -0.88, 0.76, 1.72], [4.1, 1.45, 2.1, 1.6, -1.42, -0.85, 0.46, 1.1], [5.45, 1.15, 1.6, 1.18, -1.2, -0.75, 0.16, 0.56], [6.2, 0.8, 1.05, 0.76, -0.95, -0.64, -0.1, 0.12]]
const stubWing = () => [
  wing([[2.3, 0.3, -0.9], [2.3, 0.66, -1.5], [2.3, 0.6, -3.35], [2.3, 0.36, -4.45], [2.3, 0.02, -3.35], [2.3, -0.04, -1.5]], [[4.3, 0.52, -2.1], [4.3, 0.74, -2.5], [4.3, 0.7, -3.75], [4.3, 0.56, -4.5], [4.3, 0.36, -3.75], [4.3, 0.32, -2.5]], (f) => (f === 2 || f === 3 ? 'orange' : f === 0 || f === 5 ? 'dark' : 'white')),
  put([plate([[-2.15, 0.35], [-2.5, 0.02], [-4.55, 0.02], [-4.8, 0.27], [-4.8, 1.2], [-2.75, 1.2], [-2.15, 0.8]].map(([z, y]) => [-z, y]), 0.24, 'white', { bevel: 0.05 }), plate([[2.74, 1.17], [4.8, 1.17], [4.8, 1.5], [4.55, 1.74], [3.5, 1.74]], 0.27, 'orange', { bevel: 0.05 })], { rot: [0, 90, 0], at: [4.36, 0, 0] }), box([0.14, 0.34, 0.1], 'glow', { at: [4.4, 0.9, -4.84], bevel: 0.02 }),
]
const scout = () => [ // the glider that flies today
  hull(HULL, ['white', 'white', 'white', 'white', 'orange']), both(engine(1.17, 2.7, [1.78, 0.1, -5.0])), both(tank(0.6, 3.0, [1.22, 1.98, -3.4])), both(tube([[1.22, 1.98, -4.9], [1.22, 1.9, -5.2], [0.95, 1.45, -5.2], [0.5, 1.2, -4.8]], 0.085, 'steel', { sides: 6 })),
  box([1.2, 2.1, 2.2], 'steel', { at: [0, 0.4, -3.85], bevel: 0.1 }), ...[0, 1, 2, 3].map((i) => box([0.86, 0.14, 0.1], 'dark', { at: [0, -0.2 + i * 0.26, -4.97], bevel: 0.02 })), box([0.66, 0.12, 0.1], 'glow', { at: [0, 1.16, -4.98], bevel: 0.02 }), box([1.02, 0.7, 1.5], 'dark', { at: [0, 1.78, -3.75], bevel: 0.09 }), cyl(0.4, 1.16, 'orange', { axis: 'x', at: [0, 2.1, -2.5], sides: 12 }),
  cockpit(1.9, 1.94, -1.25, 2.1), both(stubWing()), both([box([0.62, 0.24, 4.3], 'dark', { at: [2.72, -0.92, 0.75], bevel: 0.07 }), tube([[2.5, 1.45, 1.9], [2.66, 1.6, -0.3]], 0.06, 'orange', { sides: 6 }), hatch(2.64, 0, 0.4), stencil('S-1', 0.6, 'dark', { at: [2.67, 0.02, -0.72], rot: [0, 87, 0] })]), lamp(0.46, [0, -0.4, 6.3]), aerial(1.72, 2.1, -1.95), legs(1.3, 3.3, -2.2),
  scrapes([[1.3, 1.02, 4.5, 0.2, -0.05, 0.5], [0.9, 1.0, 4.6, 0.12, -0.05, 0.4]]),
]

const ranger = () => {
  // Scout hull with a longer nose, swept wings and two strap-on boosters beside the pilot's shoulders. Blunt ends and no fins: they must read as tanks, never as missiles.
  const H = [...HULL.slice(0, 4), [5.7, 1.1, 1.5, 1.05, -1.15, -0.72, 0.16, 0.56], [7.5, 0.6, 0.78, 0.5, -0.8, -0.55, -0.15, 0.02]]
  const booster = [
    lathe([[0, -3.5, 'dark'], [0.7, -3.5, 'dark'], [0.86, -3.3, 'orange'], [0.86, -2.7, 'white'], [0.86, 2.3, 'orange'], [0.86, 2.6, 'white'], [0.8, 2.95], [0.62, 3.24], [0.34, 3.42, 'dark'], [0.34, 3.56], [0, 3.56]], 'white', { sides: 16, crease: 16 }), ...[-1.9, 0.1, 1.9].map((z) => band(0.84, 0.95, 0.24, 'dark', { at: [0, 0, z], sides: 16 })),
    lathe([[0, 0.1], [0.5, 0.1], [0.44, -0.12, 'steel'], [0.56, -0.5, 'steel'], [0.74, -1.02, 'dark'], [0.66, -1.02, 'dark'], [0.42, -0.3, 'glow'], [0, -0.32]], 'dark', { sides: 18, at: [0, 0, -3.5] }), ring(4, () => box([0.1, 0.16, 3.6], 'dark', { at: [0.9, 0, -0.3], bevel: 0.03 }), { from: 45, to: 405 }),
    hatch(0.86, 0, 1.0).map((p) => put([p], { scale: 1 })[0]),
  ]
  const delta = [
    wing([[2.2, 0.16, 2.2], [2.2, 0.5, 1.3], [2.2, 0.55, -3.2], [2.2, 0.3, -4.6], [2.2, 0.0, -3.2], [2.2, -0.05, 1.3]], [[6.9, 0.3, -2.9], [6.9, 0.4, -3.2], [6.9, 0.42, -4.6], [6.9, 0.34, -5.2], [6.9, 0.24, -4.6], [6.9, 0.22, -3.2]], (f) => (f === 2 || f === 3 ? 'orange' : f === 0 || f === 5 ? 'dark' : 'white')),
    plate([[2.9, -0.5], [5.2, -0.5], [5.5, 0.5], [5.2, 2.0], [4.2, 2.0]], 0.2, 'white', { rot: [0, 90, 0], at: [6.95, 0.25, 0], bevel: 0.05 }), plate([[4.05, 1.7], [5.27, 1.7], [5.2, 2.05], [4.2, 2.05]], 0.26, 'orange', { rot: [0, 90, 0], at: [6.95, 0.25, 0], bevel: 0.04 }), box([0.16, 0.4, 0.12], 'glow', { at: [6.95, 0.6, -5.5], bevel: 0.02 }),
    box([0.5, 0.5, 2.6], 'dark', { at: [3.95, 0.72, -1.9], bevel: 0.1 }), box([0.5, 0.5, 0.5], 'dark', { at: [3.2, 1.3, -3.0], bevel: 0.1 }), rod([2.5, 1.4, -1.4], [3.6, 1.6, -1.4], 0.14, 'steel', { sides: 8 }), rod([2.1, 1.5, -2.9], [3.6, 1.7, -2.9], 0.14, 'steel', { sides: 8 }),
    line([[3.2, 0.52, -0.4], [6.2, 0.44, -3.3]], { w: 1.2 }), line([[4.9, 0.5, -2.5], [4.9, 0.5, -4.7]], { w: 1.2 }),
  ]
  const tail = put([plate([[2.2, 0], [5.3, 0], [6.3, 3.2], [5.2, 3.2]], 0.26, 'white', { bevel: 0.06 }), plate([[4.78, 2.66], [6.14, 2.66], [6.34, 3.3], [5.24, 3.3]], 0.32, 'orange', { bevel: 0.05 }), box([0.1, 0.1, 0.1], 'glow', { at: [6.3, 3.0, 0], bevel: 0.02 })], { rot: [0, 90, 0], at: [0, 1.5, 0] })
  return [
    hull(H, ['white', 'white', 'white', 'white', 'orange']), both(engine(1.1, 2.7, [1.2, 0.05, -5.0])), engine(0.72, 1.8, [0, 1.42, -4.7]), box([2.4, 1.3, 1.6], 'steel', { at: [0, 0.9, -3.4], bevel: 0.12 }), cockpit(1.9, 1.94, -1.25, 2.1), both(delta), both(put(booster, { at: [3.95, 1.78, -1.6] })), tail,
    both([tube([[2.5, 1.45, 1.9], [2.66, 1.6, -0.3]], 0.06, 'orange', { sides: 6 }), hatch(2.64, 0, 1.0), box([0.1, 0.1, 1.6], 'dark', { at: [1.0, 0.72, 5.1], rot: [16, -14, 0], bevel: 0.02 })]), lamp(0.36, [0, -0.45, 7.58]), rod([0, -0.1, 7.5], [0, 0.02, 9.1], 0.06, 'dark', { sides: 6 }), ball(0.1, 'orange', { at: [0, 0.02, 9.14], rings: 5, sides: 8 }), legs(1.3, 3.6, -2.2),
  ]
}

const cruiser = () => {
  // A wheel turns around the stern: living rooms on a ring, spokes, a dish. The pilot looks through the open wheel, never at it.
  const H = [[-6.6, 0.8, 1.1, 0.8, 0.6, 0.9, 1.9, 2.25], [-3.5, 0.95, 1.35, 1.0, 0.3, 0.7, 1.9, 2.3], [-2.9, 1.5, 2.3, 1.7, -1.35, -0.8, 0.85, 1.5], ...HULL.slice(1, 3), [4.5, 1.5, 2.1, 1.55, -1.42, -0.85, 0.42, 0.98], [6.0, 1.1, 1.5, 1.0, -1.15, -0.72, 0.1, 0.4], [7.0, 0.7, 0.9, 0.6, -0.85, -0.55, -0.16, 0.02]]
  const R = 4.05, Z = -4.9 // the lowest cabin stays above the ground plate
  const room = put([
    loft([[-0.74, 0.86], [-0.6, 1], [0.6, 1], [0.74, 0.86]].map(([z, k]) => [[0.58 * k, -0.9 * k], [0.74 * k, -0.6 * k], [0.74 * k, 0.6 * k], [0.58 * k, 0.9 * k], [-0.5 * k, 0.9 * k], [-0.62 * k, 0.6 * k], [-0.62 * k, -0.6 * k], [-0.5 * k, -0.9 * k]].map(([x, y]) => [x, y, z])), 'white', { crease: 24 }),
    box([1.44, 0.24, 1.56], 'orange', { at: [0.05, 0.48, 0], bevel: 0.04 }), ...[-0.34, 0.06].map((y) => box([0.06, 0.24, 0.5], 'glow', { at: [0.75, y, 0], bevel: 0.01 })), ...[-1, 1].map((s) => [0.0, -0.4].map((y) => box([0.34, 0.24, 0.06], 'glow', { at: [0.05, y, s * 0.745], bevel: 0.01 }))),
  ], { at: [R, 0, 0], scale: 0.84 })
  const wheel = put([
    hoop(R, 0.24, 'steel', { sides: 48, rings: 8 }), ring(8, () => room), ring(8, () => band(0.22, 0.33, 0.2, 'dark', { axis: 'y', at: [R, 0, 0], sides: 12 }), { from: 22.5, to: 382.5 }), ring(4, () => [tube([[0.9, 0, 0], [R - 0.5, 0, 0]], 0.15, 'white', { sides: 8 }), band(0.13, 0.24, 0.3, 'orange', { axis: 'x', at: [2.4, 0, 0], sides: 10 }), rod([1.3, 0, -0.6], [2.9, 0, 0], 0.06, 'dark', { sides: 6 }), rod([1.3, 0, 0.6], [2.9, 0, 0], 0.06, 'dark', { sides: 6 })], { from: 45, to: 405 }),
    lathe([[1.05, -0.7, 'dark'], [1.5, -0.7, 'white'], [1.62, -0.5], [1.62, 0.5, 'dark'], [1.5, 0.7], [1.05, 0.7], [1.05, -0.7]], 'white', { sides: 20 }), band(1.6, 1.68, 0.3, 'orange', { sides: 20 }), ring(20, () => box([0.12, 0.12, 0.16], 'dark', { at: [1.5, 0, 0.72], bevel: 0.02 })),
  ], { at: [0, 1.4, Z] })
  const stern = [engine(1.3, 2.2, [0, 1.42, -8.2], {}), ring(3, () => engine(0.62, 1.7, [1.5, 0, 0]), { from: 30, to: 390 }).map((p) => put([p], { at: [0, 1.42, -7.9] })[0]), cyl(1.9, 0.3, 'dark', { at: [0, 1.42, -6.55], sides: 12 })]
  const dish = put([lathe([[0, 0.0, 'white'], [0.5, 0.08], [1.0, 0.34], [1.34, 0.72], [1.34, 0.8], [0.96, 0.44, 'steel'], [0.46, 0.18], [0, 0.1]], 'white', { sides: 24 }), ring(3, () => rod([0.9, 0, 0.36], [0.06, 0, 1.2], 0.035, 'dark', { sides: 6 }), { from: 90, to: 450 }), ball(0.14, 'glow', { at: [0, 0, 1.2], rings: 6, sides: 10 }), cyl(0.3, 0.5, 'dark', { at: [0, 0, -0.2], sides: 12 })], { rot: [-52, -40, 0], at: [-1.75, 3.1, -2.2] })
  const panel = put([beam([0, 0, 0], [0.5, 0, 0], 0.14, 'dark'), ...[0, 1].map((i) => [box([1.36, 0.08, 1.7], 'dark', { at: [1.2 + i * 1.44, 0, 0], bevel: 0.02, faces: { top: 'orange' } }), ...[-0.34, 0.34].flatMap((x) => [-0.42, 0.42].map((z) => box([0.6, 0.04, 0.74], 'steel', { at: [1.2 + i * 1.44 + x, 0.05, z], bevel: 0.01 })))])], { rot: [0, 0, 12], at: [2.5, 0.2, 0.0] })
  return [
    hull(H, ['dark', 'white', 'white', 'white', 'white', 'white', 'orange']), wheel, stern, dish, rod([-1.3, 1.5, -2.2], [-1.7, 2.95, -2.2], 0.12, 'steel', { sides: 8 }), both(panel), cockpit(1.9, 1.94, -1.25, 2.1),
    both([tube([[2.5, 1.45, 1.9], [2.66, 1.6, -0.3]], 0.06, 'orange', { sides: 6 }), hatch(2.64, 0, 1.3), tank(0.5, 2.6, [2.28, 0.1, 4.4], { rot: [0, -12, 0] })]), lamp(0.4, [0, -0.45, 7.08]), aerial(1.72, 2.1, -1.95), legs(1.3, 3.6, -1.9),
  ]
}

const H = 'nicht getragen, der Spieler sitzt vorn im offenen Cockpit'
export default [
  { id: 'rocket_0', line: 'rocket', tier: 0, name: 'Hopper', parts: hopper, hold: H, moves: 'Beine klappen ein, Düse glüht, Antenne federt', hero: { yaw: 38, pitch: 18 }, pad: 215, bar: 2,
    brief: 'Die erste Rakete: eine kurze Kapsel, dahinter ein offenes Gitter mit einem Triebwerk und zwei Kugeltanks. Gleiche Bauart wie das jetzige Schiff, nur mit dem Nötigsten, geflickt und mit Leiter zum Einsteigen. Man sieht durch das Heck hindurch, daran erkennt man sie.',
    palette: P, notes: [{ at: [0, -0.34, 4.0], text: 'Suchlampe', side: 'l' }, { at: [0.3, 2.4, 1.0], text: 'Offenes Cockpit', side: 'l' }, { at: [2.3, 0.5, -3.0], text: 'Kugeltank', side: 'r' }, { at: [1.1, 0.8, -4.4], text: 'Offenes Gitterheck', side: 'r' }, { at: [3.2, -2.0, 0.2], text: 'Leiter', side: 'r' }] },
  { id: 'rocket_1', line: 'rocket', tier: 1, name: 'Scout', parts: scout, hold: H, moves: 'Beine klappen ein, Düsen glühen, Antenne federt', hero: { yaw: 38, pitch: 18 }, pad: 215, bar: 2,
    brief: 'Das ist das jetzige Schiff aus dem Spiel, das Jacob gelobt hat: Plattenrumpf, zwei Triebwerke, zwei Tanks auf dem Rücken, kurze Flügel. Es bleibt, wie es ist, und wird Stufe 1. Alle anderen Stufen sind aus denselben Teilen gebaut.',
    palette: P, plain: 'Kein neuer Bau nötig: tools/model/glider.py steht schon im Spiel.', notes: [{ at: [0, 2.9, 1.3], text: 'Cockpit mit Scheibe', side: 'l' }, { at: [1.4, 2.5, -3.4], text: 'Zwei Rückentanks', side: 'r' }, { at: [4.4, 1.0, -3.5], text: 'Kurzer Flügel', side: 'r' }, { at: [2.72, -0.8, 1.2], text: 'Trittbrett', side: 'r' }, { at: [0, -0.4, 6.4], text: 'Suchlampe', side: 'l' }] },
  { id: 'rocket_2', line: 'rocket', tier: 2, name: 'Ranger', feature: 'zwei große Zusatzraketen auf gepfeilten Flügeln.', parts: ranger, hold: H, moves: 'Beine klappen ein, beim Schub zünden die Zusatzraketen', hero: { yaw: 38, pitch: 18 }, pad: 215, bar: 2,
    brief: 'Ein Langstreckenschiff: längere Nase, breite gepfeilte Flügel, hohes Leitwerk und zwei Zusatzraketen mit eigenen Düsen. Die Bauart ist dieselbe wie beim Scout, Booster und Flügel sind sichtbar mit Streben angesteckt. Merkmal sind die Booster, die beim Schub mitzünden.',
    palette: P, notes: [{ at: [4.3, 2.5, 0.3], text: 'Zusatzrakete mit Streben', side: 'r' }, { at: [0.1, 4.2, -5.3], text: 'Hohes Leitwerk', side: 'r' }, { at: [6.9, 1.2, -4.0], text: 'Flügel mit Endplatte', side: 'r' }, { at: [0, 0.02, 9.1], text: 'Messfühler', side: 'l' }, { at: [0, 2.9, 1.3], text: 'Cockpit wie beim Scout', side: 'l' }] },
  { id: 'rocket_3', line: 'rocket', tier: 3, name: 'Ring Cruiser', feature: 'ein großes Wohnrad, das sich um das Heck dreht.', parts: cruiser, hold: H, moves: 'Wohnrad dreht sich (unterste Kabine bleibt über dem Boden), Schüssel folgt dem Ziel, Beine klappen ein', hero: { yaw: 42, pitch: 18 }, pad: 215, bar: 2,
    brief: 'Ein Fernreiseschiff: Um den schlanken Heckträger dreht sich ein Rad mit acht Kabinen, dahinter sitzen ein großes und drei kleine Triebwerke. Gleiche Platten, Ringe und Streben wie bei den kleineren Schiffen, dazu Richtschüssel und Solarflächen. Merkmal ist das Rad: Kabinenfenster leuchten, und der Pilot schaut nach vorn, ohne dass es im Weg ist.',
    palette: P, notes: [{ at: [0, 5.5, -4.4], text: 'Wohnrad mit acht Kabinen', side: 'l' }, { at: [-1.9, 3.3, -1.9], text: 'Richtschüssel', side: 'l' }, { at: [4.0, 0.7, 0.4], text: 'Solarfläche', side: 'r' }, { at: [1.9, 3.2, -4.8], text: 'Speiche', side: 'r' }, { at: [2.5, 0.2, 4.6], text: 'Seitentank', side: 'r' }] },
]
export const row = { yaw: 38, pitch: 16, bar: 5, gap: 30 }
