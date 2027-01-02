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
// Python feed timestamps use microseconds; JavaScript clocks use milliseconds.
// Keep cutoff parsing unchanged and validate the rest of the snapshot timestamp.
function feedStamp(at){
  if(typeof at!=='string')return null;
  return deadlineStamp({day:at.replace(/(\.\d{3})\d{1,3}(?=Z$|[+-]\d{2}:\d{2}$)/,'$1')});
}
// Match the existing 15-minute window and monitor's five-minute clock tolerance.
function feedIsFresh(data,now=Date.now()){
  if(!Array.isArray(data?.rows)||data.stale)return false;
  const at=feedStamp(data.at);
  if(at===null)return false;
  const age=now-at;
  return age>=-300000&&age<900000;
}
// Use integer cents, thousandths of a euro per word and tenths of a percent.
function validNumber(x,min,max,scale=1){
  return Number.isFinite(x)&&x>=min&&x<=max&&Math.round(x*scale)/scale===x;
}
const limits={rate:[0,10,1000],sell:[.001,10,1000],fixed:[0,1e8,100],target:[0,99,10],
  pay:[0,3650],cash:[0,1e8,100],capacity:[1,1e8],words:[1,1e8],price:[.01,1e9,100],days:[0,3650],advance:[0,100,10]};
function forecast(p,terms){
  const valid=k=>validNumber(p[k],...limits[k]);
  const margin=valid('target')?1000-Math.round(p.target*10):null;
  const rate=valid('rate')?Math.round(p.rate*1000):null;
  const fixed=valid('fixed')?Math.round(p.fixed*100):null;
  const sell=valid('sell')?Math.round(p.sell*1000):null;
  const words=validNumber(terms.words,...limits.words)?terms.words:null;
  const standard=!!(words&&terms.price==null&&sell);
  const price=standard?Math.round(words*sell/10)||null:validNumber(terms.price,...limits.price)?Math.round(terms.price*100):null;
  const cost=words&&rate!==null&&fixed!==null?Math.round(words*rate/10)+fixed:null;
  const floor=cost===null||!margin?null:Math.ceil(cost*1000/margin);
  const contribution=sell&&rate!==null&&margin?sell*margin-rate*1000:null;
  const minWords=contribution>0&&fixed!==null?Math.max(1,Math.ceil(fixed*10000/contribution)):null;
  const profit=price&&cost!==null?price-cost:null;
  let gap=null,ledger=[];
  if(profit!==null&&valid('pay')&&validNumber(terms.days,...limits.days)&&validNumber(terms.advance,...limits.advance)){
    const upfront=Math.round(price*Math.round(terms.advance*10)/1000);
    const events=new Map([[0,upfront]]);
    for(const [day,net] of [[p.pay,-cost],[terms.days,price-upfront]])events.set(day,(events.get(day)||0)+net);
    let balance=0;
    ledger=[...events].sort(([a],[b])=>a-b).map(([day,net])=>({day,balance:balance+=net}));
    gap=Math.max(0,...ledger.map(row=>-row.balance));
  }
  const shortfall=gap===null||!valid('cash')?null:Math.max(0,gap-Math.round(p.cash*100));
  return {price,cost,floor,profit,gap,shortfall,ledger,standard,minWords};
}
function assess(n,p,values,now=Date.now()){
  p={...p,...values?.overrides};
  const terms={words:n.words,price:n.price,days:n.days,advance:n.advance,...values};
  const money=forecast(p,terms);
  const {price,floor,profit,shortfall}=money;
  if(money.standard)terms.price=price===null?null:price/100;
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
  let status='Missing terms',group='missing',priority=3;
  if(profit!==null&&floor!==null){
    if(profit<0){status='Loss';group='bad';priority=5}
    else if(price<floor){status='Below target';group='bad';priority=4}
    else{status='Meets target';group='good';priority=shortfall===null?2:shortfall>0?1:0}
  }
  // A profitable scenario never overrides an unverified submission deadline.
  if(warnings.length&&group!=='bad'){status='Deadline unverified';group='missing';priority=3}
  if(reasons.length){status='Excluded';group='blocked';priority=6}
  return {terms,...money,fit,exact:matches.length>0,status,group,priority,reasons,warnings,cutoff};
}
if(typeof module!=='undefined')module.exports={forecast,assess,examples,notices,defaults,feedIsFresh};
else initialize();
function startRadar(){
  const $=id=>document.getElementById(id);
  const euro=c=>c==null?'Unknown':(c/100).toLocaleString('en-IE',{style:'currency',currency:'EUR'});
  function add(parent,tag,text,cls=''){
    const e=document.createElement(tag);e.className=cls;i18n.set(e,text);parent.append(e);return e;
  }
  const prefix='pilot.'+(workspaceId?workspaceId+'.':'');
  function load(key,fallback){
    try{return JSON.parse(localStorage.getItem(prefix+key))||fallback}catch{return fallback}
  }
  function save(key,data){
    try{localStorage.setItem(prefix+key,JSON.stringify(data))}catch{i18n.set($('storageWarning'),'Storage unavailable. Changes last until reload.')}
  }
  let profile={...defaults,...load('profile',{})}, estimates=load('quotes',{}), live=load('feed',{rows:[]}), demo=false;
  let imports=load('imports',[]);
  let fresh=false;
  // First seen per workspace. Never count archived or stale rows as new.
  let seen=load('seen',{}),lastCheck=0;
  const dayKey=()=>new Date().toLocaleDateString('sv-SE');
  function markNew(){
    const today=dayKey();
    seen=Object.fromEntries(live.rows.map(n=>[n.id,seen[n.id]||today]));
    save('seen',seen);
  }
  if(!Array.isArray(imports))imports=[];
  imports=imports.filter(n=>typeof n?.id==='string'&&n.id.startsWith('import-')&&n.review?.fields);
  if(!Array.isArray(live.rows)||feedStamp(live.at)===null)live={rows:[]};
  live.rows=live.rows.filter(n=>/^\d+-\d{4}$/.test(n?.id));
  if(!estimates||typeof estimates!=='object'||Array.isArray(estimates))estimates={};
  for(const key of Object.keys(defaults)){
    if(key==='cash'&&!validNumber(profile.cash,...limits.cash))profile.cash=null;
    else if(limits[key]?!validNumber(profile[key],...limits[key]):typeof profile[key]!=='string')profile[key]=defaults[key];
  }
  const offline=location.hostname.endsWith('github.io') || location.protocol==='file:';
  if(location.search==='?mine=1')$('filter').value='mine';
  else if(offline&&!imports.length)$('filter').value='archive';
  let status=$('filter').value==='all'?'eligible':'all';
  const choices=[['eligible','For review'],['good','At target or above'],['missing','Check terms'],['bad','Below target or loss'],['blocked','Excluded'],['all','All']];
  const buttons=choices.map(([value,label])=>{
    const button=add($('totals'),'button',label);
    button.dataset.status=value;
    const count=add(button,'b','');
    button.onclick=()=>{status=value;redraw()};
    return {button,count,value};
  });
  function reset(){
    status=$('filter').value==='all'?'eligible':'all';
    $('today').checked=$('exact').checked=false;
    $('search').value='';
  }
  function changeSource(){
    demo=$('filter').value==='demo';
    reset();draw();
  }
  $('createBid').onclick=()=>{location.hash='review';$('new').click()};
  $('clear').onclick=()=>{reset();redraw();$('search').focus()};
  $('exact').onchange=$('today').onchange=redraw;
  const form=$('form');
  $('profile').onclick=()=>{
    for(const [key,value] of Object.keys(defaults).map(k=>[k,profile[k]]))form.elements.namedItem(key).value=value;
    $('settings').showModal();
  };
  $('cancelProfile').onclick=()=>$('settings').close();
  form.onsubmit=e=>{
    e.preventDefault();
    const next=Object.fromEntries(new FormData(form));
    next.name=next.name.trim()||'My agency';
    next.pairs=next.pairs.toUpperCase();
    for(const key of ['rate','sell','fixed','target','capacity','cash','pay'])next[key]=next[key]===''?null:Number(next[key]);
    profile=next;save('profile',profile);applyProfile();calculate();$('settings').close();redraw();
  };
  $('filter').onchange=changeSource;$('search').oninput=redraw;
  let drawnAt=0;
  function draw(){
    drawnAt=Date.now();
    if(fresh)markNew();
    i18n.set($('agency'),profile.name+' · '+profile.pairs+' · '+profile.target+'% target');
    i18n.set($('basis'),demo?'Sample values only.':'Unpriced work uses your €'+profile.sell.toFixed(3)+'/word rate when volume is known. Minimum volume is a planning threshold for written translation. Expand a notice to enter your own figures.');
    const filter=$('filter').value;
    const source=demo?examples(profile):filter==='archive'?notices:filter==='cached'?live.rows:
      filter==='mine'?imports:[...imports.filter(n=>n.buyer!=='Fictional example'),...(fresh?live.rows:[])];
    const rows=source.map(n=>({n,a:assess(n,profile,estimates[n.id])}));
    rows.sort((x,y)=>x.a.priority-y.a.priority||Number(y.a.exact)-Number(x.a.exact)||(y.a.profit||0)-(x.a.profit||0)||String(x.n.day).localeCompare(String(y.n.day)));
    const todayAllowed=filter==='all'&&fresh;
    $('todayLabel').hidden=!todayAllowed;
    $('sync').hidden=filter!=='all'&&!offline;
    if(!todayAllowed)$('today').checked=false;
    const query=$('search').value.trim().toLowerCase();
    const filtered=rows.filter(({n,a})=>
      (!$('exact').checked||a.exact)&&
      (!$('today').checked||seen[n.id]===dayKey())&&
      [n.title,n.country,n.buyer,n.pairs].join(' ').toLowerCase().includes(query));
    const matches=(a,value)=>value==='all'||(value==='eligible'?a.group!=='blocked':a.group===value);
    for(const {button,count,value} of buttons){
      count.textContent=filtered.filter(r=>matches(r.a,value)).length;
      button.setAttribute('aria-pressed',String(status===value));
    }
    const board=$('board');
    board.replaceChildren();
    if(demo)add(board,'p','Fictional examples · 80,000 words each. Costs come from your profile.');
    let shown=0;
    for(const {n,a} of filtered){
      if(!matches(a,status))continue;
      shown++;
      const detail=add(board,'details',''),summary=add(detail,'summary','');
       detail.dataset.notice=n.id;const main=add(summary,'div','');
      add(main,'small',(filter==='archive'?'UNGM archive · ':filter==='cached'?'Cached TED · ':'')+n.buyer+' · '+n.country);if(n.id.startsWith('demo'))add(main,'strong',n.title);else add(main,'strong','').textContent=n.title;
      const dateLabel=a.cutoff!==null?new Date(a.cutoff).toISOString().replace('T',' ').replace('.000Z',' UTC').replace(/Z$/,' UTC'):n.day?String(n.day).slice(0,10)+' · Deadline unverified':n.id.startsWith('demo')?'Example':'Deadline unverified';
      add(main,'span',a.fit+' · '+dateLabel,'note');
      const terms=add(summary,'div','');
      add(terms,'em',a.status,a.group);
      add(terms,'span',[...a.reasons,...a.warnings,...(!a.terms.words?['Need volume']:[])].join(' · ')||(a.profit==null?[!a.terms.words?'Need volume':'',!a.price&&!profile.sell?'Need quote':''].filter(Boolean).join(' · '):(a.profit*100/a.price).toFixed(1)+'% margin'),'note');
      const amount=add(summary,'div','');
      add(amount,'strong',a.profit==null?(a.floor==null?(a.minWords===null?'Rate too low':a.minWords>profile.capacity?'Target above capacity':a.minWords.toLocaleString('en-IE')+' words for target'):euro(a.floor)+' min.'):euro(a.profit)+' profit');
      add(amount,'span',a.gap==null?'Cash need unknown':a.shortfall===null?euro(a.gap)+' cash needed · Available cash unknown':a.shortfall>0?'Short by '+euro(a.shortfall):euro(a.gap)+' cash needed','note');
      const body=add(detail,'div','','body');
      add(body,'p',n.note);
      if(!demo){
        const gaps=[];
        if(!a.terms.words)gaps.push('Missing source word count');
        if(!n.pairs)gaps.push('Confirm languages');
        if(a.standard||!a.price)gaps.push('Buyer price unknown');
        if(a.terms.days==null)gaps.push('Missing payment term');
        if(a.terms.advance==null)gaps.push('Advance unknown');
        if(gaps.length)add(body,'p',gaps.join(' · '),'note');
      }
      if(a.standard)add(amount,'span','Standard rate estimate','note');
      if(a.standard)add(body,'p','Indicative quote at your standard rate. The buyer has not committed to this price.');
      if(!n.words && !demo)add(body,'p','Buyer volume unconfirmed. Enter a scenario in source words. Leave the quote blank to apply your standard rate.');
      if(/^https:\/\/(?:ted\.europa\.eu|www\.ungm\.org)\//.test(n.url)){const link=add(body,'a',n.url.includes('ungm.org')?'Open UNGM notice':'Open TED notice');link.href=n.url;link.target='_blank';link.rel='noopener noreferrer'}
      add(body,'p','Your scenario · Enter estimated terms excluding VAT. Costs are paid together on day '+(estimates[n.id]?.overrides?.pay??profile.pay)+'. Same-day payments net.','note');
      const fields=add(body,'div','','values');
      const inputs={};
      for(const [key,label,max,min,step] of [['words','Source words',100000000,1,1],['price','Your quote (€)',1000000000,.01,.01],['days','Client pays on day',3650,0,1],['advance','Advance (%)',100,0,.1]]){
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
        if(t.gap!==null&&t.shortfall===null)add(line,'span','Available cash unknown');
        if(t.shortfall>0)add(line,'span','Funding shortfall '+euro(t.shortfall));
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
    $('found').textContent=shown;
    if(!shown){
      add(board,'p',rows.length?'No matches. Change the filters or search.':'No notices in this source.');
      if(rows.length)add(board,'button','All notices').onclick=()=>{reset();status='all';draw()};
      else add(board,'button','Try examples').onclick=()=>{$('filter').value='demo';changeSource()};
    }
  }
  function redraw(){
    const drafts=new Map([...$('board').querySelectorAll('details[open]')].map(d=>[d.dataset.notice,[...d.querySelectorAll('input')].map(i=>i.value)]));
    draw();
    for(const d of $('board').querySelectorAll('details')){
      const draft=drafts.get(d.dataset.notice);
      if(!draft)continue;
      d.open=true;
      d.querySelectorAll('input').forEach((input,i)=>input.value=draft[i]);
      d.querySelector('.values').oninput();
    }
  }
  function showFeedStatus(unavailable=false){
    const stamp=feedStamp(live.at);
    const snapshot=stamp===null?'':' · Cached TED · '+live.rows.length+' · '+new Date(stamp).toISOString();
    if(unavailable)i18n.set($('feed'),'TED unavailable'+snapshot);
    else i18n.set($('feed'),(fresh?'TED live':'Cached TED')+' · '+live.rows.length+' · '+new Date(stamp).toISOString());
  }
  async function refresh(){
    lastCheck=Date.now();
    $('refresh').disabled=true;
    i18n.set($('feed'),'Checking TED for translation and interpreting notices…');
    try{
      const response=await fetch('/api/tenders',{signal:AbortSignal.timeout(22000)});
      if(!response.ok)throw Error((await response.json()).error);
      const data=await response.json();
      if(!Array.isArray(data.rows)||!data.rows.every(n=>/^\d+-\d{4}$/.test(n?.id))||feedStamp(data.at)===null)throw Error();
      fresh=feedIsFresh(data);
      live=data;save('feed',live);
      showFeedStatus();
      if(!demo)redraw();
    }catch(error){
      fresh=false;
      showFeedStatus(true);
      if(!demo)redraw();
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
    if(page==='radar')redraw();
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
    if(t.reasons.length&&current.decision!=='No bid')current={...current,decision:'No bid'};
    if(n.id.startsWith('demo'))i18n.set($('name'),n.title);else $('name').textContent=n.title;
    i18n.set($('kind'),n.buyer+' · '+t.fit);
    i18n.set($('pin'),'Save to radar');
    $('feedback').hidden=true;
    $('price').value=t.terms.price??'';
    $('words').value=t.terms.words??'';
    $('collect').value=t.terms.days??'';
    $('advance').value=t.terms.advance??'';
    for(const key of ['rate','fixed','target','pay'])if(values.overrides?.[key]!=null)$(key).value=values.overrides[key];
    calculate();
    location.hash='review';
  }
  $('pin').onclick=()=>{
    const values={overrides:{}};
    for(const [key,id] of Object.entries({words:'words',price:'price',days:'collect',advance:'advance'})){
      if(($(id).value||$(id).validity?.badInput)&&!$(id).reportValidity())return;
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
      pairs:Object.keys(current.directions||{}).join(' ')||text.toUpperCase().match(/\b[A-Z]{2}-[A-Z]{2}\b/)?.[0]||'',
      day:current.fields.deadline.value?.match(/\d{4}-\d{2}-\d{2}T\d{2}:\d{2}(?::\d{2}(?:\.\d{1,3})?)?(?:Z|[+-]\d{2}:\d{2})(?![\d:])/i)?.[0]||(current.fields.deadline.value&&current.fields.deadline.evidence?.match(/\d{4}-\d{2}-\d{2}T\d{2}:\d{2}(?::\d{2}(?:\.\d{1,3})?)?(?:Z|[+-]\d{2}:\d{2})(?![\d:])/i)?.[0])||current.fields.deadline.value?.match(/\d{4}-\d{2}-\d{2}/)?.[0],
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
    $('filter').value=demo?'demo':mine?'mine':notices.includes(n)?'archive':!fresh?'cached':'all';
    reset();status='all';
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
    if(!document.hidden&&!demo&&!$('refresh').hidden&&!$('refresh').disabled&&
       (Date.now()-lastCheck>= (fresh?900000:300000)||dayKey()!==new Date(lastCheck).toLocaleDateString('sv-SE')))refresh();
    if(fresh&&!feedIsFresh(live)){
      fresh=false;
      showFeedStatus();
      if(!demo)redraw();
    }
    if($('radarView').hidden||demo)return;
    const now=Date.now();
    if([...imports,...notices,...live.rows].some(n=>{
      const cutoff=deadlineStamp(n);
      return cutoff!==null&&cutoff>drawnAt&&cutoff<=now;
    }))redraw();
  },30000);
  if(offline){
    $('refresh').hidden=true;
    i18n.set($('feed'),'Offline view. TED updates are available online.');
    const hosted=add($('sync'),'a','Open online version ↗','action');
    hosted.target='_blank';hosted.rel='noopener noreferrer';
    hosted.href='https://tenderpilot-agency-radar.courteoushymn8.chatgpt.site/';
  }
  $('refresh').onclick=refresh;
  applyProfile();
  calculate();
  draw();
  route();
  if(!$('refresh').hidden)refresh();
  function restore(review){
    if(!selected||selected.review?.id!==review.id)return;
    const saved=estimates[selected.id];
    if(!saved)return;
    const t=assess(selected,profile,saved);
    for(const [key,id] of Object.entries({words:'words',price:'price',days:'collect',advance:'advance'}))$(id).value=t.terms[key]??'';
    for(const key of ['rate','fixed','target','pay'])if(saved.overrides?.[key]!=null)$(key).value=saved.overrides[key];
  }
  return {onReview,restore,applyProfile,cashNote:gap=>profile.cash===null?' · Available cash unknown':gap>Math.round(profile.cash*100)?' Funding shortfall: '+euro(gap-Math.round(profile.cash*100))+'.':''};

}
