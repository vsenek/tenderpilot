const form=document.querySelector('form'),result=document.querySelector('#result');
const reference=document.querySelector('#reference'),code=document.querySelector('#referenceCode'),copyStatus=document.querySelector('#copyStatus');
document.querySelector('#copyReference').onclick=async()=>{
  code.focus();code.select();
  try{
    await navigator.clipboard.writeText(code.value);
    copyStatus.textContent='Reference copied.';
  }catch{copyStatus.textContent='Reference selected. Copy it using your browser.';}
};
let last='',ref='';
form.onsubmit=async e=>{
  e.preventDefault();
  reference.hidden=true;code.value="";copyStatus.textContent="";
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
    if(!r.ok)throw Error();
    const receipt=await r.json();
    if(receipt.ok!==true||receipt.ref!==ref)throw Error();
    result.textContent+='\nRecorded anonymous interest.';
    code.value=receipt.ref;reference.hidden=false;
  }catch{result.textContent+='\nNo receipt confirmed. Retry using the same options; no payment or booking was made.'}
  finally{button.disabled=false}
};

const volume=document.getElementById('volume');
const money=new Intl.NumberFormat('en-IE',{style:'currency',currency:'EUR',minimumFractionDigits:0,maximumFractionDigits:2});
function priceOrder(){
  const words=volume.valueAsNumber;
  const supplier=words*85/1000;
  const cost=supplier+250;
  const quote=Math.ceil(cost*400/3)/100;
  const unit=Math.ceil(quote*10000/words)/10000;
  document.getElementById('quantity').textContent=words.toLocaleString('en-IE')+' words';
  document.getElementById('supplier').textContent=money.format(supplier);
  document.getElementById('reserve').textContent=money.format(cost);
  document.getElementById('minimum').textContent=money.format(quote);
  document.getElementById('unit').textContent='≈ €'+unit+' / word';
}
volume.oninput=priceOrder;
priceOrder();
