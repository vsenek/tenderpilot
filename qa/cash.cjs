const assert=require('node:assert/strict');
const {assess,defaults,examples}=require('../public/radar.js');
const offer=examples(defaults)[0];
for (const [cash,expected] of [[5000,0],[3700,0],[3699.99,1],[0,1]]) {
 const r=assess(offer,{...defaults,cash},{});
 assert.equal(r.gap,370000);
 assert.equal(r.priority,expected,'priority at EUR '+cash);
}
console.log('Cash priority: 4 scenarios passed')
