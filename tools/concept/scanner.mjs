// Scanner: finds aliens sooner. One idea in six steps: a box with a screen for the left hand, and above it an antenna that turns.
// +Z is the screen side, the side the player sees. Glow is teal here, warm on the beamers.
import { put, both, ring, box, lathe, cyl, cone, ball, hoop, band, smooth, tube, rod, beam, coil, plate, rrect, ngon, paint, hazard, line, stencil, bolt, bolts } from './kit.mjs'

const P = { white: ['#d9d6ca', 'Weißblech'], dark: ['#3a4046', 'Dunkelmetall'], orange: ['#cf6a2c', 'Warnorange'], copper: ['#b0703f', 'Kupferdraht'], mirror: ['#a4c4cf', 'Glas, Gitter'], foil: ['#cc9a3e', 'Goldfolie'] }
const G = (name) => ({ glow: ['#63f0d8', name] })
const rad = Math.PI / 180

/** Short handle under the box. */
const hold = (y, l = 0.95, o = {}) => put([
  lathe([[0, 0, 'dark'], [0.24, 0, 'white'], [0.24, 0.1, 'orange'], [0.2, 0.12], [0.2, 0.18, 'dark'], [0.14, 0.22], [0.14, l, 'dark'], [0.2, l + 0.04], [0.2, l + 0.14, 'dark'], [0.13, l + 0.2], [0, l + 0.2]], 'dark', { axis: 'y', sides: 20, scale: [1, -1, 1] }),
  Array.from({ length: Math.round((l - 0.28) / 0.13) }, (_, i) => hoop(0.15, 0.06, 'dark', { axis: 'y', rings: 8, sides: 20, flat: 1.1, at: [0, -0.34 - i * 0.13, 0] })),
], { at: [0, y, 0], ...o })
/** Round radar screen with a lit wedge, echoes and range rings, faces +Z. */
const screen = (r, o = {}) => {
  const arc = (q, a0, a1, n = 8) => Array.from({ length: n + 1 }, (_, i) => { const a = (a0 + ((a1 - a0) * i) / n) * rad; return [Math.cos(a) * q, Math.sin(a) * q] })
  return put([
    lathe([[r + 0.09, -0.06, o.ring ?? 'dark'], [r + 0.09, 0.07], [r + 0.05, 0.1], [r, 0.1], [r - 0.02, 0.02, 'dark'], [0, 0.02]], 'dark', { sides: 28 }),
    paint([[0, 0], ...arc(r * 0.94, 38, 84)], 'glow', { at: [0, 0, 0.022] }),
    ...[0.38, 0.68, 0.94].map((k) => line(arc(r * k, 0, 360, 24).map(([x, y]) => [x, y, 0.034]), { w: 1.6, c: 'glow' })), line([[-r * 0.94, 0, 0.034], [r * 0.94, 0, 0.034]], { w: 1, c: 'glow' }), line([[0, -r * 0.94, 0.034], [0, r * 0.94, 0.034]], { w: 1, c: 'glow' }),
    ...[[-0.45, 0.3], [0.3, -0.5], [-0.2, -0.35]].map(([x, y]) => paint(ngon(r * 0.085, 8), 'glow', { at: [x * r, y * r, 0.024] })),
  ], o)
}
const knob = (r, c, o) => put([cyl(r, 0.1, c, { sides: 12, at: [0, 0, 0.05] }), line([[0, 0, 0.115], [0, r * 0.8, 0.115]], { w: 2, c: '#f0ede2' })], o)

const tinDish = () => {
  const lid = put([ // pot lid as a dish, its knob points away
    lathe([[0, 0.1, 'tin'], [0.3, 0.13], [0.55, 0.22], [0.76, 0.36], [0.84, 0.36], [0.84, 0.41], [0.74, 0.41, 'tin'], [0.53, 0.27], [0.29, 0.18], [0, 0.15]], 'tin', { sides: 30, gloss: 0.9 }), hoop(0.52, 0.016, 'tin', { at: [0, 0, 0.275], rings: 6, sides: 30 }),
    lathe([[0, -0.14, 'dark'], [0.13, -0.12], [0.15, -0.04], [0.07, 0.02], [0.07, 0.12], [0, 0.12]], 'dark', { sides: 14 }),
    // a fork holds the receiver in the focus
    tube(smooth([[0, 0.74, 0.4], [0, 0.72, 0.66], [0, 0.5, 0.84], [0, 0.18, 0.84]], 5), 0.03, 'tin', { sides: 6 }), plate([[-0.09, 0.2], [-0.1, 0.04], [0.1, 0.04], [0.09, 0.2]], 0.03, 'tin', { at: [0, 0, 0.84] }), ...[-0.085, -0.028, 0.028, 0.085].map((x) => box([0.026, 0.3, 0.03], 'tin', { at: [x, -0.09, 0.84], bevel: 0.005 })),
    ball(0.085, 'glow', { at: [0, 0.03, 0.76], rings: 6 }), box([0.16, 0.13, 0.13], 'orange', { at: [0, 0.74, 0.43], bevel: 0.03 }),
  ], { rot: [-34, 24, 0], at: [0.02, 1.28, 0.1] })
  const mast = [tube([[0, 0.3, -0.06], [0.01, 1.24, 0.0]], 0.07, 'wood', { sides: 8 }), ...[0.5, 0.6].map((y) => hoop(0.08, 0.045, 'cloth', { axis: 'y', at: [0, y, -0.04], rot: [8, 0, 6], rings: 6, sides: 12 })), hoop(0.09, 0.06, 'orange', { axis: 'y', at: [0, 1.12, 0], rings: 6, sides: 12, rot: [0, 0, -12] })]
  const tin = [
    box([1.2, 0.72, 0.46], 'tin', { at: [0, -0.06, 0], bevel: 0.09 }), box([1.25, 0.1, 0.5], 'tin', { at: [0, 0.26, 0], bevel: 0.03 }), box([0.16, 0.84, 0.53], 'orange', { at: [-0.44, -0.05, 0], bevel: 0.02, rot: [0, 0, 3] }),
    // jam jar lid as a gauge
    put([cyl(0.22, 0.09, 'dark', { sides: 24 }), paint(ngon(0.175, 20), 'cloth', { at: [0, 0, 0.05] }), line([[0, -0.07, 0.07], [0.09, 0.09, 0.07]], { w: 3, c: 'orange' }), ...[30, 60, 90, 120, 150].map((a) => line([[Math.cos(a * rad) * 0.12, Math.sin(a * rad) * 0.12 - 0.02, 0.06], [Math.cos(a * rad) * 0.155, Math.sin(a * rad) * 0.155 - 0.02, 0.06]], { w: 1.6 }))], { at: [-0.1, -0.08, 0.26] }),
    ...[[0.26, 0.02], [0.44, -0.14]].map(([x, y], i) => put([lathe([[0, 0, 'orange'], [0.1, 0, i ? 'dark' : 'orange'], [0.085, 0.06], [0, 0.065]], 'orange', { sides: 11, crease: 20 })], { at: [x, y, 0.23] })), line([[0.3, 0.16, 0.236], [0.48, 0.1, 0.236], [0.5, 0.14, 0.236]], { w: 1.2 }),
  ]
  const wire = tube(smooth([[0.12, 1.06, 0.0], [0.5, 0.95, 0.08], [0.78, 0.6, 0.05], [0.74, 0.2, 0], [0.6, 0.04, 0]], 7), 0.03, 'orange', { sides: 6 })
  const grip = [cyl(0.125, 1.15, 'wood', { axis: 'y', at: [0, -0.95, 0], sides: 10 }), ...Array.from({ length: 5 }, (_, i) => hoop(0.135, 0.05, 'cloth', { axis: 'y', rings: 6, sides: 14, flat: 1.25, at: [0, -0.74 - i * 0.125, 0], rot: [10, 0, 8] })), box([0.36, 0.1, 0.36], 'orange', { at: [0, -0.45, 0], bevel: 0.03 })]
  return [lid, mast, tin, wire, grip]
}

const signalBox = () => {
  const ear = put([cyl(0.1, 0.12, 'dark', { axis: 'y', sides: 12 }), tube([[0, 0.04, 0], [0, 0.72, 0]], 0.04, 'dark', { sides: 8 }), tube([[0, 0.7, 0], [0, 1.32, 0]], 0.026, 'white', { sides: 8 }), cyl(0.052, 0.07, 'dark', { axis: 'y', at: [0, 0.72, 0] }), ball(0.085, 'orange', { at: [0, 1.38, 0], rings: 8, sides: 14 })], { rot: [0, 0, -30], at: [0.16, 0.5, -0.04] })
  const body = [
    box([1.16, 0.96, 0.44], 'white', { bevel: 0.08 }), box([1.22, 0.16, 0.5], 'dark', { at: [0, -0.42, 0], bevel: 0.04 }), box([1.22, 0.14, 0.5], 'dark', { at: [0, 0.42, 0], bevel: 0.04 }), box([0.62, 0.12, 0.26], 'dark', { at: [0, 0.52, -0.04], bevel: 0.03 }),
    screen(0.27, { at: [-0.19, 0.02, 0.24] }), knob(0.095, 'orange', { at: [0.36, 0.18, 0.22], rot: [0, 0, 40] }), knob(0.07, 'dark', { at: [0.36, -0.03, 0.22], rot: [0, 0, -50] }), ...[0, 1, 2].map((i) => box([0.24, 0.028, 0.03], 'dark', { at: [0.36, -0.16 - i * 0.06, 0.225], bevel: 0.008 })),
    both(tube([[0.58, 0.28, 0], [0.74, 0.22, 0], [0.74, -0.22, 0], [0.58, -0.28, 0]], 0.045, 'dark', { sides: 8 })), line([[-0.5, -0.24, 0.222], [-0.42, -0.31, 0.222]], { w: 1.3 }),
  ]
  return [both(ear), body, hold(-0.48)]
}

const yagi = () => {
  const comb = put([
    tube([[-1.16, 0, 0], [1.2, 0, 0]], 0.065, 'white', { sides: 4 }), ...[[-1.05, 0.72, 'dark'], [-0.55, 0.56, 'copper'], [-0.12, 0.47, 'dark'], [0.28, 0.41, 'dark'], [0.66, 0.35, 'dark'], [1.02, 0.29, 'dark']].map(([x, l, c]) => [tube([[x, -l, 0], [x, l, 0]], 0.034, c, { sides: 8 }), box([0.13, 0.15, 0.15], c === 'copper' ? 'orange' : 'dark', { at: [x, 0, 0], bevel: 0.03 }), both([]), ball(0.05, 'orange', { at: [x, l, 0], rings: 5, sides: 10 }), ball(0.05, 'orange', { at: [x, -l, 0], rings: 5, sides: 10 })]),
    tube(smooth([[-0.5, 0.05, 0.06], [-0.3, -0.24, 0.1], [-0.05, -0.4, 0.05]], 5), 0.028, 'copper', { sides: 6 }), box([0.3, 0.2, 0.2], 'white', { at: [0.08, -0.06, 0], bevel: 0.04 }),
  ], { rot: [0, 16, 12], at: [0, 1.48, -0.06] })
  const mast = [cyl(0.19, 0.16, 'dark', { axis: 'y', at: [0, 0.5, -0.06] }), cyl(0.075, 0.9, 'white', { axis: 'y', at: [0, 0.98, -0.06], sides: 12 }), cyl(0.11, 0.1, 'orange', { axis: 'y', at: [0, 0.68, -0.06], sides: 6 }), cyl(0.11, 0.16, 'dark', { axis: 'y', at: [0, 1.34, -0.06] })]
  const body = [
    plate([[-0.62, -0.34], [-0.52, -0.46], [0.52, -0.46], [0.62, -0.34], [0.62, 0.26], [0.44, 0.44], [-0.44, 0.44], [-0.62, 0.26]], 0.5, 'white', { bevel: 0.05 }), screen(0.3, { at: [0, 0.02, 0.27], ring: 'orange' }),
    both([box([0.16, 0.66, 0.34], 'dark', { at: [0.66, -0.06, 0], bevel: 0.04 }), ...[0.12, -0.02, -0.16].map((y) => box([0.18, 0.05, 0.36], 'orange', { at: [0.665, y - 0.04, 0], bevel: 0.01 })), bolt(0.035, 'dark', { at: [0.48, 0.28, 0.25] }), bolt(0.035, 'dark', { at: [0.48, -0.34, 0.25] })]),
    knob(0.06, 'dark', { at: [0.45, -0.05, 0.25] }), box([0.07, 0.12, 0.06], 'glow', { at: [-0.45, -0.02, 0.26], bevel: 0.01 }),
  ]
  return [comb, mast, body, hold(-0.46)]
}

const sweep = () => {
  // curved reflector bar like on a ship, with slats
  const a0 = 212, a1 = 328, R = 1.55, pt = (a, q = R) => [Math.cos(a * rad) * q, 0, Math.sin(a * rad) * q + 1.42]
  const ang = Array.from({ length: 13 }, (_, i) => a0 + ((a1 - a0) * i) / 12), edge = (i) => 0.34 - 0.16 * Math.abs((i - 6) / 6) ** 2
  const bar = put([
    ...[1, 0.5, 0, -0.5, -1].map((k) => tube(ang.map((a, i) => { const p = pt(a); return [p[0], k * edge(i), p[2] + 0.1 * k * k] }), k === 0 ? 0.035 : Math.abs(k) === 1 ? 0.05 : 0.026, Math.abs(k) === 1 ? 'orange' : 'white', { sides: 6 })),
    ...ang.filter((_, i) => i % 2 === 0).map((a, j) => { const p = pt(a), e = edge(j * 2); return tube([[p[0], -e, p[2] + 0.1], [p[0], 0, p[2]], [p[0], e, p[2] + 0.1]], 0.034, 'white', { sides: 6 }) }),
    // feed horn in front of it on a boom
    beam([0, -0.34, 0.0], [0, -0.3, 0.84], 0.09, 'dark'), put([box([0.24, 0.24, 0.18], 'white', { bevel: 0.04 }), plate(rrect(0.5, 0.3, 0.03, 1), 0.1, 'dark', { at: [0, 0, -0.14] }), box([0.4, 0.2, 0.05], 'glow', { at: [0, 0, -0.19], bevel: 0.01 })], { at: [0, -0.12, 0.86] }),
    both(rod([0.05, -0.33, 0.3], [0.66, -0.2, 0.06], 0.03, 'dark')), box([0.3, 0.16, 0.5], 'dark', { at: [0, -0.4, 0.08], bevel: 0.04 }),
  ], { rot: [0, 26, 0], at: [0, 1.5, -0.06] })
  const mast = [lathe([[0, 0.42, 'dark'], [0.36, 0.42, 'dark'], [0.36, 0.52, 'white'], [0.26, 0.64], [0.2, 0.84, 'orange'], [0.25, 0.86], [0.25, 0.94, 'dark'], [0.16, 0.96], [0.16, 1.12], [0, 1.12]], 'white', { axis: 'y', sides: 20 }), ring(6, () => box([0.07, 0.07, 0.07], 'dark', { at: [0.27, 0.9, 0], bevel: 0.015 }), { axis: 1 })].map((p) => put(p, { at: [0, 0, -0.06] }))
  const body = [
    plate([[-0.7, -0.3], [-0.5, -0.5], [0.5, -0.5], [0.7, -0.3], [0.7, 0.24], [0.5, 0.44], [-0.5, 0.44], [-0.7, 0.24]], 0.54, 'white', { bevel: 0.06 }), screen(0.36, { at: [0, -0.03, 0.29] }),
    put([...[-60, -30, 0, 30, 60].map((a) => box([0.15, 0.26, 0.045], 'dark', { at: [Math.sin(a * rad) * 0.5, Math.cos(a * rad) * 0.5, 0.12], rot: [18, 0, -a], bevel: 0.01 }))], { at: [0, -0.03, 0.26] }), // hood against the sun
    both([tube([[0.66, 0.2, 0.06], [0.9, 0.14, 0.06], [0.9, -0.34, 0.06], [0.64, -0.4, 0.06]], 0.06, 'dark', { sides: 8 }), tube([[0.9, 0.1, 0.06], [0.9, -0.3, 0.06]], 0.09, 'orange', { sides: 10 })]), ...[-0.52, -0.43].map((x) => box([0.06, 0.06, 0.05], 'glow', { at: [x, -0.34, 0.28], bevel: 0.01 })), knob(0.065, 'orange', { at: [0.5, -0.32, 0.26] }),
  ]
  return [bar, mast, body, hold(-0.5)]
}

const deepDish = () => {
  const n = 12, prof = [[0.16, 0], [0.5, 0.08], [0.86, 0.26], [1.2, 0.56]]
  const gore = (k) => { const w = (r) => Math.tan((180 / n) * rad) * r * 0.95; return prof.slice(0, -1).map(([r0, z0], i) => { const [r1, z1] = prof[i + 1], L = Math.hypot(r1 - r0, z1 - z0), t = Math.atan2(z1 - z0, r1 - r0) / rad
    return put([plate([[0, -w(r0)], [L * 0.99, -w(r1)], [L * 0.99, w(r1)], [0, w(r0)]], 0.045, i === 2 && k % 3 === 0 ? 'orange' : 'white', { bevel: 0.012, front: i === 1 ? 'mirror' : i === 2 && k % 3 === 0 ? 'orange' : 'white' })], { rot: [0, -t, 0], at: [r0, 0, z0] }) }) }
  const dish = put([
    ring(n, gore), ring(n, () => [tube([[0.12, 0, -0.07], [0.5, 0, 0.0], [0.88, 0, 0.19], [1.26, 0, 0.56]], 0.03, 'dark', { sides: 6 }), ball(0.055, 'dark', { at: [1.27, 0, 0.57], rings: 5, sides: 8 })], { from: 15, to: 375 }),
    cyl(0.24, 0.16, 'dark', { at: [0, 0, 0.0] }), ring(3, () => tube([[0.84, 0, 0.3], [0.16, 0, 1.14]], 0.032, 'dark', { sides: 6 }), { from: 90, to: 450 }),
    lathe([[0, 1.0, 'dark'], [0.11, 1.0, 'white'], [0.19, 1.1], [0.19, 1.22, 'orange'], [0.15, 1.28], [0.08, 1.3], [0, 1.3]], 'white', { sides: 18 }), ball(0.105, 'glow', { at: [0, 0, 1.0], rings: 6 }), cyl(0.045, 0.4, 'copper', { at: [0, 0, 0.22] }),
    put([cyl(0.2, 0.4, 'white', { sides: 16 }), band(0.2, 0.22, 0.09, 'orange', { sides: 16 })], { at: [0, 0, -0.34] }),
  ], { rot: [-30, 22, 0], at: [0, 1.98, 0.02] })
  const mount = [
    lathe([[0, 0.4, 'dark'], [0.4, 0.4, 'dark'], [0.4, 0.52, 'white'], [0.3, 0.6], [0.3, 0.76, 'dark'], [0, 0.76]], 'white', { axis: 'y', sides: 20 }), ring(16, () => box([0.08, 0.08, 0.055], 'dark', { at: [0.41, 0.46, 0], bevel: 0.01 }), { axis: 1 }),
    both([tube([[0.2, 0.74, 0], [0.44, 1.1, 0], [0.44, 1.72, -0.12]], 0.075, 'white', { sides: 4 }), cyl(0.15, 0.12, 'dark', { axis: 'x', at: [0.46, 1.72, -0.12] }), cyl(0.08, 0.18, 'orange', { axis: 'x', at: [0.49, 1.72, -0.12], sides: 6 })]), beam([-0.44, 1.72, -0.12], [0.44, 1.72, -0.12], 0.12, 'dark'),
  ]
  const body = [
    box([1.1, 0.96, 0.58], 'white', { at: [0, -0.06, 0], bevel: 0.07 }), screen(0.33, { at: [0, 0, 0.31], ring: 'orange' }), box([1.16, 0.12, 0.64], 'dark', { at: [0, -0.5, 0], bevel: 0.03 }), box([1.16, 0.1, 0.64], 'dark', { at: [0, 0.4, 0], bevel: 0.03 }),
    both([put([lathe([[0, -0.42, 'white'], [0.13, -0.4], [0.19, -0.3], [0.19, -0.06, 'orange'], [0.19, 0.06, 'white'], [0.19, 0.3], [0.13, 0.4], [0, 0.42]], 'white', { axis: 'y', sides: 16 }), band(0.19, 0.21, 0.04, 'dark', { axis: 'y', at: [0, 0.18, 0], sides: 16 }), band(0.19, 0.21, 0.04, 'dark', { axis: 'y', at: [0, -0.18, 0], sides: 16 })], { at: [0.74, -0.06, 0] }), tube(smooth([[0.74, 0.34, 0], [0.72, 0.56, 0], [0.5, 0.62, 0], [0.34, 0.56, 0]], 5), 0.035, 'copper', { sides: 6 }), box([0.1, 0.05, 0.05], 'glow', { at: [0.43, -0.34, 0.3], bevel: 0.01 })]),
  ]
  return put([dish, mount, body, hold(-0.54)], { scale: 0.95 })
}

const gimbal = () => {
  const c = [0, 1.92, 0]
  const hoopPart = (r, color, tilt, extra) => put([
    lathe([[r - 0.05, -0.09, 'dark'], [r + 0.05, -0.09, color], [r + 0.07, -0.05], [r + 0.07, 0.05], [r + 0.05, 0.09, 'dark'], [r - 0.05, 0.09, 'dark'], [r - 0.05, -0.09]], color, { sides: 48 }),
    ring(24, () => line([[r + 0.06, 0, 0.088], [r - 0.045, 0, 0.096]], { w: 1.1, c: '#e8e4d8' })), both([cyl(0.1, 0.24, 'dark', { axis: 'x', at: [r + 0.02, 0, 0], sides: 14 }), cyl(0.055, 0.32, 'orange', { axis: 'x', at: [r + 0.03, 0, 0], sides: 6 })]), extra ?? [],
  ], { rot: tilt, at: c })
  const pod = (r) => put([ // little dish that rides on the ring
    box([0.22, 0.22, 0.24], 'white', { at: [0, 0, 0], bevel: 0.04 }), lathe([[0.06, 0.1, 'white'], [0.2, 0.18], [0.29, 0.34], [0.31, 0.34], [0.31, 0.37], [0.27, 0.37, 'mirror'], [0.17, 0.22], [0, 0.16]], 'white', { sides: 18 }), cyl(0.02, 0.24, 'dark', { at: [0, 0, 0.3] }), ball(0.05, 'glow', { at: [0, 0, 0.43], rings: 5, sides: 10 }),
  ], { rot: [-90, 0, 0], at: [0, r + 0.12, 0] })
  const big = hoopPart(1.24, 'white', [0, 0, 20], [pod(1.24), put(pod(1.24), { rot: [0, 0, 120] }), put(pod(1.24), { rot: [0, 0, 240] })].flat())
  const mid = hoopPart(0.98, 'orange', [0, 32, 24]), small = hoopPart(0.74, 'foil', [38, -40, 0])
  const core = put([
    ball(0.34, 'glow', { rings: 10, sides: 22 }), ...[0, 60, 120].map((a) => hoop(0.37, 0.022, 'dark', { rot: [0, a, 0], rings: 6, sides: 26 })), hoop(0.37, 0.035, 'dark', { axis: 'y', rings: 6, sides: 26 }),
    ring(4, () => [cyl(0.03, 0.18, 'dark', { axis: 'x', at: [0.42, 0, 0] }), cone(0.07, 0.03, 0.1, 'orange', { rot: [0, 90, 0], at: [0.5, 0, 0] })], { from: 45, to: 405 }),
  ], { at: c, rot: [14, 20, 0] })
  const cradle = [ // half ring that carries the big one
    tube(Array.from({ length: 15 }, (_, i) => { const a = (200 + (140 * i) / 14) * rad; return [Math.cos(a) * 1.5, Math.sin(a) * 1.5 + 1.92, -0.2] }), 0.085, 'white', { sides: 4 }), both([put([box([0.24, 0.32, 0.46], 'dark', { bevel: 0.05 }), cyl(0.09, 0.56, 'orange', { sides: 8 })], { at: [-1.4, 1.36, -0.1], rot: [0, 0, 20] }), beam([0.25, 0.34, -0.2], [0.86, 0.72, -0.2], 0.09, 'dark')]),
    lathe([[0, 0.3, 'dark'], [0.42, 0.3, 'dark'], [0.42, 0.4, 'foil'], [0.24, 0.58], [0.2, 0.62, 'dark'], [0, 0.62]], 'foil', { axis: 'y', sides: 12, crease: 12, gloss: 1, at: [0, -0.02, -0.14] }),
  ]
  const body = [
    plate([[-0.72, -0.2], [-0.5, -0.56], [0.5, -0.56], [0.72, -0.2], [0.72, 0.1], [0.52, 0.34], [-0.52, 0.34], [-0.72, 0.1]], 0.6, 'white', { bevel: 0.07 }), screen(0.34, { at: [0, -0.11, 0.33], ring: 'orange' }),
    both([box([0.2, 0.36, 0.4], 'dark', { at: [0.74, -0.05, 0], bevel: 0.05 }), ...[-0.1, 0, 0.1].map((z) => box([0.24, 0.3, 0.035], 'foil', { at: [0.76, -0.05, z], bevel: 0.01 })), box([0.05, 0.16, 0.05], 'glow', { at: [0.54, -0.06, 0.3], bevel: 0.01 })]), box([0.9, 0.1, 0.66], 'orange', { at: [0, -0.53, 0], bevel: 0.03 }),
  ]
  return put([big, mid, small, core, cradle, body, hold(-0.56)], { scale: 0.92 })
}

const H = 'linke Hand, am kurzen Griff'
export default [
  { id: 'scanner_0', line: 'scanner', tier: 0, name: 'Tin Dish', parts: tinDish, hold: H, moves: 'Topfdeckel wackelt, Zeiger schlägt aus', hero: { yaw: -28, pitch: 12 },
    brief: 'Ein Topfdeckel als Schüssel, eine verbogene Gabel als Empfänger, eine Keksdose als Gehäuse. Baukasten-Stil aus der Küche: Kochlöffel als Mast, Marmeladendeckel als Anzeige, Kronkorken als Knöpfe, Klebeband überall. Der Name „Tin Dish“ bleibt, er beschreibt genau, was es ist.',
    palette: { tin: ['#a9aca6', 'Blech'], dark: P.dark, wood: ['#8b6a47', 'Holz'], orange: ['#cf6a2c', 'Klebeband'], cloth: ['#c8b78f', 'Stoff, Papier'], ...G('Lämpchen') },
    notes: [{ at: [-0.3, 1.5, 0.5], text: 'Topfdeckel als Schüssel', side: 'l' }, { at: [0.3, 1.75, 0.75], text: 'Gabel mit Lämpchen', side: 'r' }, { at: [0.76, 0.5, 0.05], text: 'Loser Draht', side: 'r' }, { at: [-0.1, -0.08, 0.3], text: 'Zeiger im Marmeladendeckel', side: 'l' }, { at: [0.44, -0.14, 0.28], text: 'Kronkorken als Knöpfe', side: 'r' }, { at: [0, -1.0, 0.1], text: 'Besenstiel mit Stoffband', side: 'l' }] },
  { id: 'scanner_1', line: 'scanner', tier: 1, name: 'Signal Box', parts: signalBox, hold: H, moves: 'Radarbild läuft, Antennen federn nach', hero: { yaw: -30, pitch: 14 },
    brief: 'Ein einfaches Funkgerät mit rundem Schirm, zwei Drehknöpfen und einer V-Antenne. Baukasten-Stil in schlicht: weißer Blechkasten zwischen zwei dunklen Gummirahmen, Schutzbügel an den Seiten. Erkennbar ist es sofort an den zwei Stabantennen.',
    palette: { white: P.white, dark: P.dark, orange: P.orange, ...G('Radarschirm') },
    notes: [{ at: [-0.85, 1.7, 0], text: 'Stabantenne, ausziehbar', side: 'l' }, { at: [-0.19, 0.02, 0.3], text: 'Radarschirm', side: 'l' }, { at: [0.36, 0.18, 0.3], text: 'Zwei Drehknöpfe', side: 'r' }, { at: [0.74, 0, 0], text: 'Schutzbügel', side: 'r' }, { at: [0, -1.1, 0.1], text: 'Kurzer Griff', side: 'l' }] },
  { id: 'scanner_2', line: 'scanner', tier: 2, name: 'Yagi Scanner', parts: yagi, hold: H, moves: 'Antenne schwenkt langsam hin und her', hero: { yaw: -30, pitch: 14 },
    brief: 'Ein Peilgerät mit Kammantenne: sechs Stäbe auf einem Balken, nach vorn immer kürzer. Diese Bauart heißt wirklich Yagi-Antenne und wird zum Anpeilen von Tieren mit Sender benutzt. Baukasten-Stil mit achteckigem Gehäuse, Kühlrippen in Orange und verschraubtem Mast.',
    palette: { white: P.white, dark: P.dark, orange: P.orange, copper: P.copper, ...G('Radarschirm') },
    notes: [{ at: [-1.14, 1.75, 0.25], text: 'Reflektorstab, der längste', side: 'l' }, { at: [0.95, 1.5, -0.3], text: 'Stäbe werden kürzer', side: 'r' }, { at: [0, 0.68, 0.05], text: 'Mast mit Klemme', side: 'r' }, { at: [-0.1, 0.02, 0.35], text: 'Radarschirm', side: 'l' }, { at: [0.72, -0.1, 0.1], text: 'Kühlrippen', side: 'r' }] },
  { id: 'scanner_3', line: 'scanner', tier: 3, name: 'Sweep Radar', feature: 'ein breiter Radarbalken, der sich wie auf einem Schiff dreht.', parts: sweep, hold: H, moves: 'Radarbalken dreht ganze Runden, Schirm läuft im gleichen Takt', hero: { yaw: -26, pitch: 16 },
    brief: 'Ein Schiffsradar zum Mitnehmen: ein gebogener Gitterreflektor mit Hornstrahler auf einem drehenden Sockel. Baukasten-Stil mit Gitterstäben, Zahnkranz, Blendschutz über dem Schirm und zwei Haltebügeln. Merkmal ist der Balken, breiter als das Gerät selbst, der ruhig seine Runden zieht.',
    palette: { white: P.white, dark: P.dark, orange: P.orange, ...G('Schirm, Horn') },
    notes: [{ at: [-0.84, 1.5, 1.02], text: 'Gitterreflektor', side: 'l' }, { at: [0.36, 1.38, 0.7], text: 'Hornstrahler', side: 'r' }, { at: [0.2, 0.9, 0.1], text: 'Drehsockel mit Zahnkranz', side: 'r' }, { at: [0, 0.45, 0.4], text: 'Blendschutz', side: 'l' }, { at: [0.9, -0.1, 0.1], text: 'Haltebügel', side: 'r' }] },
  { id: 'scanner_4', line: 'scanner', tier: 4, name: 'Deep Dish', feature: 'eine große Schüssel aus zwölf Blättern, die sich wie ein Schirm aufspannt.', parts: deepDish, hold: H, moves: 'Schüssel spannt sich auf, dreht und kippt in der Gabel', hero: { yaw: -30, pitch: 10 }, pad: 90,
    brief: 'Eine Bodenstation im Kleinen: Die Schüssel aus zwölf Blechblättern sitzt in einer Gabel auf einem Zahnkranz. Baukasten-Stil mit Rippen, Dreibein für den Empfänger, zwei Tanks und Kupferleitungen. Merkmal ist das Aufspannen: Im Gehen liegt sie gefaltet, beim Locken öffnet sie sich Blatt für Blatt.',
    palette: { white: P.white, dark: P.dark, orange: P.orange, copper: P.copper, mirror: P.mirror, ...G('Empfänger, Schirm') },
    notes: [{ at: [-0.45, 2.3, 0.35], text: 'Zwölf Blechblätter auf Rippen', side: 'l' }, { at: [0.5, 2.6, 0.9], text: 'Empfänger am Dreibein', side: 'r' }, { at: [-0.4, 1.15, 0.03], text: 'Kippgabel', side: 'l' }, { at: [-0.35, 0.44, 0.1], text: 'Zahnkranz dreht alles', side: 'l' }, { at: [0.7, -0.05, 0.15], text: 'Tank', side: 'r' }] },
  { id: 'scanner_5', line: 'scanner', tier: 5, name: 'Gimbal Array', feature: 'drei ineinander drehende Ringe um einen leuchtenden Kern.', parts: gimbal, hold: H, moves: 'drei Ringe drehen um verschiedene Achsen, drei kleine Schüsseln fahren mit, Kern pulsiert', hero: { yaw: -30, pitch: 14 }, pad: 90,
    brief: 'Drei Ringe drehen sich ineinander um einen leuchtenden Messkern, auf dem größten fahren drei kleine Schüsseln mit. Kardanringe halten in echten Raumschiffen die Messgeräte ruhig, hier tun sie dasselbe. Baukasten-Stil als Prunkstück, mit Gradstrichen, Lagerzapfen, Goldfolie und einer Wiege aus weißem Blech.',
    palette: { white: P.white, dark: P.dark, orange: P.orange, foil: P.foil, mirror: P.mirror, ...G('Kern, Schirm') },
    notes: [{ at: [-0.45, 2.9, 0], text: 'Kleine Schüssel fährt auf dem Ring', side: 'l' }, { at: [0, 1.77, 0.3], text: 'Messkern im Käfig', side: 'l' }, { at: [0.95, 1.5, 0.1], text: 'Ringe mit Gradstrichen', side: 'r' }, { at: [1.28, 1.25, -0.1], text: 'Lager der Wiege', side: 'r' }, { at: [0.7, -0.05, 0.1], text: 'Kühlrippen in Gold', side: 'r' }, { at: [0, -0.1, 0.35], text: 'Radarschirm', side: 'l' }] },
]
export const row = { yaw: -28, pitch: 12 }
