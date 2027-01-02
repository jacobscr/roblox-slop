// The forms of a concept sheet as plain faces for Blender: node to_json.mjs OUT.json   (read by tools/model/from_concept.py)
// Suits, ship parts and the sign stone are described once here in tools/concept, drawn from there and built from there.
import fs from 'node:fs'
import { mirror } from './kit.mjs'
import suits, { PIECES, LIMBS } from './suit.mjs'
import extras, { PARTS } from './extras.mjs'

const colours = (d) => Object.fromEntries(Object.entries(d.palette).map(([k, v]) => [k, v[0]]))
const plain = (parts) => [parts].flat(Infinity).filter((p) => p.f.length && !p.thin).map((p) => ({ v: p.v.map((q) => q.map((x) => +x.toFixed(4))), f: p.f }))
const out = []
for (const [suit, set] of Object.entries(PIECES)) {
  const palette = colours(suits.find((d) => d.id === suit))
  for (const [slot, make] of Object.entries(set)) {
    if (slot === 'tail') out.push({ name: `${suit}_tail_l`, limb: LIMBS[slot], palette, parts: plain(make()) }, { name: `${suit}_tail_r`, limb: LIMBS[slot], palette, parts: plain(mirror(make())) })
    else out.push({ name: `${suit}_${slot}`, limb: LIMBS[slot], palette, parts: plain(make()) })
  }
}
for (const [ship, make] of Object.entries(PARTS)) out.push({ name: `${ship}_parts`, palette: colours(extras[1]), parts: plain(make()) })
const stone = extras.find((d) => d.id === 'sign_stone')
out.push({ name: 'sign_stone', palette: colours(stone), parts: plain(stone.parts()) })
fs.writeFileSync(process.argv[2], JSON.stringify(out))
console.log(out.map((p) => `${p.name} ${p.parts.reduce((s, q) => s + q.f.reduce((a, f) => a + f.i.length - 2, 0), 0)}`).join('\n'))
