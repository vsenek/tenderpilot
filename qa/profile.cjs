'use strict';
// Exercise every native select value without a network or a stored profile.
const {chromium}=require('playwright');
const assert=require('node:assert/strict');
const fs=require('node:fs');
const types={'index.html':'text/html','app.js':'text/javascript','radar.js':'text/javascript','styles.css':'text/css'};
(async()=>{
  const choices=['/Applications/Google Chrome.app/Contents/MacOS/Google Chrome','/opt/google/chrome/chrome','/usr/lib/chromium/chromium',chromium.executablePath()];
  const executablePath=choices.find(file=>{try{fs.accessSync(file,fs.constants.X_OK);return fs.statSync(file).isFile()}catch{return false}});
  const useShell=process.env.PILOT_QA_HEADLESS==='1';
 if(!useShell&&!executablePath)throw Error('BROWSER_NOT_FOUND');
  const browser=await chromium.launch({...(useShell?{}:{executablePath}),chromiumSandbox:true,args:['--disable-background-networking','--host-resolver-rules=MAP * ~NOTFOUND','--disable-sync']});
  try {
    for(const width of [360,390,768,1024,1440]){
      const p=await browser.newPage({viewport:{width,height:700},offline:true,serviceWorkers:'block'});
      await p.route('**/*',route=>{
        const url=new URL(route.request().url()), name=url.pathname.slice(1);
        if(url.origin!=='https://offline-fixture.github.io'||!Object.hasOwn(types,name))return route.abort();
        return route.fulfill({body:fs.readFileSync('public/'+name),contentType:types[name]+'; charset=utf-8'});
      });
      await p.goto('https://offline-fixture.github.io/index.html');
      for(const lang of ['ru','en']){
        await p.click('#languages [lang='+lang+']');
        await p.click('#profile');
        const panel=p.locator('.profileFields');
        for(const [name,value] of [['service','both'],['service','translation'],['kind','individual'],['kind','company']]){
          const select=p.locator('#form [name='+name+']');
          if(!(await select.locator('option[value="'+value+'"]').count()))throw Error(name+' '+value);
          await select.selectOption(value);
          const fits=await select.evaluate(e=>{
            const css=getComputedStyle(e), ctx=document.createElement('canvas').getContext('2d');
            ctx.font=css.fontSize+' '+css.fontFamily;
            return ctx.measureText(e.selectedOptions[0].textContent).width+parseFloat(css.paddingLeft)+24<=e.clientWidth;
          });
          assert(fits,[width,lang,name,value].join(' '));
        }
        for(const end of [true,false]){
          await panel.evaluate((e,bottom)=>e.scrollTop=bottom?e.scrollHeight:0,end);
          for(const button of ['#cancelProfile','#form .primary']){
            assert(await p.locator(button).evaluate(e=>{
              const r=e.getBoundingClientRect();
              return r.top>=0&&r.bottom<=innerHeight&&document.elementFromPoint(r.x+r.width/2,r.y+r.height/2)===e;
            }));
          }
        }
        await p.click('#cancelProfile');
        console.log('Profile options and actions PASS',width,lang);
      }
      await p.close();
    }
  } finally {await browser.close()}
})().catch(err=>{console.error(err);process.exitCode=1});
