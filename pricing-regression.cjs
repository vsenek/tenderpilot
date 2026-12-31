'use strict';
const assert=require('node:assert/strict');
const {assess,forecast,defaults,examples}=require('./public/radar.js');
const offer=examples(defaults)[0];
const terms={words:80000,price:12000,days:60,advance:30};
const score=(p={},v={})=>forecast({...defaults,...p},{...terms,...v});
for(const value of [null,undefined,NaN,-1,Infinity,'','5000',.001]){
  assert.equal(score({cash:value}).shortfall,null);
  assert.equal(score({},{advance:value}).gap,null);
  assert.equal(score({},{days:value}).gap,null);
}
for(const value of [0,-5,Infinity,NaN,.001,'12000']){
  assert.equal(score({},{price:value}).profit,null);
  assert.equal(score({},{words:value}).gap,null);
}
assert.equal(score({cash:3699.99}).shortfall,1);
assert.equal(score({cash:3700}).shortfall,0);
assert.equal(score({cash:0}).shortfall,370000);
assert.equal(assess(offer,{...defaults,cash:null},{}).priority,2);
assert.equal(score({},{days:15,price:6400}).gap,90000);
assert.equal(score({},{days:0}).gap,0);
assert.equal(score({},{advance:100}).gap,0);
assert.equal(score({},{advance:30.1}).gap,368800);
assert.equal(score({},{price:null}).price,960000);
assert.equal(score({target:99}).floor,73000000);
for(const target of [0,1.1,24.9,25,33.3,96.7,99]){
  const {cost,floor,profit,ledger}=score({target});
  const retained=1000-Math.round(10*target);
  assert(floor*retained>=cost*1000);
  assert((floor-1)*retained<cost*1000);
  assert.equal(ledger.at(-1).balance,profit);
}
console.log('Pricing regressions passed: missing cash, invalid inputs, payment timing, fractional percentages and minimum quotes.');
