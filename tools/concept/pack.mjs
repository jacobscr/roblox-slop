// Backpacks: room for more aliens. One idea in six steps: a home on the back. Cloth first, then a frame, then glass houses.
// +Z is the outside, the side other players and the camera see; the wearer's back is at z = 0. Never wider than 2.7 studs (torso 2).
import { put, both, ring, box, lathe, cyl, cone, ball, hoop, band, smooth, tube, rod, beam, coil, plate, loft, rrect, ngon, paint, hazard, line, stencil, bolt, bolts } from './kit.mjs'

const P = { white: ['#d9d6ca', 'Weißblech'], dark: ['#3a4046', 'Dunkelmetall'], orange: ['#cf6a2c', 'Warnorange'], copper: ['#b0703f', 'Kupferdraht'], glass: ['#a9d3dc', 'Glas'], cloth: ['#b09a6c', 'Segeltuch'], leaf: ['#6f8f4e', 'Pflanzen'] }
const rad = Math.PI / 180

/** Two shoulder straps on the wearer's side. */
const straps = (top, bottom, x = 0.52, color = 'dark') => both([
  tube(smooth([[x, top, 0.02], [x, top + 0.06, -0.2], [x, top - 0.35, -0.42], [x + 0.04, (top + bottom) / 2, -0.46], [x + 0.1, bottom + 0.3, -0.3], [x + 0.12, bottom, 0.02]], 6), 0.045, color, { sides: 6, wide: 3.4 }),
  box([0.36, 0.14, 0.1], 'orange', { at: [x + 0.06, (top + bottom) / 2 - 0.25, -0.48], bevel: 0.02 }),
])
/** Soft bag: rounded sections stacked upwards. rows: [y, width, depth, dz] */
const bag = (rows, color, o = {}) => put(loft(rows.map(([y, w, d, dz = 0], j) => rrect(w, d, Math.min(w, d) * 0.36, 4).map(([x, z], i) => [x * (1 + 0.02 * Math.sin(i * 2.3 + j * 1.7)), y, -(z * (1 + 0.03 * Math.sin(i * 1.7 + j)) ) + d / 2 + dz])).map((r) => r), color, { crease: 34 }), o)
const buckle = (o) => put([box([0.2, 0.17, 0.07], 'orange', { bevel: 0.03 }), box([0.1, 0.07, 0.09], 'dark', { bevel: 0.015 })], o)

const sack = () => {
  const body = bag([[-1.02, 0.9, 0.6, 0.1], [-0.9, 1.36, 0.94, 0.02], [-0.5, 1.66, 1.14], [-0.05, 1.6, 1.1], [0.4, 1.28, 0.9, 0.04], [0.66, 0.78, 0.6, 0.14], [0.78, 0.46, 0.42, 0.2]], 'sack')
  const top = bag([[0.76, 0.44, 0.4, 0.2], [0.92, 0.74, 0.62, 0.1], [1.1, 0.96, 0.74, 0.04], [1.16, 0.8, 0.6, 0.11]], 'sack')
  const knot = [hoop(0.27, 0.07, 'rope', { axis: 'y', at: [0, 0.74, 0.41], rings: 6, sides: 20 }), hoop(0.28, 0.06, 'rope', { axis: 'y', at: [0, 0.84, 0.41], rot: [6, 0, 4], rings: 6, sides: 20 }), tube(smooth([[0.1, 0.78, 0.68], [0.3, 0.6, 0.86], [0.34, 0.3, 1.0], [0.28, 0.1, 1.06]], 5), 0.045, 'rope', { sides: 6 }), tube(smooth([[0, 0.78, 0.69], [-0.14, 0.58, 0.9], [-0.1, 0.36, 1.02]], 5), 0.045, 'rope', { sides: 6 }), ball(0.08, 'rope', { at: [0.28, 0.08, 1.07], rings: 5, sides: 8 }), ball(0.08, 'rope', { at: [-0.1, 0.33, 1.03], rings: 5, sides: 8 })]
  const patch = (w, h, c, o) => put([plate([[-w / 2, -h / 2], [w / 2 * 0.94, -h / 2 * 1.05], [w / 2, h / 2 * 0.92], [-w / 2 * 0.95, h / 2]], 0.05, c, { bevel: 0.015 }), ...[-1, 1].flatMap((s) => [-0.6, -0.2, 0.2, 0.6].map((t) => line([[t * w / 2, s * h * 0.42, 0.04], [t * w / 2 + 0.01, s * h * 0.62, 0.03]], { w: 2.2, c: 'rope' }))), ...[-1, 1].flatMap((s) => [-0.5, 0, 0.5].map((t) => line([[s * w * 0.42, t * h / 2, 0.04], [s * w * 0.6, t * h / 2, 0.03]], { w: 2.2, c: 'rope' })))], o)
  const can = put([lathe([[0, -0.2, 'dark'], [0.16, -0.2, 'tin'], [0.17, -0.17], [0.155, -0.14], [0.155, 0.14], [0.17, 0.17], [0.17, 0.2], [0.14, 0.2, 'tin'], [0.14, -0.1], [0, -0.1]], 'tin', { axis: 'y', sides: 18, gloss: 0.7 }), tube(smooth([[0.14, 0.1, 0], [0.3, 0.1, 0], [0.3, -0.1, 0], [0.14, -0.1, 0]], 4), 0.025, 'tin', { sides: 6 })], { at: [0.86, -0.16, 0.62], rot: [0, -20, -12] })
  const ropes = both(tube(smooth([[0.3, 0.72, 0.28], [0.56, 0.92, -0.1], [0.62, 0.5, -0.42], [0.66, -0.2, -0.44], [0.66, -0.8, -0.2], [0.55, -0.95, 0.3]], 6), 0.065, 'rope', { sides: 7 }))
  return [body, top, knot, patch(0.52, 0.46, 'orange', { at: [-0.36, -0.36, 1.14], rot: [-2, -5, 6] }), patch(0.36, 0.34, 'tin', { at: [0.36, -0.62, 1.1], rot: [9, 5, -8] }), can, tube([[0.74, 0.12, 0.6], [0.84, 0.04, 0.62]], 0.025, 'rope', { sides: 5 }), ropes]
}

const dayPack = () => {
  const body = bag([[-1.0, 1.3, 0.66, 0.02], [-0.92, 1.5, 0.78], [-0.3, 1.58, 0.84], [0.3, 1.52, 0.8], [0.66, 1.36, 0.68, 0.02], [0.78, 1.1, 0.5, 0.06]], 'cloth')
  const lid = [bag([[0.5, 1.62, 0.96, -0.02], [0.66, 1.6, 0.94, -0.02], [0.84, 1.4, 0.78, 0.02], [0.92, 1.0, 0.5, 0.1]], 'white'), box([0.5, 0.09, 0.1], 'dark', { at: [0, 0.92, 0.1], bevel: 0.03 })]
  const pocket = bag([[-0.86, 0.98, 0.3], [-0.78, 1.08, 0.36], [-0.36, 1.08, 0.36], [-0.2, 1.0, 0.28]], 'cloth', { at: [0, 0, 0.72] })
  const flap = [box([1.1, 0.16, 0.14], 'white', { at: [0, -0.24, 1.0], rot: [-14, 0, 0], bevel: 0.04 }), buckle({ at: [0, -0.36, 1.1] })]
  const bands = both([tube([[0.42, 0.72, 0.93], [0.42, 0.5, 0.94], [0.42, 0.36, 0.86], [0.42, 0.0, 0.86]], 0.03, 'dark', { sides: 6, wide: 3 }), buckle({ at: [0.42, 0.24, 0.88] })])
  const roll = put([cyl(0.25, 1.36, 'orange', { axis: 'x', sides: 18 }), both([cyl(0.18, 0.03, 'dark', { axis: 'x', at: [0.68, 0, 0], sides: 16 }), band(0.25, 0.28, 0.09, 'dark', { axis: 'x', at: [0.4, 0, 0], sides: 18 })])], { at: [0, -1.18, 0.42] })
  const bottle = put([lathe([[0, -0.34, 'dark'], [0.15, -0.34, 'dark'], [0.17, -0.3], [0.17, -0.08, 'white'], [0.16, -0.06], [0.16, 0.24], [0.1, 0.32, 'orange'], [0.1, 0.42], [0, 0.42]], 'white', { axis: 'y', sides: 16 })], { at: [0.9, -0.46, 0.4] })
  return [body, lid, pocket, flap, bands, roll, bottle, straps(0.66, -0.86)]
}

const framePack = () => {
  const bar = (p, c = 'white') => tube(smooth(p, 5), 0.07, c, { sides: 10 })
  const frame = [
    bar([[-0.74, -1.3, 0.0], [-0.74, -0.4, 0.02], [-0.74, 0.8, 0.0], [-0.7, 1.34, -0.06], [-0.46, 1.52, -0.1], [0, 1.56, -0.12], [0.46, 1.52, -0.1], [0.7, 1.34, -0.06], [0.74, 0.8, 0], [0.74, -0.4, 0.02], [0.74, -1.3, 0]]),
    ...[-0.95, -0.1, 0.72, 1.12].map((y) => tube([[-0.74, y, 0], [0.74, y, 0]], 0.05, 'dark', { sides: 8 })), both([tube([[0.74, -1.3, 0], [0.74, -1.3, 0.86]], 0.07, 'white', { sides: 10 }), rod([0.74, -0.6, 0.02], [0.74, -1.24, 0.74], 0.04, 'dark'), cyl(0.09, 0.12, 'orange', { at: [0.74, -1.3, 0.9] }), cyl(0.1, 0.12, 'orange', { axis: 'y', at: [0.74, 0.96, -0.01] })]), tube([[-0.74, -1.3, 0.82], [0.74, -1.3, 0.82]], 0.05, 'dark', { sides: 8 }),
    both(tube([[0.3, 1.5, -0.12], [0.3, 1.12, 0]], 0.04, 'dark', { sides: 8 })),
  ]
  const big = bag([[-0.62, 1.26, 0.72], [-0.54, 1.4, 0.84], [-0.1, 1.46, 0.9], [0.36, 1.38, 0.84], [0.5, 1.2, 0.7, 0.04]], 'cloth', { at: [0, 0.02, 0.06] })
  const top = bag([[0.46, 1.1, 0.56], [0.52, 1.26, 0.7], [0.88, 1.24, 0.68], [1.0, 1.04, 0.52, 0.04]], 'white', { at: [0, 0.02, 0.06] })
  const roll = put([cyl(0.3, 1.72, 'orange', { axis: 'x', sides: 20 }), both([line(Array.from({ length: 26 }, (_, i) => { const a = i * 0.5, r = 0.02 + i * 0.01; return [0.868, Math.cos(a) * r, Math.sin(a) * r] }), { w: 1.3 }), band(0.3, 0.33, 0.1, 'dark', { axis: 'x', at: [0.46, 0, 0], sides: 20 })])], { at: [0, -0.95, 0.48] })
  const side = both([bag([[-0.5, 0.3, 0.44], [-0.44, 0.38, 0.52], [0.02, 0.38, 0.52], [0.12, 0.3, 0.44]], 'cloth', { at: [0.88, 0, 0.18] }), box([0.42, 0.1, 0.58], 'white', { at: [0.88, 0.12, 0.44], bevel: 0.03 }), buckle({ at: [0.88, 0.02, 0.73] })])
  const bands = both([tube([[0.4, 0.94, 0.7], [0.4, 0.7, 0.8], [0.4, 0.44, 0.9], [0.4, 0, 0.99], [0.4, -0.54, 0.9]], 0.028, 'dark', { sides: 6, wide: 3 }), buckle({ at: [0.4, 0.1, 0.99] }), buckle({ at: [0.4, 0.74, 0.8] })])
  const pole = [tube([[-0.62, 1.1, 0.1], [-0.62, 2.0, 0.06]], 0.026, 'dark', { sides: 6 }), plate([[0, 0], [0.42, -0.08], [0.34, -0.2], [0.44, -0.34], [0, -0.3]], 0.03, 'orange', { at: [-0.6, 1.96, 0.06], bevel: 0.008 }), cyl(0.09, 0.14, 'dark', { axis: 'y', at: [-0.62, 1.12, 0.08] })]
  const lamp = put([cyl(0.1, 0.2, 'dark', { axis: 'y' }), cyl(0.075, 0.16, 'glow', { axis: 'y', at: [0, -0.15, 0] }), cyl(0.1, 0.05, 'dark', { axis: 'y', at: [0, -0.25, 0] })], { at: [0.74, 0.62, 0.16] })
  return [frame, big, top, roll, side, bands, pole, lamp, straps(0.72, -0.7)]
}

/** Little garden: mound, leaves and a glowing bud. */
const garden = (r, seed = 1, n = 7, tall = 0.5) => [
  lathe([[0, -0.1, 'dark'], [r, -0.1, 'leaf'], [r, 0], [r * 0.7, 0.07], [r * 0.3, 0.12], [0, 0.13]], 'leaf', { axis: 'y', sides: 16 }),
  ...Array.from({ length: n }, (_, i) => { const a = i * 2.4 + seed, l = tall * (0.65 + 0.35 * Math.abs(Math.sin(i * 1.9 + seed))), q = r * (0.15 + 0.5 * ((i * 0.37 + seed * 0.2) % 1)); return put([plate([[0, 0], [l * 0.12, l * 0.3], [l * 0.13, l * 0.62], [0, l], [-l * 0.13, l * 0.62], [-l * 0.12, l * 0.3]], 0.03, 'leaf', { bevel: 0.01 }), line([[0, 0.05, 0.022], [0, l * 0.9, 0.022]], { w: 1 })], { rot: [14 + 10 * Math.sin(i), a * 57, 8 * Math.cos(i * 3)], at: [Math.cos(a) * q, 0.08, Math.sin(a) * q] }) }),
]

const porthole = () => {
  const o = [[-0.5, -1.08], [0.5, -1.08], [0.92, -0.72], [0.98, 0.3], [0.66, 0.92], [0.3, 1.08], [-0.3, 1.08], [-0.66, 0.92], [-0.98, 0.3], [-0.92, -0.72]]
  const shell = [
    loft([[0, 0.9], [0.08, 1], [0.62, 1], [0.86, 0.84]].map(([z, k]) => o.map(([x, y]) => [x * k, y * k, z])), (j) => (j === 1 ? 'white' : 'white'), { crease: 24 }),
    loft([[0.5, 1.035], [0.62, 1.035]].map(([z, k]) => o.map(([x, y]) => [x * k, y * k, z])), 'dark', { crease: 30 }), both([bolt(0.05, 'dark', { at: [0.7, 0.34, 0.82] }), bolt(0.05, 'dark', { at: [0.62, -0.66, 0.84] })]),
  ]
  const r = 0.64, win = put([
    lathe([[r - 0.02, -0.14, 'dark'], [r + 0.16, -0.14, 'orange'], [r + 0.16, 0.08], [r + 0.11, 0.14, 'dark'], [r + 0.02, 0.14], [r, 0.1], [r, -0.06, 'dark'], [0, -0.1]], 'orange', { sides: 32 }), bolts(12, r + 0.075, 0.042, 'white', { at: [0, 0, 0.15] }),
    put(garden(0.4, 1, 8, 0.66), { at: [0, -0.44, 0.1], scale: [1.15, 1, 0.5] }), ball(0.085, 'glow', { at: [0.17, 0.12, 0.14], rings: 6, sides: 10 }), tube(smooth([[0.06, -0.36, 0.12], [0.12, -0.1, 0.16], [0.17, 0.08, 0.14]], 4), 0.02, 'leaf', { sides: 5 }), ball(0.06, 'glow', { at: [-0.22, -0.02, 0.16], rings: 6, sides: 10 }), tube(smooth([[-0.1, -0.36, 0.12], [-0.2, -0.2, 0.16], [-0.22, -0.05, 0.16]], 4), 0.018, 'leaf', { sides: 5 }),
    ball(r + 0.01, 'glass', { lat0: 0, lat1: 90, rings: 6, sides: 28, scale: [1, 1, 0.62], at: [0, 0, 0.12], crease: 80 }), line(Array.from({ length: 9 }, (_, i) => { const a = (112 + i * 6) * rad; return [Math.cos(a) * 0.47, Math.sin(a) * 0.47, 0.44] }), { w: 7, c: '#f2fbfd' }), line([[-0.42, 0.12, 0.44], [-0.43, 0.06, 0.44]], { w: 7, c: '#f2fbfd' }),
    put([box([0.16, 0.5, 0.16], 'dark', { bevel: 0.03 }), cyl(0.06, 0.6, 'white', { axis: 'y', sides: 10 })], { at: [-r - 0.2, 0, 0.0] }), put([box([0.14, 0.3, 0.14], 'dark', { bevel: 0.03 }), box([0.1, 0.16, 0.2], 'orange', { at: [0.02, 0, 0.06], bevel: 0.03 })], { at: [r + 0.2, 0, 0.0] }),
  ], { at: [0, 0, 0.9] })
  const extra = [
    both(put([lathe([[0, -0.5, 'white'], [0.12, -0.48], [0.17, -0.38], [0.17, -0.06, 'orange'], [0.17, 0.08, 'white'], [0.17, 0.36], [0.12, 0.47], [0, 0.5]], 'white', { axis: 'y', sides: 16 }), band(0.17, 0.195, 0.05, 'dark', { axis: 'y', at: [0, 0.22, 0], sides: 16 }), band(0.17, 0.195, 0.05, 'dark', { axis: 'y', at: [0, -0.24, 0], sides: 16 }), tube(smooth([[0, 0.48, 0], [-0.02, 0.64, 0], [-0.16, 0.72, 0]], 4), 0.035, 'dark', { sides: 6 })], { at: [1.1, -0.2, 0.34] })),
    box([0.7, 0.16, 0.5], 'dark', { at: [0, 1.1, 0.36], bevel: 0.05 }), box([0.34, 0.14, 0.24], 'white', { at: [-0.1, 1.22, 0.36], bevel: 0.04 }), tube([[0.2, 1.14, 0.36], [0.24, 1.85, 0.34]], 0.025, 'dark', { sides: 6 }), ball(0.06, 'orange', { at: [0.24, 1.88, 0.34], rings: 6, sides: 10 }),
    box([1.0, 0.18, 0.7], 'dark', { at: [0, -1.1, 0.4], bevel: 0.05 }), ...[-0.3, 0, 0.3].map((x) => box([0.16, 0.12, 0.08], 'orange', { at: [x, -1.1, 0.76], bevel: 0.02 })),
  ]
  return put([shell, win, extra, straps(0.7, -0.8)], { scale: 0.97 })
}

const carousel = () => {
  const c = [0, 0.08, 0.84], R = 0.95, n = 6
  const pod = (i) => put([ // always hangs upright, like a cabin on a big wheel
    lathe([[0, -0.3, 'dark'], [0.17, -0.3, 'dark'], [0.25, -0.24, 'white'], [0.285, -0.12, 'orange'], [0.285, -0.06, 'dark'], [0.26, -0.05]], 'white', { axis: 'y', sides: 18 }), put(garden(0.23, i * 1.3, 4, 0.26), { at: [0, -0.04, 0] }), ball(0.05, 'glow', { at: [0.06 * Math.cos(i), 0.1, 0.06], rings: 5, sides: 8 }),
    ball(0.265, 'glass', { axis: 'y', lat0: 0, lat1: 90, rings: 5, sides: 18, scale: [1, 1.05, 1], at: [0, -0.05, 0], crease: 80 }), cyl(0.085, 0.09, 'dark', { axis: 'y', at: [0, 0.25, 0], sides: 12 }), ring(3, () => tube(smooth([[0.27, -0.05, 0], [0.22, 0.12, 0], [0.06, 0.24, 0]], 4), 0.02, 'white', { sides: 5 }), { axis: 1, from: 30, to: 390 }),
    line([[-0.16, 0.02, 0.2], [-0.13, 0.1, 0.17]], { w: 4, c: '#f2fbfd' }),
  ])
  const wheel = put([
    ring(n, () => [both(beam([0.2, 0, -0.1], [R, 0, -0.1], 0.07, 'white')).slice(0, 1), plate([[0.16, -0.14], [R - 0.06, -0.06], [R - 0.06, 0.06], [0.16, 0.14]], 0.07, 'white', { at: [0, 0, -0.1], bevel: 0.02 }), cyl(0.08, 0.5, 'dark', { at: [R, 0, -0.06], sides: 12 })], { from: 90, to: 450 }),
    lathe([[R - 0.05, -0.16, 'dark'], [R + 0.03, -0.16, 'orange'], [R + 0.03, -0.06, 'dark'], [R - 0.05, -0.06, 'dark'], [R - 0.05, -0.16]], 'orange', { sides: 42 }), ring(30, () => box([0.07, 0.07, 0.08], 'dark', { at: [R + 0.05, 0, -0.11], bevel: 0.015 })),
    lathe([[0, -0.24, 'dark'], [0.3, -0.24, 'white'], [0.3, 0.02], [0.24, 0.1, 'dark'], [0.24, 0.13], [0.13, 0.15, 'glow'], [0, 0.18]], 'white', { sides: 20 }), bolts(6, 0.185, 0.03, 'white', { at: [0, 0, 0.15] }),
  ], { at: c })
  const pods = Array.from({ length: n }, (_, i) => { const a = (90 + i * 60) * rad; return put(pod(i), { at: [c[0] + Math.cos(a) * R, c[1] + Math.sin(a) * R, c[2] + 0.12] }) })
  const base = [ // slim back plate, so that the wheel makes the outline
    plate([[-0.34, -0.86], [0.34, -0.86], [0.56, -0.64], [0.56, 0.72], [0.34, 0.94], [-0.34, 0.94], [-0.56, 0.72], [-0.56, -0.64]], 0.36, 'white', { at: [0, 0, 0.2], bevel: 0.07 }), box([0.9, 0.1, 0.42], 'orange', { at: [0, -0.56, 0.2], bevel: 0.02 }), lathe([[0, 0.3, 'dark'], [0.4, 0.3, 'dark'], [0.4, 0.42], [0.28, 0.58, 'dark'], [0, 0.58]], 'dark', { at: [0, 0.08, 0], sides: 24 }),
    both([cyl(0.13, 0.7, 'white', { axis: 'y', at: [0.64, 0.06, 0.16], sides: 16 }), band(0.13, 0.15, 0.1, 'orange', { axis: 'y', at: [0.64, 0.24, 0.16], sides: 16 }), band(0.13, 0.15, 0.1, 'dark', { axis: 'y', at: [0.64, -0.14, 0.16], sides: 16 })]),
    put([cyl(0.12, 0.36, 'dark', { axis: 'x', sides: 14 }), ...[-0.09, 0, 0.09].map((x) => band(0.12, 0.155, 0.04, 'orange', { axis: 'x', at: [x, 0, 0], sides: 14 }))], { at: [0, -0.84, 0.46] }),
  ]
  return put([wheel, pods, base, straps(0.76, -0.8)], { scale: 1.0 })
}

const biosphere = () => {
  const silo = (r, l, y, x, z, seed, colors, tall) => put([
    lathe([[0, -0.3, 'dark'], [r * 0.7, -0.3, 'white'], [r + 0.03, -0.14], [r + 0.03, 0, 'orange'], [r + 0.06, 0.02], [r + 0.06, 0.1, 'dark'], [r + 0.02, 0.12], [0, 0.12]], 'white', { axis: 'y', sides: 24 }),
    put(garden(r * 0.9, seed, colors, tall), { at: [0, 0.18, 0] }), ball(0.055, 'glow', { at: [r * 0.3, tall * 0.9, r * 0.35], rings: 5, sides: 8 }), ball(0.045, 'glow', { at: [-r * 0.4, tall * 0.55 + 0.15, r * 0.4], rings: 5, sides: 8 }), ball(0.04, 'glow', { at: [-r * 0.05, tall * 1.25, r * 0.2], rings: 5, sides: 8 }),
    lathe([[r, 0.1], [r, l]], 'glass', { axis: 'y', sides: 24, two: false }), ball(r, 'glass', { axis: 'y', lat0: 0, lat1: 90, rings: 6, sides: 24, at: [0, l, 0], crease: 80 }),
    ring(6, () => tube([[r + 0.01, 0.1, 0], [r + 0.01, l, 0], ...[25, 50, 72].map((a) => [Math.cos(a * rad) * (r + 0.01), l + Math.sin(a * rad) * (r + 0.01), 0])], 0.024, 'white', { sides: 6 }), { axis: 1, from: 0, to: 360 }), hoop(r + 0.01, 0.03, 'white', { axis: 'y', at: [0, l, 0], rings: 6, sides: 24 }),
    lathe([[r * 0.42, l + r * 0.86, 'dark'], [r * 0.42, l + r * 0.95, 'orange'], [r * 0.3, l + r * 1.06], [0.06, l + r * 1.1, 'dark'], [0.05, l + r * 1.3], [0, l + r * 1.3]], 'orange', { axis: 'y', sides: 16 }),
    line([[-r * 0.62, 0.3, r * 0.8], [-r * 0.62, l * 0.8, r * 0.8]], { w: 5, c: '#f2fbfd' }), line([[-r * 0.62, l * 0.9, r * 0.8], [-r * 0.6, l * 0.98, r * 0.81]], { w: 5, c: '#f2fbfd' }),
  ], { at: [x, y, z] })
  const towers = [silo(0.5, 1.5, -0.12, 0, 0.66, 2, 11, 1.05), silo(0.34, 0.66, -0.3, 0.97, 0.5, 0.7, 7, 0.5), silo(0.34, 0.66, -0.3, -0.97, 0.5, 3.1, 6, 0.6)]
  const base = [
    plate([[-0.92, -1.18], [0.92, -1.18], [1.24, -0.94], [1.24, -0.56], [1.02, -0.4], [-1.02, -0.4], [-1.24, -0.56], [-1.24, -0.94]], 0.86, 'white', { at: [0, 0, 0.48], bevel: 0.08 }), box([2.1, 0.12, 0.94], 'orange', { at: [0, -0.5, 0.48], bevel: 0.03 }), box([1.9, 0.14, 0.9], 'dark', { at: [0, -1.18, 0.48], bevel: 0.04 }),
    box([0.72, 1.7, 0.18], 'white', { at: [0, 0.3, 0.09], bevel: 0.06 }), both([box([0.08, 1.5, 0.24], 'dark', { at: [0.3, 0.3, 0.1], bevel: 0.03 })]),
    put([ // round hatch in the middle
      lathe([[0.3, -0.06, 'dark'], [0.38, -0.06, 'orange'], [0.38, 0.06], [0.33, 0.1, 'dark'], [0.24, 0.1], [0.22, 0.03, 'glow'], [0, 0.05]], 'orange', { sides: 24 }), bolts(8, 0.285, 0.026, 'white', { at: [0, 0, 0.1] }), ring(3, () => beam([0, 0, 0.1], [0.24, 0, 0.1], 0.045, 'dark'), { from: 90, to: 450 }),
    ], { at: [0, -0.84, 0.93] }),
    both([ // louvres and pipes that keep the air moving; no round ones, two circles beside the hatch look like a face
put([box([0.42, 0.34, 0.1], 'dark', { bevel: 0.03 }), ...[-0.1, 0, 0.1].map((y) => box([0.36, 0.06, 0.08], 'white', { at: [0, y, 0.05], rot: [30, 0, 0], bevel: 0.01 }))], { at: [0.76, -0.84, 0.92] }), tube(smooth([[0.5, -0.74, 0.95], [0.56, -0.62, 1.1], [0.72, -0.5, 1.02], [0.86, -0.56, 0.86]], 5), 0.04, 'orange', { sides: 7 }),
      box([0.16, 0.1, 0.06], 'glow', { at: [1.08, -0.72, 0.92], bevel: 0.02 }),
    ]),
  ]
  const arm = put([ // folded loading arm
    cyl(0.1, 0.2, 'dark', { axis: 'x', at: [0, 0, 0] }), beam([0, 0, 0], [0, 0.72, -0.04], 0.09, 'white'), cyl(0.09, 0.2, 'orange', { axis: 'x', at: [0, 0.74, -0.04], sides: 12 }), beam([0.02, 0.74, -0.04], [0.02, 0.24, 0.3], 0.08, 'white'), cyl(0.07, 0.16, 'dark', { axis: 'x', at: [0.02, 0.22, 0.32] }), ...[-0.07, 0.07].map((x) => tube([[x, 0.2, 0.34], [x * 1.6, 0.08, 0.42], [x * 0.6, -0.04, 0.44]], 0.024, 'dark', { sides: 5 })),
  ], { at: [1.2, -0.42, 0.04], scale: 0.7 })
  return put([towers, base, arm, straps(0.9, -0.9)], { scale: 0.96 })
}

/** Plain figure, 5 studs tall, as a measure. Not a part of any pack. */
const figure = () => [box([1.96, 2, 0.96], 'dark', { bevel: 0.1 }), both([box([0.96, 2, 0.96], 'dark', { at: [1.48, 0, 0], bevel: 0.1 }), box([0.94, 2, 0.94], 'dark', { at: [0.49, -2, 0], bevel: 0.1 })]), cyl(0.6, 1.15, 'dark', { axis: 'y', at: [0, 1.6, 0], bevel: 0.16, sides: 24 })]

const H = 'auf dem Rücken, mit zwei Schultergurten'
export default [
  { id: 'pack_0', pad: 210, line: 'pack', tier: 0, name: 'Patched Sack', parts: sack, hold: 'auf dem Rücken, an zwei Seilen', moves: 'Blechtasse baumelt, Seilenden schwingen', hero: { yaw: 32, pitch: 12 },
    brief: 'Ein alter Jutesack, oben mit Seil zugebunden, geflickt mit Zeltstoff und einem Stück Blech. Baukasten-Stil in seiner ärmsten Form: Das Seil ist Verschluss und Schultergurt zugleich, eine Blechtasse hängt daran. Platz für 15 Tiere, mehr verspricht er auch nicht.',
    palette: { sack: ['#a88b5e', 'Jute'], rope: ['#d2bd8c', 'Seil, Garn'], orange: ['#cf6a2c', 'Zeltstoff'], tin: ['#a9aca6', 'Blech'], dark: P.dark },
    notes: [{ at: [0, 0.8, 0.7], text: 'Seil als Verschluss', side: 'l' }, { at: [-0.36, -0.36, 1.17], text: 'Flicken aus Zeltstoff', side: 'l' }, { at: [0.36, -0.62, 1.13], text: 'Blech, angenäht', side: 'r' }, { at: [0.9, -0.16, 0.7], text: 'Blechtasse', side: 'r' }] },
  { id: 'pack_1', pad: 210, line: 'pack', tier: 1, name: 'Day Pack', parts: dayPack, hold: H, moves: 'nichts, der Deckel klappt beim Verstauen auf', hero: { yaw: 32, pitch: 14 },
    brief: 'Ein ordentlicher Wanderrucksack aus Segeltuch mit weißem Regendeckel, Vortasche und aufgerollter Matte. Baukasten-Stil bei Stoff: orange Schnallen, sichtbare Gurte, alles austauschbar. Der Name passt schon und bleibt.',
    palette: { cloth: P.cloth, white: ['#d9d6ca', 'Regendeckel'], dark: ['#3a4046', 'Gurt, Gummi'], orange: P.orange },
    notes: [{ at: [0, 0.8, 0.85], text: 'Regendeckel', side: 'l' }, { at: [0.42, 0.28, 0.97], text: 'Orange Schnallen', side: 'r' }, { at: [0.9, -0.3, 0.55], text: 'Trinkflasche', side: 'r' }, { at: [0, -0.6, 1.08], text: 'Vortasche', side: 'l' }, { at: [-0.1, -1.18, 0.68], text: 'Aufgerollte Matte', side: 'l' }] },
  { id: 'pack_2', pad: 210, line: 'pack', tier: 2, name: 'Frame Pack', parts: framePack, hold: H, moves: 'Wimpel weht, Lampe schaukelt', hero: { yaw: 32, pitch: 12 },
    brief: 'Ein Expeditionsrucksack auf einem Rohrgestell, das über die Schultern hinausragt. Baukasten-Stil zum ersten Mal mit Metall: weißes Rohr, dunkle Querstreben, gestapelte Taschen, die man einzeln abnehmen kann. Gestell und Wimpel machen den Umriss.',
    palette: { cloth: P.cloth, white: ['#d9d6ca', 'Weißblech, Tuch'], dark: P.dark, orange: P.orange, glow: ['#ffe2a0', 'Lampe'] },
    notes: [{ at: [0, 1.55, -0.05], text: 'Rohrgestell', side: 'r' }, { at: [-0.4, 1.8, 0.08], text: 'Wimpel', side: 'l' }, { at: [0.74, 0.5, 0.25], text: 'Kleine Lampe', side: 'r' }, { at: [-0.88, -0.2, 0.7], text: 'Abnehmbare Seitentasche', side: 'l' }, { at: [0.5, -0.95, 0.78], text: 'Schlafmatte auf der Ablage', side: 'r' }] },
  { id: 'pack_3', pad: 210, line: 'pack', tier: 3, name: 'Porthole Pack', feature: 'ein großes Bullauge, durch das man die Tiere im Garten sieht.', parts: porthole, hold: H, moves: 'im Fenster bewegt sich das zuletzt gefangene Tier, Antenne federt', hero: { yaw: 32, pitch: 12 },
    brief: 'Eine Wohnkapsel für den Rücken: harte Schale aus weißem Blech, Druckring, zwei Lufttanks und ein großes Bullauge. Baukasten-Stil wie bei der Landekapsel der Rakete, mit Schrauben, Scharnier und Riegel. Merkmal ist das Fenster: Dahinter wächst ein kleiner Garten, und das letzte gefangene Tier schaut heraus.',
    palette: { white: P.white, dark: P.dark, orange: P.orange, glass: P.glass, leaf: P.leaf, glow: ['#c8ff9a', 'Leuchtknospe'] },
    notes: [{ at: [0, 0.1, 1.3], text: 'Gewölbtes Bullauge mit Garten', side: 'l' }, { at: [0.82, 0.05, 0.98], text: 'Riegel', side: 'r' }, { at: [1.1, -0.25, 0.5], text: 'Lufttank', side: 'r' }, { at: [-0.9, -0.3, 0.55], text: 'Druckring', side: 'l' }, { at: [0.22, 1.5, 0.35], text: 'Antenne', side: 'r' }] },
  { id: 'pack_4', pad: 210, line: 'pack', tier: 4, name: 'Carousel Pack', feature: 'ein Riesenrad aus sechs Glasgondeln, das sich langsam dreht.', parts: carousel, hold: H, moves: 'Rad dreht sich, die Gondeln bleiben aufrecht', hero: { yaw: 32, pitch: 12 },
    brief: 'Sechs Glasgondeln hängen an einem Rad, jede mit eigenem kleinen Garten. Baukasten-Stil mit Zahnkranz, Nabe, Antriebsmotor und zwei Batterien auf einer weißen Rückenplatte. Merkmal ist das Riesenrad: Es dreht beim Laufen langsam weiter, und jede Gondel bleibt aufrecht.',
    palette: { white: P.white, dark: P.dark, orange: P.orange, glass: P.glass, leaf: P.leaf, glow: ['#c8ff9a', 'Knospe, Nabe'] },
    notes: [{ at: [0, 1.05, 1.2], text: 'Glasgondel mit Garten', side: 'l' }, { at: [0, 0.08, 1.02], text: 'Nabe', side: 'l' }, { at: [0.93, 0.0, 0.76], text: 'Zahnkranz', side: 'r' }, { at: [0.66, 0.2, 0.3], text: 'Batterie', side: 'r' }, { at: [0.15, -0.84, 0.6], text: 'Antriebsmotor', side: 'r' }] },
  { id: 'pack_5', pad: 210, line: 'pack', tier: 5, name: 'Biosphere Pack', feature: 'drei Glastürme mit eigener leuchtender Wildnis.', parts: biosphere, hold: H, moves: 'Pflanzen wiegen sich, Lichter steigen auf, Ladearm klappt beim Verstauen aus', hero: { yaw: 30, pitch: 12 },
    brief: 'Ein Gewächshaus für 150 Tiere: drei Glastürme mit Rippen und Kuppeln, in jedem wächst eine eigene Wildnis. Baukasten-Stil als Prunkstück, mit Luftschleuse, Lüftungsgittern, Rohren, Ladearm und weißem Maschinenfuß. Merkmal sind die Türme, die bei Nacht von innen leuchten; breiter als Schultern plus ein Drittel wird der Rucksack nicht.',
    palette: { white: P.white, dark: P.dark, orange: P.orange, glass: P.glass, leaf: P.leaf, glow: ['#c8ff9a', 'Leuchtsporen'] },
    notes: [{ at: [0, 1.2, 1.2], text: 'Hauptturm mit Kuppel', side: 'l' }, { at: [0.86, 0.3, 0.84], text: 'Seitenturm', side: 'r' }, { at: [0, -0.8, 0.95], text: 'Luftschleuse', side: 'l' }, { at: [0.76, -0.8, 0.98], text: 'Lüftungsgitter', side: 'r' }, { at: [1.15, -0.02, 0.06], text: 'Ladearm, geklappt', side: 'r' }] },
]
export const row = { yaw: 30, pitch: 12, first: { name: 'Figur, 5 Studs', line: 'pack', palette: { dark: ['#8d9aa5', ''] }, parts: figure } }
