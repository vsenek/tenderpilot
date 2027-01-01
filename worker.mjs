function label(data){
  if(!data) return '';
  if(Array.isArray(data))return data.map(label).filter(Boolean).join(' · ');
  if(typeof data==='object')return label(data.eng || data.en || Object.values(data)[0]);
  return String(data);
}
const DATE_FIELD='deadline-receipt-tender-date-lot';
const TIME_FIELD='deadline-receipt-tender-time-lot';
function values(value){return Array.isArray(value)?value:typeof value==='string'?[value]:[];}
function validDate(value){
  const m=typeof value==='string' && value.match(/^(\d{4}-\d{2}-\d{2})(Z|[+-]\d{2}:\d{2})?$/);
  if(!m)return null;
  const stamp=Date.parse(m[1]+'T00:00:00Z');
  return Number.isFinite(stamp)&&new Date(stamp).toISOString().slice(0,10)===m[1]?m:null;
}
// TED search projects lot fields into separate arrays, without a reliable lot
// identity for each value. Only a common date/time for every listed lot is
// unambiguous. Never zip different dates/times or invent a closing time.
export function tenderDeadline(notice){
  const dates=values(notice[DATE_FIELD]),times=values(notice[TIME_FIELD]),lots=values(notice['identifier-lot']);
  const dateParts=dates.map(validDate);
  const knownDates=dateParts.filter(Boolean).map(m=>m[1]).sort();
  const day=knownDates[0]||null;
  const unresolved={day,deadlineUnverified:true};
  if(!day||dateParts.some(m=>!m)||!lots.length||new Set(lots).size!==lots.length||lots.length!==dates.length||dates.length!==times.length||
     new Set(dates).size!==1||new Set(times).size!==1)return unresolved;
  const time=typeof times[0]==='string'&&times[0].match(/^((?:[01]\d|2[0-3]):[0-5]\d(?::[0-5]\d(?:\.\d{1,3})?)?)(Z|[+-]\d{2}:\d{2})$/);
  const date=dateParts[0];
  if(!time||(date[2]&&date[2]!==time[2]))return unresolved;
  const stamp=Date.parse(date[1]+'T'+time[1]+time[2]);
  return Number.isFinite(stamp)?{day:new Date(stamp).toISOString(),deadlineUnverified:false}:unresolved;
}
export async function tenders(now=new Date()){
  const fields=['publication-number','notice-title','buyer-name','buyer-country','identifier-lot',DATE_FIELD,TIME_FIELD];
  // Include yesterday's date to cover cutoffs still in the future in a
  // negative UTC offset, while avoiding old notices filling the first page.
  const since=new Date(now.getTime()-86400000).toISOString().slice(0,10).replace(/-/g,'');
  const query='(classification-cpv=79530000 OR classification-cpv=79540000) AND '+DATE_FIELD+'>='+since;
  const rows=new Map();
  const expires=Date.now()+8500;
  for(let page=1;page<=5;page++){
    const response=await fetch('https://api.ted.europa.eu/v3/notices/search',{
      method:'POST',headers:{'Content-Type':'application/json',Accept:'application/json'},
      signal:AbortSignal.timeout(Math.max(1,expires-Date.now())),
      body:JSON.stringify({query,fields,scope:'ACTIVE',limit:100,page})
    });
    if(!response.ok)throw Error('TED HTTP '+response.status);
    const {notices,totalNoticeCount,timedOut}=await response.json();
    if(timedOut||!Array.isArray(notices))throw Error('Invalid TED response');
    for(const n of notices){
    const id=label(n['publication-number']);
    const deadline=tenderDeadline(n);
    if(!/^\d+-\d{4}$/.test(id))throw Error("Invalid notice");
    rows.set(id,{id,title:label(n['notice-title'])||id,buyer:label(n['buyer-name']),country:label(n['buyer-country']),...deadline,
      url:'https://ted.europa.eu/en/notice/-/detail/'+id,note:'TED metadata. Confirm lot, time zone, languages, volumes and eligibility in the original notice.'});
  }
    if(rows.size===totalNoticeCount||notices.length<100){
      if(rows.size<totalNoticeCount)throw Error('Incomplete TED response');
      return [...rows.values()];
    }
  }
  throw Error('Too many results');
}
let last, pending;
async function refresh(env){
  if(!last&&env.BUCKET)try{last=await (await env.BUCKET.get('feed/v1'))?.json()}catch{}
  const age=()=>Date.now()-Date.parse(last?.at);
  if(last&&age()>=0&&age()<900000)return last;
  for(let i=0;i<2;i++){
    try{
      const data={rows:await tenders(),at:new Date().toISOString()};
      last=data;
      if(env.BUCKET)try{await env.BUCKET.put('feed/v1',JSON.stringify(data))}catch{console.error('Feed persistence failed')}
      return data;
    }catch(error){
      if(!i){await new Promise(r=>setTimeout(r,350));continue}
      console.error('TED refresh failed');
      if(last&&age()>=0&&age()<86400000)return {...last,stale:true};
      throw error;
    }
  }
}
const reply=(data,status=200)=>Response.json(data,{status,headers:{'Cache-Control':'no-store'}});
async function intake(request,env,path){
  const bucket=env.BUCKET;
  if(!bucket)return reply({error:'Unavailable'},503);
  if(path==='/api/inbox'){
    if(request.method!=='GET'||!env.INBOX_KEY||request.headers.get('Authorization')!=='Bearer '+env.INBOX_KEY)return reply({},403);
    const items=[];
    let cursor;
    do{
      const page=await bucket.list({prefix:'request/',cursor,include:['customMetadata']});
      for(const row of page.objects){
        if(Date.now()-row.uploaded.getTime()>30*86400000){await bucket.delete(row.key);continue}
        items.push({id:row.key.slice(8),at:row.uploaded,...row.customMetadata});
      }
      cursor=page.truncated?page.cursor:null;
    }while(cursor);
    return reply({items:items.sort((a,b)=>b.at-a.at)});
  }
  if(path==='/api/activity'&&request.method==='GET'){
    const obj=await bucket.get('latest');
    return reply({at:obj?obj.uploaded.toISOString():null});
  }
  if(path!=='/api/sample'||request.method!=='POST'||request.headers.get('Origin')!==new URL(request.url).origin||
     request.headers.get('Content-Type')!=='application/json')return reply({},403);
  if(!(Number(request.headers.get('Content-Length'))>0&&Number(request.headers.get('Content-Length'))<=512))return reply({},413);
  const raw=await request.text();
  if(new TextEncoder().encode(raw).length>512)return reply({},413);
  const input=JSON.parse(raw);
  if(!input||typeof input!=='object'||Array.isArray(input)||
     Object.keys(input).sort().join(',')!=='pair,plan,ref')return reply({},400);
  const {pair,plan,ref}=input;
  if(!['EN-RU','EN-FR','EN-ES','EN-AR','EN-ZH','FR-EN','AR-EN'].includes(pair)||
     !['Starter','Professional','Sample'].includes(plan)||typeof ref!=='string'||!/^[a-f0-9]{32}$/.test(ref))return reply({},400);
  const key='request/'+ref;
  const saved=await bucket.put(key,'1',{onlyIf:{etagDoesNotMatch:'*'},customMetadata:{pair,plan}});
  const recorded=saved||await bucket.get(key);
  if(recorded?.customMetadata?.pair!==pair||recorded?.customMetadata?.plan!==plan)
    return reply({error:'Reference conflict'},409);
  // A retry repairs a failed activity write, but does not refresh it for the same receipt.
  const latest=await bucket.get('latest');
  if(saved||!latest||latest.uploaded.getTime()<recorded.uploaded.getTime())
    await bucket.put('latest','1');
  return reply({ok:true,ref});
}
export default {async fetch(request,env={}){
  const path=new URL(request.url).pathname;
  if(['/api/sample','/api/inbox','/api/activity'].includes(path)){
    try{return await intake(request,env,path)}catch{return reply({error:'Request failed'},400)}
  }
  if(path==='/api/tenders'){
    try{
      pending??=refresh(env).finally(()=>{pending=null});
      return reply(await pending);
    }catch{return reply({error:'TED unavailable'},503)}
  }
  const file=path==='/'?'/index.html':path;
  if(!Object.hasOwn(assets,file))return new Response('Not found',{status:404});
  const type=file.endsWith('js')?'text/javascript':file.endsWith('.css')?'text/css':'text/html';
  return new Response(assets[file],{headers:{'Content-Type':type+'; charset=utf-8','X-Content-Type-Options':'nosniff','Referrer-Policy':'no-referrer','Content-Security-Policy':"default-src 'self'; worker-src 'self' blob:; style-src 'self' 'unsafe-inline'; frame-ancestors 'none'; base-uri 'none'; object-src 'none'; form-action 'self'"}});
}};
