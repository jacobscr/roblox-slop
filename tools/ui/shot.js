// Pictures of the pages that preview.luau wrote: node tools/ui/shot.js DIR [filter]
const { chromium } = require('playwright'), fs = require('fs'), path = require('path');
(async () => {
  const [dir, filter] = process.argv.slice(2), browser = await chromium.launch();
  for (const file of fs.readdirSync(dir).filter(f => f.endsWith('.html') && (!filter || f.includes(filter)))) {
    const phone = file.startsWith('phone');
    const page = await browser.newPage({ viewport: phone ? { width: 852, height: 393 } : { width: 1920, height: 1080 }, deviceScaleFactor: phone ? 2 : 1 });
    await page.goto('file://' + path.resolve(dir, file));
    await page.evaluate(() => document.fonts.ready);
    await page.screenshot({ path: path.join(dir, file.replace('.html', '.jpg')), type: 'jpeg', quality: 82 });
    await page.close();
  }
  await browser.close();
})();
