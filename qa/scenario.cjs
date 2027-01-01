// Logic-only exercise of real event handlers. No layout or rendering assertions.
const vm=require('node:vm'),fs=require('node:fs'),assert=require('node:assert/strict');
const html=fs.readFileSync('public/index.html','utf8'),ids={},storage=new Map();
function make(tag){
 return {tag,value:'',dataset:{},children:[],style:{},classList:{add(){}},files:[],
 append(c){this.children.push(c)},prepend(c){this.children.unshift(c)},replaceChildren(){this.children=[]},
 querySelectorAll(){return []},setAttribute(){},removeAttribute(){},scrollIntoView(){},focus(){},showModal(){this.open=true},close(){this.open=false},
 checkValidity(){return this.elements?this.elements.every(e=>e.value!==''&&Number.isFinite(e.valueAsNumber)):true},
 reportValidity(){return this.checkValidity()},reset(){this.elements.forEach(x=>x.value=x.initial)},
 get valueAsNumber(){return Number(this.value)}}
}
for(const [_,tag,id,rest] of html.matchAll(/<(\w+) [^>]*?\bid="([^"]+)"([^>]*)>/g)){
 const e=ids[id]=make(tag);e.id=id;e.value=e.initial=rest.match(/value="([^"]+)"/)?.[1]||'';
}
ids.planner.elements=['price','words','rate','fixed','target','advance','pay','collect'].map(k=>ids[k]);
ids.filter.value='eligible';
// The real filter contains the persistent new-today option; model that DOM lookup.
const todayOption=make('option');todayOption.value='today';
ids.filter.querySelector=selector=>selector==='[value=today]'?todayOption:null;
const form={};ids.form.elements={namedItem:k=>form[k]??=make('input')};
const context=vm.createContext({
 document:{getElementById:id=>ids[id],createElement:make,querySelector:()=>make('a')},
 location:{protocol:'file:',hash:'#radar',hostname:'',search:''},scrollTo(){},setInterval(){},addEventListener(){},
 requestAnimationFrame:f=>f(),localStorage:{getItem:k=>storage.get(k),setItem:(k,v)=>storage.set(k,v)},
 FormData:class{entries(){return Object.entries(form).map(([k,v])=>[k,String(v.value)])}[Symbol.iterator](){return this.entries()[Symbol.iterator]()}}
});
vm.runInContext('window=globalThis',context);
for (const f of ['app','radar'])vm.runInContext(fs.readFileSync('public/'+f+'.js','utf8'),context,{timeout:1500});
const scenario=()=>vm.runInContext('scenario',context);
(async()=>{
 assert.equal(scenario().minimum,973334);
 assert.equal(todayOption.textContent,'New today · 0');
 ids.profile.onclick();form.name.value='QA Studio';ids.form.onsubmit({preventDefault(){}});
 assert.equal(JSON.parse(storage.get('pilot.profile')).name,'QA Studio');
 ids.examples.onclick();assert.equal(ids.board.children.filter(e=>e.tag==='details').length,3);
 ids.search.value='zz_no_hit';ids.search.oninput();assert.equal(ids.board.children.some(e=>e.tag==='details'),false);
 ids.search.value='';ids.filter.value='good';ids.filter.onchange();
 const cards=ids.board.children.filter(e=>e.tag==='details');assert.equal(cards.length,1);
 cards[0].children[1].children.find(e=>e.textContent==='Open bid review').onclick();
 assert.equal(context.location.hash,'review');assert.equal(scenario().gap,370000);assert.equal(scenario().price-scenario().costs,470000);
 ids.advance.value='75';ids.planner.oninput();assert.equal(scenario().gap,0);ids.pin.onclick();
 assert.equal(JSON.parse(storage.get('pilot.quotes')).demo0.advance,75);
 ids.new.onclick();await ids.run.onclick();assert.match(ids.status.textContent,/Paste text/);
 ids.sample.onclick();await ids.run.onclick();assert.equal(scenario().recommendation,'Renegotiate');
 ids.fixed.value='400';ids.planner.oninput();assert.equal(scenario().recommendation,'Review funding');
 ids.advance.value='75';ids.planner.oninput();assert.equal(scenario().recommendation,'Review eligibility');
 await ids.history.onclick();assert(ids.items.children.length);
 console.log('Event handlers PASS');
})().catch(e=>{console.error(e);process.exitCode=1});
