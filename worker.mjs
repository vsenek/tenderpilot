function label(data){
  if(!data) return '';
  if(Array.isArray(data))return data.map(label).filter(Boolean).join(' · ');
  if(typeof data==='object')return label(data.eng || data.en || Object.values(data)[0]);
  return String(data);
}
async function tenders(){
  const fields=['publication-number','notice-title','buyer-name','buyer-country','deadline-receipt-tender-date-lot'];
  const query='(classification-cpv=79530000 OR classification-cpv=79540000)';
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
    const dates=label(n[fields[4]]).match(/\d{4}-\d\d-\d\d/g)||[];
    const day=dates.sort().find(d=>d>=new Date().toISOString().slice(0,10));
    if(!day||!/^\d+-\d{4}$/.test(id))continue;
    result.push({id,title:label(n['notice-title'])||id,buyer:label(n['buyer-name']),country:label(n['buyer-country']),day,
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
