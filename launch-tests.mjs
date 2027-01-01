import assert from 'node:assert/strict';
import worker from './worker.mjs';
const store=new Map(),env={INBOX_KEY:'fixture',BUCKET:{
  async get(key){return store.get(key)},
  async put(key,value,opts={}){
    if(store.has(key)&&opts.onlyIf)return null;
    store.set(key,{key,uploaded:new Date(),customMetadata:opts.customMetadata,json:async()=>JSON.parse(value)});
    return store.get(key);
  },
  async list({prefix}){return {objects:[...store.values()].filter(o=>o.key.startsWith(prefix))}},
  async delete(k){store.delete(k)}
}};
const url='https://test.invalid';
const run=(path,options)=>worker.fetch(new Request(url+'/api/'+path,options),env);
const send=(data,origin=url)=>{const body=JSON.stringify(data);return run('sample',{method:'POST',headers:{Origin:origin,'Content-Type':'application/json','Content-Length':String(body.length)},body})};
const lead={ref:'a'.repeat(32),pair:'EN-RU',plan:'Starter'};
assert.equal((await send(lead,'https://other.invalid')).status,403);
assert.equal((await send({...lead,pair:'invalid'})).status,400);
assert.equal((await send({...lead,email:'fake@example.invalid'})).status,400);
for(let i=0;i<2;i++){
  const r=await send(lead);assert.equal(r.status,200);assert.deepEqual(await r.json(),{ok:true,ref:lead.ref});
}
assert.equal((await send({...lead,plan:'Professional'})).status,409);
assert.equal((await run('inbox')).status,403);
assert.equal((await run('inbox',{headers:{Authorization:'Bearer wrong'}})).status,403);
const inbox=async()=> (await (await run('inbox',{headers:{Authorization:'Bearer fixture'}})).json()).items;
assert.equal((await inbox()).length,1);
assert.deepEqual(Object.keys(await (await run('activity')).json()),['at']);
store.get('request/'+lead.ref).uploaded=new Date(0);
assert.equal((await inbox()).length,0);
let calls=0;
globalThis.fetch=async()=>++calls===1?new Response('',{status:503}):Response.json({notices:[{'publication-number':'123-2027'}]});
assert.equal((await (await run('tenders')).json()).rows.length,1);
assert.equal(calls,2);
assert.equal((await run('tenders')).status,200);
assert.equal(calls,2);
console.log('Intake, deduplication, access, retention, TED retry and cache passed');
