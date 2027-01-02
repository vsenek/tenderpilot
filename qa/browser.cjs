'use strict';
const fs=require('node:fs'), assert=require('node:assert/strict');
const {chromium}=require('playwright');
const assets={'index.html':'text/html','app.js':'text/javascript','radar.js':'text/javascript','styles.css':'text/css'};
const origin='https://offline-fixture.github.io', out=process.argv[2];
async function run(browser,width){
 const errors=[];
 const ctx=await browser.newContext({viewport:{width,height:860},serviceWorkers:'block',offline:true,locale:'en-IE',timezoneId:'UTC'});
 await ctx.route('**/*',route=>{
   const u=new URL(route.request().url()), name=u.pathname.split('/').pop();
   if(u.origin!==origin||!Object.hasOwn(assets,name)||u.pathname!=='/public/'+name||route.request().method()!=='GET'){
     errors.push('blocked request');return route.abort();
   }
   return route.fulfill({body:fs.readFileSync('public/'+name),contentType:assets[name]+'; charset=utf-8',headers:{
    'Content-Security-Policy':"default-src 'none'; script-src 'self'; style-src 'self' 'unsafe-inline'; form-action 'none'; base-uri 'none'; frame-src 'none'"
   }});
 });
 await ctx.routeWebSocket('**/*',ws=>{errors.push('socket');ws.close()});
 const p=await ctx.newPage();p.setDefaultTimeout(4500);
 p.on('pageerror',()=>errors.push('pageerror'));
 p.on('console',m=>{if(m.type()==='error')errors.push('console')});
 ctx.on('page',page=>{errors.push('popup');page.close()});
 const $=s=>p.locator(s),click=s=>$(s).click();
 const state=async name=>{
   await $('#'+name+'View').waitFor({state:'visible'});
   assert.equal(await $('.tabs [aria-current=page]').getAttribute('href'),'#'+name);
   assert.equal(await $('main h1:visible').count(),1);
 };
 const shot=async (label,capture=true)=>{
   if(capture&&width!==1024)await p.screenshot({path:out+'/'+width+'-'+label+'.png',fullPage:true,animations:'disabled'});
   const issues=await p.evaluate(()=>{
     const bad=[],w=document.documentElement.clientWidth;
     if(document.documentElement.scrollWidth>w+1)bad.push('page');
     if(getComputedStyle(document.querySelector('nav')).display!=='flex')bad.push('stylesheet');
     for(const e of document.querySelectorAll('button,.tabs a,summary,summary div,.metrics div,#totals button,dialog')){
       const r=e.getBoundingClientRect();if(!r.width||!r.height)continue;
       if(r.left< -1||r.right>w+1||e.scrollWidth>e.clientWidth+1)bad.push(e.id||e.tagName);
     }
     const panel=document.querySelector('dialog[open]')||document;
     if(panel.id==='settings'){
       for(const action of panel.querySelectorAll('button')){
         const r=action.getBoundingClientRect();
         if(r.bottom>innerHeight||r.top<0||document.elementFromPoint(r.x+r.width/2,r.y+r.height/2)!==action)bad.push('profile action');
       }
       for(const select of panel.querySelectorAll('select')){
         const ctx=document.createElement('canvas').getContext('2d'),css=getComputedStyle(select);
         ctx.font=css.fontSize+' '+css.fontFamily;
         if(ctx.measureText(select.selectedOptions[0].textContent).width+parseFloat(css.paddingLeft)+24>select.clientWidth)bad.push('clipped '+select.name);
       }
     }
     const controls=[...panel.querySelectorAll('button,.tabs a,input,select')].map(e=>e.getBoundingClientRect()).filter(r=>r.width&&r.height);
     controls.forEach((a,i)=>{for(const b of controls.slice(i+1))
       if(Math.min(a.right,b.right)-Math.max(a.left,b.left)>1&&Math.min(a.bottom,b.bottom)-Math.max(a.top,b.top)>1)bad.push('overlap');
     });
     return bad;
   });
   if(issues.length)errors.push(label+' overflow '+issues.join(','));
 };
 await p.goto(origin+'/public/index.html#radar');
 await state('radar');
 const switchTo=async lang=>{
   const selector='#languages [lang='+lang+']';
   await $(selector).press('Enter');
   assert.equal(await $('html').getAttribute('lang'),lang);
   assert.equal(await $(selector).getAttribute('aria-pressed'),'true');
   assert.equal(await $('#languages [aria-pressed=true]').count(),1);
   assert.equal(await $(selector).evaluate(n=>n===document.activeElement),true);
 };
 await switchTo('ru');assert.equal(await $('#radarView h1').innerText(),'Тендеры');
 await p.reload();assert.equal(await $('html').getAttribute('lang'),'ru');
 await shot('ru-radar',false);
 await $('#profile').press('Enter');
 await shot('ru-profile',false);
 const active=()=>p.evaluate(()=>document.activeElement.name);
 assert.equal(await active(),'name');
 await p.keyboard.press('Tab');assert.equal(await active(),'pairs');
 await p.keyboard.press('Shift+Tab');assert.equal(await active(),'name');
 await p.keyboard.press('Escape');
 await $('#settings').waitFor({state:'hidden'});
 assert(await $('#profile').evaluate(e=>e===document.activeElement));
 await switchTo('en');await shot('radar');await click('#profile');await shot('profile');
 await $('#form [name=name]').fill('QA Studio');
 await $('#form [name=pairs]').fill('EN');await click('#form .primary');
 assert(await $('#settings').isVisible());
 await $('#form [name=pairs]').fill('EN-AR, EN-FR');await click('#form .primary');
 await p.reload();assert.match(await $('#agency').innerText(),/QA Studio/i);
 await $('#filter').selectOption('demo');assert.equal(await $('#board details').count(),3);
 await $('#search').fill('zz_no_hit');
 await switchTo('ru');assert.equal(await $('#search').inputValue(),'zz_no_hit');
 assert.match(await $('#board').innerText(),/Ничего не найдено\. Измените условия/);await switchTo('en');assert.equal(await $('#board details').count(),0);
 await $('#search').fill('');await click('[data-status="good"]');
 assert.equal(await $('#board details').count(),1);
 await $('#board summary').press('Enter');await shot('card');await switchTo('ru');await shot('ru-card',false);await switchTo('en');
 await p.getByRole('button',{name:'Open bid review'}).click();await state('review');
 assert.equal(await $('#price').inputValue(),'12000');
 assert.equal(await $('#profit').innerText(),'€4,700.00');assert.equal(await $('#gap').innerText(),'€3,700.00');
 const checkExport=async (advance,gap)=>{
   const [file]=await Promise.all([p.waitForEvent('download'),click('#download')]);
   const {scenario:s}=JSON.parse(fs.readFileSync(await file.path()));
   assert.equal(await $('#profit').innerText(),'€4,700.00');
   assert.equal(s.inputs.advance,advance);
   assert.equal(s.price,1200000);
   assert.equal(s.costs,730000);
   assert.equal(s.price-s.costs,470000);
   assert.equal(s.gap,gap);
 };
 await checkExport(30,370000);
 await shot('review');await $('#advance').fill('75');assert.equal(await $('#gap').innerText(),'€0.00');
 await checkExport(75,0);
 await switchTo('ru');assert.equal(await $('#advance').inputValue(),'75');
 assert.equal(await $('#gap').innerText(),'€0.00');await state('review');await shot('ru-review',false);await switchTo('en');
 await click('#pin');await state('radar');await $('#board [data-notice=demo0] summary').click();
 assert.equal(await $('#board [data-notice=demo0] input').nth(3).inputValue(),'75');
 await click('.tabs [href="#case"]');await state('case');await shot('case');await switchTo('ru');await shot('ru-case',false);await switchTo('en');
 await click('.tabs [href="#review"]');await click('#new');await click('#run');
 assert.match(await $('#status').innerText(),/Paste text/);
 await click('#sample');await click('#run');assert.equal(await $('#verdict').innerText(),'Renegotiate');
 await $('#fixed').fill('400');assert.equal(await $('#verdict').innerText(),'Review funding');
 await $('#advance').fill('75');assert.equal(await $('#verdict').innerText(),'Review eligibility');
 const [dl]=await Promise.all([p.waitForEvent('download'),click('#download')]);
 assert.equal(JSON.parse(fs.readFileSync(await dl.path())).scenario.gap,0);
 await click('#history');assert(await $('#items button').count()>0);
 await shot('en-history',false);await click('#close');
 await switchTo('ru');await click('#history');
 assert.match(await $('#storage').innerText(),/сохраните его в тендерах/);
 await shot('ru-history',false);await click('#close');
 await ctx.close();assert.deepEqual(errors,[]);
 console.log(width+' PASS');
}
(async()=>{
 const choices = process.platform==='darwin'
   ? ['/Applications/Google Chrome.app/Contents/MacOS/Google Chrome']
   : ['/opt/google/chrome/chrome','/usr/lib/chromium/chromium','/usr/lib64/chromium-browser/chromium-browser'];
 choices.push(chromium.executablePath());
 const executablePath=choices.find(file=>{try{fs.accessSync(file,fs.constants.X_OK);return fs.statSync(file).isFile()}catch{return false}});
 const useShell=process.env.PILOT_QA_HEADLESS==='1';
 if(!useShell&&!executablePath)throw Error('BROWSER_NOT_FOUND');
 const b=await chromium.launch({...(useShell?{}:{executablePath}),chromiumSandbox:true,args:['--disable-background-networking','--host-resolver-rules=MAP * ~NOTFOUND','--disable-sync']});
 try{for(const width of [360,390,768,1024,1440])await run(b,width)}finally{await b.close()}
})().catch(e=>{console.error(e.message.includes('SIGABRT')?'SIGABRT':e.stack.slice(0,900));process.exitCode=1});
