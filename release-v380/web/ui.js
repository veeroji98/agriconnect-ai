/*js*/
'use strict';
const $=q=>document.querySelector(q), entry=$('#entry'), prefs=$('#prefs'), card=$('article'), msg=$('#msg');
let register=true, csrf='',busy=false;
function screen(view){
  $('#recovery').hidden=view!==entry;
  $('#recover').reset();$('#recovery').open=false;
  if(view!==card)document.body.classList.remove('member');
  for(const v of [entry,prefs,card])v.hidden=v!==view;
  $('footer').hidden=view===entry;
  if(view===entry){csrf='';card.querySelector('h2').textContent='';$('#summary').textContent='';clearBoard();prefs.reset();}
  let h=view.querySelector('h2');h.tabIndex=-1;h.focus();
}
function mode(create){
  register=create;entry.reset();$('#notice').hidden=false;
  entry.elements.consent.disabled=false;
  entry.elements.pass.autocomplete=create?'new-password':'current-password';
  entry.querySelector('h2').textContent=create?'Create your account':'Upgrade your account';
  entry.querySelector('button:not([type])').textContent=create?'Create account':'Move my account to Keycloak';
  $('#switch').textContent=create?'Upgrade a V36.0 account':'Create a new account';
  screen(entry);
}
async function api(action,form,extra={}){
  if(busy)return;
  busy=true;msg.textContent='';document.querySelectorAll('button').forEach(b=>b.disabled=true);
  try{
    const data=new URLSearchParams(form?new FormData(form):[]);
    data.set('action',action);if(csrf)data.set('csrf',csrf);
    for(const k in extra)data.set(k,extra[k]);
    let res=await fetch('/join/api',{method:'POST',headers:{'Content-Type':'application/x-www-form-urlencoded','X-Join':'1'},body:data,redirect:'error'});
    let text=await res.text();
    if(action==='recover')$('#recover').reset();
    if(res.status===401){mode(action!=='login');if(action!=='me')msg.textContent=text;return;}
    if(res.status===403){mode(true);msg.textContent='Session changed. Sign in again.';return;}
    if(res.status===409&&dialog.open){dialog.close();}
    if(!res.ok){
      const target=dialog.open?$('#warning'):msg;
      target.textContent=res.status===400&&dialog.open?'Check the name, date, quantity and price. Use letters or numbers for names.':text.length<120?text:'Try again later.';
      msg.focus();return;
    }
    if(action==='recover'){$('#recovery').open=false;msg.textContent='Passphrase reset. Sign in again.';return;}
    if(action==='newCode'){$('#codeOut').textContent=text;return;}
    if(moreOps.includes(action)){showMarket(text,action);return;}
    if(action==='receipt'){downloadReceipt(text,extra.id);return;}
    if(['pay','decline','refund','cartSet','drop','checkout','market','publish','close','reserve','accept','receive','cancel'].includes(action)){showMarket(text,action);return;}
    if(action==='save')clearBoard();
    if(['logout','delete','save'].includes(action))channel?.postMessage('refresh');
    if(['board','put','erase','step'].includes(action)){showBoard(text);return;}
    if(action==='begin'){
      if(!text.startsWith('https://auth.agriconnectai.com/realms/agri-members/protocol/openid-connect/auth?'))throw Error();
      try{sessionStorage.setItem('agri362-login','1');}catch{}location.assign(text);return;
    }
    if(text==='enrolled'){entry.reset();msg.textContent='Account ready. Sign in with Keycloak above.';return;}
    if(text==='local-only'){mode(true);msg.textContent='Portal signed out. Close this private window to clear remaining sign-in cookies.';return;}
    if(text==='signed-out'){mode(true);msg.textContent=action==='delete'?'Account deleted.':'Signed out.';return;}
    let [name,key,interest,topic,language]=text.split('\n');
    if(!key||!/^[a-f0-9]{64}$/.test(key))throw Error();
    csrf=key;entry.reset();
    if(!deadline)deadline=setTimeout(()=>{mode(true);msg.textContent='Session ended. Sign in again.';},Math.max(1,Number(res.headers.get('X-Session-Seconds')||900))*1000);
    if(!interest){screen(prefs);return;}
    for(const [k,v] of Object.entries({interest,topic,language}))prefs.elements[k].value=v;
    profile=name;view=interest;
    $('#welcome').textContent='Welcome, '+name;
    $('#summary').textContent=[interest,topic,language].join(' · ');
    filter.replaceChildren(new Option('All stages',''),...specs[view][7].map((t,i)=>new Option(t,String(i))));
    busy=false;
    await api('board');
  }catch{if(dialog.open)dialog.close();msg.textContent='Connection interrupted. Refresh to check your account before retrying.';}
  finally{busy=false;document.querySelectorAll('button').forEach(b=>b.disabled=false);}
}
entry.onsubmit=e=>{e.preventDefault();api(register?'register':'login',entry);};
prefs.onsubmit=e=>{e.preventDefault();api('save',prefs);};
$('#switch').onclick=()=>{msg.textContent='';mode(!register);};
$('#edit').onclick=()=>screen(prefs);
$('#out').onclick=()=>api('logout');
$('#remove').onclick=()=>{if(prompt('Type DELETE to remove your account, close listings and cancel pending requests. Listing and request history remains without your account ID.')==='DELETE')api('delete',null,{confirm:'DELETE'});};
$('#sso').onclick=()=>api('begin');
const dialog=$('#plan').closest('dialog'), plan=$('#plan'), filter=$('#filter');
const specs={
 Farmer:['Harvest planner','Harvest lots','Add harvest','Crop','Field or variety','Harvest date','Projected revenue',['Growing','Ready','Harvested'],['Mark ready','Harvest','Reopen'],'Add your first crop to estimate harvest revenue.'],
 Consumer:['Shopping list','Shopping items','Add item','Produce','Shop or variety','Buy by','Shopping budget',['Needed','Bought'],['Mark bought','Reopen'],'Add produce to plan quantities and your grocery budget.'],
 Business:['Procurement','Purchase requirements','Add request','Commodity','Supplier or grade','Delivery date','Planned spend',['Draft','Sourcing','Received'],['Start sourcing','Mark received','Reopen'],'Add a requirement to track volume and sourcing costs.']
};
let items=[],version='',view='',editing='',profile='',deadline;
const channel='BroadcastChannel' in window?new BroadcastChannel('agri362'):null;
const money=n=>n.toLocaleString('en-IN',{style:'currency',currency:'INR',maximumFractionDigits:2});
function el(tag,text,cls=''){
 const node=document.createElement(tag);node.className=cls;node.textContent=text;return node;
}
function button(text,fn,cls){
 const node=el('button',text,cls);node.onclick=fn;return node;
}
function clearBoard(){
 $('#address').reset();$('#personal').open=false;$('#operator').hidden=true;
 for(const q of ['#codeOut','#memberId','#adminInfo','#news','#newsTitle'])$(q).replaceChildren();
 $('#paymentFilter').value='';$('#eventCount').textContent='';$('#history365').replaceChildren();
 resetCart();box.hidden=true;marketRows=[];search.value='';$('#lots').replaceChildren();$('#orders').replaceChildren();$('#tradeStatus').textContent='';
 if(dialog.open)dialog.close();plan.reset();editing='';items=[];version='';view='';profile='';
 for(const q of ['#welcome','#list','.metrics','#summary','article h2'])$(q).replaceChildren();
 document.body.classList.remove('member');clearTimeout(deadline);deadline=null;
}
function render(){
 const [heading,list,add,item,detail,date,amount,steps,verbs,hint]=specs[view];
 card.querySelector('h2').textContent=heading;
 $('#listTitle').textContent=list;$('#add').textContent='+ '+add;
 $('#itemLabel').textContent=item;$('#detailLabel').textContent=detail+' (optional)';$('#dateLabel').textContent=date;
 const open=items.filter(r=>r.stage<steps.length-1);
 const stats=[[steps.at(-1),String(items.length-open.length)+' / '+items.length],['Outstanding weight',open.reduce((a,b)=>a+Math.round(b.kg*1000),0)/1000+' kg'],[amount+' · open',money(open.reduce((a,b)=>a+b.cost,0)/100)]];
 $('.metrics').replaceChildren(...stats.map(([label,n])=>{let t=el('div','','metric');t.append(el('small',label),el('span',n));return t;}));
 const selected=items.filter(r=>!filter.value||filter.value===String(r.stage));
 $('#list').replaceChildren();
 if(!selected.length)$('#list').append(el('p',items.length?'No items match this filter.':hint));
 for(const r of selected){
   const node=el('div','','row'),body=el('div','','body'),actions=el('div','','actions');
   body.append(el('h4',r.item),el('small',[r.detail,r.kg+' kg × '+money(+r.rate),new Date(r.date+'T00:00:00').toLocaleDateString('en-IN',{day:'numeric',month:'short',year:'numeric'})].filter(Boolean).join(' · ')));
   actions.append(button(verbs[r.stage],()=>change('step',r.id),'advance'),button('Edit',()=>openItem(r),'link'),button('Remove',()=>{if(confirm('Remove '+r.item+' from your plan?'))change('erase',r.id);},'link erase'));
   if(view==='Farmer')actions.prepend(button('Publish',()=>{
    if(confirm('Share '+r.item+', '+r.kg+' kg at '+money(+r.rate)+'/kg, harvest '+r.date+' with members? Your notes stay private. Planner edits will not update this listing. Each harvest can be published once.')){
     search.value='';trade('publish',r.id,version);
    }
   },'publish'));
   for(const b of actions.children)b.setAttribute('aria-label',b.textContent+' '+r.item);
   node.append(body,el('span',steps[r.stage],'tag'),el('span',money(r.cost/100),'money'),actions);
   $('#list').append(node);
 }
}
function openItem(r={}){
 editing=r.id||'';plan.reset();$('#warning').textContent='';
 $('#heading').textContent=editing?'Edit '+r.item:specs[view][2];
 for(const field of ['item','detail','kg','rate','date'])plan.elements.namedItem(field).value=r[field]||'';
 plan.oninput();dialog.showModal();plan.elements.namedItem('item').focus();
}
function paise(kg,rate){if(!Number.isFinite(kg*rate)||kg>1e9||rate>1e9)return 0;return Number((BigInt(Math.round(kg*1000))*BigInt(Math.round(rate*100))+500n)/1000n);}
plan.oninput=()=>{$('#estimate').textContent='Estimate '+money(paise(+plan.elements.kg.value,+plan.elements.rate.value)/100);};
function change(action,id,form){return api(action,form,{id,version,view});}
plan.onsubmit=e=>{e.preventDefault();change('put',editing,plan);};
$('#cancel').onclick=()=>dialog.close();
$('#add').onclick=()=>openItem();
$('#refresh').onclick=()=>api('board');
filter.onchange=render;
function showBoard(text){
 const [role,rev,...rows]=text.split('\n');
 if(!Object.hasOwn(specs,role)||role!==view||!rev){location.reload();return;}
 version=rev;
 items=rows.map(line=>{
   const [id,stage,item,detail,kg,rate,date]=line.split('\t');
   return {id,stage:+stage,item,detail,kg,rate,date,cost:paise(+kg,+rate)};
 }).sort((a,b)=>a.date.localeCompare(b.date));
 if(dialog.open)dialog.close();
 render();document.body.classList.add('member');screen(card);
}
const box=$('#market'), search=$('#search');
let marketRows=[];
const cart=$('#cart'),review=$('#review'),ordersFilter=$('#ordersFilter');
let cartVersion='0',summaryTotal=0;
function resetCart(){
 cartVersion='0';summaryTotal=0;
 review.close();$('#reviewItems').replaceChildren();$('#reviewTotal').textContent='';
 $('#cartItems').replaceChildren();$('#subtotal').textContent='';$('#cartHeading').textContent='Cart';
 ordersFilter.value='';cart.hidden=true;
}
function renderCart(){
 const rows=marketRows.filter(r=>r[0]==='cart'),meta=marketRows.find(r=>r[0]==='summary');
 cartVersion=meta?.[1]||'0';summaryTotal=Number(meta?.[2]||0);
 cart.hidden=view==='Farmer';
 $('#cartHeading').textContent='Your cart · '+rows.length;
 const area=$('#cartItems');area.replaceChildren();
 $('#subtotal').textContent=money(summaryTotal/100);
 $('#reviewBtn').hidden=!rows.length||rows.some(r=>r[7]!=='Ready');
 if(!rows.length)area.append(el('p','Add produce from the listings below. Stock is checked at checkout.'));
 for(const [,id,,name,qty,rate,day,state,avail,amount] of rows){
  const row=el('div','','row'),info=el('div','','body'),actions=el('div','','actions');
  info.append(el('h4',name),el('small',qty+' kg × '+money(+rate)+'/kg · Lot '+id.slice(0,8)),el('small',state+' · '+avail+' kg available',state==='Ready'?'':'issue'));
  const input=el('input');Object.assign(input,{type:'number',min:'0.001',max:avail,step:'0.001',value:qty,required:true});
  input.setAttribute('aria-label','Cart kilograms of '+name);
  input.oninput=()=>{$('#reviewBtn').hidden=true;$('#tradeStatus').textContent='Update each quantity before reviewing. Update one line at a time.';};
  actions.append(input,el('small','kg'),button('Update',()=>{if(input.reportValidity())trade('cartSet',id,cartVersion,{kg:input.value});},'update'),button('Remove',()=>trade('drop',id,cartVersion),'link'));
  row.append(info,el('span',money(+amount/100),'money'),actions);area.append(row);
 }
}
$('#reviewBtn').onclick=()=>{
 const panel=$('#reviewItems');panel.replaceChildren();
 for(const [type,id,,name,qty,rate,day,,,,] of marketRows)if(type==='cart'){
  panel.append(el('h4',name+' · '+id.slice(0,8)),el('p',qty+' kg × '+money(+rate)+'/kg · Harvest '+day));
 }
 $('#reviewTotal').textContent='Order total '+money(summaryTotal/100);
 review.showModal();
};
$('#backCart').onclick=()=>review.close();
$('#place').onclick=()=>{review.close();trade('checkout','',cartVersion);};
ordersFilter.onchange=renderMarket;

function trade(action,id='',rev='',extra={}){
 return api(action,null,{view,id,rev,...extra});
}
function downloadReceipt(text,id){
 if(!text.startsWith('AgriConnect AI  |  SIMULATION ONLY')||!text.includes('Transaction  '+id))throw Error();
 const link=el('a','Download simulation receipt');
 link.download='AgriConnect-SIMULATION-'+id+'.txt';
 link.href=URL.createObjectURL(new Blob([text],{type:'text/plain;charset=utf-8'}));
 document.body.append(link);link.click();link.remove();
 setTimeout(()=>URL.revokeObjectURL(link.href),30000);
}
function showHistory(){
 const list=$('#history365'),filter=$('#paymentFilter').value;
 list.replaceChildren();
 const rows=marketRows.filter(r=>r[0]==='event'&&(!filter||filter===r[7]));
 $('#eventCount').textContent=rows.length+' records';
 for(const [,id,side,crop,qty,amount,at,result,order] of rows){
  const row=el('div','','row'),info=el('div','','body');
  const when=new Date(at).toLocaleString('en-IN',{dateStyle:'medium',timeStyle:'short',timeZone:'Asia/Kolkata'});
  info.append(el('small',side+' · Order '+order.slice(0,8)),el('h4',crop+' · '+qty+' kg'),el('small',when+' IST · Ref '+id.slice(0,8)));
  row.append(info,el('span','Simulated · '+result,'tag '+result),el('span',money(+amount/100),'money'));
  if(result!=='Declined')row.append(button('Download receipt',()=>trade('receipt',id),'receipt'));
  list.append(row);
 }
 if(!rows.length)list.append(el('p','No matching transactions.'));
}
$('#paymentFilter').onchange=showHistory;

const moreOps=['dispatch','route','rate','dispute','resolve','suspend','resume','readAll','profile','gateway','recheck'];
const group=t=>marketRows.filter(r=>r[0]===t);
const timeLabel=t=>new Date(t).toLocaleString('en-IN',{dateStyle:'medium',timeStyle:'short',timeZone:'Asia/Kolkata'})+' IST';
function askFor(title,action,id){
 const text=prompt(title+' (up to 160 characters)');
 if(text?.trim())trade(action,id,text.trim());
}
function drawTools(){
 const [,id,n,h,w,read,access,mode]=group('member')[0];
 $('#memberId').textContent=id;
 $('#gatewayLabel').textContent=mode==='off'?'Simulation only · No money moves.':mode==='test'?'Gateway test mode · No money moves.':'Live checkout available · A real payment can be collected.';
 const fields=$('#address').elements;
 fields.display.value=n;fields.home.value=h;fields.work.value=w;
 $('#welcome').textContent='Welcome, '+(n||profile);
 const events=group('activity'),news=$('#news');news.replaceChildren();
 const count=Math.max(0,events.length-Number(read));
 $('#newsTitle').textContent='Activity · '+count+' unread';
 if(!events.length)news.append(el('p','Updates about your orders will appear here.'));
 events.forEach((r,i)=>{
  const line=el('div','',i<count?'fresh':'');
  line.append(el('b',r[6]+' · '+r[2]),el('small',r[3]+' · '+r[1].slice(0,8)+' · '+timeLabel(r[4])));news.append(line);
 });
 const admin=$('#adminInfo');admin.replaceChildren();$('#operator').hidden=access!=='admin';
 if(access==='admin'){
  const members=group('user'),cases=group('case');
  admin.append(el('h4',members.length+' accounts · '+cases.filter(r=>!r[5]).length+' open disputes'));
  for(const [,key,crop,state,reason,result] of cases){
   const d=el('div',crop+' · '+key.slice(0,8)+' · '+state+' · '+reason);
   d.append(result?el('p',result):button('Resolve dispute',()=>askFor('Record resolution. No funds move','resolve',key),'resolve'));admin.append(d);
  }
  for(const [,key,name,state] of members){
   const d=el('div',name+' · '+state),op=state==='Active'?'suspend':'resume';
   if(key!==id)d.append(button(op==='suspend'?'Suspend':'Restore access',()=>{if(confirm(op+' '+name+'?'))trade(op,key);},op));
   admin.append(d);
  }
 }
}
function moreOrder(id,sale,status,paid,info,actions){
 const rows=group('activity').filter(r=>r[1]===id),has=t=>rows.some(r=>r[2]===t),shipped=has('Dispatched');
 const locked=has('GatewayStarted')&&!has('Expired'),collected=has('Collected'),mode=group('member')[0][7];
 const timeline=el('details','');timeline.append(el('summary','Order timeline'));
 for(const r of rows)timeline.append(el('small',r[2]+' · '+r[3]+' · '+timeLabel(r[4])));
 info.append(timeline);
 const ask=(title,verb,hint)=>actions.append(button(title,()=>askFor(hint,verb,id),verb));
 if(status==='Accepted'){
  if(sale&&(!locked||collected)){
   if(!shipped)ask('Dispatch','dispatch','Carrier and tracking reference');
   else if(!has('Out for delivery'))ask('Out for delivery','route','Delivery update');
  }
  if(!sale&&shipped)actions.append(button('Confirm delivery',()=>{if(confirm('Confirm this order arrived?'))trade('receive',id,status);},'receive'));
  if(!sale&&mode!=='off'&&!shipped&&paid==='Unpaid'&&!has('GatewayStarted')){
   actions.append(button('Razorpay · '+mode,()=>{if(confirm('Start '+mode+' checkout? This locks simulation and cancellation until reconciliation.'))trade('gateway',id,mode);},'gateway'));
  }
  if(!sale&&locked&&!collected){
   const link=group('link').find(r=>r[1]===id);
   if(link){
    const a=el('a','Open hosted checkout');a.href=link[2];a.target='_blank';a.rel='noopener noreferrer';actions.append(a);
    actions.append(button('Check payment',()=>trade('recheck',id,mode),'recheck'));
   }else info.append(el('small','Contact the operator to reconcile this order.'));
  }
 }
 if(status==='Received'&&!sale&&!has('Review'))actions.append(button('Write review',()=>{
  const stars=prompt('Stars from 1 to 5');if(!/^[1-5]$/.test(stars||''))return;
  const text=prompt('Public product review. Do not include private details.');
  if(text?.trim())trade('rate',id,stars+' '+text.trim());
 },'rate'));
 if(status!=='Requested'&&!has('Dispute'))ask('Open dispute','dispute','Describe the issue for the other party and administrator');
 if(locked)info.append(el('small',collected?'Provider confirmed · see timeline':'Provider checkout pending'));
 return {shipped,locked};
}
function reputation(id,info){
 const score=group('score').find(r=>r[1]===id);
 if(score)info.append(el('small','Seller ★ '+(+score[2]/+score[3]).toFixed(1)+' / 5 · '+score[3]+' reviews'));
 const rows=group('review').filter(r=>r[1]===id);
 if(rows.length){
  const d=el('details','');d.append(el('summary','Product reviews ('+rows.length+')'));
  for(const r of rows)d.append(el('p','★ '+r[3]));info.append(d);
 }
}
$('#markRead').onclick=()=>trade('readAll');
$('#issueCode').onclick=()=>{if(confirm('Replace any previous recovery code?'))api('newCode');};
$('#address').onsubmit=e=>{e.preventDefault();trade('profile','',Array.from(new FormData(e.target).values()).join('\n'));};
$('#recover').onsubmit=e=>{e.preventDefault();api('recover',e.target);};

function showMarket(text,act){
 const [role,...rows]=text.split('\n');
 if(role!==view){location.reload();return;}
 marketRows=rows.reverse().map(r=>r.split('\t'));
 $('#marketTitle').textContent=view==='Farmer'?'My farm listings':view==='Business'?'Source produce':'Shop the harvest';
 $('#stocks').textContent=view==='Farmer'?'Your listings':'Available produce';
 $('#tradeStatus').textContent=({pay:'Simulated payment approved.',decline:'Simulated decline. You can retry.',refund:'Simulated refund completed.',cartSet:'Cart saved. No stock held yet.',drop:'Item removed.',checkout:'Order placed. See My orders for each lot.',publish:'Listed for members.',reserve:'Request sent. Stock reserved.',accept:'Request accepted.',close:'Listing closed.',cancel:'Request cancelled.',receive:'Receipt recorded.'})[act]||'';
 if(act==='checkout')ordersFilter.value='';
 if(['pay','decline','refund','cancel'].includes(act))$('#paymentFilter').value='';
 drawTools();renderCart();renderMarket();showHistory();
 if(moreOps.includes(act))$('#tradeStatus').textContent='Updated.';
 box.hidden=false;
 if(['publish','cartSet','checkout','drop'].includes(act))box.scrollIntoView();
}
function renderMarket(){
 const lots=$('#lots'),orders=$('#orders');
 lots.replaceChildren();orders.replaceChildren();
 for(const [type,id,kind,name,qty,price,day,status,rev,lot,paid] of marketRows){
  if(!['lot','order'].includes(type)||(type==='order'&&ordersFilter.value&&status!==ordersFilter.value))continue;
  const listing=type==='lot',mine=kind==='mine',sale=kind==='sale';
  if(listing&&!name.toLowerCase().includes(search.value.trim().toLowerCase()))continue;
  const row=el('div','','row'),info=el('div','','body'),actions=el('div','','actions');
  const ref=(listing?'Lot ':'Order ')+id.slice(0,8);
  const label=listing?ref:(sale?'Sale · ':'Purchase · ')+rev+' · '+ref+' · Lot '+lot.slice(0,8);
  info.append(el('small',label),el('h4',name),el('small',qty+' kg'+(listing?' remaining':'')+' · '+money(+price)+'/kg · Harvest '+day));
  row.append(info,el('span',listing&&status==='Open'&&+qty===0?'Sold out':status,'tag'));
  if(!listing)row.append(el('span',money(paise(+qty,+price)/100),'money'));
  function action(title,verb){
   actions.append(button(title,()=>{if(confirm(title+' · '+ref+' · '+name+'?'))trade(verb,id,listing?rev:status);},verb));
  }
  let flow={};
  if(listing)reputation(id,info);
  else flow=moreOrder(id,sale,status,paid,info,actions);
  if(!listing&&!flow.locked){
   const total=money(paise(+qty,+price)/100);
   info.append(el('small','Simulation · '+paid,'simState'));
   function simulate(label,verb){
    actions.append(button(label,()=>{
     if(confirm(label+' · '+ref+' · '+total+'? Simulation only. No money moves.'))trade(verb,id,status+'-'+paid);
    },verb));
   }
   if(!sale&&!flow.shipped&&status==='Accepted'&&['Unpaid','Declined'].includes(paid)){
    simulate('Simulate payment','pay');
    if(paid==='Unpaid')simulate('Test decline','decline');
   }
   if(sale&&status==='Received'&&paid==='Paid')simulate('Simulate full refund','refund');
  }
  if(listing&&mine&&status==='Open')action('Close listing','close');
  if(listing&&!mine){
   const amount=el('input');Object.assign(amount,{type:'number',min:'0.001',step:'0.001',max:qty,value:String(Math.min(1,+qty)),required:true});
   amount.setAttribute('aria-label','Kilograms of '+name);
   const existing=marketRows.find(r=>r[0]==='cart'&&r[1]===id);
   if(existing)amount.value=existing[4];
   const ask=button(existing?'Update cart':'Add to cart',()=>{
    if(!amount.reportValidity())return;
    trade('cartSet',id,cartVersion,{kg:amount.value});
   },'addCart');
   actions.append(amount,el('small','kg'),ask);
  }
  if(!listing&&['Accepted','Requested'].includes(status)){
   if(sale&&status==='Requested')action('Accept','accept');

   if(!flow.shipped&&!flow.locked)action(paid==='Paid'?'Cancel & simulate refund':'Cancel order','cancel');
  }
  if(actions.childElementCount)row.append(actions);
  (listing?lots:orders).append(row);
 }
 if(!lots.childElementCount)lots.append(el('p',search.value?'No matching listings.':view==='Farmer'?'Publish a harvest from your planner to list it here.':'No produce available. Check again later.'));
 if(!orders.childElementCount)orders.append(el('p','No orders to show.'));
}
search.oninput=renderMarket;
$('#openMarket').onclick=()=>{if(box.hidden)trade('market');else box.hidden=true;};
$('#refreshMarket').onclick=()=>trade('market');

if(channel)channel.onmessage=()=>{clearBoard();location.reload();};
window.addEventListener('pagehide',()=>{clearBoard();entry.reset();prefs.reset();});
window.addEventListener('pageshow',e=>{if(e.persisted)location.reload();});

if(location.search){history.replaceState({},'',location.pathname);msg.textContent='Sign-in did not finish. Try again.';}
try{if(sessionStorage.getItem('agri362-login')){sessionStorage.removeItem('agri362-login');channel?.postMessage('refresh');}}catch{}
api('me');
