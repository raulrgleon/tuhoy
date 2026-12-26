// Run with Playwright installed (or NODE_PATH pointing to the desktop runtime).
const {chromium} = require('playwright');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const http = require('node:http');
const theme = path.join(__dirname, '../themes/tuhoy');
const controls = fs.readFileSync(path.join(theme, 'partials/language-switch.hbs'), 'utf8');
const fixture = `<!doctype html><html lang="es"><head><meta charset="utf-8"><title>Noticias</title></head><body>
<header data-header><div class="th-language-inner">${controls}<p data-language-status translate="no"></p></div>
<button data-menu-toggle aria-expanded="false">Menú</button><p data-today-date>TuHoy</p></header>
<div data-drawer hidden><div data-drawer-panel><button data-menu-close>Cerrar</button><a href="/noticia/">Leer</a></div></div>
<main><h1>Noticias</h1><p>Texto original con <strong>énfasis</strong>.</p>
<a id="internal" href="/noticia/?page=2">Leer</a><a id="external" href="https://example.com/">Fuente</a>
<a id="portal" href="#/portal/signup" data-portal="signup">Cuenta</a>
<input placeholder="Tu correo" aria-label="Tu correo"><img alt="Foto" src="data:image/gif;base64,R0lGODlhAQABAIAAAAAAAP///yH5BAEAAAAALAAAAAABAAEAAAIBRAA7">
<button data-copy-link>Copiar</button><span data-share-status></span></main>
<script src="/main.js" defer></script><script src="/language.js" defer></script></body></html>`;
const strings = {'Noticias':'News','Menú':'Menu','Cerrar':'Close','Leer':'Read','Texto original con':'Original text with','énfasis':'emphasis','.':'.','Fuente':'Source','Cuenta':'Account','Tu correo':'Your email','Foto':'Photo','Copiar':'Copy'};
const filename = 'a'.repeat(64)+'.json';
let mode = 'ready';
const server = http.createServer((req,res)=>{
 const url = new URL(req.url, 'http://localhost');
 if (url.pathname === '/main.js' || url.pathname === '/language.js') {
  res.setHeader('Content-Type','application/javascript');res.end(fs.readFileSync(path.join(theme,'assets/js',url.pathname.slice(1))));
 } else if (url.pathname.endsWith('index.json')) {
  res.setHeader('Content-Type','application/json');
  const respond = ()=>{res.statusCode=mode==='missing'?404:200;res.end(JSON.stringify({pages:{'/':filename}}));};
  mode === 'slow' ? setTimeout(respond,200) : respond();
 } else if (url.pathname.endsWith(filename)) {
  res.setHeader('Content-Type','application/json');res.end(JSON.stringify({strings}));
 } else {res.setHeader('Content-Type','text/html');res.end(fixture);}
});
(async()=>{
 await new Promise(resolve=>server.listen(0,'127.0.0.1',resolve));
 const origin = `http://127.0.0.1:${server.address().port}`;
 const browser = await chromium.launch({headless:true,channel:process.env.PLAYWRIGHT_CHANNEL || 'chrome'});
 try {
  const context = await browser.newContext();const page = await context.newPage();const errors=[];
  page.on('pageerror',e=>errors.push(e.message));await page.goto(origin);await page.waitForLoadState('networkidle');
  const original = await page.locator('main').innerHTML();
  const en = ()=>page.getByRole('button',{name:'English',exact:true}).click();
  const es = ()=>page.getByRole('button',{name:'Español',exact:true}).click();
  const waitEnglish = async()=>{await page.waitForFunction(()=>document.querySelector('[data-language-status]').textContent!=='Cargando traducción…');assert.equal(await page.locator('html').getAttribute('lang'),'en',await page.locator('[data-language-status]').innerText());};
  assert.equal(await page.locator('html').getAttribute('lang'),'es');
  await en();await waitEnglish();assert.equal(await page.locator('h1').innerText(),'News');
  assert.equal(await page.locator('input').getAttribute('placeholder'),'Your email');
  assert.equal(await page.locator('input').inputValue(),'');
  await page.reload();await waitEnglish();await es();assert.equal(await page.locator('main').innerHTML(),original);
  console.log('PASS ES/EN, saved preference, title/attributes, exact original restoration');
  await en();await waitEnglish();
  await page.evaluate(()=>{document.querySelector('#internal').addEventListener('click',e=>e.preventDefault());document.querySelector('#internal').click()});
  assert.match(await page.locator('#internal').getAttribute('href'),/page=2&lang=en/);
  assert.equal(await page.locator('#external').getAttribute('href'),'https://example.com/');
  assert.equal(await page.locator('#portal').getAttribute('href'),'#/portal/signup');
  await es();assert.equal(await page.locator('#internal').getAttribute('href'),'/noticia/?page=2');
  console.log('PASS internal links preserve language; external/account links unchanged; Spanish restores URLs');
  mode='missing';await en();await page.waitForFunction(()=>document.querySelector('[data-language-status]').textContent.includes('no disponible'));
  assert.equal(await page.locator('main').innerHTML(),original);
  mode='ready';await page.evaluate(()=>document.querySelector('h1').textContent='Noticia nueva');
  await en();await page.waitForFunction(()=>document.querySelector('[data-language-status]').textContent.includes('no disponible'));
  assert.equal(await page.locator('html').getAttribute('lang'),'es');assert.equal(await page.locator('h1').innerText(),'Noticia nueva');
  console.log('PASS missing/stale caches fail closed, without mixed content');
  await page.reload();mode='slow';await en();await es();await page.waitForLoadState('networkidle');
  assert.equal(await page.locator('html').getAttribute('lang'),'es');mode='ready';
  strings.Noticias='<img src=x onerror="window.injected=true">';await en();await waitEnglish();
  assert.equal(await page.locator('h1 img').count(),0);assert.equal(await page.evaluate(()=>window.injected),undefined);
  await es();strings.Noticias='News';
  console.log('PASS cancellation and inert rendering of model output (no HTML execution)');
  for (const width of [320,390,768,1366]) {
   await page.setViewportSize({width,height:850});assert(await page.getByRole('button',{name:'English',exact:true}).isVisible());
  }
  await page.locator('[data-menu-toggle]').click();assert(await page.locator('[data-drawer]').isVisible());
  await page.keyboard.press('Escape');assert(!(await page.locator('[data-drawer]').isVisible()));
  assert.deepEqual(errors,[]);console.log('PASS mobile/desktop controls and menu, no JS errors');
 } finally {await browser.close();server.close();}
})().catch(e=>{console.error(e);server.close();process.exitCode=1});
