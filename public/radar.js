const notices=[
 ['326116','WIPO','English to Arabic · Translation and post-editing','Switzerland','22T13:00','EN-AR','company',null,'Commercial companies only. Confirm rates and volumes in the RFQ.'],
 ['322443','UNFPA','On-demand language services · Written translation, lot 1','USA','17T22:59','EN-AR EN-FR EN-ES EN-RU EN-ZH AR-EN FR-EN','',null,'Multiple sublots. Quote one language direction at a time. Check supplier criteria.'],
 ['325790','UN Women','Translation, interpreting and equipment','Senegal','13T12:47','','',null,'Confirm whether translation can be offered separately from equipment and interpreting.'],
 ['326056','ILO','Interpretation, translation, formatting and printing','Jordan','03T08:59','','',null,'Check delivery and printing requirements in the annexes.'],
 ['326352','IDLO','Conference and translation framework','Montenegro','18T14:00','','',null,'Verify lot structure. Scope also includes accommodation and transport.'],
 ['326374','ILO','Social and labour policy report','Kazakhstan','10T15:00','EN-RU','individual',20386,'Individual collaborator. Daily fees depend on residence.'],
 ['326085','ILO','Older workers policy briefs · Spanish','Multiple countries','03T22:00','EN-ES','individual',null,'External collaborator call. Check individual eligibility.'],
 ['326086','ILO','Older workers policy briefs · Korean','Multiple countries','03T22:00','EN-KO','individual',59400,'Individual translator. Estimated volume across six briefs.']
].map(([id,buyer,title,country,time,pairs,kind,words,note])=>({id,buyer,title,country,day:'2027-01-'+time+'Z',pairs,kind,words,note,url:'https://www.ungm.org/Public/Notice/'+id}));
const defaults={name:'Example agency',pairs:'EN-AR, EN-FR, EN-ES',kind:'company',service:'translation',rate:.085,sell:.12,fixed:500,target:25,capacity:100000,cash:5000,pay:15};
function examples(p){
  return [12000,9600,6400].map((price,i)=>({id:'demo'+i,buyer:'Fictional example',title:['Product documentation','Training manuals','Retail catalogue'][i],country:'Sample',pairs:p.pairs.split(',')[0],words:80000,price,days:60,advance:i?0:30,note:'Fictional terms for comparing quotes. Change the inputs below.'}));
}
// A date without an explicit time AND offset is not a verified cutoff.
function deadlineStamp(n){
  if(n.deadlineUnverified||typeof n.day!=='string')return null;
  const m=n.day.match(/^(\d{4}-\d{2}-\d{2})T(?:[01]\d|2[0-3]):[0-5]\d(?::[0-5]\d(?:\.\d{1,3})?)?(?:Z|[+-]\d{2}:\d{2})$/);
  if(!m)return null;
  const date=Date.parse(m[1]+'T00:00:00Z'),stamp=Date.parse(n.day);
  return Number.isFinite(date)&&new Date(date).toISOString().slice(0,10)===m[1]&&Number.isFinite(stamp)?stamp:null;
}
function assess(n,p,values,now=Date.now()){
  p={...p,...values?.overrides};
  const terms={words:n.words,price:n.price,days:n.days,advance:n.advance,...values};
  const standard=terms.words && !terms.price && p.sell;
  if(standard)terms.price=Math.round(terms.words*Math.round(p.sell*1000)/10)/100;
  const contribution=Math.round(p.sell*1000)*(100-p.target)-Math.round(p.rate*1000)*100;
  const minWords=contribution>0?Math.max(1,Math.ceil(Math.round(p.fixed*100)*1000/contribution)):null;
  const reasons=[];
  const pairs=n.pairs?.split(' ').filter(Boolean)||[];
  const matches=pairs.filter(x=>p.pairs.split(/, */).includes(x));
  const cutoff=deadlineStamp(n);
  const warnings=[];
  if(cutoff!==null&&cutoff<=now)reasons.push('Deadline passed');
  else if(cutoff===null&&!String(n.id||'').startsWith('demo'))warnings.push('Confirm exact lot deadline and time zone');
  if(n.kind && n.kind!==p.kind)reasons.push(n.kind==='company'?'Companies only':'Individual applicants only');
  if(pairs.length&&!matches.length)reasons.push('Language mismatch');
  if(terms.words>p.capacity)reasons.push('Volume above capacity');
  if(p.service==='translation'&&/interpret/i.test(n.title)&&!/translat/i.test(n.title))reasons.push('Interpreting outside profile');
  const fit=matches.length?matches.join(', '):pairs.join(', ')||'Confirm languages';
  const cost=terms.words?Math.round(terms.words*Math.round(p.rate*1000)/10)+Math.round(p.fixed*100):null;
  const price=terms.price?Math.round(terms.price*100):null;
  const floor=cost===null?null:Math.ceil(cost*100/(100-p.target));
  const profit=price&&cost!==null?price-cost:null;
  const gap=profit===null||terms.days==null||terms.advance==null?null:Math.max(0,cost-(terms.days<=p.pay?price:Math.round(price*terms.advance/100)));
  let status='Missing terms',group='missing',priority=3;
  if(profit!==null){
    if(profit<0){status='Loss';group='bad';priority=5}
    else if(price<floor){status='Below target';group='bad';priority=4}
    else{status='Meets target';group='good';priority=gap>Math.round(p.cash*100)?1:0}
  }
  // A profitable scenario never overrides an unverified submission deadline.
  if(warnings.length&&group!=='bad'){status='Deadline unverified';group='missing';priority=3}
  if(reasons.length){status='Excluded';group='blocked';priority=6}
  return {terms,standard,minWords,fit,exact:matches.length>0,cost,floor,profit,gap,price,status,group,priority,reasons,warnings,cutoff};
}
if(typeof module!=='undefined')module.exports={assess,examples,notices,defaults};
else window.workspace=startRadar();
function startRadar(){
  const $=id=>document.getElementById(id);
  const euro=c=>c==null?'Unknown':(c/100).toLocaleString('en-IE',{style:'currency',currency:'EUR'});
  function add(parent,tag,text,cls=''){
    const e=document.createElement(tag);e.className=cls;i18n.set(e,text);parent.append(e);return e;
  }
  function load(key,fallback){
    try{return JSON.parse(localStorage.getItem('pilot.'+key))||fallback}catch{return fallback}
  }
  function save(key,data){
    try{localStorage.setItem('pilot.'+key,JSON.stringify(data))}catch{i18n.set($('feed'),'Storage unavailable. Changes last until reload.')}
  }
  let profile={...defaults,...load('profile',{})}, estimates=load('quotes',{}), live=load('feed',{rows:[]}), demo=false;
  let imports=load('imports',[]);
  if(location.search==='?mine=1')$('filter').value='mine';
  const form=$('form');
  $('profile').onclick=()=>{
    for(const [key,value] of Object.entries(profile))form.elements.namedItem(key).value=value;
    $('settings').showModal();
  };
  $('cancelProfile').onclick=()=>$('settings').close();
  form.onsubmit=e=>{
    e.preventDefault();
    const next=Object.fromEntries(new FormData(form));
    next.name=next.name.trim()||'My agency';
    next.pairs=next.pairs.toUpperCase();
    for(const key of ['rate','sell','fixed','target','capacity','cash','pay'])next[key]=Number(next[key]);
    profile=next;save('profile',profile);applyProfile();calculate();$('settings').close();$('filter').value='eligible';$('search').value='';draw();
  };
  $('examples').onclick=()=>{demo=!demo;i18n.set($('examples'),demo?'Back to notices':'Try sample bids');$('filter').value='eligible';$('search').value='';draw()};
  $('filter').onchange=draw;$('search').oninput=draw;
  let drawnAt=0;
  function draw(){
    drawnAt=Date.now();
    i18n.set($('agency'),profile.name+' · '+profile.pairs+' · '+profile.target+'% target');
    i18n.set($('basis'),demo?'Sample values only.':'Unpriced work uses your €'+profile.sell.toFixed(3)+'/word rate when volume is known. Minimum volume is a planning threshold for written translation. Expand a notice to enter your own figures.');
    const rows=(demo?examples(profile):[...imports,...notices,...live.rows]).map(n=>({n,a:assess(n,profile,estimates[n.id])}));
    rows.sort((x,y)=>x.a.priority-y.a.priority||Number(y.a.exact)-Number(x.a.exact)||(y.a.profit||0)-(x.a.profit||0)||String(x.n.day).localeCompare(String(y.n.day)));
    const totals=$('totals');totals.replaceChildren();
    for(const [label,count] of [['Potential matches',rows.filter(r=>r.a.group!=='blocked').length],['Meets target','good'],['Missing terms','missing'],['Excluded','blocked']]){
      const cell=add(totals,'div',label);cell.prepend(Object.assign(document.createElement('b'),{textContent:typeof count==='number'?count:rows.filter(r=>r.a.group===count).length}));
    }
    const board=$('board'),filter=$('filter').value;
    board.replaceChildren();
    if(demo)add(board,'p','Fictional examples · 80,000 words each. Costs come from your profile.');
    let shown=0;
    for(const {n,a} of rows){
      if(filter!=='all' && !(filter==='mine'?n.id.startsWith('import-'):filter==='eligible'?a.group!=='blocked':filter==='exact'?a.exact&&a.group!=='blocked':filter===a.group))continue;
      if(![n.title,n.country,n.buyer,n.pairs].join(' ').toLowerCase().includes($('search').value.trim().toLowerCase()))continue;
      shown++;
      const detail=add(board,'details',''),summary=add(detail,'summary','');
       detail.dataset.notice=n.id;const main=add(summary,'div','');
      add(main,'small',n.buyer+' · '+n.country);if(n.id.startsWith('demo'))add(main,'strong',n.title);else add(main,'strong','').textContent=n.title;
      const dateLabel=a.cutoff!==null?new Date(a.cutoff).toISOString().replace('T',' ').replace('.000Z',' UTC').replace(/Z$/,' UTC'):n.day?String(n.day).slice(0,10)+' · Deadline unverified':n.id.startsWith('demo')?'Example':'Deadline unverified';
      add(main,'span',a.fit+' · '+dateLabel,'note');
      const terms=add(summary,'div','');
      add(terms,'em',a.status,a.group);
      add(terms,'span',[...a.reasons,...a.warnings].join(' · ')||(a.profit==null?[!a.terms.words?'Need volume':'',!a.price&&!profile.sell?'Need quote':''].filter(Boolean).join(' · '):(a.profit*100/a.price).toFixed(1)+'% margin'),'note');
      const amount=add(summary,'div','');
      add(amount,'strong',a.profit==null?(a.floor==null?(a.minWords===null?'Rate too low':a.minWords>profile.capacity?'Target above capacity':a.minWords.toLocaleString('en-IE')+' words for target'):euro(a.floor)+' min.'):euro(a.profit)+' profit');
      add(amount,'span',a.gap==null?'Cash need unknown':a.gap>profile.cash*100?'Short by '+euro(a.gap-profile.cash*100):euro(a.gap)+' cash needed','note');
      const body=add(detail,'div','','body');
      add(body,'p',n.note);
      if(a.standard)add(body,'p','Indicative quote at your standard rate. The buyer has not committed to this price.');
      if(!n.words && !demo)add(body,'p','Buyer volume unconfirmed. Enter a scenario in source words. Leave the quote blank to apply your standard rate.');
      if(n.url){const link=add(body,'a',n.url.includes('ungm.org')?'Open UNGM notice':'Open TED notice');link.href=n.url;link.target='_blank';link.rel='noopener noreferrer'}
      add(body,'p','Your scenario · Enter estimated terms excluding VAT. Costs are paid together on day '+profile.pay+'. Same-day payments net.','note');
      const fields=add(body,'div','','values');
      const inputs={};
      for(const [key,label,max,min,step] of [['words','Source words',100000000,1,1],['price','Your quote (€)',1000000000,.01,.01],['days','Client pays on day',3650,0,1],['advance','Advance (%)',100,0,1]]){
        const field=add(add(fields,'label',label),'input','');inputs[key]=field;
        Object.assign(field,{type:'number',min,max,step,value:key==='price'&&a.standard?'':a.terms[key]??'',placeholder:i18n.placeholder()});
      }
      const line=add(body,'div','','line');
      function preview(){
        const values={overrides:estimates[n.id]?.overrides};
        line.replaceChildren();
        for(const [key,field] of Object.entries(inputs)){
          if(!field.checkValidity()){add(line,'span','Check input values');return}
          values[key]=field.value===''?null:field.valueAsNumber;
        }
        const t=assess(n,profile,values);
        for(const [label,value] of [['Quote',t.price],['Break-even',t.cost],['Target quote',t.floor],['Profit',t.profit],['Cash needed',t.gap]])add(line,'span',label+' '+euro(value));
        add(line,'span',[...t.reasons,...t.warnings].join(' · ')||t.status);
        if(t.gap>profile.cash*100)add(line,'span','Funding shortfall '+euro(t.gap-profile.cash*100));
        return values;
      }
      for(const field of Object.values(inputs))field.setAttribute('data-original-placeholder','Unknown');
      fields.oninput=preview;preview();
      const open=add(body,'button','Open bid review');
      open.onclick=()=>{
        const values=preview();
        if(values)openReview(n,values);
      };
      const saveBtn=add(body,'button','Save estimate','primary');
      saveBtn.onclick=()=>{const v=preview();if(v){estimates[n.id]=v;save('quotes',estimates);draw()}};
      if(n.id.startsWith('import-'))add(body,'button','Remove from radar').onclick=()=>{
        imports=imports.filter(row=>row.id!==n.id);
        delete estimates[n.id];save('imports',imports);save('quotes',estimates);draw();
      };
      add(body,'button','Reset terms').onclick=()=>{delete estimates[n.id];save('quotes',estimates);draw()};
    }
    if(!shown)add(board,'p','No results here. Choose All notices to inspect exclusions or edit the agency profile.');
  }
  async function refresh(){
    $('refresh').disabled=true;
    i18n.set($('feed'),'Checking TED for translation and interpreting notices…');
    const info='8 UNGM notices · snapshot 31 Dec 2026. ';
    try{
      const response=await fetch('/api/tenders',{signal:AbortSignal.timeout(12000)});
      if(!response.ok)throw Error((await response.json()).error);
      const data=await response.json();
      if(!Array.isArray(data.rows))throw Error();
      live=data;save('feed',live);
      i18n.set($('feed'),info+live.rows.length+' dated TED results · checked '+new Date(live.at).toLocaleString()+'. Confirm unknown language pairs.');
      if(!demo&&!$('board').querySelector('details[open]'))draw();
    }catch(error){
      i18n.set($('feed'),info+(live.at?'TED unavailable. Showing cached results from '+new Date(live.at).toLocaleString():'TED unavailable. Showing saved UNGM notices only.')+(error.message.startsWith('TED ')?' '+error.message:''));
    }finally{$('refresh').disabled=false}
  }
  let selected=null;
  function route(){
    const view=location.hash.slice(1);
    const page=['review','case'].includes(view)?view:'radar';
    for(const name of ['radar','review','case']){
      $(name+'View').hidden=page!==name;
      const link=document.querySelector('.tabs a[href="#'+name+'"]');
      if(name===page)link.setAttribute('aria-current','page');
      else link.removeAttribute('aria-current');
    }
    window.scrollTo(0,0);
  }
  function applyProfile(){
    for(const key of ['rate','fixed','target','pay'])$(key).value=profile[key];
    i18n.set($('assumptions'),'Costs, margin and supplier timing come from '+profile.name+'. Edits here apply to this bid only.');
  }
  function onReview(review){
    selected=null;
    i18n.set($('pin'),'Add to radar');
    const existing=imports.find(n=>n.id==='import-'+review.id);
    if(existing){
      selected=existing;
      i18n.set($('pin'),'Save to radar');
    }
  }
  function openReview(n,values){
    const t=assess(n,profile,values);
    if(n.review)render(n.review);
    else{
      const data=local('');
      data.id='notice-'+n.id;
      data.mode='Radar';
      data.risks=[n.note,...t.reasons,...t.warnings];
      data.decision=t.reasons.length?'No bid':'Review';
      for(const [key,value] of Object.entries({deadline:n.day,words:n.words,payment_days:n.days,budget:n.price?'EUR '+n.price:null})){
        if(value!=null)data.fields[key]={value:String(value),evidence:n.buyer+' · '+n.title+' · '+value};
      }
      render(data);
    }
    selected=n;
    if(n.id.startsWith('demo'))i18n.set($('name'),n.title);else $('name').textContent=n.title;
    i18n.set($('kind'),n.buyer+' · '+t.fit);
    i18n.set($('pin'),'Save to radar');
    $('feedback').hidden=true;
    $('price').value=t.terms.price??'';
    $('words').value=t.terms.words??'';
    $('collect').value=t.terms.days??'';
    $('advance').value=t.terms.advance??'';
    for(const [key,value] of Object.entries(values.overrides||{}))$(key).value=value;
    calculate();
    location.hash='review';
  }
  $('pin').onclick=()=>{
    const values={overrides:{}};
    for(const [key,id] of Object.entries({words:'words',price:'price',days:'collect',advance:'advance'})){
      if($(id).value&&!$(id).reportValidity())return;
      values[key]=$(id).value===''?null:$(id).valueAsNumber;
    }
    for(const key of ['rate','fixed','target','pay']){
      if(!$(key).reportValidity())return;
      if($(key).valueAsNumber!==profile[key])values.overrides[key]=$(key).valueAsNumber;
    }
    const text=sources.get(current.id)||'';
    const n=selected||{
      id:'import-'+current.id,title:text.split(/\r?\n/)[0].slice(0,100)||'Imported tender',
      buyer:text===sample?'Fictional example':'My document',country:'Local',
      pairs:text.toUpperCase().match(/\b[A-Z]{2}-[A-Z]{2}\b/)?.[0]||'',
      day:current.fields.deadline.value?.match(/\d{4}-\d{2}-\d{2}T\d{2}:\d{2}(?::\d{2}(?:\.\d{1,3})?)?(?:Z|[+-]\d{2}:\d{2})(?![\d:])/i)?.[0]||current.fields.deadline.value?.match(/\d{4}-\d{2}-\d{2}/)?.[0],
      note:current.risks.join(' '),review:current
    };
    const mine=n.id.startsWith('import-');
    if(mine){
      imports=[n,...imports.filter(item=>item.id!==n.id)];
      save('imports',imports);
    }
    selected=n;
    estimates[n.id]=values;
    save('quotes',estimates);
    demo=n.id.startsWith('demo');
    i18n.set($('examples'),demo?'Back to notices':'Try sample bids');
    $('filter').value=mine?'mine':'all';
    $('search').value='';
    i18n.set($('pin'),'Save to radar');
    draw();
    location.hash='radar';
    requestAnimationFrame(()=>{
      const card=Array.from($('board').children).find(row=>row.dataset.notice===n.id);
      if(card){card.classList.add('updated');card.scrollIntoView({block:'nearest'})}
    });
  };
  window.addEventListener('hashchange',route);
  // Deadline can pass while a tab is open; preserve unsaved expanded inputs.
  setInterval(()=>{
    if($('radarView').hidden||$('board').querySelector('details[open]')||demo)return;
    const now=Date.now();
    if([...imports,...notices,...live.rows].some(n=>{
      const cutoff=deadlineStamp(n);
      return cutoff!==null&&cutoff>drawnAt&&cutoff<=now;
    }))draw();
  },30000);
  if(location.hostname.endsWith('github.io') || location.protocol==='file:'){
    $('refresh').hidden=true;
    i18n.set($('feed'),'8 UNGM notices · 31 Dec 2026. ');
    const hosted=add($('feed'),'a','Open the hosted radar for TED refreshes');
    hosted.href='https://tenderpilot-agency-radar.courteoushymn8.chatgpt.site/';
  }
  $('refresh').onclick=refresh;
  applyProfile();
  calculate();
  draw();
  route();
  if(!$('refresh').hidden)refresh();
  return {onReview,applyProfile,cashNote:gap=>gap>profile.cash*100?' Funding shortfall: '+euro(gap-profile.cash*100)+'.':''};

}
