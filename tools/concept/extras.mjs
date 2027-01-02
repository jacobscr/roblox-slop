// The sign stone of every planet, and the three parts that get a ship through a harsh sky (shown on the ships of rocket.mjs).
import { put, both, ring, box, lathe, cyl, ball, tube, rod, loft, plate, rrect, bolt, bolts, band } from './kit.mjs'
import rockets from './rocket.mjs'

// Upright slab out of the ground at y = 0. The front is rubbed smooth and a little hollow, with three shallow bowls for the signs at y = 1.95, 3.7, 5.45
// (radius 0.8, surface z = 0.66). The round notch at the top is its mark.
const notch = (cx, cy, r, a0, a1, n = 8) => Array.from({ length: n + 1 }, (_, i) => { const a = ((a0 + ((a1 - a0) * i) / n) * Math.PI) / 180; return [cx + Math.cos(a) * r, cy + Math.sin(a) * r] })
export const BOWLS = [1.95, 3.7, 5.45]
const stone = () => {
  const edge = [[-2.0, -0.8], [2.1, -0.8], [1.95, 1.2], [1.72, 3.2], [1.8, 4.6], [1.5, 6.4], [1.5, 7.8], [1.1, 8.05], ...notch(0.16, 8.0, 0.78, 0, -172, 10), [-0.95, 7.75], [-1.34, 7.1], [-1.5, 5.6], [-1.78, 4.0], [-1.7, 2.4], [-2.0, 1.0]]
  const face = [[-1.22, 1.0], [0.3, 0.86], [1.3, 1.05], [1.2, 3.0], [1.26, 4.8], [1.05, 6.35], [0.1, 6.5], [-0.95, 6.3], [-1.1, 4.6], [-1.24, 2.7]]
  return [
    plate(edge, 1.4, 'stone', { bevel: 0.24 }), plate(face, 0.04, 'slate', { at: [0, 0, 0.7], bevel: 0.01 }),
    ...BOWLS.flatMap((y) => [cyl(0.84, 0.03, 'bowl', { at: [0, y, 0.72], sides: 26, bevel: 0.005 }), band(0.56, 0.62, 0.05, 'glow', { at: [0, y, 0.75], sides: 26 })]),
    plate([[-1.9, -0.5], [-0.6, -0.5], [-0.8, 0.5], [-1.3, 0.85], [-1.85, 0.5]], 1.0, 'stone', { at: [-0.45, 0, 0.45], rot: [-16, 14, 0], bevel: 0.2 }), plate([[-0.8, -0.5], [0.8, -0.5], [0.6, 0.35], [0, 0.6], [-0.6, 0.4]], 1.0, 'stone', { at: [1.85, 0, 0.5], rot: [-20, -20, 0], bevel: 0.2 }), plate([[-1, -0.5], [1, -0.5], [0.8, 0.9], [-0.2, 1.3], [-0.9, 0.8]], 0.9, 'stone', { at: [0.4, 0, -0.95], rot: [20, 10, 0], bevel: 0.2 }),
    ...[[-1.78, 2.6, 0.1, 0.5], [-1.5, 6.2, -0.1, 0.4], [1.84, 1.4, 0, 0.55]].map(([x, y, z, r]) => put(ball(r, 'moss', { rings: 5, sides: 9 }), { at: [x, y, z], scale: [0.3, 1, 0.9] })), put(ball(0.5, 'moss', { rings: 5, sides: 9 }), { at: [-0.85, 7.72, 0], scale: [0.9, 0.25, 1] }),
  ]
}

// ---- ship parts. Hull sections as in rocket.mjs: z, half widths floor / side / deck, heights floor / lower edge / upper edge / deck
const at = (H, z) => { const k0 = H.findIndex((r) => r[0] >= z), i = k0 < 0 ? H.length - 2 : Math.max(0, k0 - 1), a = H[i], b = H[i + 1], t = (z - a[0]) / (b[0] - a[0]); return a.map((p, k) => p + (b[k] - p) * t) }
/** Tiled apron below the bow, held off the hull by struts: from z0 (back) to z1 (front). */
const heatShield = (H, z0, z1) => {
  const row = (z, lip = 0) => { const [, fl, sd, , f, lo] = at(H, z), out = 0.62 - lip; return [[sd + out, lo + 0.34, z], [sd + out * 0.7, lo - 0.16, z], [fl + 0.16, f - 0.34 + lip * 0.3, z], [0, f - 0.4 + lip * 0.3, z], [-fl - 0.16, f - 0.34 + lip * 0.3, z], [-sd - out * 0.7, lo - 0.16, z], [-sd - out, lo + 0.34, z]] }
  const n = 5, rows = Array.from({ length: n + 1 }, (_, i) => row(z0 + ((z1 - z0) * i) / n, i === n ? 0.25 : 0)), out = []
  for (let j = 0; j < n; j++) for (let i = 0; i < 6; i++) {
    const q = [rows[j][i], rows[j][i + 1], rows[j + 1][i + 1], rows[j + 1][i]], m = q.reduce((s, p) => s.map((x, k) => x + p[k] / 4), [0, 0, 0]), s = q.map((p) => p.map((x, k) => m[k] + (x - m[k]) * 0.95)), up = s.map(([x, y, z]) => [x * 0.985, y + 0.1, z])
    out.push({ v: [...s, ...up], f: [{ i: [0, 1, 2], c: 'tile' }, { i: [0, 2, 3], c: 'tile' }, { i: [6, 5, 4], c: 'dark' }, { i: [7, 6, 4], c: 'dark' }, ...[0, 1, 2, 3].map((k) => ({ i: [(k + 1) % 4, k, 4 + k, 4 + ((k + 1) % 4)], c: 'dark' }))], crease: 30, two: true })
  }
  return [out, both([tube(rows.map((r) => r[0]), 0.09, 'orange', { sides: 6 }), ...[0.5, 2.5, 4.3].map((j) => { const r = rows[Math.floor(j)][0], h = at(H, r[2]); return rod([h[2] - 0.1, h[6] - 0.3, r[2]], [r[0], r[1], r[2]], 0.07, 'steel', { sides: 6 }) })])]
}
/** Thick bolted plates on the shoulders of the bow and a deflector before the screen. */
const hullPlating = (H, z0, z1) => {
  const n = 3, out = []
  for (let j = 0; j < n; j++) { const a = at(H, z0 + ((z1 - z0) * j) / n - 0.08), b = at(H, z0 + ((z1 - z0) * (j + 1)) / n + 0.08), lift = 0.3 + 0.06 * (j % 2)
    const q = (h, e) => [[h[2] + lift, h[6] - 0.34, h[0] + e], [h[2] + lift, h[6] + 0.02, h[0] + e], [h[3] + lift * 0.8, h[7] + lift, h[0] + e]], A = q(a, 0), B = q(b, 0), low = (p) => [p[0] - 0.14, p[1] - 0.1, p[2]]
    out.push(loft([[...A, ...[...A].reverse().map(low)], [...B, ...[...B].reverse().map(low)]], 'steel', { crease: 20 }))
    for (const e of [0.14, 0.86]) for (const u of [0.25, 0.75]) { const p = [1, 2].map((i) => A[i].map((x, c) => x + (B[i][c] - x) * e)), q3 = p[0].map((x, c) => x + (p[1][c] - x) * u); out.push(ball(0.085, 'dark', { at: [q3[0], q3[1] + 0.01, q3[2]], rings: 4, sides: 7 })) } }
  const d = at(H, 3.3)
  return [both(out), both(plate([[0, 0], [1.5, 0], [1.3, 0.42], [0, 0.5]], 0.14, 'steel', { at: [0.02, d[7] + 0.2, 3.5], rot: [-34, 26, 0], bevel: 0.03 })), both(rod([1.1, d[7], 2.75], [1.0, d[7] + 0.36, 3.0], 0.07, 'dark')), both(box([0.9, 0.1, 0.16], 'orange', { at: [0.72, d[7] + 0.46, 3.0], rot: [-34, 26, 0], bevel: 0.02 }))]
}
/** Copper coil around the large bell and three heater boxes between the small engines. */
const engineHeater = () => put([
  ...[[1.02, -8.72], [1.1, -8.95], [1.19, -9.18], [1.27, -9.41]].map(([r, z], i) => tube(Array.from({ length: 28 }, (_, k) => { const a = (k / 28) * 2 * Math.PI; return [Math.cos(a) * r, Math.sin(a) * r, z] }), 0.075, i === 1 || i === 3 ? 'glow' : 'copper', { closed: true, sides: 6 })),
  ring(3, () => [box([0.5, 0.56, 1.5], 'white', { at: [1.62, 0, -7.5], bevel: 0.07 }), box([0.1, 0.4, 1.1], 'dark', { at: [1.88, 0, -7.5], bevel: 0.02 }), ...[-0.36, 0, 0.36].map((z) => box([0.06, 0.32, 0.12], 'glow', { at: [1.94, 0, -7.5 + z], bevel: 0.01 })), box([0.54, 0.6, 0.16], 'orange', { at: [1.62, 0, -6.95], bevel: 0.03 }), tube([[1.62, 0, -8.2], [1.6, 0, -8.6], [1.2, 0, -8.72]], 0.08, 'copper', { sides: 6 })], { from: 30, to: 390 }),
], { at: [0, 1.4, 0] })

const S = [[-3.1, 1.5, 2.4, 1.7, -1.35, -0.8, 0.85, 1.6], [-1.45, 1.7, 2.7, 2.25, -1.6, -0.88, 0.92, 2.0], [2.45, 1.65, 2.5, 2.08, -1.55, -0.88, 0.76, 1.72], [4.1, 1.45, 2.1, 1.6, -1.42, -0.85, 0.46, 1.1], [5.45, 1.15, 1.6, 1.18, -1.2, -0.75, 0.16, 0.56], [6.2, 0.8, 1.05, 0.76, -0.95, -0.64, -0.1, 0.12]]
const Rg = [...S.slice(0, 4), [5.7, 1.1, 1.5, 1.05, -1.15, -0.72, 0.16, 0.56], [7.5, 0.6, 0.78, 0.5, -0.8, -0.55, -0.15, 0.02]]
const Rc = [...S.slice(0, 3), [4.5, 1.5, 2.1, 1.55, -1.42, -0.85, 0.42, 0.98], [6.0, 1.1, 1.5, 1.0, -1.15, -0.72, 0.1, 0.4], [7.0, 0.7, 0.9, 0.6, -0.85, -0.55, -0.16, 0.02]]
const P = { white: ['#d9d6ca', 'Weißblech'], dark: ['#3a4046', 'Dunkelmetall'], orange: ['#cf6a2c', 'Warnorange'], steel: ['#8d9498', 'Stahl'], tile: ['#2b2728', 'Keramik'], copper: ['#b0703f', 'Kupfer'], glass: ['#a9d3dc', 'Glas'], glow: ['#ffb45e', 'Heizdraht'] }
const ship = { line: 'shippart', hold: 'fest am Schiff, kommt mit dem Schiff', bar: 2, pad: 200, palette: P }
export const PARTS = { scout: () => [heatShield(S, 4.15, 6.3)], ranger: () => [heatShield(Rg, 4.5, 7.6), hullPlating(Rg, 2.6, 5.6)], ring: () => [heatShield(Rc, 4.5, 7.1), hullPlating(Rc, 2.6, 5.9), engineHeater()] }
export default [
  { id: 'sign_stone', line: 'stone', name: 'Zeichenstein', parts: stone, hold: 'steht am Weg, die Schrift zeigt zum Weg', moves: 'nichts, bekannte Zeichen leuchten', pad: 110, bar: 1, hero: { yaw: 28, pitch: 8 }, plain: 'Erkennungszeichen: die runde Kerbe oben. Kein Gesicht, keine Figur.',
    brief: 'Eine alte aufrechte Steinplatte, dreimal so hoch wie breit, vorn glatt gerieben, mit drei flachen Schalen für die Lichtzeichen. Oben ist eine runde Kerbe herausgeschlagen, daran erkennt man sie von weitem. Unten halten sie drei Keilsteine, Moos sitzt auf der Wetterseite.',
    palette: { stone: ['#8b877b', 'Fels'], slate: ['#6d6b63', 'Glatte Fläche'], bowl: ['#504f4b', 'Schale'], moss: ['#6f7f45', 'Moos'], glow: ['#9fe8dc', 'Lichtzeichen'] }, notes: [{ at: [0.42, 7.0, 0.5], text: 'Runde Kerbe', side: 'r' }, { at: [0.9, 4.6, 0.65], text: 'Schalen für drei Zeichen', side: 'r' }, { at: [-1.4, 0.4, 1.0], text: 'Keilsteine', side: 'l' }] },
  { ...ship, id: 'part_1', name: 'Heat Shield', parts: () => [rockets[1].parts(), PARTS.scout()], moves: 'nichts', hero: { yaw: 38, pitch: -6 }, plain: 'Kommt mit dem Scout (Pink Dunes).',
    brief: 'Eine Schürze aus dunklen Keramikkacheln unter dem Bug, mit sichtbaren Streben vom Rumpf abgesetzt. Sie nimmt die Hitze beim Eintauchen auf, der orange Rand zeigt, wo man nicht anfasst.', notes: [{ at: [1.2, -1.5, 5.4], text: 'Keramikkacheln', side: 'l' }, { at: [2.3, -0.5, 4.6], text: 'Streben halten Abstand', side: 'r' }] },
  { ...ship, id: 'part_2', name: 'Hull Plating', parts: () => [rockets[2].parts(), PARTS.ranger()], moves: 'nichts', hero: { yaw: 38, pitch: 16 }, plain: 'Kommt mit dem Ranger (Crystal Hollow), dazu das Hitzeschild.',
    brief: 'Überlappende Stahlplatten mit dicken Bolzen auf den Bugschultern und ein Abweiser vor der Scheibe. Kristallstaub kommt von vorn, also sitzt die Panzerung nur vorn.', notes: [{ at: [1.9, 1.0, 4.4], text: 'Stahlplatten', side: 'r' }, { at: [0.6, 1.8, 3.3], text: 'Abweiser', side: 'l' }] },
  { ...ship, id: 'part_3', name: 'Engine Heater', parts: () => [rockets[3].parts(), PARTS.ring()], moves: 'Heizdraht glimmt', hero: { yaw: 148, pitch: 14 }, plain: 'Kommt mit dem Ring Cruiser (Frost Lake), dazu die beiden anderen Teile.',
    brief: 'Kupferschlangen um die große Düse und drei Heizkästen zwischen den kleinen Triebwerken. Sie halten die Leitungen warm, damit im Frost nichts einfriert.', notes: [{ at: [0, 2.6, -9.2], text: 'Heizschlange', side: 'l' }, { at: [1.5, 2.3, -7.5], text: 'Heizkasten', side: 'l' }] },
]
export const row = { title: 'Zeichenstein und Schiffsteile', yaw: 38, pitch: 10, bar: 2 }
