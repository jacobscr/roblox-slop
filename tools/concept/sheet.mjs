// Concept sheets. node sheet.mjs <file.mjs | all> [id ...] [--draft]  ->  docs/konzept-art/<id>.svg + .png
import fs from 'node:fs'
import path from 'node:path'
import { createRequire } from 'node:module'
import { fileURLToPath } from 'node:url'
import { prepare, draw } from './draw.mjs'

const HERE = path.dirname(fileURLToPath(import.meta.url)), OUT = path.join(HERE, '../../docs/konzept-art')
export const FILES = ['beamer.mjs', 'scanner.mjs', 'pack.mjs', 'rocket.mjs', 'treats.mjs']
const W = 2400, H = 1500, FONT = "font-family=\"Inter, 'Segoe UI', Arial, sans-serif\""
const esc = (s) => s.replace(/&/g, '&amp;').replace(/</g, '&lt;')
const text = (x, y, s, size, o = {}) => `<text x="${x}" y="${y}" font-size="${size}" font-weight="${o.w ?? 400}" fill="${o.c ?? '#23282f'}" text-anchor="${o.a ?? 'start'}"${o.ls ? ` letter-spacing="${o.ls}"` : ''}>${esc(s)}</text>`
function wrap(s, max) { const out = ['']; for (const w of s.split(' ')) { if ((out.at(-1) + ' ' + w).length > max && out.at(-1)) out.push(w); else out[out.length - 1] = (out.at(-1) + ' ' + w).trim() } return out }
const DEFS = `<defs><filter id="halo" x="-60%" y="-60%" width="220%" height="220%"><feGaussianBlur stdDeviation="9"/></filter><filter id="halo2" x="-100%" y="-100%" width="300%" height="300%"><feGaussianBlur stdDeviation="34"/></filter>
<radialGradient id="night" cx=".46" cy=".42" r=".75"><stop offset="0" stop-color="#4b5a6b"/><stop offset=".6" stop-color="#303b4a"/><stop offset="1" stop-color="#1f2733"/></radialGradient>
<pattern id="grid" width="30" height="30" patternUnits="userSpaceOnUse"><path d="M30 0H0V30" fill="none" stroke="#b9c2c9" stroke-width="1"/></pattern></defs>`
const field = (x, y, w, h, fill, body, grid) => `<svg x="${x}" y="${y}" width="${w}" height="${h}" viewBox="0 0 ${w} ${h}"><rect width="${w}" height="${h}" rx="14" fill="${fill}"/>${grid ? `<rect width="${w}" height="${h}" rx="14" fill="url(#grid)"/>` : ''}${body}</svg>`

export const TITLE = { beamer: 'Beamer', scanner: 'Scanner', pack: 'Rucksack', rocket: 'Rakete', treat: 'Leckerli' }

export function sheet(d) {
  const t0 = Date.now(), model = prepare(d.parts(), ['glow', 'flame'])
  const pal = Object.fromEntries(Object.entries(d.palette).map(([k, v]) => [k, v[0]])), hero = { yaw: 35, pitch: 20, dist: 0, ...d.hero }
  const ext = [0, 1, 2].map((a) => { const v = model.polys.flatMap((q) => q.p.map((p) => p[a])); return Math.max(...v) - Math.min(...v) }), big = Math.max(...ext), dims = ext.map((x) => x.toFixed(1).replace('.', ',')).join(' × ')
  hero.dist = hero.dist || big * 5
  const HX = 48, HY = 190, HW = 1240, HH = 1262
  const main = draw(model, hero, HW, HH, pal, { pad: d.pad ?? 120, ink: 1.35 })
  const side = { yaw: d.sideYaw ?? -90 }
  // front and side share one scale
  const RX = 1312, RW = 508, RH = 620, a = draw(model, { yaw: 0 }, RW, RH, pal, { pad: 44 }), b = draw(model, side, RW, RH, pal, { pad: 44 }), s = Math.min(a.scale, b.scale)
  const front = a.scale === s ? a : draw(model, { yaw: 0 }, RW, RH, pal, { scale: s }), flank = b.scale === s ? b : draw(model, side, RW, RH, pal, { scale: s })
  const stud = (sc, w, h) => `<g stroke="#23282f" stroke-width="3"><path d="M${w - 30 - sc * (d.bar ?? 1)} ${h - 26}h${sc * (d.bar ?? 1)}m0 -7v14m${-sc * (d.bar ?? 1)} 0v-14"/></g>` + text(w - 30 - (sc * (d.bar ?? 1)) / 2, h - 40, `${d.bar ?? 1} ${(d.bar ?? 1) === 1 ? 'Stud' : 'Studs'}`, 18, { a: 'middle', w: 600 })
  let notes = ''
  const sides = { l: [], r: [] }
  for (const n of d.notes ?? []) { const p = main.at(n.at); sides[n.side ?? (p[0] < HW / 2 ? 'l' : 'r')].push({ ...n, p }) }
  for (const [k, list] of Object.entries(sides)) {
    list.sort((x, y) => x.p[1] - y.p[1]); let y = 70
    list.forEach((n, i) => { const rows = wrap(n.text, 21), room = (HH - 60 - y) / (list.length - i), want = Math.max(y, Math.min(n.p[1], y + Math.max(0, room - 80))), x = k === 'l' ? 34 : HW - 34
      const wide = Math.max(...rows.map((r) => r.length)) * 12
      const x2 = k === 'l' ? x + wide + 10 : x - wide - 10
      notes += `<path d="M${x2} ${want - 7}L${n.p[0].toFixed(0)} ${n.p[1].toFixed(0)}" stroke="#e9eef2" stroke-width="1.6" fill="none" opacity=".75"/><circle cx="${n.p[0].toFixed(0)}" cy="${n.p[1].toFixed(0)}" r="5" fill="#e9eef2" stroke="#1f2733" stroke-width="2"/>` + rows.map((r, j) => text(x, want + j * 25, r, 21, { c: '#f2f5f7', w: 500, a: k === 'l' ? 'start' : 'end' })).join('')
      y = want + rows.length * 25 + 34 })
  }
  // silhouettes: three sides large, oblique view small as from far away
  const SY = 190 + RH + 22, SH = 300, sw = 342, sil = (o, w, h, pad) => { const [x0, y0, x1, y1] = o.box, k = Math.min((w - 2 * pad) / (x1 - x0), (h - 2 * pad) / (y1 - y0)); return `<path transform="translate(${w / 2 - (k * (x0 + x1)) / 2} ${h / 2 - (k * (y0 + y1)) / 2}) scale(${k})" d="${o.outline}" fill="#000" fill-rule="evenodd"/>` }
  const tiny = [90, 48, 26].map((z, i) => `<g transform="translate(${[14, 118, 180][i]} ${[196, 238, 260][i]})"><g transform="scale(1)">${sil(main, z, z, 0)}</g></g>`).join('')
  const silh = [front, flank, main].map((o, i) => field(RX + i * (sw + 7), SY, sw, SH, '#f6f7f8', sil(o, sw, SH, 22) )).join('')
  const PY = SY + SH + 22, cols = Object.entries(d.palette), cw = (1040 - (cols.length - 1) * 10) / cols.length
  const swatches = cols.map(([k, [c, name]], i) => `<g transform="translate(${RX + i * (cw + 10)} ${PY})"><rect width="${cw}" height="74" rx="10" fill="${c}" stroke="#15181d" stroke-width="${k === 'glow' ? 4 : 1.5}"/>${text(0, 98, name, 17, { w: 600 })}${text(0, 119, (k === 'glow' ? 'leuchtet · ' : '') + c, 15, { c: '#5a646e' })}</g>`).join('')
  const brief = wrap([d.brief].flat().join(' '), 122)
  const kind = d.tier != null ? `${TITLE[d.line]} · Stufe ${d.tier}` : TITLE[d.line]
  const svg = `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ${W} ${H}" width="${W}" height="${H}" ${FONT}>${DEFS}<rect width="${W}" height="${H}" fill="#dfe4e8"/>
${text(48, 62, kind.toUpperCase(), 24, { w: 700, c: '#b4531f', ls: 2 })}${text(46, 138, d.name, 78, { w: 800 })}
${brief.map((l, i) => text(930, 52 + i * 31, l, 22)).join('')}
${field(HX, HY, HW, HH, 'url(#night)', main.svg + notes)}
${field(RX, HY, RW, RH, '#eef1f3', front.svg + text(20, 36, 'VORN', 18, { w: 700, ls: 1 }) + stud(s, RW, RH), true)}${field(RX + RW + 24, HY, RW, RH, '#eef1f3', flank.svg + text(20, 36, 'SEITE', 18, { w: 700, ls: 1 }), true)}
${silh}${swatches}
${d.feature ? text(RX, PY + 176, 'Merkmal, das hängen bleibt: ' + d.feature, 22, { w: 700, c: '#b4531f' }) : text(RX, PY + 176, d.plain ?? 'Kein Merkmal nötig: schlichtes, sauberes Stück.', 20, { c: '#5a646e' })}
${text(RX, PY + 210, `Maße: ${dims} Studs (breit, hoch, tief). ${d.size ?? ''}`, 20, { c: '#5a646e' })}
</svg>`
  console.log(d.id, model.polys.length, 'Flächen', (svg.length / 1e6).toFixed(2), 'MB', Date.now() - t0, 'ms')
  return { svg, main, front, flank, pal, model }
}

export async function shoot(jobs, scale = 1) { // [[svg, png, w, h], ...]
  const { chromium } = createRequire(import.meta.url)("playwright")
  const br = await chromium.launch(), page = await br.newPage({ deviceScaleFactor: scale })
  for (const [svg, png, w, h] of jobs) { await page.setViewportSize({ width: w, height: h }); await page.setContent(`<style>body{margin:0}svg{display:block}</style>${svg}`); await page.screenshot({ path: png }) }
  await br.close()
}

if (process.argv[1] === fileURLToPath(import.meta.url)) {
  const args = process.argv.slice(2), files = args[0] === 'all' ? FILES : [args[0]], want = args.slice(1)
  const jobs = []; fs.mkdirSync(OUT, { recursive: true })
  for (const f of files) for (const d of (await import(path.join(HERE, f))).default) {
    if (want.length && !want.includes(d.id)) continue
    const { svg } = sheet(d); fs.writeFileSync(path.join(OUT, d.id + '.svg'), svg); jobs.push([svg, path.join(OUT, d.id + '.png'), W, H])
  }
  await shoot(jobs)
}
