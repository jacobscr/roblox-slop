// Protective suits: three steps against wind, lightning and frost. The cloth itself is painted onto the avatar (classic shirt and trousers,
// tools/suit_cloth.py), only what stands off the body is a model: PIECES, each around the middle of its limb. tools/model/from_concept.py makes the meshes.
// +Z front, +X right, 1 = 1 stud. Limbs of the block avatar: chest 2 x 1.6 x 1, hips 2 x 0.4 x 1, upper arm 1 x 1.17 x 1, lower arm 1 x 1.05 x 1, upper leg 1 x 1.22 x 1, lower leg 1 x 1.19 x 1.
// Arms and legs share one form for left and right, so those forms are the same on both sides of x. The chest stays bare: there lie the straps of the backpack.
import { put, both, box, lathe, cyl, ball, tube, rod, loft, plate, rrect, smooth, bolt, band } from './kit.mjs'

export const LIMBS = { collar: [[0, 3.2, 0], [2, 1.6, 1]], belt: [[0, 2.2, 0], [2, 0.4, 1]], shoulder: [[1.5, 3.41, 0], [1, 1.17, 1]], cuff: [[1.5, 2.3, 0], [1, 1.05, 1]], tail: [[0.5, 1.5, 0], [1, 1.22, 1]], boot: [[0.5, 0.56, 0], [1, 1.19, 1]] }

/** Hollow sleeve around a limb. rows: [y, width, depth, dz, colour] upwards; wall = thickness. */
const sleeve = (rows, color, { wall = 0.07, r = 0.2, k = 3, wave = 0, o = {} } = {}) => {
  const ring = ([y, w, d, dz = 0], by, j) => rrect(w - 2 * by, d - 2 * by, Math.max(0.04, r - by), k).map(([x, z], i) => [x, y + (by ? 0 : wave * Math.sin(i * 2.1 + j)), -z + dz])
  const all = [...rows.map((q, j) => ring(q, 0, j)), ...[...rows].reverse().map((q, j) => ring(q, wall, j)), ring(rows[0], 0, 0)]
  return loft(all, (j) => (j < rows.length - 1 ? rows[j][4] ?? color : j === rows.length - 1 ? rows.at(-1)[4] ?? color : 'dark'), { open: true, crease: 32, ...o })
}
/** Round bar along a rounded rectangle at height y. */
const hoopAt = (w, d, y, t, color, { r = 0.2, dz = 0, sides = t < 0.07 ? 5 : 6, lift = () => 0, wide = 1 } = {}) => tube(rrect(w, d, r, r >= 0.4 ? 4 : t < 0.1 ? 2 : 3).map(([x, z], i, a) => [x, y + lift(x, -z, i / a.length), -z + dz]), t, color, { closed: true, sides, wide })
const buckle = (w, h, o) => put([box([w, h, 0.07], 'orange', { bevel: 0.02 }), box([w * 0.45, h * 0.45, 0.09], 'dark', { bevel: 0.01 })], o)
const mid = (parts) => both(parts) // the same on both sides of x

// 1 Dust Coat: a scarf against the sand, a belt with two pouches, turned-up cuffs, two coat tails
const dustCoat = {
  collar: () => [
    sleeve([[0.66, 1.5, 1.08, 0, 'cloth'], [0.86, 1.62, 1.2, 0, 'cloth']], 'cloth', { r: 0.4, k: 4 }),
    hoopAt(1.38, 1.24, 0.94, 0.14, 'orange', { r: 0.5, lift: (x, z) => 0.05 * z - 0.03 * x, sides: 8 }), hoopAt(1.3, 1.16, 1.12, 0.11, 'orange', { r: 0.5, lift: (x, z) => -0.04 * z + 0.05 * x, sides: 8 }),
    put(ball(0.15, 'orange', { rings: 6, sides: 9 }), { at: [0.2, 0.9, 0.66], scale: [1.2, 1, 0.8] }),
    loft([[0.88, 0.1, 0.7], [0.6, 0.15, 0.72], [0.28, 0.2, 0.66], [0.02, 0.2, 0.62]].map(([y, w, z], j) => [[0.22 + j * 0.03 + w, y, z], [0.22 + j * 0.03 + w * 0.3, y, z + 0.06], [0.22 + j * 0.03 - w, y - 0.03, z + 0.01], [0.22 + j * 0.03 - w, y - 0.03, z - 0.06], [0.22 + j * 0.03 + w, y, z - 0.07]].reverse()).reverse(), 'orange', { crease: 40 }),
  ],
  belt: () => [
    sleeve([[-0.26, 2.16, 1.16, 0, 'cloth'], [0.24, 2.1, 1.1, 0, 'cloth']], 'cloth', { r: 0.16 }), sleeve([[-0.1, 2.24, 1.24, 0], [0.12, 2.24, 1.24, 0]], 'leather', { r: 0.18, wall: 0.06 }), buckle(0.34, 0.3, { at: [0, 0.01, 0.65] }),
    mid([box([0.46, 0.44, 0.2], 'leather', { at: [0.62, -0.08, 0.7], bevel: 0.05 }), box([0.5, 0.2, 0.24], 'leather', { at: [0.62, 0.1, 0.71], bevel: 0.05 }), box([0.1, 0.1, 0.05], 'orange', { at: [0.62, 0.02, 0.845], bevel: 0.015 })]),
  ],
  cuff: () => [sleeve([[-0.5, 1.08, 1.1, 0, 'cloth'], [-0.44, 1.16, 1.22, 0, 'cloth'], [-0.06, 1.24, 1.32, 0, 'cloth'], [0.0, 1.18, 1.24, 0, 'cloth']], 'cloth', { r: 0.22 }), sleeve([[-0.34, 1.24, 1.32], [-0.22, 1.27, 1.35]], 'leather', { r: 0.24, wall: 0.07 }), put(mid(buckle(0.16, 0.18, { rot: [0, 90, 0], at: [0.64, -0.28, 0] })), {})],
  // one tail: outside, back and half the front, open towards the other leg; x > 0 is the outside of the right leg
  tail: () => {
    const row = (y, out, front, back, lap) => [[lap, y, front], [0.3, y, front + 0.03], [out - 0.1, y, front - 0.03], [out, y, front - 0.16], [out + 0.02, y, 0], [out, y, back + 0.16], [out - 0.1, y, back + 0.03], [0.1, y, back - 0.03], [-0.36, y, back - 0.01]]
    const rows = [[0.62, 0.56, 0.58, -0.58, -0.3], [0.2, 0.62, 0.63, -0.66, -0.3], [-0.3, 0.7, 0.7, -0.78, -0.24], [-0.74, 0.77, 0.76, -0.92, -0.14], [-0.98, 0.8, 0.78, -1.0, -0.08]].map((q) => row(...q))
    const inner = rows.map((q) => q.map(([x, y, z]) => [x - 0.06, y, z * 0.93]))
    const n = rows[0].length, v = [...rows.flat(), ...inner.flat()], f = [], m = rows.length, at = (s, j, i) => s * m * n + j * n + i
    for (let j = 0; j + 1 < m; j++) for (let i = 0; i + 1 < n; i++) { f.push({ i: [at(0, j, i), at(0, j, i + 1), at(0, j + 1, i + 1)], c: j === m - 2 ? 'leather' : 'cloth' }, { i: [at(0, j, i), at(0, j + 1, i + 1), at(0, j + 1, i)], c: j === m - 2 ? 'leather' : 'cloth' }, { i: [at(1, j, i + 1), at(1, j, i), at(1, j + 1, i)], c: 'dark' }, { i: [at(1, j, i + 1), at(1, j + 1, i), at(1, j + 1, i + 1)], c: 'dark' }) }
    for (let j = 0; j + 1 < m; j++) f.push({ i: [at(0, j + 1, 0), at(1, j + 1, 0), at(1, j, 0), at(0, j, 0)], c: 'cloth' }, { i: [at(0, j, n - 1), at(1, j, n - 1), at(1, j + 1, n - 1), at(0, j + 1, n - 1)], c: 'cloth' })
    for (let i = 0; i + 1 < n; i++) f.push({ i: [at(0, m - 1, i), at(0, m - 1, i + 1), at(1, m - 1, i + 1), at(1, m - 1, i)], c: 'leather' }, { i: [at(0, 0, i + 1), at(0, 0, i), at(1, 0, i), at(1, 0, i + 1)], c: 'cloth' })
    return [{ v, f: f.map((q) => ({ ...q, i: [...q.i].reverse() })), crease: 30, two: true }, box([0.07, 0.42, 0.4], 'cloth', { at: [0.69, -0.1, 0.04], rot: [0, 0, 7], bevel: 0.03 }), box([0.1, 0.13, 0.44], 'leather', { at: [0.7, 0.08, 0.04], rot: [0, 0, 7], bevel: 0.03 })]
  },
}

// 2 Storm Suit: rubber rings and white plates, copper bands lead the lightning away
const stormSuit = {
  collar: () => [
    sleeve([[0.62, 1.66, 1.16, 0, 'dark'], [0.84, 1.6, 1.16, 0, 'dark'], [1.02, 1.42, 1.24, 0, 'white'], [1.3, 1.5, 1.36, -0.02, 'white']], 'white', { r: 0.42, k: 4, wall: 0.08 }), hoopAt(1.54, 1.28, 0.97, 0.06, 'copper', { r: 0.45 }), hoopAt(1.47, 1.34, 1.31, 0.055, 'dark', { r: 0.46, dz: -0.02 }),
    mid([bolt(0.07, 'dark', { at: [0.44, 1.14, 0.68] }), box([0.12, 0.34, 0.3], 'dark', { at: [0.8, 1.1, 0], bevel: 0.03 }), cyl(0.09, 0.06, 'orange', { axis: 'x', at: [0.88, 1.12, 0], sides: 10 })]), box([0.3, 0.24, 0.1], 'dark', { at: [0, 1.1, 0.68], bevel: 0.03 }),
    box([0.2, 0.3, 0.2], 'dark', { at: [-0.78, 1.16, -0.34], bevel: 0.04 }), tube(smooth([[-0.78, 1.2, -0.34], [-0.84, 1.7, -0.4], [-0.9, 2.2, -0.52]], 4), 0.035, 'copper', { sides: 6 }), ball(0.08, 'copper', { at: [-0.9, 2.24, -0.53], rings: 6, sides: 8 }), // takes the lightning
  ],
  belt: () => [
    sleeve([[-0.24, 2.2, 1.2, 0], [0.22, 2.16, 1.16, 0]], 'dark', { r: 0.16 }), hoopAt(2.24, 1.24, 0.2, 0.045, 'copper', { r: 0.18 }), box([0.46, 0.36, 0.16], 'white', { at: [0, 0, 0.66], bevel: 0.05 }), box([0.2, 0.14, 0.05], 'orange', { at: [0, 0, 0.75], bevel: 0.015 }),
    mid([box([0.4, 0.5, 0.24], 'white', { at: [0.66, -0.08, 0.7], bevel: 0.05 }), box([0.43, 0.09, 0.26], 'dark', { at: [0.66, 0.04, 0.71], bevel: 0.02 })]),
  ],
  shoulder: () => [
    ...[[0.66, 0.34, 1.2, 1.26, 0.9], [0.38, 0.1, 1.26, 1.32, 1], [0.12, -0.16, 1.24, 1.3, 1]].map(([t, b, w, d], i) => sleeve([[b - 0.04, w + 0.06, d + 0.06], [b + 0.03, w + 0.08, d + 0.08], [t - 0.04, w - 0.08, d - 0.08], ...(i ? [] : [[t + 0.1, w - 0.42, d - 0.42]])], 'white', { r: 0.14, k: 2, wall: 0.07 })),
    box([0.84, 0.12, 0.9], 'white', { at: [0, 0.74, 0], bevel: 0.05 }), box([0.3, 0.1, 0.5], 'dark', { at: [0, 0.82, 0], bevel: 0.03 }), hoopAt(1.3, 1.36, -0.24, 0.06, 'copper', { r: 0.14 }), mid(bolt(0.07, 'orange', { rot: [0, 90, 0], at: [0.68, 0.24, 0] })),
  ],
  cuff: () => [
    ...[0.3, 0.12, -0.06].map((y, i) => hoopAt(1.06 + i * 0.03, 1.06 + i * 0.03, y, 0.085, 'dark', { r: 0.24 })), sleeve([[-0.5, 1.12, 1.16], [-0.44, 1.22, 1.28], [-0.2, 1.26, 1.32], [-0.14, 1.18, 1.22]], 'white', { r: 0.26 }), hoopAt(1.27, 1.33, -0.31, 0.05, 'copper', { r: 0.28 }),
  ],
  boot: () => [
    ...[0.5, 0.34].map((y) => hoopAt(1.08, 1.08, y, 0.09, 'dark', { r: 0.24 })), put(ball(0.34, 'white', { rings: 8, sides: 14, lat0: 0 }), { at: [0, 0.44, 0.46], scale: [1.05, 0.9, 0.62] }), cyl(0.1, 0.07, 'orange', { at: [0, 0.44, 0.68], sides: 10 }),
    sleeve([[-0.62, 1.16, 1.2], [-0.54, 1.24, 1.3], [0.06, 1.2, 1.28], [0.14, 1.12, 1.16]], 'dark', { r: 0.24 }), plate([[-0.36, -0.5], [0.36, -0.5], [0.42, -0.1], [0.3, 0.16], [-0.3, 0.16], [-0.42, -0.1]], 0.12, 'white', { at: [0, 0, 0.68], bevel: 0.04 }), hoopAt(1.27, 1.34, -0.4, 0.05, 'copper', { r: 0.26 }),
  ],
}

// 3 Polar Suit: thick quilted rolls, large round shoulders with a heating loop, boots with steel spikes
const roll = (w, d, y, t, color, more = {}) => hoopAt(w, d, y, t, color, { r: 0.3, sides: 8, ...more })
const polarSuit = {
  collar: () => [
    roll(1.62, 1.2, 0.78, 0.2, 'orange', { r: 0.5 }), roll(1.6, 1.36, 1.06, 0.2, 'white', { r: 0.56, dz: -0.02, lift: (x, z) => -0.1 * z }), roll(1.56, 1.34, 1.32, 0.15, 'white', { r: 0.56, dz: -0.06, lift: (x, z) => -0.2 * z }),
    box([0.34, 0.3, 0.12], 'dark', { at: [0, 0.9, 0.84], rot: [-12, 0, 0], bevel: 0.04 }), cyl(0.07, 0.05, 'orange', { at: [0, 0.92, 0.92], rot: [-12, 0, 0], sides: 10 }),
  ],
  belt: () => [
    roll(2.16, 1.18, 0.12, 0.13, 'white', { r: 0.22 }), roll(2.18, 1.2, -0.12, 0.13, 'white', { r: 0.22 }), sleeve([[-0.06, 2.42, 1.44], [0.06, 2.42, 1.44]], 'dark', { r: 0.3, wall: 0.08 }), box([0.66, 0.46, 0.26], 'dark', { at: [0.0, 0, 0.78], bevel: 0.06 }), ...[-0.17, 0.17].map((x) => box([0.2, 0.3, 0.06], 'orange', { at: [x, 0, 0.92], bevel: 0.02 })),
  ],
  shoulder: () => [
    sleeve([[0.0, 1.3, 1.38], [0.34, 1.32, 1.4], [0.6, 1.16, 1.22], [0.76, 0.84, 0.9], [0.8, 0.4, 0.44]], 'orange', { r: 0.34, k: 4 }), box([0.42, 0.08, 0.46], 'dark', { at: [0, 0.81, 0], bevel: 0.03 }),
    roll(1.24, 1.32, 0.04, 0.16, 'white', { r: 0.4 }), roll(1.16, 1.22, -0.24, 0.16, 'white', { r: 0.34 }), roll(1.1, 1.14, -0.48, 0.13, 'white', { r: 0.3 }),
    ...[-0.34, 0.34].flatMap((x) => [tube(smooth([[x, 0.2, 0.74], [x, 0.4, 0.73], [x, 0.66, 0.58], [x, 0.84, 0.26], [x, 0.86, 0], [x, 0.84, -0.26], [x, 0.66, -0.58], [x, 0.4, -0.73], [x, 0.2, -0.74]], 2), 0.05, 'glow', { sides: 5 }), ...[-1, 1].map((s) => box([0.16, 0.16, 0.14], 'dark', { at: [x, 0.2, 0.74 * s], bevel: 0.03 }))]),
  ],
  cuff: () => [roll(1.1, 1.14, 0.22, 0.13, 'white'), roll(1.16, 1.2, -0.02, 0.15, 'white'), sleeve([[-0.54, 1.18, 1.22], [-0.46, 1.34, 1.38], [-0.24, 1.36, 1.4], [-0.16, 1.22, 1.26]], 'orange', { r: 0.3, k: 4 }), roll(1.3, 1.34, -0.56, 0.06, 'dark')],
  boot: () => [
    roll(1.16, 1.2, 0.44, 0.15, 'white'), roll(1.18, 1.22, 0.18, 0.15, 'white'), sleeve([[-0.86, 1.2, 1.34, 0.03, 'dark'], [-0.7, 1.24, 1.4, 0.04, 'orange'], [-0.3, 1.2, 1.3, 0.02, 'orange'], [0.02, 1.26, 1.3, 0, 'orange'], [0.1, 1.16, 1.2, 0]], 'orange', { r: 0.3, k: 4, wall: 0.09 }),
    sleeve([[-0.3, 1.3, 1.4, 0.02], [-0.16, 1.3, 1.4, 0.02]], 'dark', { r: 0.32, wall: 0.06 }), box([0.24, 0.2, 0.08], 'dark', { at: [0, -0.23, 0.74], bevel: 0.02 }), ...[-1, 1].map((s) => tube(smooth([[0.3 * s, 0.0, 0.66], [0.34 * s, -0.3, 0.72], [0.36 * s, -0.56, 0.76]], 4), 0.045, 'glow', { sides: 6 })),
    ...[-0.4, 0, 0.4].flatMap((z) => [-1, 1].map((s) => lathe([[0, -0.1], [0.07, 0.04], [0, 0.05]], 'steel', { axis: 'y', at: [0.46 * s, -0.86, z + 0.05], sides: 5 }))),
  ],
}
export const PIECES = { suit_1: dustCoat, suit_2: stormSuit, suit_3: polarSuit }

/** The grey figure with everything on. */
const body = (tone) => [box([2, 1.6, 1], tone[0], { at: [0, 3.2, 0], bevel: 0.05 }), box([2, 0.4, 1], tone[1], { at: [0, 2.2, 0], bevel: 0.03 }), put(box([1.2, 1.2, 1.2], 'skin', { bevel: 0.28 }), { at: [0, 4.6, 0] }),
  both([box([1, 1.17, 1], tone[0], { at: [1.5, 3.41, 0], bevel: 0.06 }), box([1, 1.05, 1], tone[0], { at: [1.5, 2.3, 0], bevel: 0.06 }), box([1, 0.3, 1], 'skin', { at: [1.5, 1.63, 0], bevel: 0.06 }), box([1, 1.22, 1], tone[1], { at: [0.5, 1.4, 0], bevel: 0.05 }), box([1, 1.1, 1], tone[1], { at: [0.5, 0.5, 0], bevel: 0.05 }), box([1, 0.3, 1], 'dark', { at: [0.5, -0.19, 0], bevel: 0.05 })])]
const worn = (set, tone) => () => [body(tone), ...Object.entries(set).flatMap(([slot, make]) => { const p = put(make(), { at: LIMBS[slot][0] }); return slot === 'collar' || slot === 'belt' ? [p] : both(p) })]

const P = (o) => ({ ...o, skin: ['#9a9da0', 'Figur'] })
const G = { white: ['#d9d6ca', 'Weißblech'], dark: ['#3a4046', 'Gummi'], orange: ['#cf6a2c', 'Warnorange'], copper: ['#b0703f', 'Kupfer'], glow: ['#ffb45e', 'Heizdraht'] }
const common = { line: 'suit', hold: 'am Körper, der Rucksack sitzt darüber', pad: 90, hero: { yaw: 32, pitch: 10 } }
export default [
  { ...common, id: 'suit_1', tier: 1, name: 'Dust Coat', parts: worn(dustCoat, ['cloth', 'leather']), moves: 'Schoßteile gehen mit den Beinen mit',
    brief: 'Ein langer Mantel aus Segeltuch gegen Sand und Hitze, mit Halstuch, Gürteltaschen und umgeschlagenen Ärmeln. Schlicht und praktisch wie der Day Pack. Man erkennt ihn am zweigeteilten Mantelschoß und am orangen Tuch.',
    palette: P({ cloth: ['#b09a6c', 'Segeltuch'], leather: ['#6b4a31', 'Leder'], dark: G.dark, orange: G.orange }), notes: [{ at: [0.2, 4.2, 0.8], text: 'Halstuch', side: 'r' }, { at: [0.62, 2.15, 0.8], text: 'Gürteltasche', side: 'r' }, { at: [-2.1, 2.1, 0.3], text: 'Umgeschlagener Ärmel', side: 'l' }, { at: [-1.2, 0.9, 0.5], text: 'Geteilter Mantelschoß', side: 'l' }] },
  { ...common, id: 'suit_2', tier: 2, name: 'Storm Suit', parts: worn(stormSuit, ['slate', 'slate']), moves: 'Platten gehen mit Armen und Beinen mit',
    brief: 'Ein Gummianzug mit gesteckten weißen Platten gegen Sturm und Blitz. Kupferbänder an jedem Ring leiten den Blitz zum Boden ab. Man erkennt ihn an den gestuften Schulterplatten und dem hohen Ringkragen.',
    palette: P({ slate: ['#56646d', 'Gewebe'], dark: G.dark, white: G.white, copper: G.copper, orange: G.orange }), notes: [{ at: [0.5, 4.35, 0.6], text: 'Ringkragen', side: 'r' }, { at: [2.1, 3.5, 0.3], text: 'Gestufte Platten', side: 'r' }, { at: [-2.1, 1.95, 0.4], text: 'Kupferband', side: 'l' }, { at: [0.5, 1.0, 0.7], text: 'Knieplatte', side: 'r' }] },
  { ...common, id: 'suit_3', tier: 3, name: 'Polar Suit', feature: 'riesige gepolsterte Schultern mit glühendem Heizdraht.', parts: worn(polarSuit, ['white', 'slate']), moves: 'Heizdraht glimmt',
    brief: 'Ein dick gepolsterter Kälteanzug aus Wülsten, dazu Stiefel mit Steigeisen und eine Batterie am Gürtel. Heizdrähte laufen über Schultern und Stiefel. Merkmal sind die großen runden Schultern, die im Dunkeln glimmen.',
    palette: P({ white: ['#e2ded2', 'Polster'], orange: G.orange, slate: ['#56646d', 'Gewebe'], dark: G.dark, steel: ['#9aa0a3', 'Stahl'], glow: G.glow }), notes: [{ at: [1.16, 4.1, 0.55], text: 'Heizdraht', side: 'r' }, { at: [-0.6, 4.3, 0.7], text: 'Polsterkragen', side: 'l' }, { at: [0, 2.2, 0.9], text: 'Batterie', side: 'l' }, { at: [0.9, -0.3, 0.5], text: 'Steigeisen', side: 'r' }] },
]
export const row = { yaw: 30, pitch: 10, title: 'Schutzanzug, alle Stufen im selben Maßstab' }
