// Beamer: the hand lamp that earns an alien's trust. Lamps, never weapons: no barrel, no trigger, no sights.
import { put, both, ring, box, lathe, cyl, cone, ball, hoop, band, smooth, tube, rod, beam, coil, plate, rrect, ngon, paint, hazard, line, stencil, bolt, bolts } from './kit.mjs'

const C = { white: '#d9d6ca', grey: '#8d9496', dark: '#3a4046', orange: '#cf6a2c' }

/** Rubber grip that hangs down from the origin. */
const grip = (l, color, ribs = 5, o = {}) => put([
  put(box([0.34, l, 0.46], color, { bevel: 0.1 }), { at: [0, -l / 2, 0] }),
  Array.from({ length: ribs }, (_, i) => box([0.38, 0.06, 0.5], color, { bevel: 0.025, at: [0, -l * (0.18 + (0.7 * i) / ribs), 0] })),
], o)

const canLamp = () => {
  const r = 0.62
  const can = lathe([[0, -0.75, 'dark'], [r - 0.06, -0.75, 'tin'], [r + 0.03, -0.72], [r + 0.03, -0.66], [r, -0.64],
    ...[-0.4, -0.22, -0.04, 0.14, 0.32].flatMap((z) => [[r, z - 0.06], [r - 0.035, z - 0.03], [r - 0.035, z + 0.03], [r, z + 0.06]]),
    [r, 0.66], [r + 0.035, 0.68], [r + 0.035, 0.75], [r - 0.03, 0.76, 'tin'], [r - 0.06, 0.7], [0.2, -0.1], [0, -0.1]], 'tin', { sides: 32, gloss: 0.6 })
  const lid = put([ // the opened lid, still hanging on by a strip, serves as a visor
    plate(Array.from({ length: 22 }, (_, i) => { const a = (i / 22) * 2 * Math.PI, q = 0.6 * (1 + (i % 2 ? 0.035 : -0.02)); return [Math.cos(a) * q, Math.sin(a) * q + 0.6] }), 0.035, 'tin', { bevel: 0.01, gloss: 0.6 }),
    hoop(0.42, 0.018, 'tin', { at: [0, 0.6, 0.02], rings: 6 }), hoop(0.24, 0.015, 'tin', { at: [0, 0.6, 0.02], rings: 6 }),
  ], { at: [0, r - 0.01, 0.74], rot: [38, 0, 6] })
  const bulb = [cyl(0.15, 0.2, 'dark', { at: [0, 0, 0] }), ball(0.235, 'glow', { at: [0, 0, 0.3] }), cone(0.12, 0.19, 0.14, 'glow', { at: [0, 0, 0.14] })]
  const stick = put([
    cyl(0.155, 2.3, 'wood', { axis: 'y', sides: 12, at: [0, -1.25, 0] }),
    // cloth tape for the hand, wound at a slant
    ...Array.from({ length: 6 }, (_, i) => hoop(0.165, 0.06, 'cloth', { rings: 6, sides: 14, flat: 1.25, at: [0, -1.25 - i * 0.14, 0], rot: [90 + 14, 8, 0] })),
  ], { at: [0, 0, 0.02], rot: [-9, 0, 0] })
  const straps = [-0.3, 0.3].map((z) => put([band(r - 0.02, r + 0.045, 0.17, 'orange', { sides: 32 }), box([0.3, 0.16, 0.2], 'orange', { at: [0.1, -r - 0.05, 0], rot: [0, 0, 6], bevel: 0.03 })], { at: [0, 0, z], rot: [0, 0, z < 0 ? 9 : -5] }))
  const battery = put([
    box([0.52, 0.78, 0.44], 'dark', { bevel: 0.05, faces: { back: 'dark' } }), box([0.53, 0.2, 0.45], 'cloth', { at: [0, -0.2, 0], bevel: 0.02 }),
    box([0.56, 0.13, 0.48], 'orange', { at: [0, 0.16, 0], bevel: 0.02, rot: [0, 0, 4] }),
    cyl(0.06, 0.12, 'tin', { axis: 'y', at: [-0.13, 0.43, -0.08] }), cyl(0.045, 0.12, 'tin', { axis: 'y', at: [0.13, 0.43, -0.08] }),
  ], { at: [0, -1.02, -0.56], rot: [-9, 0, 0] })
  const wires = [
    tube(smooth([[-0.13, -0.56, -0.62], [-0.2, -0.42, -0.95], [-0.28, -0.05, -1.25], [-0.16, 0.25, -1.1], [-0.08, 0.16, -0.76]], 7), 0.035, 'orange', { sides: 6 }),
    tube(smooth([[0.13, -0.56, -0.62], [0.24, -0.5, -0.9], [0.32, -0.2, -1.02], [0.2, -0.06, -0.9], [0.12, -0.08, -0.76]], 7), 0.035, 'dark', { sides: 6 }),
  ]
  const peg = put([ // clothes peg as the switch
    box([0.13, 0.09, 0.62], 'wood', { bevel: 0.02, at: [0, 0.03, 0], rot: [-7, 0, 0] }), box([0.13, 0.09, 0.62], 'wood', { bevel: 0.02, at: [0, 0.17, 0], rot: [9, 0, 0] }), coil(0.07, 0.17, 2, 0.016, 'dark', { rot: [0, 90, 0], at: [0, 0.1, 0.02] }),
  ], { at: [0.05, r + 0.03, -0.42], rot: [0, 12, 0] })
  return [can, lid, bulb, stick, straps, battery, wires, peg,
    line([[-0.5, 0.38, 0.5], [-0.56, 0.3, 0.42], [-0.53, 0.35, 0.3]], { w: 1.4 }), line([[0.58, 0.24, -0.5], [0.55, 0.32, -0.58]], { w: 1.4 })]
}

const heliograph = () => {
  // mirror blade: root at the origin, points along +X, mirror looks to the front
  const blade = (l, w0, w1) => {
    const o = [[0, -w0 / 2], [l * 0.84, -w1 / 2], [l, -w1 * 0.16], [l, w1 * 0.16], [l * 0.84, w1 / 2], [0, w0 / 2]]
    return [
      plate(o, 0.08, 'white', { bevel: 0.025 }),
      paint([[0.1, -w0 * 0.3], [l * 0.8, -w1 * 0.36], [l * 0.8, w1 * 0.36], [0.1, w0 * 0.3]], 'mirror', { at: [0, 0, 0.037], gloss: 1 }),
      ...[0.34, 0.58].map((t) => line([[l * t, -(w0 + (w1 - w0) * t) * 0.34, 0.05], [l * t, (w0 + (w1 - w0) * t) * 0.34, 0.05]], { w: 1.3 })),
      line([[l * 0.42, -w1 * 0.1, 0.05], [l * 0.52, w1 * 0.16, 0.05]], { w: 1, c: '#f4fbff' }), line([[l * 0.47, -w1 * 0.12, 0.05], [l * 0.55, w1 * 0.08, 0.05]], { w: 1, c: '#f4fbff' }),
      plate([[l * 0.82, -w1 * 0.53], [l * 0.87, -w1 * 0.5], [l * 1.025, -w1 * 0.17], [l * 1.025, w1 * 0.17], [l * 0.87, w1 * 0.5], [l * 0.82, w1 * 0.53]], 0.12, 'orange', { bevel: 0.03 }),
      box([l * 0.86, 0.09, 0.1], 'dark', { at: [l * 0.46, 0, -0.08], bevel: 0.03 }), box([0.1, w1 * 0.8, 0.07], 'dark', { at: [l * 0.58, 0, -0.07], bevel: 0.02 }),
      cyl(0.085, w0 * 1.15, 'dark', { axis: 'y', sides: 10 }),
    ]
  }
  const N = 9, blades = Array.from({ length: N }, (_, i) => {
    const a = -28 + (236 * i) / (N - 1), up = Math.max(0, Math.sin((a * Math.PI) / 180)), l = 0.9 + 1.2 * up ** 1.3 + (i % 2 ? -0.24 : 0.08), tilt = 24
    const hx = 1.24, t = (tilt * Math.PI) / 180, px = hx + Math.cos(t) * l * 0.52, pz = 0.12 + Math.sin(t) * l * 0.52 - 0.1
    return put([
      put(blade(l, 0.34, 0.62 + 0.16 * up), { rot: [0, -tilt, 0], at: [hx, 0, 0.1] }),
      rod([0.78, 0, -0.62], [px, 0, pz], 0.04, 'white', { sides: 8 }), rod([0.78, 0, -0.62], [(0.78 + px) / 2, 0, (-0.62 + pz) / 2], 0.075, 'dark', { sides: 8 }), box([0.18, 0.2, 0.18], 'dark', { at: [0.8, 0, -0.62], bevel: 0.04 }),
    ], { rot: [0, 0, a] })
  })
  const lens = [ // stepped lens as in a lighthouse: a bull's eye and three prism rings
    ball(0.3, 'glow', { lat0: 0, lat1: 90, rings: 5, scale: [1, 1, 0.8], at: [0, 0, 0.5] }),
    ...[[0.33, 0.48, 0.62], [0.52, 0.66, 0.5], [0.7, 0.84, 0.38]].flatMap(([a, b, z]) => [lathe([[a, 0.1], [b, 0.1], [b, z - 0.14], [a, z], [a, 0.1]], 'mirror', { sides: 40, gloss: 1 }), band(b, b + 0.035, 0.05, 'glow', { sides: 40, at: [0, 0, z - 0.2] })]),
    cyl(0.92, 0.1, 'dark', { at: [0, 0, 0.12], sides: 40 }),
  ]
  const head = [
    lathe([[0.88, -0.04, 'dark'], [1.02, -0.04, 'orange'], [1.08, 0.02], [1.08, 0.3], [1.02, 0.38, 'dark'], [0.88, 0.38], [0.88, -0.04]], 'orange', { sides: 40, crease: 24 }), bolts(16, 0.95, 0.045, 'white', { at: [0, 0, 0.39] }),
    lathe([[0, -1.02, 'dark'], [0.5, -1.02, 'dark'], [0.56, -0.96, 'white'], [0.78, -0.82, 'white'], [0.84, -0.72, 'dark'], [0.88, -0.7], [0.88, -0.56, 'foil'], [0.84, -0.54], [1.0, -0.06], [1.0, 0]], 'foil', { sides: 20, crease: 14, gloss: 1 }),
    ...[-1.08, -1.2, -1.32].map((z, i) => cyl(0.5 - i * 0.05, 0.05, 'white', { at: [0, 0, z], bevel: 0.015 })), cyl(0.26, 0.5, 'dark', { at: [0, 0, -1.2] }), cyl(0.2, 0.06, 'orange', { at: [0, 0, -1.44], sides: 8 }),
    lathe([[1.0, -0.3, 'foil'], [1.2, -0.24], [1.25, -0.1], [1.2, 0.02], [1.0, 0.06]], 'foil', { sides: 18, crease: 10, gloss: 1 }),
    ring(6, () => line([[0.58, 0, -0.96], [0.8, 0, -0.82]], { w: 1.2 })),
  ]
  const fork = [ // the head tips in this fork
    tube(smooth([[-1.34, 0, 0], [-1.34, -0.42, 0], [-1.02, -1.02, 0], [-0.5, -1.4, 0], [0, -1.52, 0], [0.5, -1.4, 0], [1.02, -1.02, 0], [1.34, -0.42, 0], [1.34, 0, 0]], 5), 0.1, 'white', { sides: 10 }),
    both([cyl(0.2, 0.2, 'dark', { axis: 'x', at: [1.34, 0, 0], sides: 20 }), cyl(0.12, 0.28, 'orange', { axis: 'x', at: [1.36, 0, 0], sides: 6 }), band(0.1, 0.135, 0.16, 'dark', { axis: 'x', at: [0.62, -1.33, 0], rot: [0, 0, 22], sides: 14 })]),
  ].map((p) => put(p, { at: [0, 0, -0.3] }))
  const stem = put([
    lathe([[0, 0.02, 'dark'], [0.16, 0.02, 'dark'], [0.24, 0.1, 'white'], [0.24, 0.4, 'dark'], [0.3, 0.42], [0.3, 0.54, 'orange'], [0.25, 0.56], [0.25, 0.7, 'dark'], [0.16, 0.74], [0.16, 2.02, 'dark'], [0.27, 2.06], [0.27, 2.16], [0.2, 2.2, 'dark'], [0, 2.2]], 'dark', { axis: 'y', sides: 20, scale: [1, -1, 1] }),
    Array.from({ length: 7 }, (_, i) => hoop(0.175, 0.075, 'dark', { axis: 'y', rings: 8, sides: 20, flat: 1.1, at: [0, -0.9 - i * 0.165, 0] })),
    // tank as counterweight, held by three bars
    lathe([[0, -3.3, 'dark'], [0.1, -3.3, 'dark'], [0.14, -3.22, 'white'], [0.3, -3.1], [0.33, -2.98, 'orange'], [0.33, -2.82, 'white'], [0.33, -2.5], [0.28, -2.36], [0.12, -2.28, 'dark'], [0.1, -2.18], [0, -2.18]], 'white', { axis: 'y', sides: 20 }),
    ring(3, () => tube(smooth([[0.24, -2.1, 0], [0.4, -2.3, 0], [0.42, -2.75, 0], [0.34, -3.06, 0], [0.16, -3.22, 0]], 4), 0.035, 'dark', { sides: 6 }), { axis: 1 }),
    tube(smooth([[0.26, -0.3, -0.05], [0.44, -0.6, -0.1], [0.4, -1.4, -0.16], [0.44, -2.1, -0.1], [0.2, -2.24, -0.02]], 6), 0.035, 'orange', { sides: 6 }),
    box([0.2, 0.22, 0.14], 'orange', { at: [0, -0.28, 0.24], bevel: 0.03 }),
  ], { at: [0, -1.44, -0.3] })
  return put([blades, lens, head, fork, stem], { scale: 0.58 })
}

export default [
  {
    id: 'beamer_0', line: 'beamer', tier: 0, name: 'Can Lamp',
    brief: 'Eine Blechdose mit Glühbirne, mit Klebeband an einen Besenstiel gebunden. Der aufgebogene Deckel dient als Blende, eine Wäscheklammer als Schalter, die Flachbatterie hängt am Draht. Baukasten-Stil in seiner ärmsten Form: lauter Fundstücke, alles sichtbar verbunden, nichts poliert.',
    palette: { tin: ['#a9aca6', 'Dosenblech'], dark: [C.dark, 'Dunkelmetall'], wood: ['#8b6a47', 'Holz'], orange: [C.orange, 'Klebeband'], cloth: ['#c8b78f', 'Stoffband'], glow: ['#ffe9a6', 'Glühbirne'] },
    hero: { yaw: 38, pitch: 14 }, parts: canLamp, size: 'Griff am Stiel, Lichtpunkt an der Birne.',
    notes: [{ at: [0, 1.3, 1.1], text: 'Dosendeckel als Blende' }, { at: [0.05, 0.75, -0.55], text: 'Wäscheklammer schaltet' }, { at: [0, 0, 0.5], text: 'Birne auf Alufolie', side: 'l' }, { at: [0, -1.1, -0.75], text: 'Flachbatterie am Klebeband', side: 'r' }, { at: [0, -1.7, 0.4], text: 'Stoffband für die Hand', side: 'l' }],
  },
  {
    id: 'beamer_5', line: 'beamer', tier: 5, name: 'Heliograph', feature: 'eine Krone aus neun Spiegelblättern um eine Leuchtturmlinse.',
    brief: 'Ein tragbarer Leuchtturm: eine gestufte Linse in einer Kippgabel, darüber ein Kranz aus neun Spiegelblättern auf Schubstangen. Baukasten-Stil in voller Ausbaustufe, mit weißem Blech, Goldfolie, Kühlrippen und einem Tank als Gegengewicht am Stiel. Merkmal ist die Spiegelkrone: In Ruhe liegt sie an, beim Fangen klappt sie auf und wirft das Licht nach vorn.',
    palette: { white: [C.white, 'Weißblech'], dark: [C.dark, 'Dunkelmetall'], orange: [C.orange, 'Warnorange'], foil: ['#cc9a3e', 'Goldfolie'], mirror: ['#a4c4cf', 'Spiegel, Glas'], glow: ['#ffe2a0', 'Lichtkern'] },
    hero: { yaw: 32, pitch: 10 }, pad: 70, parts: heliograph, size: 'Griff am Stiel, Lichtpunkt vor der Linse. Bewegt: Spiegelblätter.',
    notes: [{ at: [0.00, 1.24, 0.53], text: 'Spiegelblatt auf Scharnier', side: 'l' }, { at: [0.00, 0.00, 0.42], text: 'Stufenlinse wie im Leuchtturm', side: 'l' }, { at: [0.39, 0.35, -0.25], text: 'Goldfolie und Schubstangen', side: 'r' }, { at: [0.6, -0.56, -0.17], text: 'Kippgabel', side: 'r' }, { at: [0.25, -1.77, -0.25], text: 'Stromkabel', side: 'r' }, { at: [0.00, -1.56, -0.07], text: 'Gummigriff', side: 'l' }, { at: [0.00, -2.48, 0.00], text: 'Tank als Gegengewicht', side: 'r' }],
  },
]
