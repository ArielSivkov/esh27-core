// usage: node screenshot.js HTML OUT.png "REF"
// The sandbox browser has no direct route to sefaria.org, so each request the page makes is fetched live here (curl through the session proxy)
// and handed to the page; the page code is unchanged.
const { chromium } = require('playwright'); const { execFileSync } = require('child_process');
const [html, out, ref] = process.argv.slice(2);
(async () => {
  const b = await chromium.launch(); const pg = await b.newPage({ viewport: { width: 1320, height: 900 }, deviceScaleFactor: 2 });
  await pg.route('https://www.sefaria.org/api/**', route => {
    const body = execFileSync('curl', ['-s', '-m', '60', route.request().url()], { maxBuffer: 1 << 28 });
    route.fulfill({ status: 200, body, headers: { 'content-type': 'application/json', 'access-control-allow-origin': '*' } });
  });
  await pg.goto('file://' + html); await pg.fill('#ref', ref); await pg.click('button');
  await pg.waitForSelector('#out table', { timeout: 90000 });
  await pg.screenshot({ path: out, fullPage: true }); console.log(await pg.innerText('#status')); await b.close();
})();
