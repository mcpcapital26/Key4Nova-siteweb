/* Local synthetic build only. Every API request is intercepted, all external traffic blocked. */
const { chromium } = require(process.env.PLAYWRIGHT_MODULE || 'playwright');
const assert = require('node:assert/strict');
const origin = process.env.SITE_QA_ORIGIN || 'http://127.0.0.1:8908';
const liveSynthetic = process.env.WEBSITE_LIVE_SYNTHETIC === '1';
const job = {id:97,title:'Synthetic vacancy',location:'Belgium',sector:'Synthetic',published_at:'2026-12-01T10:00:00Z',text_fr:'Synthetic reviewed FR',text_nl:'Synthetic reviewed NL',text_en:'Synthetic reviewed EN'};
let activeBrowser;
(async()=>{
  const browser=await chromium.launch({headless:true});activeBrowser=browser;const page=await browser.newPage();
  let posts=[],mode='active',ambiguous=true,blockedLegacy=0,missingConfig=false,missingHelper=false;const errors=[];
  page.on('pageerror',e=>errors.push(e.message));
  await page.route('**/*',async route=>{
    const request=route.request(),url=new URL(request.url());
    if((missingConfig && url.pathname==='/website-api-config.js') || (missingHelper && url.pathname==='/website-api.js'))return route.fulfill({status:404,body:''});
    if(url.hostname.endsWith('supabase.co')){blockedLegacy++;return route.abort();}
    if(url.pathname==='/api/public/applications'){
      assert.equal(url.origin,'http://127.0.0.1:8898');
      assert.equal(request.method(),'POST');assert(!request.headers().authorization);assert(!request.headers().apikey);assert(!request.headers().cookie);
      const body=request.postData();const match=/name="submission_key"\r?\n\r?\n([a-f0-9-]{36})/.exec(body);assert(match,'durable submission key');
      assert(body.includes('name="consent"'));posts.push(match[1]);
      const upstream=liveSynthetic ? await route.fetch() : null;
      if(upstream)assert.equal(upstream.status(),200);
      if(ambiguous){ambiguous=false;return route.fulfill({status:503,contentType:'application/json',body:'{"ok":false,"code":"server"}'});}
      if(upstream)return route.fulfill({response:upstream});
      return route.fulfill({status:200,contentType:'application/json',body:'{"ok":true}'});
    }
    if(url.pathname.startsWith('/api/public/job-offers')){
      assert.equal(url.origin,'http://127.0.0.1:8898');
      if(liveSynthetic && mode==='active')return route.fulfill({response:await route.fetch()});
      if(mode==='error')return route.fulfill({status:503,contentType:'application/json',body:'{"ok":false,"code":"server"}'});
      if(/\/97$/.test(url.pathname))return route.fulfill({status:mode==='empty'?404:200,contentType:'application/json',body:JSON.stringify(mode==='empty'?{ok:false,code:'job'}:job)});
      return route.fulfill({status:200,contentType:'application/json',headers:{'Access-Control-Allow-Origin':origin,'Access-Control-Expose-Headers':'X-Total-Count','X-Total-Count':mode==='empty'?'0':'1'},body:JSON.stringify(mode==='empty'?[]:[job])});
    }
    if(url.origin!==origin)return route.abort();return route.continue();
  });
  for(const [index,path] of ['/offres/97/','/nl/vacatures/97/','/en/careers/97/'].entries()){
    await page.goto(origin+path);await page.locator('[data-apply]').click();
    for(const [name,value] of Object.entries({first_name:'Synthetic',last_name:'Applicant',email:'synthetic@example.invalid',phone:'+32470123456'}))await page.locator('[name="'+name+'"]').fill(value);
    await page.locator('[name="consent"]').check();await page.waitForTimeout(3200);
    await page.locator('.apply-form button[type=submit]').click();
    if(index===0){
      await page.locator('.form-feedback.error').waitFor({state:'visible'});
      assert.equal(await page.locator('[name=email]').inputValue(),'synthetic@example.invalid');
      await page.locator('.apply-cancel').click();await page.locator('[data-apply]').click();await page.waitForTimeout(3200);
      await page.locator('.apply-form button[type=submit]').click();
    }
    await page.locator('.apply-done').waitFor({state:'visible'});
  }
  assert.equal(posts.length,4);assert.equal(posts[0],posts[1]);assert.notEqual(posts[1],posts[2]);
  mode='empty';await page.goto(origin+'/offres/');await page.locator('.offers-empty').waitFor({state:'visible'});assert.equal(await page.locator('[data-job-card]').count(),0);
  await page.goto(origin+'/offres/97/');await page.locator('[data-job-unavailable]').waitFor({state:'visible'});assert.equal(await page.locator('[data-apply]:visible').count(),0);assert.equal(await page.locator('#job-posting').count(),0);
  mode='error';await page.goto(origin+'/nl/vacatures/97/');await page.locator('[data-job-unavailable]').waitFor({state:'visible'});assert.equal(await page.locator('[data-apply]:visible').count(),0);
  mode='active';missingConfig=true;await page.goto(origin+'/offres/97/');await page.locator('[data-job-unavailable]').waitFor({state:'visible'});assert.equal(await page.locator('[data-apply]:visible').count(),0);
  missingHelper=true;await page.goto(origin+'/en/careers/97/');await page.locator('[data-job-unavailable]').waitFor({state:'visible'});assert.equal(await page.locator('[data-apply]:visible').count(),0);
  assert.equal(blockedLegacy,0);assert.deepEqual(errors,[]);
  console.log(JSON.stringify({languages:3,syntheticPosts:posts.length,liveSyntheticAPI:liveSynthetic,retryKeyPreserved:true,emptyExpiredAndFailureStatesPassed:true,missingConfigurationAndHelperFailClosed:true,legacyFallbackRequests:blockedLegacy,realApplicationsSent:0}));await browser.close();
})().catch(async error=>{console.error(error);if(activeBrowser)await activeBrowser.close();process.exitCode=1;});
