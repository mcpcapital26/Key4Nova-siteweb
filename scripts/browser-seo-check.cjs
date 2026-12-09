/* Local Chromium QA. External tracking and real application submissions are blocked. */
const { chromium } = require(process.env.PLAYWRIGHT_MODULE || 'playwright');
const fs = require('node:fs');
const path = require('node:path');
const assert = require('node:assert/strict');
const output = process.env.SEO_BUILD_DIR || '/tmp/key4nova-site';
const origin = 'http://127.0.0.1:8000';
const manifest = JSON.parse(fs.readFileSync(path.join(output, 'job-pages.json')));
const articles = JSON.parse(fs.readFileSync('content/insights.json'));
const routes = ['/', '/entreprises/', '/offres/', '/insights/', '/a-propos/', '/flex/', '/confidentialite/',
  '/en/', '/en/companies/', '/en/careers/', '/en/insights/', '/en/about/', '/en/flex/', '/en/privacy/',
  '/nl/', '/nl/bedrijven/', '/nl/vacatures/', '/nl/insights/', '/nl/over-ons/', '/nl/flex/', '/nl/privacy/'];
for (const a of articles) routes.push((a.lang === 'fr' ? '/insights/' : '/en/insights/') + a.slug + '/');
for (const versions of Object.values(manifest)) routes.push(...Object.values(versions));
const feed = [{ id: 97, title: 'Supply Chain Manager', location: 'Limbourg', sector: 'Pharma', work_mode: 'Hybrid', text_nl: 'Regio: Limburg, België\nSupply Chain Manager. Een vacature met ervaring in planning en logistiek.', published_at: '2026-10-28T14:51:32+00:00' }];
(async () => {
  const browser = await chromium.launch({ headless: true, args: ['--no-sandbox'] });
  const page = await browser.newPage();
  const errors = []; let checks = 0, posts = 0, mode = 'active';
  page.on('pageerror', e => errors.push(e.message));
  await page.route('**/*', async route => {
    const url = new URL(route.request().url());
    if (url.pathname.includes('/functions/v1/website-application') || url.pathname === '/api/public/applications') {
      posts++;
      const body = route.request().postData();
      assert(body.includes('name="consent"')); assert(body.includes('name="language"'));
      return route.fulfill({ status: 200, contentType: 'application/json', body: '{"ok":true}' });
    }
    if (/\/api\/public\/job-offers\/\d+$/.test(url.pathname)) {
      if (mode === 'error') return route.abort();
      return route.fulfill({ status: mode === 'empty' ? 404 : 200, contentType: 'application/json', body: JSON.stringify(mode === 'empty' ? {ok:false,code:'job'} : feed[0]) });
    }
    if (url.pathname.includes('/rest/v1/public_job_offers') || url.pathname === '/api/public/job-offers') {
      if (mode === 'error') return route.abort();
      return route.fulfill({ status: 200, contentType: 'application/json', headers: {'X-Total-Count':mode === 'empty' ? '0' : String(feed.length)}, body: JSON.stringify(mode === 'empty' ? [] : feed) });
    }
    if (url.hostname === 'baseline.test') {
      let file = path.join('/tmp/key4nova-before', url.pathname);
      if (url.pathname.endsWith('/')) file = path.join(file, 'index.html');
      if (!fs.existsSync(file)) return route.fulfill({ status: 404, body: '' });
      const contentType = ({'.html':'text/html','.css':'text/css','.js':'text/javascript','.jpg':'image/jpeg','.png':'image/png','.svg':'image/svg+xml'})[path.extname(file)] || 'application/octet-stream';
      return route.fulfill({ status:200, contentType, body:fs.readFileSync(file) });
    }
    if (!['127.0.0.1', 'localhost', ''].includes(url.hostname)) return route.abort();
    return route.continue();
  });
  for (const width of [320, 375, 768, 1024, 1440]) {
    await page.setViewportSize({ width, height: 900 });
    for (const route of routes) {
      const response = await page.goto(origin + route);
      assert.equal(response.status(), 200, route);
      await page.waitForTimeout(30);
      assert.equal(await page.locator('h1').count(), 1, route);
      const overflow = await page.evaluate(() => document.documentElement.scrollWidth > innerWidth);
      assert(!overflow, `Overflow ${width} ${route}`);
      if (width < 1241) {
        await page.locator('[data-menu]').click();
        await page.locator('.language-menu summary').click();
        assert(await page.locator('.language-options').isVisible());
        await page.keyboard.press('Escape'); await page.keyboard.press('Escape');
        assert.equal(await page.locator('[data-menu]').getAttribute('aria-expanded'), 'false');
      }
      checks++;
    }
  }
  // No-JS discovery and complete real job description in initial HTML.
  const staticPage = await browser.newPage({ javaScriptEnabled: false });
  await staticPage.route('**/www.googletagmanager.com/**', r => r.abort());
  await staticPage.goto(origin + '/nl/vacatures/97/');
  assert((await staticPage.locator('.offer-body').innerText()).length > 3000);
  assert((await staticPage.locator('[data-apply]').getAttribute('href')).startsWith('mailto:'));
  await staticPage.goto(origin + '/offres/');assert(await staticPage.locator('a[href="/nl/vacatures/97/"]').count() > 0);checks+=2;
  await staticPage.close();
  for (const route of ['/offres/','/en/careers/','/nl/vacatures/']) {
    mode='active'; await page.goto(origin + route);
    await page.waitForFunction(() => !document.querySelector('#job-list[aria-busy]'));
    assert.equal(await page.locator('[data-job-card]').count(),1);
    await page.locator('[data-job-search]').fill('zzzz-no-result');
    assert.equal(await page.locator('[data-job-card]:visible').count(),0);
    await page.locator('[data-job-search]').fill('');
    assert.equal(await page.locator('[data-job-card]:visible').count(),1);
    assert(await page.locator('[data-job-card] a[href$="/nl/vacatures/97/"]').count() > 0);
    checks++;
  }
  mode='empty';await page.goto(origin+'/offres/');await page.waitForFunction(()=>!document.querySelector('#job-list[aria-busy]'));
  assert.equal(await page.locator('[data-job-card]').count(),0);assert(await page.locator('.offers-empty').isVisible());checks++;
  mode='error';await page.goto(origin+'/offres/');await page.waitForFunction(()=>!document.querySelector('#job-list[aria-busy]'));
  assert.equal(await page.locator('[data-job-card]').count(),1);checks++;
  mode='empty';await page.goto(origin+'/nl/vacatures/97/');await page.locator('[data-job-unavailable]').waitFor({state:'visible'});
  assert.equal(await page.locator('#job-posting').count(),0);assert(!await page.locator('[data-apply]').isVisible());checks++;
  mode='error';await page.goto(origin+'/nl/vacatures/97/');await page.locator('[data-job-unavailable]').waitFor({state:'visible'});
  assert(!await page.locator('[data-apply]').isVisible());checks++;
  // Existing Supabase application contract: test with an intercepted POST, never a real candidate.
  mode='active';
  for (const route of ['/offres/','/en/careers/','/nl/vacatures/','/nl/vacatures/97/']) {
    await page.goto(origin+route);
    if (!route.endsWith('/97/')) await page.waitForFunction(()=>!document.querySelector('#job-list[aria-busy]'));
    await page.locator('[data-apply-job="97"]').click();
    await page.locator('dialog[open]').waitFor();
    await page.locator('.apply-form button[type=submit]').click();
    assert(await page.locator('.form-feedback').isVisible());
    for (const [name,value] of Object.entries({first_name:'Local',last_name:'Test',email:'qa@example.test',phone:'+32470000000'})) await page.locator('[name="'+name+'"]').fill(value);
    await page.locator('[name=consent]').check();
    await page.locator('.apply-form button[type=submit]').click();
    await page.locator('.apply-done').waitFor({state:'visible'});
    assert(await page.locator('.apply-done').isVisible());checks++;
  }
  assert.equal(posts,4);
  // Compare unchanged homepage pixels to HEAD, with the same external requests blocked.
  for (const width of [375,1440]) {
    await page.setViewportSize({width,height:900});
    const capture = async url => {
      await page.goto(url);
      await page.evaluate(async()=>{for(const i of document.images)i.loading='eager';await Promise.all([...document.images].map(i=>i.decode().catch(()=>{})));});
      return page.screenshot({fullPage:true,animations:'disabled'});
    };
    const before=await capture('http://baseline.test/');
    const after=await capture(origin+'/');
    fs.writeFileSync(`qa/seo-home-${width}.png`,after);
    assert(before.equals(after),`Homepage pixels changed at ${width}`);checks++;
  }
  await page.goto('file://'+process.cwd()+'/preview.html');
  await page.frameLocator('#preview').locator('h1').waitFor();
  assert.equal(await page.frameLocator('#preview').locator('iframe[src*="googletagmanager"]').count(),0);checks++;
  await page.goto('file://'+process.cwd()+'/preview.html#/offres/');
  await page.frameLocator('#preview').locator('[data-job-card]').first().waitFor();
  await page.frameLocator('#preview').locator('[data-job-card] a.text-link').first().click();
  await page.frameLocator('#preview').locator('.offer-body').waitFor();checks++;
  await page.setViewportSize({width:375,height:900});
  await page.goto(origin+'/nl/vacatures/97/');await page.screenshot({path:'qa/seo-job-375.png',fullPage:true});
  await page.goto(origin+'/en/insights/passivity-virus-infects-progress-infectious/');await page.screenshot({path:'qa/seo-article-375.png',fullPage:true});
  assert.deepEqual(errors,[]);
  const report={checks,routes:routes.length,widths:[320,375,768,1024,1440],mockApplicationPosts:posts,realApplicationPosts:0,homepagePixelComparison:'identical at 375 and 1440',errors};
  fs.writeFileSync('qa/seo-browser-results.json',JSON.stringify(report,null,2)+'\n');console.log(JSON.stringify(report));
  await browser.close();
})().catch(e=>{console.error(e);process.exitCode=1;});
