const form=document.querySelector('form'),result=document.querySelector('#result');
let last='',ref='';
form.onsubmit=async e=>{
  e.preventDefault();
  const {pair,plan}=Object.fromEntries(new FormData(form));
  if(last!==pair+plan){last=pair+plan;ref=crypto.randomUUID().replaceAll('-','')}
  const lot=['EN-AR','EN-FR','EN-ES','EN-RU','EN-ZH','AR-EN','FR-EN'].indexOf(pair)+1;
  const sample='UNFPA-USA-00026 · '+pair+' · Sublot 1.'+lot+'\n'+
    (Date.now()>=Date.parse('2027-01-17T22:59:00Z')?'Historical example. The stated deadline has passed. ':'Check the current deadline. ')+
    'Language matches. Check supplier qualifications and whether you can bid on this sublot alone. Volume and budget are unconfirmed. At the example costs above, a 20,000-word order requires €0.13/word for a 25% margin.';
  result.textContent=sample;
  const button=form.querySelector('button');button.disabled=true;
  try{
    const r=await fetch('/api/sample',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({pair,plan,ref}),signal:AbortSignal.timeout(8000)});
    if(!r.ok||!(await r.json()).ok)throw Error();
    result.textContent+='\nRecorded · '+ref;
  }catch{result.textContent+='\nRequest not recorded. Retry to register your interest.'}
  finally{button.disabled=false}
};
