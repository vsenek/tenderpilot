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
  const response=await fetch('https://api.ted.europa.eu/v3/notices/search',{
    method:'POST',headers:{'Content-Type':'application/json',Accept:'application/json'},
    body:JSON.stringify({query,fields,scope:'ACTIVE',limit:100,page:1})
  });
  if(!response.ok){
    console.error('TED request rejected',response.status,(await response.text()).slice(0,350));
    throw Error('TED HTTP '+response.status);
  }
  const {notices}=await response.json();
  const result=[];
  for(const n of notices){
    const id=label(n['publication-number']);
    const deadline=tenderDeadline(n);
    if(!/^\d+-\d{4}$/.test(id))continue;
    result.push({id,title:label(n['notice-title'])||id,buyer:label(n['buyer-name']),country:label(n['buyer-country']),...deadline,
      url:'https://ted.europa.eu/en/notice/-/detail/'+id,note:'TED metadata. Confirm lot, time zone, languages, volumes and eligibility in the original notice.'});
  }
  return result;
}
export default {async fetch(request){
  const path=new URL(request.url).pathname;
  if(path==='/api/tenders'){
    try {
      const response=Response.json({rows:await tenders(),at:new Date().toISOString()},{headers:{'Cache-Control':'public,max-age=900'}});
      return response;
    } catch(error){
      console.error('TED refresh',error.message);
      return Response.json({error:error.message.startsWith('TED HTTP')?error.message:'TED connection failed'},{status:503});
    }
  }
  const file=path==='/'?'/index.html':path;
  if(!Object.hasOwn(assets,file))return new Response('Not found',{status:404});
  const type=file.endsWith('.js')?'text/javascript':file.endsWith('.css')?'text/css':'text/html';
  return new Response(assets[file],{headers:{'Content-Type':type+'; charset=utf-8','X-Content-Type-Options':'nosniff'}});
}};
