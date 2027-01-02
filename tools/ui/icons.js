// Draws the line icons of the interface ("Klare Sicht", docs/STIL.md) into one white picture and writes where each one
// stands. One picture = one upload, one id:
//   node tools/ui/icons.js            -> tools/ui/lines.png and src/shared/Config/LineIcons.luau
//   node tools/ui/icons.js --sheet X  -> also a dark sheet with names, to look at
// Then on the PC: python tools/upload_paints.py lines tools/ui/lines.png (private, replaces the old id).
const fs = require('fs'), path = require('path');
const { chromium } = require('playwright');

// 24 x 24 grid, round ends, no fills (except `f`). New icons go to the END: an icon keeps its cell.
const c = (x, y, r) => `<circle cx="${x}" cy="${y}" r="${r}"/>`;
const p = d => `<path d="${d}"/>`;
const f = s => `<g fill="white" stroke="none">${s}</g>`;
const ICONS = {
	book: p('M12 6.2C10 4.6 7 4.2 3.5 4.6V18.400C7 18 10 18.400 12 20c2-1.600 5-2 8.500-1.600V4.600C17 4.200 14 4.600 12 6.200zM12 6.200V20'),
	pack: p('M9 3.500h6l-1.500 4C17.800 9 20 13 20 16.300 20 19.600 17.600 20.800 12 20.800S4 19.600 4 16.300C4 13 6.200 9 10.500 7.500zM9.300 7.600h5.400'),
	tasks: p('M5.500 5H18.500V20.800H5.500zM9 3.200h6v3.400H9zM8.500 11.200l1.200 1.200 2-2.300M8.500 16.200l1.200 1.200 2-2.300M14 11.600h2M14 16.600h2'),
	settings: p('M3.500 7.500h8M16.500 7.500h4M3.500 16.500h4M12.500 16.500h8') + c(14, 7.5, 2.5) + c(10, 16.5, 2.5),
	gift: p('M3.800 9h16.400v11H3.800zM3.800 9l2.200-4.800h12L20.200 9M12 4.200V20M9 13.500h6'),
	map: p('M12 21s6.500-6 6.500-11.300A6.500 6.500 0 0 0 5.500 9.700C5.500 15 12 21 12 21z') + c(12, 9.7, 2.2),
	stardust: p('M12 2.800l5 6.200-2.700 12h-4.600L7 9zM7 9h10M12 2.800L10.500 9l1.500 12'),
	chances: p('M12 3.600c-4.600 0-7.600 3-7.600 7.200 0 5 4.200 9.600 7.600 9.600s7.600-4.600 7.600-9.600c0-4.200-3-7.200-7.600-7.200zM7.400 11.200c1.900-.2 3.300 1 3.500 3.200-1.900.2-3.300-1-3.500-3.200zM16.600 11.200c-1.900-.2-3.300 1-3.500 3.200 1.900.2 3.300-1 3.500-3.200z'),
	treat: p('M8 3h8v3.200H8zM7.500 6.200h9C18.200 7.700 19 9.200 19 11v7.500c0 1.400-.9 2.300-2.300 2.300H7.300C5.900 20.800 5 19.900 5 18.500V11c0-1.800.8-3.300 2.500-4.800zM5 12h14M5 17h14'),
	speedy_snack: p('M12 13.500C9 9 7.800 5 5.600 5.300 3 5.700 2.800 9.600 4.600 12.800c1.700 3 4.400 5.600 7.400 5.600s5.700-2.600 7.400-5.600c1.800-3.200 1.600-7.100-1-7.500C16.200 5 15 9 12 13.500zM12 13.500l-4.600 4M12 13.500l4.600 4'),
	star_candy: p('M12 2.900l1.900 3.700 4.100.6-3 2.900.7 4.100-3.700-1.900-3.700 1.900.7-4.100-3-2.900 4.100-.6zM12 12.300v8.800'),
	moon_cake: p('M4 9.500c0-2.700 3.600-4.700 8-4.700s8 2 8 4.700-3.600 4.700-8 4.700-8-2-8-4.700zM4 9.500v5c0 2.700 3.600 4.700 8 4.700s8-2 8-4.700v-5M13.600 7.300a2.700 2.300 0 1 0 1.200 3.500 3 2.500 0 0 1-1.200-3.500z'),
	day: c(12, 12, 4) + p('M12 2.800v2.400M12 18.800v2.400M2.800 12h2.400M18.800 12h2.400M5.500 5.500l1.700 1.700M16.800 16.800l1.700 1.700M18.500 5.500l-1.700 1.700M7.200 16.800l-1.700 1.700'),
	night: p('M19.600 14.600A8.200 8.200 0 0 1 9.400 4.400a8.200 8.200 0 1 0 10.200 10.200z'),
	bubble_rain: c(8, 7.5, 3.6) + c(16.4, 12.2, 2.9) + c(9, 17.4, 2.6) + c(17, 4.9, 1.2) + c(17.2, 19.4, 1.1),
	aurora: p('M3.500 16.500c2-9 4.500-9 6.500-4.500s4.500 4 6-1 2.500-6 4.500-6.500M3.500 20.500c2-5 4.500-5 6.500-2.500s4.500 2.500 6-.5 2.500-3.500 4.500-4'),
	lock: p('M6 11h12v9H6zM8.500 11V8a3.500 3.500 0 0 1 7 0v3'),
	buddy: c(8.5, 8, 3) + c(16.3, 9.2, 2.4) + p('M2.800 19.500c0-3.700 2.300-6 5.700-6s5.700 2.300 5.700 6M15.800 14.300c3.100-.2 5.400 1.700 5.400 5'),
	star: p('M12 3.200l2.700 5.500 6.100.9-4.400 4.300 1 6.100-5.400-2.900-5.400 2.900 1-6.100-4.400-4.300 6.100-.9z'),
	beamer: p('M3.800 9.200h7.400l4-2.700v11l-4-2.700H3.800zM7 14.800v4.400M18.200 12h3M17.800 8.200l2.400-1.700M17.800 15.800l2.400 1.700'),
	scanner: c(12, 14, 1.6) + p('M8.300 17.500a5.200 5.200 0 1 1 7.400 0M5.300 20.300a9.200 9.200 0 1 1 13.400 0'),
	rocket: p('M12 2.800c3.200 2.500 4.600 5.800 4.600 9.300 0 1.800-.4 3.500-1.100 5h-7c-.7-1.500-1.100-3.200-1.100-5 0-3.500 1.400-6.800 4.600-9.300zM7.500 13l-3 3.400v3.200l4-2.500M16.500 13l3 3.400v3.200l-4-2.500M10.500 19.800l1.500 1.700 1.500-1.700') + c(12, 9.6, 1.9),
	suit: p('M8.500 3.500C5.800 5 4 6.600 3.300 8.700L5.200 12l1.900-.8V20.500h9.800V11.200l1.900.8 1.900-3.300C20 6.600 18.200 5 15.500 3.500M8.500 3.500a3.600 3.600 0 0 0 7 0M12 11.500v5M9.800 14h4.400'),
	tap: c(12, 7.4, 2.2) + p('M7.200 9.800A5.400 5.400 0 1 1 16.800 9.800M10.200 8.500v8.200l-2-1.700c-1.200-.9-2.600.5-1.700 1.700l3.300 4.500h6.400c1-1.700 1.500-3.200 1.500-5.200 0-1.700-1-2.400-3.900-2.800V8.500'),
	left: p('M20 12H4.500M10.500 5.800L4.300 12l6.200 6.200'),
	auto: p('M19.400 9.300A7.900 7.900 0 0 0 4.800 9M4.600 14.700A7.900 7.900 0 0 0 19.200 15M19.800 4.800v4.700h-4.700M4.200 19.200v-4.700h4.700'),
	click: '<rect x="6" y="3" width="12" height="18" rx="6"/>' + p('M12 3v7M6 10h12') + f(p('M11.200 3.900C8.500 4.200 6.800 6.400 6.800 9.200H11.200z')), // the left button is the one to press
	sounds: p('M4 9.300h3.600L12.500 5v14l-4.900-4.300H4zM15.700 9a4.300 4.300 0 0 1 0 6M18.300 6.300a8 8 0 0 1 0 11.400'),
	music: p('M9 17.300V5.300l10-2v12') + c(6.6, 17.3, 2.4) + c(16.6, 15.3, 2.4),
	calm: p('M3.500 9c2.100-2 4.300-2 6.400 0s4.300 2 6.400 0 2.800-1.800 4.200-1.500M3.500 15.500c2.100-2 4.300-2 6.400 0s4.300 2 6.400 0 2.800-1.800 4.200-1.500'),
	alien: p('M5 20.500c0-6.500 2.500-10.500 7-10.500s7 4 7 10.500zM9 10.700L7.300 5.500M15 10.700l1.700-5.200') + c(7, 4.3, 1.3) + c(17, 4.3, 1.3) + f(c(9.7, 15.2, 1.1) + c(14.3, 15.2, 1.1)),
	clock: c(12, 12, 8.4) + p('M12 7.200V12l3.200 2.200'),
	check: p('M5 12.500l4.500 4.500L19 7.500'),
	hand: p('M7 12.500V6.800a1.500 1.500 0 0 1 3 0V11M10 11V4.700a1.500 1.500 0 0 1 3 0V11M13 11V5.700a1.500 1.500 0 0 1 3 0V12M16 9.500a1.500 1.500 0 0 1 3 0V14c0 4-2.300 7-6.300 7-3 0-4.700-1.500-6.200-4.200L4.300 13c-.8-1.500 1-2.700 2.200-1.500L8.500 14'),
	sell: p('M3.800 11.700V4.500h7.200l9.200 9.200-7.200 7.200z') + c(7.9, 8.6, 1.4),
	leaf: p('M5 19C4 10.500 8.500 5 19.500 4.500 20 15.500 14.500 20 7 17.500M4 21c1.500-4.500 4.500-8 9-10.500'),
	drop: p('M12 3.200c3.600 4.400 6 7.600 6 11a6 6 0 0 1-12 0c0-3.400 2.400-6.600 6-11z'),
	gem: p('M7.500 4.500h9l4 5L12 20.500 3.500 9.500zM3.500 9.500h17M9 9.500l3 11 3-11'),
	skull: p('M12 3.800l9 16H3zM12 9.800v4.700') + f(c(12, 17.2, 1.05)), // danger: a warning sign, nobody dies here
	kiosk: p('M4.500 10.500V20h15v-9.500M3.300 9.500L5.500 4h13l2.200 5.500c0 1.400-1.200 2.300-2.900 2.300s-2.900-.9-2.900-2.300c0 1.400-1.200 2.300-2.900 2.300S9.100 10.900 9.100 9.500c0 1.400-1.200 2.300-2.900 2.300S3.300 10.900 3.300 9.500zM9 20v-4.500h6V20'),
	lure: f(c(12, 12, 1.3)) + p('M8.500 15.500a5 5 0 1 1 7 0M5.600 18.400a9 9 0 1 1 12.800 0'),
	close: p('M6 6l12 12M18 6L6 18'),
	next: p('M9 5l7 7-7 7'),
	up: p('M12 19.500V5M5.800 11L12 4.800 18.200 11'),
	heart: f(p('M12 20C6.500 15.800 3.500 12.700 3.500 9.200 3.500 6.500 5.500 4.600 8 4.600c1.700 0 3.200.9 4 2.400.8-1.500 2.300-2.400 4-2.400 2.500 0 4.500 1.900 4.500 4.600 0 3.500-3 6.600-8.500 10.800z')),
	talk: p('M4 5h16v11.500h-8.500L7 20.500v-4H4zM8 9h8M8 12.500h5'),
	unknown: p('M8.300 8.800a3.800 3.800 0 1 1 5.700 3.300c-1.300.8-2 1.600-2 3.200') + f(c(12, 19, 1.2)),
	out: f(c(12, 12, 4.2)), // someone is here now
	away: c(12, 12, 4),
	trace: p('M4 20.500c.5-5-.5-8-2-10.500M9 20.500c0-6 .5-10.500 3.500-15M12 20.500c.5-4.500 2-7.500 5-9.500M17 20.500c0-2.500.8-4.500 3-6'),
	soft: '', // drawn below: a round shade that fades out, lies behind text
};
const CELL = 128, COLUMNS = 8, SIZE = 1024, EDGE = 7, WIDTH = 1.7;

(async () => {
	const names = Object.keys(ICONS);
	const inner = CELL - EDGE * 2, k = inner / 24;
	const cell = (name, i) => {
		const x = i % COLUMNS * CELL, y = Math.floor(i / COLUMNS) * CELL;
		if (name === 'soft') return `<circle cx="${x + 64}" cy="${y + 64}" r="62" fill="url(#soft)"/>`;
		return `<g transform="translate(${x + EDGE} ${y + EDGE}) scale(${k})" fill="none" stroke="white" stroke-width="${WIDTH}" stroke-linecap="round" stroke-linejoin="round">${ICONS[name]}</g>`;
	};
	const stops = [...Array(13)].map((_, i) => { const t = i / 12; return `<stop offset="${t}" stop-color="white" stop-opacity="${(Math.cos(t * Math.PI) + 1) / 2}"/>`; }).join('');
	const svg = `<svg xmlns="http://www.w3.org/2000/svg" width="${SIZE}" height="${SIZE}"><defs><radialGradient id="soft">${stops}</radialGradient></defs>${names.map(cell).join('')}</svg>`;
	const browser = await chromium.launch();
	const page = await browser.newPage({ viewport: { width: SIZE, height: SIZE } });
	await page.setContent(`<style>body{margin:0}</style>${svg}`);
	await page.screenshot({ path: path.join(__dirname, 'lines.png'), omitBackground: true });
	const sheet = process.argv[process.argv.indexOf('--sheet') + 1];
	if (process.argv.includes('--sheet')) {
		await page.setContent(`<style>body{margin:0;background:#22404a;font:15px sans-serif;color:#fff}span{position:absolute;opacity:.7}</style>${svg}${names.map((n, i) => `<span style="left:${i % 8 * 128 + 4}px;top:${Math.floor(i / 8) * 128}px">${n}</span>`).join('')}`);
		await page.screenshot({ path: sheet, clip: { x: 0, y: 0, width: SIZE, height: Math.ceil(names.length / 8) * 128 } });
	}
	await browser.close();
	const rows = names.map((n, i) => `\t${n} = ${i},\n`).join('');
	fs.writeFileSync(path.join(__dirname, '../../src/shared/Config/LineIcons.luau'),
`--!strict
-- Written by tools/ui/icons.js: where each line icon stands in the one picture PaintIds.lines.ui. Cells count from the top
-- left, row by row.

local LineIcons = {}

LineIcons.cell = ${CELL} -- pixels
LineIcons.columns = ${COLUMNS}

LineIcons.index = {
${rows}} :: { [string]: number }

return table.freeze(LineIcons)
`);
	console.log(names.length, 'icons');
})();
