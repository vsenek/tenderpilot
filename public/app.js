'use strict';
const el=id=>document.getElementById(id);
function put(id,value){el(id).textContent=value}
function add(parent,tag,text=''){
  const child=document.createElement(tag);
  child.textContent=text;
  parent.append(child);
  return child;
}
const sample=['Technical manual · English to German','Submission deadline: 18 February 2027, 17:00 CET.','Budget: EUR 9,600 excluding VAT.','Volume: 80,000 source words.','Payment: within 60 calendar days of acceptance.','Penalties: 0.5% per day of delay, capped at 10%.','Requirements: ISO 17100 certification and two references.'].join('\n');
const patterns={
  deadline:['Submission deadline',/(?:deadline|closing date|срок подачи)\s*:?\s*(.+)/i],
  budget:['Budget',/(?:budget|value|бюджет|цена)\s*:?\s*((?:€|EUR|GBP|USD|£|\$)?\s*[\d][\d ,.]*\s*(?:EUR|€|USD|GBP|руб|₽)?)/i],
  words:['Source words',/(\d[\d ,]*)\s*(?:source )?(?:words|слов)/i],
  payment_days:['Payment term (days)',/(?:pay|оплат).*?(\d+)\s*(?:calendar |working |рабочих |календарных )?(?:days|дней)/i],
  penalties:['Penalties',/((?:penalt|штраф|неустойк).*)/i],
  requirements:['Eligibility',/((?:requirement|eligibility|требован).*)/i]
};
let online=false,current,scenario;
const historyItems=[], sources=new Map();
function local(text){
  const risks=[], fields={};
  for(const [key,[label,pattern]] of Object.entries(patterns)){
    const lines=text.split(/\r?\n/).filter(line=>pattern.test(line));
    const evidence=lines.length===1 ? lines[0] : null;
    const value=evidence ? evidence.match(pattern)[1].trim() : null;
    fields[key]={value,evidence};
    if(!value) risks.push('Confirm '+label.toLowerCase()+' in the original document.');
  }
  if(+fields.payment_days.value>30) risks.push('Payment exceeds 30 days. Check the funding gap.');
  if(fields.penalties.value) risks.push('Confirm the penalty trigger and cap.');
  if(fields.requirements.value) risks.push('Verify eligibility before preparing the bid.');
  risks.push('Browser rules only. Check dates and terms against the full notice.');
  return {id:'local-'+Date.now(),mode:'Browser rules',fields,risks,decision:'Review'};
}
async function api(path,body){
  const response=await fetch('/api/'+path,body?{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body)}:{});
  if(!response.ok) throw Error('Request failed ('+response.status+'). Check the file format and size.');
  if(path!=='feedback') return response.json();
}
function connect(ok){
  online=ok;
  put('mode',ok?'Server connected':'Browser only · text and TXT');
  put('privacy',ok?'The server saves reviews and may send content to OpenAI. Use public or redacted documents.':'Local pattern matching. Use one term per line. PDF and DOCX require the server.');
  el('upload').accept=ok?'.txt,.pdf,.docx':'.txt';
}
function euroBudget(value){
  if(!value || !/€|EUR/i.test(value)) return '';
  return Number(value.replace(/[^\d.,]/g,'').replace(/[.,](?=\d{3}(?:[.,]|$))/g,'').replace(',','.'))||'';
}
function render(review){
  current=review;
  if(typeof workspace!=='undefined')workspace.onReview(review);
  const source=sources.get(review.id);
  put('kind',(source===sample?'Fictional example':'Translation tender')+' · '+review.mode);
  put('name',source===sample?'Technical manual · EN to DE':'Tender review');
  el('editor').hidden=true;
  el('edit').hidden=!source;
  put('verdict',review.decision);
  put('risks','');
  for(const risk of review.risks) add(el('risks'),'li',risk);
  put('terms','');
  for(const [key,[label]] of Object.entries(patterns)){
    const detail=add(el('terms'),'details');
    const summary=add(detail,'summary',label);
    add(summary,'strong',review.fields[key].value||'Unconfirmed');
    add(detail,'blockquote',review.fields[key].evidence||'No single supporting passage found.');
  }
  el('planner').reset();
  el('price').value=euroBudget(review.fields.budget.value);
  el('words').value=String(review.fields.words.value||'').replace(/[ ,]/g,'');
  el('collect').value=review.fields.payment_days.value||'';
  put('assumptions','Check prefilled amounts and dates. Costs, margin, advance and supplier timing are example assumptions. Convert working days to calendar days.');
  el('feedback').hidden=review.mode==='Browser rules';
  put('question','Was this review useful?');
  el('yes').hidden=el('no').hidden=false;
  if(typeof workspace!=='undefined')workspace.applyProfile();
  calculate();
}
function euros(cents){return (cents/100).toLocaleString('en-IE',{style:'currency',currency:'EUR'})}
function calculate(){
  const valid=el('planner').checkValidity();
  el('results').hidden=!valid;
  put('invalid',valid?'':'Check all fields and enter missing values in EUR.');
  put('verdict',current.decision);
  if(!valid){scenario=null;return;}
  const inputs=Object.fromEntries(Array.from(el('planner').elements,input=>[input.id,input.valueAsNumber]));
  const price=Math.round(inputs.price*100);
  const costs=Math.round(inputs.words*Math.round(inputs.rate*1000)/10)+Math.round(inputs.fixed*100);
  const minimum=Math.ceil(costs*1000/(1000-Math.round(inputs.target*10)));
  const advance=Math.round(price*Math.round(inputs.advance*10)/1000);
  const events=new Map([[0,advance]]);
  for(const [day,net] of [[inputs.pay,-costs],[inputs.collect,price-advance]]) events.set(day,(events.get(day)||0)+net);
  let balance=0;
  const ledger=[...events].sort(([a],[b])=>a-b).map(([day,net])=>({day,balance:balance+=net}));
  const gap=Math.max(0,...ledger.map(row=>-row.balance));
  scenario={inputs,price,costs,minimum,gap,ledger,units:'EUR inputs; calculated amounts in cents'};
  put('profit',euros(price-costs));
  put('margin',((price-costs)*100/price).toFixed(1)+'%');
  put('gap',euros(gap));
  let note='Minimum quote for '+inputs.target+'% margin is '+euros(minimum)+'. ';
  const budget=Math.round(euroBudget(current.fields.budget.value)*100);
  if(budget && minimum>budget) note+='This exceeds the stated budget by '+euros(minimum-budget)+'.';
  else if(budget && price>budget) note+='Proposed quote exceeds budget.';
  else if(price<minimum) note+='Raise your quote by '+euros(minimum-price)+'.';
  if(current.decision !== 'No bid'){
    const action = budget && minimum > budget ? 'Renegotiate' :
        price < minimum || (budget && price > budget) ? 'Reprice' :
        gap > 0 ? 'Review funding' : 'Review eligibility';
    put('verdict',action);
  }
  scenario.recommendation=el('verdict').textContent;
  if(typeof workspace!=='undefined') note+=workspace.cashNote(gap);
  put('advice',note);
  el('apply').hidden=price>=minimum || minimum>1e11;
  put('ledger','');
  const max=Math.max(1,...ledger.map(row=>Math.abs(row.balance)));
  for(const row of ledger){
    const line=add(el('ledger'),'div');
    line.className='row';
    add(line,'span','Day '+row.day);
    const track=add(line,'div');
    track.className='track';
    const bar=add(track,'i');
    bar.style.width=Math.abs(row.balance)*100/max+'%';
    if(row.balance<0) bar.className='loss';
    add(line,'b',euros(row.balance));
  }
}
function edit(text){
  el('editor').hidden=false;
  put('status','');
  el('source').value=text;
  el('upload').value='';
  el('source').focus();
}
el('new').onclick=()=>{edit('');el('editor').scrollIntoView({block:'nearest'})};
el('sample').onclick=()=>edit(sample);
el('edit').onclick=()=>edit(sources.get(current.id));
el('cancel').onclick=()=>{el('editor').hidden=true};
el('upload').onchange=()=>{if(el('upload').files.length) el('source').value=''};
el('source').oninput=()=>{el('upload').value=''};
el('run').onclick=async()=>{
  const file=el('upload').files[0];
  let text=el('source').value.trim();
  el('run').disabled=true;
  put('status','Reading tender…');
  try{
    if(file && file.size>4*1024*1024) throw Error('Choose a file up to 4 MB.');
    if(file && /\.txt$/i.test(file.name)) text=(await file.text()).trim();
    if(text.length>80000) throw Error('Use up to 80,000 characters.');
    let payload={text,profile:{}};
    if(file && /\.(pdf|docx)$/i.test(file.name)){
      if(!online) throw Error('Paste the text or start the server for PDF and DOCX.');
      const bytes=new Uint8Array(await file.arrayBuffer());
      let data='';
      for(let i=0;i<bytes.length;i+=16384) data+=String.fromCharCode(...bytes.subarray(i,i+16384));
      payload={filename:file.name,base64:btoa(data)};
    }else if(!text) throw Error('Paste text or select a document.');
    let review;
    if(online){
      try{review=await api('analyze',payload)}
      catch(error){
        if(!text || !(error instanceof TypeError)) throw error;
        connect(false);
      }
    }
    if(!review){review=local(text);historyItems.unshift(review)}
    if(text) sources.set(review.id,text);
    render(review);
  }catch(error){put('status',error.message)}
  finally{el('run').disabled=false}
};
el('planner').oninput=calculate;
el('planner').onsubmit=event=>event.preventDefault();
el('apply').onclick=()=>{el('price').value=(scenario.minimum/100).toFixed(2);calculate()};
el('download').onclick=()=>{
  const link=document.createElement('a');
  link.href=URL.createObjectURL(new Blob([JSON.stringify({review:current,scenario},null,2)],{type:'application/json'}));
  link.download='tender-review.json';
  link.click();
  setTimeout(()=>URL.revokeObjectURL(link.href),2000);
};
el('history').onclick=async()=>{
  el('drawer').showModal();
  put('items','');
  put('storage','Loading…');
  try{
    const reviews=online?await api('history'):historyItems;
    put('storage',online?'Saved reviews · planner assumptions reset when reopened.':'Browser reviews last until reload. Planner assumptions reset when reopened.');
    if(!reviews.length) put('items','No saved reviews yet.');
    for(const review of reviews){
      const button=add(el('items'),'button',[review.decision,review.fields.deadline.value,review.fields.budget.value,review.mode].filter(Boolean).join(' · '));
      button.onclick=()=>{render(review);el('drawer').close()};
    }
  }catch{put('storage','Could not load history.')}
};
el('close').onclick=()=>el('drawer').close();
for(const choice of ['yes','no']){
  el(choice).onclick=async()=>{
    const review=current;
    try{
      await api('feedback',{id:review.id,useful:choice==='yes'});
      if(current!==review) return;
      put('question','Feedback saved.');
      el('yes').hidden=el('no').hidden=true;
    }catch{if(current===review) put('question','Feedback failed. Retry?')}
  };
}
const example=local(sample);
sources.set(example.id,sample);
render(example);
connect(false);
if(location.protocol.startsWith('http') && !location.hostname.endsWith('github.io') && !location.hostname.endsWith('chatgpt.site')) api('history').then(data=>connect(Array.isArray(data))).catch(()=>connect(false));


