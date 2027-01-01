// Treats: expedition food that is laid down as bait. Real food in plain packing, no sweets for a doll's house.
import { put, both, ring, box, lathe, cyl, cone, ball, hoop, band, smooth, tube, rod, plate, rrect, ngon, paint, line, stencil } from './kit.mjs'

const P = { white: ['#d9d6ca', 'Papier, Blech'], dark: ['#3a4046', 'Dunkelmetall'], orange: ['#cf6a2c', 'Warnorange'], glass: ['#a9d3dc', 'Glas'] }
const rad = Math.PI / 180

const scentBar = () => {
  const bite = [[0.1, 1.2], [0.06, 1.1], [0.1, 1.0], [0.19, 0.96], [0.23, 0.87], [0.32, 0.84], [0.4, 0.88]]
  const bar = plate([[-0.42, -0.9], [0.42, -0.9], ...[...bite].reverse().map(([x, y]) => [x + 0.02, y]), [-0.34, 1.2], [-0.42, 1.12]], 0.34, 'crust', { bevel: 0.05 })
  const bits = [[-0.26, 0.98, 0.07], [-0.05, 0.86, 0.06], [-0.28, 0.68, 0.06], [0.05, 0.62, 0.075], [0.28, 0.66, 0.055], [-0.1, 0.44, 0.06], [0.26, 0.42, 0.065], [-0.3, 0.36, 0.05]]
  const nuts = [1, -1].flatMap((s) => bits.filter((_, i) => s > 0 || i > 0).map(([x, y, r], i) => ball(r, i % 3 === 1 ? 'orange' : 'nut', { at: [x * s, y, s * 0.17], scale: [1.2, 1, 0.6], rings: 5, sides: 8, rot: [0, 0, 0] })))
  const teeth = Array.from({ length: 9 }, (_, i) => [0.5 - (i * 1.0) / 8, i % 2 ? 0.14 : 0.3]), wrap = plate([[-0.5, -1.02], [0.5, -1.02], ...teeth], 0.46, 'white', { bevel: 0.05 })
  const seal = [-0.42, 0.42].length && plate([[-0.52, -1.0], ...Array.from({ length: 11 }, (_, i) => [-0.5 + i * 0.1, i % 2 ? -1.3 : -1.24]), [0.52, -1.0]], 0.07, 'white', { bevel: 0.01 })
  const flap = [plate([[0, 0.02], [0.2, 0.06], [0.44, -0.2], [0.3, -0.24], [0.34, -0.4], [0.02, -0.42]], 0.03, 'white', { at: [0.48, 0.2, 0.1], rot: [0, 40, 12], bevel: 0.008 })]
  const print = [-1, 1].map((s) => put([box([1.04, 0.24, 0.02], 'orange', { at: [0, -0.24, 0.24], bevel: 0.004 }), box([1.04, 0.07, 0.02], 'dark', { at: [0, -0.44, 0.24], bevel: 0.004 }), stencil('X2', 0.26, 'dark', { at: [-0.2, -0.72, 0.24], w: 4 }), ...[0, 1, 2].map((i) => line([[0.12 + i * 0.1, -0.62, 0.245], [0.2 + i * 0.1, -0.72, 0.245], [0.12 + i * 0.1, -0.82, 0.245]], { w: 4, c: 'orange' })), ...[-0.8, -0.3, 0.3, 0.8].map((x) => line([[x * 0.5, -1.03, 0.045], [x * 0.5, -1.2, 0.045]], { w: 1.2 }))], { rot: [0, s < 0 ? 180 : 0, 0] }))
  return put([bar, nuts, wrap, seal, flap, print], { rot: [-8, 0, 9], scale: 0.62 })
}

const honeyDrops = () => {
  const r = 0.62
  const drops = []
  for (let layer = 0; layer < 5; layer++) { const n = layer === 4 ? 5 : 8, q = layer === 4 ? 0.24 : 0.42; for (let i = 0; i < n; i++) { const a = (i / n) * 360 + layer * 23, d = 0.145 + 0.012 * ((i * 7 + layer) % 3); drops.push(put([lathe([[0, -d], [d * 0.75, -d * 0.66], [d, -d * 0.1], [d * 0.8, d * 0.5], [d * 0.34, d * 0.95], [0, d * 1.3]], (i + layer) % 4 === 0 ? 'glow' : 'amber', { axis: 'y', sides: 10, crease: 60, gloss: 1 })], { rot: [20 * Math.sin(i * 2), a, 30 * Math.cos(i + layer)], at: [Math.cos(a * rad) * q, -0.58 + layer * 0.235, Math.sin(a * rad) * q] })) } }
  const jar = [
    lathe([[0, -0.84], [0.5, -0.84], [r, -0.74], [r, 0.52], [0.56, 0.66], [0.47, 0.74], [0.47, 0.84]], 'glass', { axis: 'y', sides: 26, crease: 80, gloss: 1 }), hoop(r - 0.04, 0.03, 'dark', { axis: 'y', at: [0, -0.8, 0], rings: 6, sides: 26 }),
    hoop(0.5, 0.055, 'orange', { axis: 'y', at: [0, 0.84, 0], rings: 6, sides: 26 }), lathe([[0, 0.87, 'white'], [0.54, 0.87, 'white'], [0.56, 0.92], [0.54, 1.0], [0.42, 1.06], [0.16, 1.1], [0.1, 1.14], [0.16, 1.22], [0.14, 1.3], [0, 1.32]], 'white', { axis: 'y', sides: 26 }),
    // wire clip that presses the lid down
    both(tube([[0.49, 0.72, 0], [0.66, 0.76, 0], [0.64, 1.06, 0], [0.3, 1.14, 0], [0.1, 1.13, 0]], 0.026, 'dark', { sides: 6 })), tube([[-0.24, 0.7, 0.44], [-0.28, 0.42, 0.66], [0.28, 0.42, 0.66], [0.24, 0.7, 0.44]], 0.032, 'dark', { sides: 6 }), hoop(0.49, 0.026, 'dark', { axis: 'y', at: [0, 0.72, 0], rings: 6, sides: 26 }),
  ]
  const label = [lathe([[r + 0.012, -0.5, 'white'], [r + 0.03, -0.5], [r + 0.03, 0.02], [r + 0.012, 0.02]], 'white', { axis: 'y', sides: 12, from: 30, to: 150, two: true }), lathe([[r + 0.034, -0.5, 'orange'], [r + 0.04, -0.5], [r + 0.04, -0.38], [r + 0.034, -0.38]], 'orange', { axis: 'y', sides: 12, from: 30, to: 150, two: true })].map((p) => put(p, { rot: [0, 180, 0] }))
  const mark = [line(ngon(0.1, 6, 30).map(([x, y]) => [x, y - 0.17, 0.655]), { w: 4, c: 'orange', closed: true }), line([[-0.2, -0.17, 0.63], [-0.3, -0.17, 0.585]], { w: 3 }), line([[0.2, -0.17, 0.63], [0.3, -0.17, 0.585]], { w: 3 })]
  const shine = [line([[-0.44, -0.66, 0.46], [-0.44, 0.48, 0.46]], { w: 6, c: '#f2fbfd' })]
  const spare = put([lathe([[0, -0.16], [0.11, -0.1], [0.155, 0], [0.12, 0.08], [0.05, 0.15], [0, 0.2]], 'amber', { axis: 'y', sides: 12, crease: 60, gloss: 1 })], { at: [0.78, -0.72, 0.42], rot: [0, 0, 70] })
  return put([drops, jar, label, mark, shine, spare], { scale: 0.62 })
}

const moonCake = () => {
  const from = 66, to = 376, h = 0.3, r = 1
  const body = lathe([[0, -h, 'crust'], [r * 0.94, -h, 'crust'], [r, -h + 0.08], [r, h - 0.1, 'top'], [r * 0.93, h, 'top'], [r * 0.8, h], [r * 0.78, h - 0.05, 'top'], [0, h - 0.05]], 'crust', { axis: 'y', sides: 34, from, to, crease: 26 })
  const scallop = Array.from({ length: 17 }, (_, i) => { const a = from + 9 + (i * (to - from - 18)) / 16; return cyl(0.12, 0.42, 'crust', { axis: 'y', at: [Math.cos(a * rad) * 0.96, -0.03, -Math.sin(a * rad) * 0.96], sides: 10, bevel: 0.05 }) })
  const cut = (a) => { // cut face: crust, dark filling, glowing middle
    const face = [plate([[0, -h], [0.97, -h], [1, -h + 0.08], [1, h - 0.1], [0.93, h], [0.8, h], [0.78, h - 0.05], [0, h - 0.05]], 0.02, 'crust', { bevel: 0 }), ...[1, -1].map((s) => put([paint([[0, -0.2], [0.84, -0.2], [0.88, -0.14], [0.88, 0.1], [0.8, 0.16], [0, 0.16]], 'fill'), put(paint(Array.from({ length: 9 }, (_, i) => { const t = (-90 + i * 22.5) * rad; return [Math.cos(t) * 0.34, Math.sin(t) * 0.13] }), 'glow'), { at: [0, -0.02, 0.006] })], s > 0 ? { at: [0, 0, 0.012] } : { scale: [1, 1, -1], at: [0, 0, -0.012] }))]
    return put(face, { rot: [0, a, 0] })
  }
  const craters = [[-0.34, 0.1, 0.2], [0.18, 0.42, 0.13], [-0.12, -0.42, 0.14], [-0.5, -0.32, 0.08], [-0.28, 0.5, 0.09], [0.42, 0.12, 0.09], [-0.02, 0.1, 0.06]].map(([x, z, q]) => [hoop(q, q * 0.2, 'top', { axis: 'y', at: [x, h - 0.045, z], rings: 6, sides: 16 }), put(paint(ngon(q * 0.86, 14), 'crust'), { rot: [-90, 0, 0], at: [x, h - 0.05, z] })])
  const wedge = put([
    lathe([[0, -h, 'crust'], [r * 0.94, -h, 'crust'], [r, -h + 0.08], [r, h - 0.1, 'top'], [r * 0.93, h, 'top'], [r * 0.8, h], [r * 0.78, h - 0.05, 'top'], [0, h - 0.05]], 'crust', { axis: 'y', sides: 5, from: -20, to: 24, crease: 26 }), cut(-20), cut(24),
  ], { rot: [0, 128, 0], at: [1.52, -0.54, 1.9], scale: 0.9 })
  // the cake stands in its tin like a moon that rises
  const cake = put([body, scallop, cut(from), cut(to), craters], { rot: [72, 0, 0], at: [0, 0.3, -0.02] })
  const tin = [
    lathe([[0, -0.84, 'white'], [1.1, -0.84, 'white'], [1.16, -0.8], [1.16, -0.62, 'orange'], [1.16, -0.46, 'white'], [1.16, -0.3], [1.2, -0.28], [1.2, -0.2], [1.12, -0.2, 'white'], [1.1, -0.74], [0, -0.74]], 'white', { axis: 'y', sides: 34 }),
    ...Array.from({ length: 22 }, (_, i) => { const a = (i / 22) * 360; return put(put(plate([[-0.17, -0.3], [0.17, -0.3], [0.13, 0.02], [0, 0.17], [-0.13, 0.02]], 0.03, 'white', { bevel: 0.008 }), { rot: [10, 0, 0], at: [0, -0.16, 1.05] }), { rot: [0, a, 0] }) }),
  ]
  const paper = put(plate([[-0.62, -0.5], [0.5, -0.56], [0.66, 0.4], [0.1, 0.52], [-0.5, 0.42]], 0.03, 'white', { rot: [-90, 0, 0], bevel: 0.008 }), { at: [1.2, -0.825, 1.58] })
  return put([cake, tin, wedge, paper], { scale: 0.62 })
}

const T = 'in der Hand gezeigt, liegt dann als Köder am Boden'
export default [
  { id: 'speedy_snack', line: 'treat', name: 'Scent Bar', parts: scentBar, hold: T, moves: 'Duftfahnen steigen auf', hero: { yaw: 30, pitch: 14 }, pad: 220,
    brief: 'Ein Kraftriegel aus Körnern und Beeren, aufgerissen und schon angebissen. Er riecht so stark, dass Tiere doppelt so schnell kommen, daher der Aufdruck X2. Verpackung im Stil der Forscher: Papier, oranger Streifen, Zackenrand.',
    palette: { crust: ['#a87a45', 'Riegel'], nut: ['#d8bd84', 'Körner'], orange: ['#cf6a2c', 'Beeren, Streifen'], white: ['#d9d6ca', 'Papier'], dark: ['#3a4046', 'Aufdruck'] },
    notes: [{ at: [0.12, 0.6, 0.1], text: 'Angebissen', side: 'r' }, { at: [-0.18, 0.5, 0.1], text: 'Körner und Beeren', side: 'l' }, { at: [0.1, -0.15, 0.16], text: 'Oranger Streifen', side: 'l' }, { at: [0.4, 0.05, 0.1], text: 'Aufgerissenes Papier', side: 'r' }] },
  { id: 'star_candy', line: 'treat', name: 'Honey Drops', parts: honeyDrops, hold: T, moves: 'Tropfen leuchten sanft', hero: { yaw: 24, pitch: 16 }, pad: 240,
    brief: 'Honigtropfen im Einmachglas mit Bügelverschluss, einer liegt schon daneben. Ein paar davon leuchten, das macht neugierig und bringt 20 % mehr Glück. Schlicht und sauber: Glas, Draht, Gummiring, Papierschild.',
    palette: { amber: ['#d08a2e', 'Honig'], glass: P.glass, white: ['#d9d6ca', 'Deckel, Schild'], orange: P.orange, dark: ['#3a4046', 'Draht'], glow: ['#ffd57a', 'Leuchttropfen'] },
    notes: [{ at: [0, 0.78, 0], text: 'Porzellandeckel', side: 'l' }, { at: [0.3, 0.52, 0.1], text: 'Gummiring und Drahtbügel', side: 'r' }, { at: [-0.05, 0.2, 0.3], text: 'Leuchtende Tropfen', side: 'l' }, { at: [0.48, -0.45, 0.26], text: 'Ein Tropfen als Köder', side: 'r' }] },
  { id: 'moon_cake', line: 'treat', name: 'Moon Cake', parts: moonCake, hold: T, moves: 'Füllung leuchtet sanft', hero: { yaw: 26, pitch: 18 }, pad: 190,
    brief: 'Ein runder gefüllter Kuchen mit Kratern auf der Kruste, der wie ein aufgehender Mond in seiner Blechdose steht. Ein Stück ist herausgeschnitten, darin leuchtet die Füllung, sie bringt 50 % mehr Glück. Mondkuchen gibt es wirklich, darum bleibt der Name.',
    palette: { crust: ['#b07a41', 'Kruste'], top: ['#dcb777', 'Helle Kruste'], fill: ['#4a3340', 'Dunkle Füllung'], white: ['#d9d6ca', 'Dose, Papier'], orange: P.orange, glow: ['#b7a6ff', 'Mondcreme'] },
    notes: [{ at: [-0.2, 0.4, 0.15], text: 'Krater in der Kruste', side: 'l' }, { at: [0.1, 0.3, 0.06], text: 'Leuchtende Füllung', side: 'r' }, { at: [0.75, -0.18, 0.95], text: 'Abgeschnittenes Stück', side: 'r' }, { at: [-0.5, -0.35, 0.5], text: 'Blechdose mit Backpapier', side: 'l' }] },
]
export const row = { yaw: 24, pitch: 16, title: 'Leckerlis im selben Maßstab', gap: 120 }
