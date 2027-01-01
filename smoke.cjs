const fs = require('node:fs');
const vm = require('node:vm');
const assert = require('node:assert/strict');
const html = fs.readFileSync('public/index.html','utf8');
const elements = {};
function element(id) {
  return {id,style:{},append(){},reset(){},checkValidity(){return true},get valueAsNumber(){return Number(this.value)}};
}
for(const match of html.matchAll(/id="([^"]+)"([^>]*)>/g)){
  const item = element(match[1]);
  item.value = match[2].match(/value="([^"]+)"/)?.[1] || '';
  elements[item.id] = item;
}
elements.planner.elements = ['price','words','rate','fixed','target','advance','pay','collect'].map(id=>elements[id]);
const document = {getElementById:id=>elements[id],createElement:()=>element('')};
const context = vm.createContext({document,location:{protocol:'file:'}});
vm.runInContext(fs.readFileSync('public/app.js','utf8'),context);
context.module={exports:{}};vm.runInContext(fs.readFileSync('public/radar.js','utf8'),context);
vm.runInContext('render(example)', context);
function check(costs,gap,minimum,action){
  const scenario = vm.runInContext('scenario',context);
  assert.deepEqual([scenario.costs,scenario.gap,scenario.minimum,scenario.recommendation],[costs,gap,minimum,action]);
}
check(730000,730000,973334,'Renegotiate');
elements.fixed.value=400;
elements.planner.oninput();
check(720000,720000,960000,'Review funding');
elements.advance.value=75;
elements.planner.oninput();
check(720000,0,960000,'Review eligibility');
console.log('Three planner scenarios passed with simulated inputs.');
for(const row of JSON.parse(fs.readFileSync('qa/ungm.json','utf8'))){
  context.notice=row.text;
  const parsed=vm.runInContext('local(notice)',context);
  assert.ok(parsed.fields.deadline.value.includes(row.date),row.url);
  assert.equal(Number(parsed.fields.words.value)||null,row.words,row.url);
  assert.equal(parsed.fields.budget.value,null,row.url);
  assert.deepEqual(Object.keys(vm.runInContext('languagePairs(notice)',context)).sort(),row.pairs.split(' ').filter(Boolean).sort(),row.url);
}
console.log('20 UNGM excerpt checks passed in browser parser.');
const first='5.1.  Lot: LOT-0001\nDeadline for requesting additional information: 01/01/2099 09:00:00 (UTC+00:00)\nDeadline for receipt of tenders: 13/01/2099 11:00:00 (UTC+00:00)\nEnglish into Bulgarian';
const second='5.1.  Lot: LOT-0002\nDeadline for receipt of tenders: 13/01/2099 13:00:00 (UTC+02:00)\nEnglish into Croatian';
context.notice=first+'\n'+second;
assert.equal(vm.runInContext('local(notice).fields.deadline.value',context),'2099-01-13T11:00:00.000Z');
assert.deepEqual(Object.keys(vm.runInContext('languagePairs(notice)',context)).sort(),['EN-BG','EN-HR']);
for(const bad of [second.replace('13:00','14:00'),second.replace('13:00','24:00'),second.replace('13:00:00','13:60:00'),second.replace('13:00:00','13:00:60'),second.split('\n')[0],second.replace(' (UTC+02:00)',''),second.replace('13/01/2099','31/02/2099')]){
  context.notice=first+'\n'+bad;
  assert.equal(vm.runInContext('local(notice).fields.deadline.value',context),null);
}
context.notice=first.replaceAll('2099','2000');
assert.equal(vm.runInContext('local(notice).decision',context),'No bid');
console.log('Full-notice exact receipt and lot ambiguity checks passed in browser parser.');
