import assert from 'node:assert/strict';
import {createRequire} from 'node:module';
import {tenderDeadline,tenders} from './worker.mjs';
const require=createRequire(import.meta.url);
const {assess,defaults,notices}=require('./public/radar.js');
const DATE='deadline-receipt-tender-date-lot',TIME='deadline-receipt-tender-time-lot';
const make=(dates,times)=>({[DATE]:dates,[TIME]:times,'identifier-lot':(dates||[]).map((_,i)=>'LOT-'+i)});
const ecb=make(Array(7).fill('2027-01-13Z'),Array(7).fill('11:00:00Z'));
const cutoff=tenderDeadline(ecb);
assert.deepEqual(cutoff,{day:'2027-01-13T11:00:00.000Z',deadlineUnverified:false});
const row={id:'824037-2026',title:'Legal translation',...cutoff};
for(const [time,closed] of [['10:59:59',false],['11:00:00',true],['11:01:00',true]]){
  assert.equal(assess(row,defaults,{},Date.parse('2027-01-13T'+time+'Z')).reasons.includes('Deadline passed'),closed);
}
assert.deepEqual(tenderDeadline(make(['2027-01-07+01:00'],['14:00:00+01:00'])),{day:'2027-01-07T13:00:00.000Z',deadlineUnverified:false});
assert.deepEqual(tenderDeadline(make(['2027-01-07-05:00'],['23:59:00-05:00'])),{day:'2027-01-08T04:59:00.000Z',deadlineUnverified:false});
for(const input of [
  {...make(['2027-01-13Z'],['11:00:00Z']),'identifier-lot':['LOT-1','LOT-2']},make(['2027-01-13Z'],[]),make(['2027-01-13Z'],['11:00:00']),
  make(['2027-01-13Z'],['11:00:00+01:00']),
  make(['2027-01-13Z','2027-01-14Z'],['11:00:00Z','11:00:00Z']),
  make(['2027-01-13Z','2027-01-13Z'],['11:00:00Z','12:00:00Z']),
  make(['2027-01-13Z','2027-01-13Z'],['11:00:00Z']),
  make(['2027-02-30Z'],['11:00:00Z']),make(['2027-01-13Z'],['24:00:00Z']),
  make(['2027-01-13Z'],['11:00:00+99:00']),make(undefined,undefined)
]){
  const deadline=tenderDeadline(input);
  assert.equal(deadline.deadlineUnverified,true);
  const a=assess({...row,...deadline},defaults,{words:100000,price:15000},Date.parse('2027-01-13T11:01Z'));
  assert.equal(a.status,'Deadline unverified');
  assert.equal(a.group,'missing');
  assert.equal(a.reasons.includes('Deadline passed'),false);
}
for(const day of ['2027-01-13','2027-01-13T11:00:00','2027-02-30T11:00:00Z']){
  const a=assess({...row,day},defaults,{words:100000,price:15000},Date.parse('2027-01-13T11:01Z'));
  assert.equal(a.status,'Deadline unverified');
}
for(const n of notices){
  const at=Date.parse(n.day);
  assert.equal(assess(n,defaults,{},at-1).reasons.includes('Deadline passed'),false);
  assert.equal(assess(n,defaults,{},at).reasons.includes('Deadline passed'),true);
}
const savedFetch=globalThis.fetch;
try{
  globalThis.fetch=async (url,options)=>{
    assert.equal(url,'https://api.ted.europa.eu/v3/notices/search');
    const req=JSON.parse(options.body);
    assert.ok(req.fields.includes(TIME));
    assert.ok(req.fields.includes('identifier-lot'));
    assert.ok(req.query.includes(DATE+'>=20261230'));
    return Response.json({notices:[{'publication-number':'824037-2026',...ecb},{'publication-number':'824038-2026',...make(['2027-01-13Z'],[])}]});
  };
  const rows=await tenders(new Date('2026-12-31T10:00Z'));
  assert.equal(rows[0].day,'2027-01-13T11:00:00.000Z');
  assert.equal(rows[1].deadlineUnverified,true);
}finally{globalThis.fetch=savedFetch}
console.log('Deadline regressions passed: exact cutoff, offsets, ambiguous lots, cached dates and all 8 UNGM notices.');
const {feedIsFresh}=require('./public/radar.js');
const clock=Date.parse('2027-01-13T10:00:00Z');
const snapshot=(age,stale=false)=>({at:new Date(clock-age).toISOString(),rows:[],stale});
for(const [age,stale,expected] of [
 [-300001,false,false],[-300000,false,true],[0,false,true],[899999,false,true],[900000,false,false],[0,true,false]
]) assert.equal(feedIsFresh(snapshot(age,stale),clock),expected,`feed age=${age}, stale=${stale}`);
assert.equal(feedIsFresh({at:'invalid',rows:[]},clock),false);
assert.equal(feedIsFresh({at:'2027-01-13',rows:[]},clock),false);
assert.equal(feedIsFresh({at:new Date(clock).toISOString(),rows:null},clock),false);
// Python's UTC feed has microsecond precision, unlike JS worker timestamps.
for(const at of ['2027-01-13T10:00:00.123456Z','2027-01-13T10:00:00.123456+00:00']) {
  assert.equal(feedIsFresh({at,rows:[]},clock+123),true);
}
for(const at of ['2027-02-30T10:00:00.123456Z','2027-01-13T10:00:00.123456','2027-01-13T10:00:00.1234567Z']) {
  assert.equal(feedIsFresh({at,rows:[]},clock),false);
}
console.log('Radar freshness regressions: 14 cases passed.');
