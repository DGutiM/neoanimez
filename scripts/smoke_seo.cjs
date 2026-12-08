const {chromium, devices} = require('playwright');
const {spawn} = require('node:child_process');
const assert = require('node:assert/strict');
const path = require('node:path');
const root = path.resolve(__dirname, '..');
const base = 'http://127.0.0.1:4199';

(async () => {
  const browser = await chromium.launch({channel:'chrome'});
  try {
    for (const options of [{viewport:{width:1366,height:768}},devices['iPhone 13']]) {
      const ctx = await browser.newContext(options);
      const server = spawn(process.execPath, ['scripts/serve-preview.cjs','--port=4199','--mock-auth','--with-worker'], {cwd:root,stdio:['ignore','pipe','pipe']});
      try {
        await new Promise((ok, fail) => {server.stdout.once('data',ok);server.once('error',fail);server.once('exit',code=>fail(Error('Preview: '+code)));});
        const page = await ctx.newPage();
        await page.goto(base+'/anime/ataque-a-los-titanes/');
        assert.equal(await page.locator('h1').innerText(),'Ataque a los titanes');
        assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));
        await page.getByRole('link',{name:'Abrir ficha interactiva'}).click();
        await page.waitForFunction(()=>document.querySelector('#animeModal')?.classList.contains('open') && currentModalAnime?.mal_id===16498);
        const reject = page.locator('#cookieRejectBtn');
        if(await reject.isVisible()) await reject.click();
        await page.evaluate(()=>closeAnimeModal());
        await page.waitForFunction(()=>!document.querySelector('#animeModal').classList.contains('open'));
        await page.waitForFunction(()=>!!navigator.serviceWorker.controller);
        await page.goto(base+'/anime/death-note/');
        assert.equal(await page.locator('h1').innerText(),'Death Note');
        assert.ok(await page.evaluate(async()=>!!await caches.match(location.href)));
        await new Promise(ok=>{server.once('exit',ok);server.kill();});
        await page.reload({waitUntil:'domcontentloaded'});
        assert.equal(await page.locator('h1').innerText(),'Death Note');
        await page.goto(base+'/',{waitUntil:'domcontentloaded'});
        assert.equal(await page.locator('#animeModal').count(),1);
        console.log('OK: ficha, modal y caché independiente', options.viewport.width);
      } finally {server.kill();await ctx.close();}
    }
  } finally {await browser.close();}
})().catch(e=>{console.error(e);process.exitCode=1;});
