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
