/*js*/
'use strict';
const $=q=>document.querySelector(q), entry=$('#entry'), prefs=$('#prefs'), card=$('article'), msg=$('#msg');
let register=true, csrf='',busy=false;
function screen(view){
 if(view!==card)drawerClose41();
  dock.show(view===card||view===prefs&&!!profile);if(view!==card)close40();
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
  busy=true;msg.textContent='';document.querySelectorAll('button:not(#pan40 button,#dock409 button)').forEach(b=>b.disabled=true);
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
    await api('board');if(!card.hidden&&csrf)await trade('market');
  }catch{if(dialog.open)dialog.close();msg.textContent='Connection interrupted. Refresh to check your account before retrying.';}
  finally{busy=false;document.querySelectorAll('button:not(#pan40 button,#dock409 button)').forEach(b=>b.disabled=false);}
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
 end41();
 reset40();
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
 if(view==='Farmer')$('.metric:nth-child(2)').append($('#farm41').content.cloneNode(true));for(const r of selected){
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
 render();layout41();document.body.classList.add('member');screen(card);overview40();if(pack40)analytics40(pack40);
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
 $('#badge41').textContent=count;$('#newsTitle').textContent='Activity · '+count+' unread';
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
   }else actions.append(button('Find existing payment',()=>trade('recheck',id,mode),'recheck'));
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
 if(['publish','cartSet','checkout','drop'].includes(act))jump41(act==='checkout'?'#order41':act==='publish'?'#shelf41':'#cart');
}
function renderMarket(){
 const lots=$('#lots'),orders=$('#orders');
 lots.replaceChildren();orders.replaceChildren();
 groups41();
 const sorted=marketRows.filter(r=>r[0]==='lot');
 const key=$('#sort41').value;
 if(key)sorted.sort((a,b)=>key==='price'?a[5]-b[5]:b[4]-a[4]);
 for(const [type,id,kind,name,qty,price,day,status,rev,lot,paid] of sorted.concat(group('order'))){
  if(type==='lot'&&category41!=='All'&&food41(name)!==category41)continue;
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
  if(listing){
   reputation(id,info);
   const picture=el('div','','produce41');picture.setAttribute('aria-hidden','true');
   paint41(picture,name.toLowerCase());row.prepend(picture);
  }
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
$('#openMarket').onclick=()=>route41('market');
$('#refreshMarket').onclick=()=>trade('market');

if(channel)channel.onmessage=()=>{clearBoard();location.reload();};
window.addEventListener('pagehide',()=>{clearBoard();entry.reset();prefs.reset();});
window.addEventListener('pageshow',e=>{if(e.persisted)location.reload();});

if(location.search){history.replaceState({},'',location.pathname);msg.textContent='Sign-in did not finish. Try again.';}
try{if(sessionStorage.getItem('agri362-login')){sessionStorage.removeItem('agri362-login');channel?.postMessage('refresh');}}catch{}
// start after workspace initialization

function createAssistant240(){
 const guide=[["Split shipment \u00b7 Net returns", "split shipment buyer limits capacity lot lots allocation quantity", "Set a lot size that divides the shipment into 1 to 500 whole lots. Each buyer limit is rounded down to full lots before spoilage. If the combined capacity falls short, increase the limits or choose smaller lots."], ["Shipment costs \u00b7 Net returns", "split shipment transport freight charge buyer costs trips fees", "Manual freight and other charges apply once per buyer used. Distance-based freight uses the assigned load to calculate trips. Production cost applies once to the entire shipment."], ["Buyer negotiation \u00b7 Net returns", "minimum offer bid selling price profit target negotiate break even", "Enter total production cost and target profit for the shipment. The planner searches whole paise per kilogram for the lowest offer covering both amounts after spoilage, selling fees and transport. A target of zero tests break-even."], ["Freight estimator \u00b7 Net returns", "freight distance capacity truck transport return charge trips", "Divide assigned weight by vehicle capacity and round up to whole trips. Each trip costs the fixed charge plus one-way distance times the outbound rate, adjusted for the return percentage. Confirm actual road distance and tariffs."], ["Weather & soil \u00b7 Water balance", "irrigation rain rainfall water efficiency soil deficit salinity", "Subtract effective rain from crop water demand and floor the deficit at zero. Multiply deficit in millimetres by 4.0468564224 and divide by irrigation efficiency as a fraction to estimate cubic metres per acre. Test water quality separately."], ["Weather & soil \u00b7 Seasonal context", "weather rainfall median forecast historic historical season", "The weather panel compares five past periods. Missing days prevent a median. The historical median is a planning assumption and cannot predict rain next season."], ["Crop planner \u00b7 Allocation", "crop cultivation allocation acres unused land unallocated constraints budget planting", "The planner maximizes weighted margin across whole-acre combinations subject to buyer quantities, acreage, soil and season fit, budget and water. Land can remain unused if limits bind or additional planting has no positive weighted margin."], ["Crop planner \u00b7 Stress test", "financial stress risk yield price drop decline profit costs margin", "The stress test holds acreage fixed. Multiply adjusted yield by adjusted price and area, then subtract adjusted costs. It assumes all harvested produce sells. A budget shortfall compares costs to available funds."], ["Simulated outlook \u00b7 Demand", "demand supply forecasts prediction simulated synthetic outlook", "Demand rankings use synthetic trading histories. They cannot establish local demand or future orders. Confirm buyer commitments before choosing acreage."], ["My orders \u00b7 Forecast", "delivery history orders deliveries forecast withheld model", "The account forecast uses completed weeks of delivered orders. It excludes cancellations and the current partial week. A lack of recent deliveries can cause the estimate to be withheld. Delivered weight cannot measure unmet demand."], ["Mandi comparisons \u00b7 Ask AgriConnect", "mandi compare comparison state variety grade dates quotes", "A two-state comparison needs matching variety, grade and date. The latest shared observation can be older than either state\u2019s newest quote. Medians exclude transport and selling fees."], ["Dispatch \u00b7 Export", "csv dispatch export finance financial file shipment", "After a complete split allocation, the dispatch CSV contains assigned buyers and shipment quantities. The financial CSV includes prices, costs and profit. Neither export places orders."]]
 const examples=[
 'split a load across buyers divide shipment lots buyer capacity limits',
 'shipment charges per buyer production expenses transport costs',
 'lowest profitable bid negotiate break even minimum selling offer price',
 'calculate freight truck trips distance vehicle capacity return journey',
 'irrigation estimate crop water needs rainfall deficit irrigation efficiency',
 'rain next season past rainfall weather median historic precipitation',
 'why acres left unused allocation crop planner land constraints budget',
 'test profit risk when yield falls costs increase stress margin decrease',
 'does simulated demand mean confirmed buyer orders supply forecast synthetic',
 'why was delivery forecast withheld delivered history order estimate',
 'compare mandi prices states matching grade variety dates',
 'download csv export dispatch shipment financial file'
 ]
 function norm(s){
  return String(s).toLowerCase().replace(/\b(andhra pradesh|a\.?p\.?)\b/g,'andhra pradesh')
   .replace(/\btamilnadu\b/g,'tamil nadu').replace(/\btomatoes\b/g,'tomato').replace(/\bpotatoes\b/g,'potato')
   .replace(/\b(peanuts?|groundnuts?)\b/g,'groundnut').replace(/\b(onion|banana|lemon|grape|apple)s\b/g,'$1')
   .replace(/[^a-z0-9]+/g,' ').trim()
 }
 function terms(s){
  return new Set(norm(s).replace(/\bcalculated\b/g,'calculate').replace(/\bestimated\b/g,'estimate').split(' ').filter(w=>w.length>2&&!/^(what|the|that|and|how|are|can|for|with|you|why|does|should|would|will|from|about|this|have|could|please|show|tell|which|into|your|much|there|when|where)$/.test(w)).map(w=>w.replace(/s$/,'')))
 }
 const docs=guide.map(([title,keys],i)=>terms(title+' '+keys+' '+examples[i]))
 const weight=t=>1+Math.log((docs.length+1)/(1+docs.filter(d=>d.has(t)).length))
 function rank(raw){
  const ask=terms(raw)
  const size=d=>Math.sqrt([...d].reduce((v,t)=>v+weight(t)**2,0))||1
  return docs.map((doc,i)=>{
   const common=[...ask].filter(t=>doc.has(t))
   return {i,common,score:common.reduce((n,t)=>n+weight(t)**2,0)/(size(doc)*size(ask))}
  }).sort((a,b)=>b.score-a.score)
 }
 const result=(title,text,source='',tab='',next=[])=>({title,text,source,tab,next})
 const guideAnswer=i=>{
  const [title,,body]=guide[i]
  return result(title,body,'AgriConnect guide · '+title,['returns','returns','returns','returns','weather','weather','plan','plan','outlook','account','regional','returns'][i])
 }
 const fmt=n=>n.toLocaleString('en-IN',{maximumFractionDigits:2})
 const money=n=>'₹'+fmt(n)
 const date=s=>/^\d{4}-\d\d-\d\d$/.test(s)&&Number.isFinite(Date.parse(s))&&new Date(s).toISOString().slice(0,10)===s
 const clean=s=>typeof s==='string'&&s.trim().length>0
 let markets=null,national=null,context=null,selected242=null
 function capture(key,data){
  if(!Array.isArray(data))data=[]
  if(key==='markets')context=null
  if(key==='markets')markets=data.filter(r=>r&&[r.crop,r.market,r.state,r.variety,r.grade].every(clean)&&date(r.last)&&Number.isFinite(r.price)&&r.price>0&&r.price<1e9)
  if(key==='national')national=data.filter(r=>r&&r.source==='FAOSTAT India'&&r.frequency==='Annual'&&clean(r.crop))
  return key==='markets'?markets.length:national.length
 }
 function matches(text,rows,key,convert=norm){
  const values=[...new Set(rows.map(r=>r[key]))]
  return values.filter(v=>(' '+text+' ').includes(' '+convert(v)+' '))
 }
 const help=()=>result('Try one specific question','Ask for a crop and state, an India production trend, or how the planner works. I can also explain irrigation, freight and break-even calculations.','AgriConnect guide','pulse234',['Tomato price in Andhra Pradesh','India groundnut production','How is freight calculated?'])
 function quote(text,prior){
  if(!markets?.length)return result('Market report unavailable','Wait for the report to load or reopen Crop intelligence to refresh your session.','','regional')
  const crops=matches(text,markets,'crop'),places=matches(text,markets,'state')
  if(crops.length>1||places.length>1)return result('Choose one crop and state','For a two-state comparison, open Ask AgriConnect and compare matching grades, varieties and dates.','','advisor')
  let rest=' '+text+' '
  for(const v of [...crops,...places])rest=rest.replace(' '+norm(v)+' ',' ')
  rest=rest.replace(/\b(please|what|s|is|the|a|show|me|give|latest|stored|mandi|market|quote|quotes|price|prices|rate|rates|for|of|in|at|per|kg|how|much|does|cost|today|current|about|and|instead)\b/g,'').trim()
  if(rest)return result('I can’t match that exact request','Use a crop and state from the regional report. I can’t infer a district quote or a future selling price.','','regional')
  const crop=crops[0]||prior?.crop,state=places[0]||prior?.state
  if(!crop||!state){
   context={type:'quote',crop,state}
   const choices=markets.filter(r=>(!crop||crop===r.crop)&&(!state||state===r.state))
   return result('Which '+(!crop?'crop':'state')+'?','Choose one of the available combinations or type the full crop and state.','','regional',[...new Set(choices.map(r=>r.crop+' price in '+r.state))].slice(0,4))
  }
  const found=markets.filter(r=>r.crop===crop&&r.state===state).sort((a,b)=>b.last.localeCompare(a.last)||a.market.localeCompare(b.market))
  const r=found[0]
  if(!r)return result('No matching quote',crop+' · '+state+'. No usable observation in this report. Try a different market.','','regional')
  context={type:'quote',crop,state,row:r}
  const range=Number.isFinite(r.low)&&Number.isFinite(r.high)&&r.low>0&&r.low<=r.price&&r.price<=r.high?' Reported range '+money(r.low/100)+'–'+money(r.high/100)+'/kg.':''
  return result(crop+' · '+money(r.price/100)+'/kg','One latest stored observation in '+state+' is from '+r.market+' on '+r.last+'. Modal price '+money(r.price)+' per quintal.'+range+' This is a dated market quote. Check availability and fees before trading.','AGMARKNET archive · '+r.market+' · '+r.variety+' · '+r.grade+' · '+r.last,'regional',['What about 100 kg?','What if the price falls by 10%?','How is freight calculated?'])
 }
 function outlook(text){
  if(!national?.length)return result('India report unavailable','Wait for the national report or reopen Crop intelligence.','','pulse234')
  const metric=/\bsupply\b/.test(text)?'Domestic supply':'Production'
  const rows=national.filter(r=>r.metric===metric)
  const name=s=>norm(s.split(/,| and products/)[0])
  const found=matches(text,rows,'crop',name)
  const extra=found.length===1?(' '+text+' ').replace(' '+name(found[0])+' ',' ').replace(/\b(the|show|me|for|in|of|what|was|is|india|indian|national|production|trend|outlook|forecast|supply|domestic|faostat|and|projection|projected|historical|last|latest|compare|how|much)\b/g,'').trim():'?'
  if(extra||(/\bproduction\b/.test(text)&&/\bsupply\b/.test(text)))return result('Choose one national series','Try “India groundnut production” or “India tomato domestic supply”. The figures cover India as a whole.','','pulse234')
  const r=rows.find(x=>x.crop===found[0])
  function valid(labels,values){
   return Array.isArray(labels)&&Array.isArray(values)&&labels.length>0&&labels.length===values.length&&labels.every((v,i)=>/^\d{4}$/.test(v)&&(!i||+v>+labels[i-1])&&Number.isFinite(values[i])&&values[i]>=0)
  }
  if(!valid(r.labels,r.values)||!clean(r.unit))return result('Incomplete series','Open the overview to inspect the available national data.','','pulse234')
  selected242=r;const t=r.labels.at(-1),n=r.values.at(-1)
  let answer='Latest historical value for '+t+' was '+fmt(n)+' '+r.unit+(r.flags?.at(-1)==='I'?' (imputed)':'')+'.'
  if(valid(r.future,r.forecast)&&+r.future[0]>+t){
   const y=r.future.at(-1),v=r.forecast.at(-1)
   answer+=' The stored '+(r.model||'model')+' projection for '+y+' is '+fmt(v)+' '+r.unit+(n>0?' ('+fmt((v/n-1)*100)+'% change from '+t+')':'')+'.'
  }
  return result(r.crop+' · '+metric,answer+' These national figures cannot establish local buyer demand.','FAOSTAT India · '+metric+' · AgriConnect projections','pulse234')
 }
 function ask(raw){
  const s=String(raw).trim(),text=norm(s),prior=context
  context=null
  if(!s||s.length>360||/[\u0000-\u001f]/.test(s))return help()
  if(/\b(dose|dosage|pesticide|insecticide|spray|diagnose|disease|fertilizer|fertiliser|poison|medicine|password|token|secret|execute|delete|transfer|refund|ignore|guarantee|guaranteed|purchase|buy now|place an order)\b/.test(text))return result('Outside my scope','I explain reports and calculations. I cannot diagnose crops, prescribe treatments, guarantee returns or perform transactions.')
  const qty=/^(?:what about |how much for |value of |for )?(\d{1,6}(?:\.\d{1,2})?)\s*(kg|kilograms?|quintals?|tonnes?)\??$/i.exec(s)
  const drop=/^(?:what if (?:the )?price (?:falls|drops) (?:by )?|down )(\d{1,3}(?:\.\d{1,2})?)%\??$/i.exec(s)
  if(qty||drop){
   if(!prior?.row)return result('Select a quote first','Ask for a crop price in a state, then enter a weight or price drop.','','regional',['Tomato price in Andhra Pradesh'])
   const r=prior.row,kg=qty?+qty[1]*(/^q/i.test(qty[2])?100:/^t/i.test(qty[2])?1000:1):prior.kg||1
   const percent=drop?+drop[1]:prior.drop||0
   context=prior
   if(kg<=0||kg>1000000||percent>100)return result('Check your scenario','Use a positive weight up to 1,000,000 kg and a drop between 0% and 100%.')
   context={...prior,kg,drop:percent}
   return result(money(r.price/100*kg*(1-percent/100))+' gross value',fmt(kg)+' kg of '+r.crop+' × '+money(r.price/100)+'/kg'+(percent?' × (1 − '+fmt(percent)+'%)':'')+'. Before transport, spoilage and costs. Each percentage is measured from the original quote.','Scenario · '+r.market+' · '+r.variety+' · '+r.grade+' · '+r.last,'returns',['What about 250 kg?','What if the price falls by 10%?'])
  }
  const water=/^(\d+(?:\.\d+)?) acres?[,]? (\d+(?:\.\d+)?) mm(?: deficit)?[,]? (\d+(?:\.\d+)?)%(?: efficiency)?\??$/i.exec(s)
  if(water){
   const [,area,mm,eff]=water.map(Number)
   if(!(area>0&&area<=100000&&mm<=5000&&eff>0&&eff<=100&&Number.isFinite(area*mm/eff)))return result('Check your inputs','Use 0–5,000 mm deficit, efficiency greater than zero and at most 100% and positive acreage up to 100,000.')
   return result(fmt(area*mm*4.0468564224*100/eff)+' m³ of irrigation water',area+' acres × '+mm+' mm of deficit after effective rain × 4.0468564224 ÷ '+eff+'% efficiency. This estimates volume only. Check soil and water quality separately.','AgriConnect guide · Water balance','weather')
  }
  if(/\b(price|prices|rate|rates)\b/.test(text)&&/\b(predict|next|future|forecast|tomorrow)\b/.test(text))return result('No future market price','The mandi archive contains observations. It cannot predict your future selling price. Try a stored quote followed by a price drop scenario.','','regional',['Tomato price in Andhra Pradesh'])
  if(/\b(india|national|production trend|domestic supply|faostat)\b/.test(text)&&!/\b(price|mandi|cost)\b/.test(text))return outlook(text)
  if(/\b(compare|comparison)\b/.test(text)&&/\b(mandi|states|quotes)\b/.test(text))return guideAnswer(10)
  if(/\b(mandi|prices?|rates?|quotes?)\b/.test(text)&&!/\b(fall|falls|costs|stress|break even|bid|offer|selling|drop|profit|risk)\b/.test(text)||prior?.type==='quote'&&(/^(what about|and|instead) /.test(text)||markets?.some(r=>[norm(r.crop),norm(r.state)].includes(text))))return quote(text,prior)
  if(/\b(mm|irrigation|water)\b/.test(text)&&/\d/.test(text))return result('Enter three inputs','Use acres, water deficit after effective rainfall in mm, and efficiency. Example values are illustrative.','','weather',['10 acres, 25 mm deficit, 80% efficiency'])
  if(/\b(acres?|acreage|land)\b/.test(text)&&/\b(plan|planning|allocate|allocation|crop|crops|unused)\b/.test(text)){
   const answer=guideAnswer(6)
   answer.text='Open Crop planner to enter your available land, water and budget. '+answer.text
   return answer
  }
  if(/\b(rain|weather|temperature|rainfall)\b/.test(text)&&/\b(today|tomorrow|week|tonight)\b/.test(text))return result('Check the weather for your location','Open Weather & soil and choose a location to load the forecast. I cannot infer your location from a mandi price.','','weather')
  const [best,second]=rank(text)
  if(best.score<0.19||best.score-second.score<0.025||(!best.common.length)||best.common.length===1&&!/^(irrigation|freight|salinity|forecast|allocation|shipment|dispatch|spoilage|rainfall|weather|export|withheld|demand)$/.test(best.common[0]))return help()
  const answer=guideAnswer(best.i)
  if(best.i===4)answer.next=['10 acres, 25 mm deficit, 80% efficiency']
  return answer
 }
 return {ask,capture,clear(){context=null},rank,guideAnswer,current:()=>context,series:()=>selected242,topic:s=>guide.findIndex(g=>s==='AgriConnect guide · '+g[0])}
}
;function newChat40(signal){
 const engine=createAssistant240()
 const root=document.getElementById('assistant240')
 const el=(tag,cls,text)=>{
  const n=document.createElement(tag)
  n.className=cls
  if(text!==undefined)n.textContent=text
  return n
 }
 const button=(label,fn,cls='')=>{
  const n=el('button',cls,label)
  n.type='button';n.onclick=fn;return n
 }
 const names={pulse234:'Market reports',returns:'Net returns',regional:'Regional markets',account:'My orders',plan:'Planner'}
 const go=id=>{if(id==='plan')$('#desk40').click();else if(id==='account')$('#orders40').click();else $('#ins40').click()}
 const cover=el('div','cover240')
 const intro=el('div','')
 intro.append(el('small','','AGRICONNECT  /  FIELD NOTES'),el('h2','','Ask about your next harvest.'),el('p','','Explore a mandi quote, test a price drop or estimate irrigation water.'))
 cover.append(intro,el('span','tag240','Local search · English'))
 const layout=el('div','layout240'),panel=el('div','chat240'),side=el('div','side240')
 const row=el('div','head240'),title=el('h3','','Conversation')
 const thread=el('div','thread240')
 thread.setAttribute('role','log');thread.setAttribute('aria-label','Questions and answers');thread.setAttribute('aria-relevant','additions')
 thread.tabIndex=0
 const next=el('div','chips240'),form=el('form','form240')
 const label=el('label','','Your question'),input=el('input','')
 input.type='text';input.autocomplete='off';input.maxLength=360;input.required=true
 input.placeholder='Tomato price in Andhra Pradesh'
 input.setAttribute('aria-describedby','hint240')
 const send=el('button','send240','Ask →');send.type='submit'
 const hint=el('p','hint240','Local answers stay on this page. Omit private information. New chat clears the last 10 exchanges.')
 hint.id='hint240'
 label.append(input);form.append(label,send)
 function suggest(items){
  next.replaceChildren()
  for(const s of items)next.append(button(s,()=>{input.value=s;input.focus()}))
 }
 function introMessage(){
  const msg=el('div','welcome240')
  msg.append(el('h3','','What would you like to check?'),el('p','','Choose a question below or type your own. After a market quote, try “What about 100 kg?”'))
  thread.replaceChildren(msg)
  suggest(['Tomato price in Andhra Pradesh','Compare tomato prices','India groundnut production','How is irrigation estimated?','How is freight calculated?'])
 }
 row.append(title,button('New chat',()=>{voice243.reset();engine.clear();input.value='';introMessage();multi242.reset();input.focus()},'clear240'))
 panel.append(row,thread,next,form,hint)
 const status=el('div','status240')
 status.setAttribute('role','status')
 const report={markets:el('div','','Mandi quotes · waiting'),national:el('div','','India series · waiting')}
 status.append(el('h3','','Available evidence'),report.markets,report.national,el('div','','12 guide topics'))
 const notes=el('div','notes240')
 notes.append(el('h3','','How answers work'),el('p','','Local search ranks guide topics by the words in your question. Calculations use your numbers and loaded reports. Quotes are historical. Projections are estimates.'),
 el('p','','Voice input may use your browser’s speech service. Do not dictate private information. Review the text before sending.'))
 side.append(status,notes)
 layout.append(panel,side)
 root.append(cover,layout)
 introMessage()
 const compare241=(()=>{
  const box=el('details','match241'),heading=el('summary','')
  heading.append(el('strong','','Compare mandi prices'),el('span','','Price, freight & take-home value'))
  box.append(heading)
  const body=el('div','body241'),notice=el('p','','Waiting for the regional market report…'),controls=el('div','')
  box.append(body);body.append(notice,controls);cover.after(box)
  const labelFor=(title,node)=>{const l=el('label','',title);l.append(node);return l}
  const select=()=>el('select','')
  const series=select()
  function number(value,max){
   const n=el('input','')
   n.type='number';n.inputMode='decimal';n.min='0';n.max=String(max);n.step='0.01';n.value=String(value)
   n.required=true;n.autocomplete='off';n.oninput=()=>{update();multi242.refresh()};return n
  }
  const weight=number(100,1000000),loss=number(0,100)
  weight.min='0.01'
  const filters=el('div','filters241')
  filters.append(labelFor('Crop · variety · grade · date',series),labelFor('Load (kg)',weight),labelFor('Loss (%)',loss))
  const grid=el('div','grid241'),summary=el('div','total241')
  summary.setAttribute('role','status')
  const sides=['A','B'].map(letter=>{
   const panel=el('div','offer241'),market=select(),cost=number(0,100000000),answer=el('div','answer241')
   market.onchange=()=>{cost.value='';update();multi242.refresh()}
   panel.append(labelFor('Market '+letter,market),labelFor('Freight & fees for '+letter+' (₹ per load)',cost),answer)
   grid.append(panel)
   return {market,cost,answer}
  })
  const reset=button('Reset example',()=>{weight.value='100';loss.value='0';choose();multi242.refresh()})
  const foot=el('div','foot241')
  foot.append(el('p','','AGMARKNET archive · Modal prices per quintal converted to ₹/kg. Both routes use the same loss. Costs start at ₹0. Excludes growing costs. Confirm prices and availability before selling.'),reset)
  controls.append(filters,grid,summary,foot);controls.hidden=true
  const fmt=(x,d=2)=>x.toLocaleString('en-IN',{maximumFractionDigits:d})
  const cash=x=>'₹'+fmt(x)
  const val=n=>/^\d+(?:\.\d{1,2})?$/.test(n.value)&&+n.value>=+n.min&&+n.value<=+n.max?+n.value:NaN
  function options(node,labels,i){
   node.replaceChildren()
   labels.forEach((label,k)=>{const o=el('option','',label);o.value=String(k);node.append(o)})
   node.value=String(i)
  }
  let groups=[]
  function choose(){
   const g=groups[+series.value];if(!g)return
   sides.forEach((s,i)=>{
    options(s.market,g.rows.map(r=>[r.market,r.district,r.state].filter(Boolean).join(' · ')),i)
    s.cost.value='0'
   })
   update()
  }
  series.onchange=()=>{choose();multi242.refresh()}
  function update(){
   const g=groups[+series.value];if(!g)return
   sides.forEach(s=>{s.answer.replaceChildren();s.answer.parentElement?.classList.remove('best241')})
   summary.replaceChildren()
   const kg=val(weight),pct=val(loss),sold=kg*(100-pct)/100
   const rows=sides.map(s=>g.rows[+s.market.value])
   if(rows[0]===rows[1]){summary.append(el('strong','','Select two different markets.'));return}
   if(!Number.isFinite(sold)||sides.some(s=>!Number.isFinite(val(s.cost)))){
    summary.append(el('strong','','Check load (0.01–10,00,000 kg), loss (0–100%) and both costs (₹0–10,00,00,000). Use up to two decimal places.'));return
   }
   const totals=rows.map((r,i)=>{
    const s=sides[i],gross=Math.round(sold*r.price),net=gross-Math.round(val(s.cost)*100)
    s.answer.append(el('small','','After freight & fees'),el('strong','',cash(net/100)),el('p','',cash(r.price/100)+'/kg × '+fmt(sold,6)+' kg = '+cash(gross/100)+' gross'))
    return net
   })
   const gap=Math.abs(totals[0]-totals[1])/100,i=totals[0]>totals[1]?0:1
   if(gap)sides[i].answer.parentElement?.classList.add('best241')
   summary.append(el('strong','',gap?rows[i].market+' leaves '+cash(gap)+' more':'Both routes leave the same amount'),
    el('p','',gap?'Another '+cash(gap)+' in fees on route '+(i?'B':'A')+' would erase its advantage.':'Compare transit time and confirmed buyer availability.'))
   if(Math.max(...totals)<=0)summary.append(el('p','','Neither route has positive proceeds at these inputs.'))
  }
  function capture(data){
   const map=new Map()
   for(const r of Array.isArray(data)?data:[]){
    if(!r||![r.crop,r.variety,r.grade,r.market,r.state].every(s=>typeof s==='string'&&s.trim())||
      !/^\d{4}-\d\d-\d\d$/.test(r.last)||!Number.isFinite(Date.parse(r.last))||new Date(r.last).toISOString().slice(0,10)!==r.last||
      !Number.isFinite(r.price)||r.price<1||r.price>=1e9)continue
    const key=JSON.stringify([r.crop,r.variety,r.grade,r.last])
    if(!map.has(key))map.set(key,new Map())
    const m=map.get(key),id=JSON.stringify([r.state,r.district||'',r.market].map(x=>String(x).trim().toLowerCase()))
    m.set(id,m.has(id)&&m.get(id)?.price!==r.price?null:r)
   }
   groups=Array.from(map.values(),m=>Array.from(m.values()).filter(Boolean)).filter(a=>a.length>1)
    .map(rows=>({rows,last:rows[0].last,crop:rows[0].crop,label:[rows[0].crop,rows[0].variety,rows[0].grade,rows[0].last].join(' · ')}))
    .sort((a,b)=>b.last.localeCompare(a.last)||a.crop.localeCompare(b.crop))
   controls.hidden=!groups.length
   notice.textContent=groups.length?groups.length+' matched sets. Only the same variety, grade and observation date are compared.':'No two distinct markets share a crop, variety, grade and date in this report.'
   options(series,groups.map(g=>g.label),0);choose()
  }
  function open(raw){
   box.open=true
   const query=raw.toLowerCase().replace(/[?.,]/g,'').replace(/\b(compare|markets?|mandis?|prices?|for|in|two)\b/g,' ').replace(/\s+/g,' ').trim()
   const i=groups.findIndex(g=>g.crop.toLowerCase()===query)
   if(query&&i<0){
    controls.hidden=true
    notice.textContent='No exact matched set for this request. Try “Compare tomato prices” or choose all available sets.'
   }else{
    controls.hidden=!groups.length
    notice.textContent=groups.length?'Matched by crop, variety, grade and observation date.':'No matched sets available. Check the regional report.'
    if(i>=0&&series.value!==String(i)){series.value=String(i);choose()}
   }
   heading.focus();box.scrollIntoView({block:'nearest'})
  }
  body.append(button('Show all matched sets',()=>{open('compare markets');multi242.refresh()},'go240'))
  return {capture,open,body,summary,controls,notice}
 })()

 let changeVoice243=()=>{};
 const multi242=(()=>{
  const words=[["Tomato", "టమాటా", "टमाटर", "தக்காளி"], ["Onion", "ఉల్లి", "प्याज", "வெங்காயம்"], ["Potato", "బంగాళాదుంప", "आलू", "உருளைக்கிழங்கு"], ["Lemon", "నిమ్మకాయ", "नींबू", "எலுமிச்சை"], ["Banana", "అరటి", "केला", "வாழை"], ["Groundnut", "వేరుశెనగ", "मूंगफली", "நிலக்கடலை"], ["Maize", "మొక్కజొన్న", "मक्का", "மக்காச்சோளம்"], ["Turmeric", "పసుపు", "हल्दी", "மஞ்சள்"], ["Rice", "బియ్యం", "चावल", "அரிசி"], ["Wheat", "గోధుమ", "गेहूं", "கோதுமை"], ["Mangoes", "మామిడి", "आम", "மாம்பழம்"], ["Pulses", "పప్పులు", "दालें", "பருப்பு"], ["Foxtail millet", "కొర్రలు", "कंगनी", "தினை"], ["Sorghum", "జొన్న", "ज्वार", "சோளம்"], ["Millet", "చిరుధాన్యాలు", "बाजरा", "சிறுதானியம்"], ["Grapes", "ద్రాక్ష", "अंगूर", "திராட்சை"], ["Apples", "ఆపిల్", "सेब", "ஆப்பிள்"], ["Beans", "బీన్స్", "बीन्स", "பீன்ஸ்"], ["Peas", "బఠానీలు", "मटर", "பட்டாணி"], ["Andhra Pradesh", "ఆంధ్రప్రదేశ్", "आंध्र प्रदेश", "ஆந்திரப் பிரதேசம்"], ["Telangana", "తెలంగాణ", "तेलंगाना", "தெலங்கானா"], ["Tamil Nadu", "తమిళనాడు", "तमिलनाडु", "தமிழ்நாடு"], ["Karnataka", "కర్ణాటక", "कर्नाटक", "கர்நாடகா"]],topics=[["Split shipment", "లోడ్ ఎలా విభజించాలి?", "माल कैसे बाँटें?", "சரக்கைப் பிரிப்பது எப்படி?"], ["Divide into 1–500 lots.", "లోడ్‌ను 1–500 సమాన భాగాలుగా విభజించండి. కొనుగోలుదారు పరిమితిలో పూర్తి భాగాలే లెక్కిస్తారు.", "माल को 1–500 समान भागों में बाँटें। खरीदार की सीमा में केवल पूरे भाग गिने जाते हैं।", "சரக்கை 1–500 சம பங்குகளாகப் பிரிக்கவும். வாங்குபவரின் வரம்பில் முழுப் பங்குகள் மட்டுமே கணக்கிடப்படும்."], ["Shipment costs", "సరుకు ఖర్చులు ఎలా లెక్కిస్తారు?", "खेप का खर्च कैसे जुड़ता है?", "சரக்குச் செலவு எப்படி கணக்கிடப்படுகிறது?"], ["Costs", "ఉత్పత్తి ఖర్చు మొత్తం లోడ్‌కు ఒకసారి. మాన్యువల్ రవాణా ఖర్చు ప్రతి కొనుగోలుదారుకు ఒకసారి.", "उत्पादन लागत पूरी खेप पर एक बार और हाथ से दर्ज भाड़ा हर खरीदार पर एक बार लगता है।", "உற்பத்திச் செலவு மொத்த சரக்குக்கும் ஒருமுறை. நீங்கள் பதிவிடும் வாடகை ஒவ்வொரு வாங்குபவருக்கும் ஒருமுறை."], ["Break even", "గిట్టుబాటు ధర ఎంత?", "लागत कैसे निकालें?", "செலவை ஈடுகட்டும் விலை என்ன?"], ["Break even", "నికర ఆదాయం ఉత్పత్తి ఖర్చుకు సమానమయ్యే ధర కోసం లాభ లక్ష్యాన్ని సున్నాగా పెట్టండి.", "खर्च निकालने वाला भाव जानने के लिए लाभ का लक्ष्य शून्य रखें। ढुलाई, शुल्क और खराबा शामिल करें।", "செலவை ஈடுகட்டும் விலை அறிய இலக்கு லாபத்தைப் பூஜ்ஜியமாக வைக்கவும். வாடகை, கட்டணம், சேதம் சேர்க்கவும்."], ["How is freight calculated?", "రవాణా ఖర్చు ఎలా లెక్కిస్తారు?", "भाड़ा कैसे जोड़ें?", "போக்குவரத்துச் செலவு எப்படி கணக்கிடப்படுகிறது?"], ["Freight", "బరువును వాహన సామర్థ్యంతో భాగించి పై పూర్ణ సంఖ్యకు పెంచండి. ప్రతి ట్రిప్పుకు స్థిర ఛార్జీ, దూరం, తిరుగు ప్రయాణ ఖర్చు లెక్కించండి.", "वजन को गाड़ी की क्षमता से भाग देकर ऊपर की पूर्ण संख्या लें। हर चक्कर में तय शुल्क, दूरी और वापसी का खर्च जोड़ें।", "எடையை வாகனக் கொள்ளளவால் வகுத்து அடுத்த முழு எண்ணுக்கு உயர்த்தவும். ஒவ்வொரு பயணத்துக்கும் நிலைக் கட்டணம், தூரம் மற்றும் திரும்பும் செலவைச் சேர்க்கவும்."], ["How is irrigation estimated?", "సాగునీరు ఎంత కావాలి?", "सिंचाई के लिए कितना पानी चाहिए?", "பாசனத்திற்கு எவ்வளவு நீர் தேவை?"], ["Water", "పంట నీటి అవసరం నుంచి ఉపయోగపడే వర్షాన్ని తీసేయండి. మిగిలిన లోటు, ఎకరాలు, నీటి వినియోగ సామర్థ్యం నమోదు చేయండి.", "फसल की जरूरत से उपयोगी वर्षा घटाएँ। बची कमी, एकड़ और सिंचाई दक्षता दर्ज करें।", "பயிரின் நீர்த் தேவையிலிருந்து பயனுள்ள மழையைக் கழிக்கவும். மீதமுள்ள பற்றாக்குறை, ஏக்கர், பாசனத் திறனை உள்ளிடவும்."], ["Seasonal rainfall", "వర్షపాతం ఎలా అంచనా వేస్తారు?", "वर्षा का अनुमान कैसे लगता है?", "மழை மதிப்பீடு எப்படி?"], ["Rain", "ఐదు గత కాలాల మధ్యగత విలువ ప్రణాళికకు మాత్రమే. వచ్చే సీజన్‌లో వర్షానికి హామీ లేదు.", "पिछली पाँच अवधियों की माध्यिका योजना के लिए है। इससे अगले मौसम की बारिश तय नहीं होती।", "கடந்த ஐந்து காலங்களின் இடைநிலை மதிப்பு திட்டமிடலுக்கு மட்டும். அடுத்த பருவ மழைக்கு உத்தரவாதமில்லை."], ["Why is land unused?", "భూమి ఎందుకు మిగిలింది?", "जमीन खाली क्यों है?", "நிலம் ஏன் மீதமுள்ளது?"], ["Land", "నీరు, బడ్జెట్, నేల, సీజన్, కొనుగోలుదారుల పరిమితులు చూడండి. అదనపు సాగుతో లాభం పెరగకపోతే భూమి మిగలవచ్చు.", "पानी, बजट, मिट्टी, मौसम और खरीदार की सीमा देखें। अतिरिक्त खेती से लाभ न बढ़े तो जमीन खाली रह सकती है।", "நீர், நிதி, மண், பருவம், வாங்குபவர் வரம்புகளைப் பாருங்கள். கூடுதல் சாகுபடியால் லாபம் உயராவிட்டால் நிலம் மீதமிருக்கலாம்."], ["Stress test", "దిగుబడి తగ్గితే?", "उपज घटे तो क्या होगा?", "விளைச்சல் குறைந்தால் என்ன ஆகும்?"], ["Stress", "ఎకరాలు మార్చకుండా కొత్త దిగుబడి × ధర × ఎకరాల నుంచి ఖర్చులు తీసేయండి. మొత్తం పంట అమ్ముడవుతుందని ఈ లెక్క భావిస్తుంది.", "नई उपज × भाव × एकड़ में से खर्च घटाएँ। यह गणना मानती है कि पूरी फसल बिकती है।", "புதிய விளைச்சல் × விலை × ஏக்கரில் இருந்து செலவைக் கழிக்கவும். பயிர் முழுவதும் விற்பதாகக் கணக்கு கருதுகிறது."], ["Simulated demand", "డిమాండ్ నిజమేనా?", "क्या मांग असली है?", "தேவை உண்மையானதா?"], ["Demand", "డిమాండ్ ర్యాంకులు నమూనా డేటాపై ఆధారపడతాయి. సాగుకు ముందు కొనుగోలుదారులతో నిర్ధారించుకోండి.", "मांग की रैंकिंग कृत्रिम आँकड़ों पर आधारित है। बुवाई से पहले खरीदारों से पुष्टि करें।", "தேவை தரவரிசை மாதிரித் தரவை அடிப்படையாகக் கொண்டது. விதைக்கும் முன் வாங்குபவரிடம் உறுதி செய்யவும்."], ["Delivery forecast", "డెలివరీ అంచనా ఎందుకు లేదు?", "डिलीवरी का अनुमान क्यों नहीं है?", "விநியோக மதிப்பீடு ஏன் இல்லை?"], ["Orders", "పూర్తయిన వారాల్లో డెలివరీలు తక్కువైతే అంచనా ఉండకపోవచ్చు. రద్దయిన ఆర్డర్లు లెక్కించరు.", "पूरे सप्ताहों में डिलीवरी कम हो तो अनुमान नहीं दिखता। रद्द ऑर्डर शामिल नहीं होते।", "முடிந்த வாரங்களில் விநியோகம் குறைவாக இருந்தால் மதிப்பீடு கிடைக்காது. ரத்தான ஆர்டர்கள் சேராது."], ["Compare mandi prices", "మార్కెట్ ధరలు పోల్చండి", "मंडी भाव की तुलना करें", "சந்தை விலைகளை ஒப்பிடு"], ["Compare", "రకం, గ్రేడ్, తేదీ ఒకటే ఉండాలి. రవాణా ఖర్చును విడిగా చూడండి.", "किस्म, ग्रेड और तारीख मिलाएँ। भाड़ा अलग देखें।", "ரகம், தரம், தேதி ஒன்றாக இருக்க வேண்டும். வாடகையைத் தனியாகப் பாருங்கள்."], ["Export dispatch CSV", "రవాణా వివరాలు ఎలా డౌన్‌లోడ్ చేయాలి?", "खेप की फ़ाइल कैसे निकालें?", "அனுப்பும் பட்டியலைப் பதிவிறக்குவது எப்படி?"], ["Export", "కేటాయింపు పూర్తయ్యాక CSVలో కొనుగోలుదారులు, పరిమాణాలు ఉంటాయి. ఎగుమతితో ఆర్డర్ పెట్టబడదు.", "आवंटन पूरा होने पर CSV में खरीदार और मात्रा मिलती है। इससे ऑर्डर दर्ज नहीं होता।", "ஒதுக்கீட்டுக்குப் பிறகு CSV கோப்பில் வாங்குபவர், அளவு கிடைக்கும். இதனால் ஆர்டர் பதிவாகாது."]],strings=[["Ask about your next harvest.", "మీ పంట గురించి అడగండి", "अपनी फसल के बारे में पूछें", "உங்கள் அறுவடை பற்றிக் கேளுங்கள்"], ["Explore a mandi quote, test a price drop or estimate irrigation water.", "మార్కెట్ ధరలు, ధర తగ్గితే వచ్చే ఆదాయం, సాగునీటి అవసరం తెలుసుకోండి.", "मंडी भाव, दाम गिरने पर आय और सिंचाई के पानी का अनुमान जानें।", "சந்தை விலை, விலை குறைந்தால் வருவாய், பாசன நீர்த் தேவை ஆகியவற்றை அறியுங்கள்."], ["Conversation", "సంభాషణ", "बातचीत", "உரையாடல்"], ["Your question", "మీ ప్రశ్న", "आपका सवाल", "உங்கள் கேள்வி"], ["Ask →", "అడగండి →", "पूछें →", "கேளுங்கள் →"], ["New chat", "కొత్త సంభాషణ", "नई बातचीत", "புதிய உரையாடல்"], ["What would you like to check?", "ఏమి తెలుసుకోవాలి?", "क्या जानना चाहते हैं?", "என்ன தெரிந்துகொள்ள விரும்புகிறீர்கள்?"], ["Welcome", "కింద ప్రశ్నను ఎంచుకోండి లేదా మీ ప్రశ్న రాయండి.", "नीचे से सवाल चुनें या अपना सवाल लिखें।", "கீழே ஒரு கேள்வியைத் தேர்ந்தெடுக்கவும் அல்லது உங்கள் கேள்வியை எழுதவும்."], ["Hint", "ఇక్కడే చివరి 10 ప్రశ్నలు ఉంటాయి. వ్యక్తిగత సమాచారం రాయవద్దు.", "अंतिम 10 सवाल इसी पेज पर रहते हैं। निजी जानकारी न लिखें।", "கடைசி 10 கேள்விகள் இப்பக்கத்தில் மட்டும் இருக்கும். தனிப்பட்ட தகவல் வேண்டாம்."], ["Tomato price in Andhra Pradesh", "ఆంధ్రప్రదేశ్‌లో టమాటా ధర ఎంత?", "आंध्र प्रदेश में टमाटर का भाव क्या है?", "ஆந்திராவில் தக்காளி விலை என்ன?"], ["Compare tomato prices", "టమాటా ధరలు పోల్చండి", "टमाटर के भाव की तुलना करें", "தக்காளி விலைகளை ஒப்பிடு"], ["India groundnut production", "భారతదేశంలో వేరుశెనగ ఉత్పత్తి", "भारत में मूंगफली उत्पादन", "இந்தியாவில் நிலக்கடலை உற்பத்தி"], ["What about 100 kg?", "100 కిలోలకు ఎంత?", "100 किलो का कितना?", "100 கிலோவுக்கு எவ்வளவு?"], ["What if the price falls by 10%?", "ధర 10% తగ్గితే?", "भाव 10% घटे तो?", "விலை 10% குறைந்தால்?"], ["10 acres, 25 mm deficit, 80% efficiency", "10 ఎకరాలు 25 మిమీ 80%", "10 एकड़ 25 मिमी 80%", "10 ஏக்கர் 25 மிமீ 80%"], ["Available evidence", "సమాచార వనరులు", "जानकारी के स्रोत", "தரவு ஆதாரங்கள்"], ["Mandi series", "మార్కెట్ శ్రేణులు", "मंडी शृंखलाएँ", "சந்தைத் தொடர்கள்"], ["India series", "జాతీయ శ్రేణులు", "राष्ट्रीय शृंखलाएँ", "தேசியத் தொடர்கள்"], ["12 guide topics", "12 మార్గదర్శక అంశాలు", "12 मार्गदर्शक विषय", "12 வழிகாட்டித் தலைப்புகள்"], ["How answers work", "సమాధానాల గురించి", "जवाब कैसे मिलते हैं", "பதில்கள் எப்படி கிடைக்கின்றன"], ["About", "స్థానిక శోధన, నిల్వ చేసిన ధరలు, మీ సంఖ్యలతో లెక్కలు. అంచనాలు మారవచ్చు.", "स्थानीय खोज, पुराने भाव और आपके आँकड़ों से गणना। अनुमान बदल सकते हैं।", "உள்ளூர் தேடல், சேமித்த விலைகள் மற்றும் உங்கள் எண்களைக் கொண்டு கணக்கிடுகிறோம். மதிப்பீடுகள் மாறலாம்."], ["Optional", "అదనపు పరిశోధన కోసం ఆంగ్ల విభాగాన్ని తెరవండి.", "अतिरिक्त शोध के लिए अंग्रेज़ी अनुभाग खोलें।", "கூடுதல் ஆய்வுக்கு ஆங்கிலப் பகுதியைத் திறக்கவும்."], ["Ask with sources →", "ఆధారాలతో అడగండి →", "स्रोतों के साथ पूछें →", "ஆதாரங்களுடன் கேளுங்கள் →"], ["My plans & orders →", "నా ప్రణాళికలు, ఆర్డర్లు →", "मेरी योजनाएँ और ऑर्डर →", "என் திட்டங்கள், ஆர்டர்கள் →"], ["Sources & licences →", "మూలాలు, లైసెన్సులు →", "स्रोत और लाइसेंस →", "ஆதாரங்கள், உரிமங்கள் →"], ["Price, freight & take-home value", "ధర, రవాణా, మిగులు", "भाव, भाड़ा और बचत", "விலை, வாடகை, மீதம்"], ["Crop · variety · grade · date", "పంట · రకం · గ్రేడ్ · తేదీ", "फसल · किस्म · ग्रेड · तारीख", "பயிர் · ரகம் · தரம் · தேதி"], ["Load (kg)", "బరువు (kg)", "वजन (kg)", "எடை (kg)"], ["Loss (%)", "నష్టం (%)", "खराबा (%)", "சேதம் (%)"], ["Market", "మార్కెట్", "मंडी", "சந்தை"], ["Cost", "రవాణా, రుసుములు (₹)", "भाड़ा और शुल्क (₹)", "வாடகை, கட்டணம் (₹)"], ["After freight & fees", "ఖర్చుల తర్వాత", "भाड़े और शुल्क के बाद", "கட்டணங்களுக்குப் பின்"], ["Reset example", "మళ్లీ ప్రారంభించండి", "फिर से शुरू करें", "மீட்டமை"], ["Show all matched sets", "అన్ని జతలు చూపండి", "सभी मिलान दिखाएँ", "அனைத்து பொருத்தங்களும்"], ["Both routes leave the same amount", "రెండింటిలో సమాన మిగులు", "दोनों में बराबर रकम", "இரண்டிலும் சமமான மீதம்"], ["Select two different markets.", "వేర్వేరు మార్కెట్లు ఎంచుకోండి.", "अलग-अलग मंडियाँ चुनें।", "வெவ்வேறு சந்தைகளைத் தேர்ந்தெடுக்கவும்."], ["Compare transit time and confirmed buyer availability.", "ప్రయాణ సమయం, కొనుగోలుదారులను చూడండి.", "समय और खरीदार की उपलब्धता देखें।", "பயண நேரம், வாங்குபவர் கிடைப்பதைச் சரிபார்க்கவும்."], ["Neither route has positive proceeds at these inputs.", "రెండింటిలోనూ మిగులు లేదు.", "किसी में भी बचत नहीं है।", "இரண்டிலும் நேர்மறை வருவாய் இல்லை."], ["more", "అదనపు మిగులు", "अधिक रकम", "கூடுதல் தொகை"], ["tie", "ఇంత అదనపు ఖర్చుతో మిగులు సమానం", "इतने अतिरिक्त खर्च पर बराबरी", "இவ்வளவு கூடுதல் செலவில் சமமாகும்"], ["Fees", "AGMARKNET · రెండు మార్గాల్లో నష్టం ఒకటే. మొదట ఖర్చు ₹0. సాగు ఖర్చు కలపలేదు.", "AGMARKNET · दोनों में समान खराबा। प्रारंभिक खर्च ₹0। खेती की लागत अलग है।", "AGMARKNET · இரண்டிலும் ஒரே சேதம். தொடக்கச் செலவு ₹0. சாகுபடிச் செலவு சேர்க்கப்படவில்லை."], ["Available", "రకం, గ్రేడ్, తేదీ సరిపోలాయి.", "किस्म, ग्रेड और तारीख समान हैं।", "ரகம், தரம், தேதி பொருந்துகின்றன."], ["Missing", "సరిపోలే ధరలు లేవు. వేరే పంటను ఎంచుకోండి.", "मिलते भाव नहीं मिले। दूसरी फसल चुनें।", "பொருந்தும் விலைகள் இல்லை. வேறு பயிரைத் தேர்ந்தெடுக்கவும்."], ["Check", "సంఖ్యలు, పరిమితులు తనిఖీ చేయండి.", "संख्या और सीमा जाँचें।", "எண்களையும் வரம்புகளையும் சரிபார்க்கவும்."], ["Quote", "నిల్వ చేసిన ధర ఇది. అమ్మే ముందు ధరను నిర్ధారించుకోండి.", "यह पुराना दर्ज भाव है। बेचने से पहले पुष्टि करें।", "இது சேமித்த விலை. விற்கும் முன் உறுதி செய்யவும்."], ["Gross", "మొత్తం విలువ", "कुल मूल्य", "மொத்த மதிப்பு"], ["Before", "రవాణా, నష్టం, ఇతర ఖర్చులకు ముందు.", "भाड़ा, खराबा और खर्च घटाने से पहले।", "வாடகை, சேதம், செலவுகளுக்கு முன்."], ["First", "ముందుగా పంట, రాష్ట్రం ధర అడగండి.", "पहले फसल और राज्य का भाव पूछें।", "முதலில் பயிர், மாநிலத்துடன் விலை கேளுங்கள்."], ["Help", "కింది ప్రశ్నల్లో ఒకటి ప్రయత్నించండి.", "नीचे दिए गए सवालों में से एक आज़माएँ।", "கீழே உள்ள கேள்விகளில் ஒன்றை முயலுங்கள்."], ["No future", "రేపటి అమ్మకపు ధర చెప్పలేను.", "भविष्य का बिक्री भाव नहीं बता सकता।", "எதிர்கால விற்பனை விலையைக் கணிக்க முடியாது."], ["Water estimate", "సాగునీటి అంచనా", "सिंचाई का अनुमान", "பாசன நீர் மதிப்பீடு"], ["Quality", "పరిమాణం మాత్రమే. నీటి నాణ్యత వేరుగా పరీక్షించండి.", "यह केवल मात्रा है। पानी की गुणवत्ता अलग से जाँचें।", "அளவு மட்டும். நீரின் தரத்தைத் தனியாகச் சோதிக்கவும்."], ["Production", "ఉత్పత్తి", "उत्पादन", "உற்பத்தி"], ["Domestic supply", "దేశీయ సరఫరా", "घरेलू आपूर्ति", "உள்நாட்டு வழங்கல்"], ["Projection", "జాతీయ అంచనా, స్థానిక డిమాండ్ కాదు", "राष्ट्रीय अनुमान, स्थानीय मांग नहीं", "தேசிய மதிப்பீடு, உள்ளூர் தேவை அல்ல"], ["Imputed", "అంచనాతో పూరించిన విలువ", "अनुमान से भरा मान", "மதிப்பிட்டு நிரப்பிய தரவு"], ["Guide", "మార్గదర్శిని", "मार्गदर्शिका", "வழிகாட்டி"], ["Try a guide question", "మార్గదర్శక ప్రశ్న ఎంచుకోండి", "मार्गदर्शिका से सवाल चुनें", "வழிகாட்டிக் கேள்வியைத் தேர்ந்தெடுக்கவும்"], ["Ask a crop and state", "పంట, రాష్ట్రం వివరాలు ఇవ్వండి", "फसल और राज्य बताइए", "பயிர், மாநிலத்தைத் தெரிவிக்கவும்"], ["Unavailable", "నివేదిక అందుబాటులో లేదు", "रिपोर्ट उपलब्ध नहीं है", "அறிக்கை கிடைக்கவில்லை"], ["price", "ధర", "भाव", "விலை"]]
  const langs=['en','te','hi','ta'],labels=['English','తెలుగు','हिन्दी','தமிழ்']
  let lang=0
  const dictionary=new Map([...words,...strings,...topics.filter((_,i)=>!(i%2))].map(row=>[row[0],row]))
  const t=s=>dictionary.get(s)?.[lang]||s
  const defaults=['Tomato price in Andhra Pradesh','Compare tomato prices','India groundnut production','How is irrigation estimated?','How is freight calculated?']
  const menu=el('div','switch242')
  menu.setAttribute('role','group');menu.setAttribute('aria-label','Language / భాష / भाषा / மொழி')
  const buttons=labels.map((name,i)=>{
   const b=button(name,()=>choose(i));b.lang=langs[i];menu.append(b);return b
  })
  cover.children[1].replaceChildren(menu)
  const originals=new WeakMap()
  function translation(s){
   if(!lang)return s
   if(s.startsWith('Choose a question below'))return t('Welcome')
   if(s.startsWith('Local answers stay'))return t('Hint')
   if(s.startsWith('Local search ranks'))return t('About')
   if(s.startsWith('For optional generation'))return t('Optional')
   if(s.startsWith('AGMARKNET archive · Modal'))return t('Fees')
   if(s.startsWith('Check load'))return t('Check')
   if(/^(No two distinct|No exact matched|No matched|Waiting for the regional)/.test(s))return t('Missing')
   if(/matched sets\.|^Matched by crop/.test(s))return t('Available')
   if(/^Market [AB]$/.test(s))return t('Market')+s.slice(-2)
   if(s.startsWith('Freight & fees for '))return t('Cost')+' '+s.split(' ')[4]
   const gap=s.match(/^(.+) leaves (₹[\d,.]+) more$/)
   if(gap)return gap[1]+' · '+t('more')+' '+gap[2]
   const tie=s.match(/^Another (₹[\d,.]+) in fees on route ([AB])/)
   if(tie)return tie[2]+' · '+t('tie')+' '+tie[1]
   if(s.endsWith(' gross'))return t('Gross')+' · '+s.slice(0,-6)
   if(/^(Mandi series|India series) · /.test(s))return t(s.split(' · ')[0])+' · '+s.split(' · ')[1]
   if(/^(Mandi|India) (quotes|series|report)/.test(s))return t(s.startsWith('Mandi')?'Mandi series':'India series')+' · —'
   return t(s)
  }
  function translate(node){
   if(node.className==="voice243"||node===thread||node===menu||node===next||node.tagName==='SELECT'||node.tagName==='OPTION')return
   const text=node.firstChild?.nodeType===3?node.firstChild:node.children.length?null:node
   if(text&&text.textContent){
    const rec=originals.get(text),s=rec?.shown===text.textContent?rec.s:text.textContent
    const shown=translation(s)
    if(text.textContent!==shown)text.textContent=shown
    originals.set(text,{s,shown})
   }
   for(const n of node.children)translate(n)
  }
  function refresh(){
   translate(root)
   const welcome=thread.querySelector('.welcome240')
   if(welcome)translate(welcome)
  }
  function choose(i){
   lang=i
   changeVoice243();rebuild()
   root.lang=langs[i]
   buttons.forEach((b,k)=>b.setAttribute('aria-pressed',String(k===i)))
   input.placeholder=t(defaults[0])
   thread.setAttribute('aria-label',t('Conversation'))
   refresh();suggest(defaults.map(t))
  }
  const strip=s=>s.normalize('NFC').replace(/[\u200c\u200d]/g,'').replace(/[?।!]/g,'').replace(/\s+/g,' ').trim()
  const digits=s=>s.replace(/[०-९౦-౯௦-௯]/g,c=>String(c.charCodeAt(0)-(c<'௦'?0x966:c<'౦'?0xbe6:0xc66)))
  function parse(raw){
   const s=strip(digits(raw))
   const found=[/[a-z]/i,/[ఀ-౿]/,/[ऀ-ॿ]/,/[஀-௿]/].map(r=>r.test(s))
   const native=found.findIndex((v,i)=>i&&v)
   if(native<1){
    const i=topics.findIndex((r,i)=>!(i%2)&&strip(r[0]).toLowerCase()===s.toLowerCase())
    return i>=0&&i!==20?{guide:i/2}:s
   }
   if(native!==lang)choose(native)
   const exact=strings.find(r=>strip(r[lang])===s)
   if(exact&&[...defaults,'What about 100 kg?','What if the price falls by 10%?','10 acres, 25 mm deficit, 80% efficiency'].includes(exact[0]))return exact[0]
   const topic=topics.findIndex((r,i)=>i%2===0&&strip(r[lang])===s)
   if(topic===20)return 'compare markets'
   if(topic>=0)return {guide:topic/2}
   if(/^(?:నీటి అవసరం ఎంత|నీరు ఎంత కావాలి|సాగు నీరు ఎంత కావాలి|पानी कितना चाहिए|सिंचाई की गणना कैसे करें|பாசன நீர் எவ்வளவு தேவை|எவ்வளவு தண்ணீர் வேண்டும்)$/.test(s))return {guide:4}
   if(/^(?:రవాణా ఖర్చు ఎంత|రవాణా ఖర్చు ఎలా లెక్కించాలి|परिवहन लागत कैसे निकालें|भाड़ा कैसे निकालें|போக்குவரத்து செலவு எவ்வளவு)$/.test(s))return {guide:3}
   const amount=s.match(/^(\d{1,6}(?:\.\d{1,2})?)\s*(kg|కిలోలు|కిలోలకు|కిలోలకి|కిలోల|కిలో|కేజీలు|కేజీ|किलोग्राम|किलो|किग्रा|கிலோவிற்கு|கிலோவுக்கு|கிலோ|క్వింటాళ్లు|క్వింటాల్|क्विंटल|குவிண்டால்)(?:\s*(ఎంత|ధర ఎంత|का कितना होगा|का कितना|का भाव|कितना|எவ்வளவு|என்ன விலை))?$/i)
   if(amount)return amount[1]+(/క్వి|क्विं|குவி/.test(amount[2])?' quintal':' kg')
   const drop=s.match(/^(?:(?:ధర|भाव|कीमत|விலை)\s*)?(\d{1,3}(?:\.\d{1,2})?)\s*%\s*(?:తగ్గితే|తగ్గితే ఎంత|తగ్గితే ఎంత వస్తుంది|घटे तो|कम हो जाए तो|कम हो तो|गिरे तो|குறைந்தால்|குறைந்தால் என்ன)$/)
   if(drop)return 'down '+drop[1]+'%'
   const water=s.match(/^(\d+(?:\.\d+)?)\s*(?:ఎకరాలు|ఎకరాలకి|एकड़|ஏக்கர்|acres?),?\s*(\d+(?:\.\d+)?)\s*(?:మిమీ|मिमी|மிமீ|mm),?\s*(\d+(?:\.\d+)?)\s*%$/i)
   if(water)return water[1]+' acres '+water[2]+' mm '+water[3]+'%'
   if(/రేపు|భవిష్య|कल |अगले|நாளை|அடுத்த/.test(s))return 'price tomorrow'
   let line=s.replace(/ఏపీలో|ఏపీ లో/g,'ఆంధ్రప్రదేశ్ లో').replace(/ఏపి|ఏపీ/g,'ఆంధ్రప్రదేశ్').replace(/నిమ్మకాయలు|నిమ్మ/g,'నిమ్మకాయ').replace(/నిమ్మకాయకాయ/g,'నిమ్మకాయ').replace(/కర్ణాటకలో/g,'కర్ణాటక లో').replace(/తెలంగాణలో/g,'తెలంగాణ లో').replace(/प्याज़/g,'प्याज').replace(/मूँगफली/g,'मूंगफली').replace(/तमिल नाडु/g,'तमिलनाडु').replace(/கர்நாடகாவில்/g,'கர்நாடகா').replace(/தெலுங்கானாவில்/g,'தெலங்கானா').replace(/ஆந்திரப் பிரதேசத்தில்|ஆந்திர பிரதேசத்தில்/g,'ஆந்திரப் பிரதேசம்').replace(/టమోటా|టమాటో/g,'టమాటా').replace(/ఉల్లిపాయ/g,'ఉల్లి').replace(/పల్లీలు/g,'వేరుశెనగ').replace(/ఆంధ్ర ప్రదేశ్/g,'ఆంధ్రప్రదేశ్').replace(/आन्ध्र प्रदेश|आंध्रप्रदेश/g,'आंध्र प्रदेश').replace(/மணிலா|வேர்க்கடலை/g,'நிலக்கடலை').replace(/ஆந்திராவில்|ஆந்திரா(?!ப்)/g,'ஆந்திரப் பிரதேசம்').replace(/தமிழ்நாட்டில்|தமிழ்நாட்டின்/g,'தமிழ்நாடு').replace(/தக்காளியின்/g,'தக்காளி').replace(/வெங்காயத்தின்/g,'வெங்காயம்').replace(/வாழைப்பழம்/g,'வாழை')
   for(const w of words)line=line.split(w[lang]).join(' '+w[0]+' ')
   const rules=[
    [/పోల్చండి|పోల్చు|तुलना करें|तुलना|ஒப்பிடுங்கள்|ஒப்பிடு/g,'compare'],
    [/ధరలను|ధరలు|ధర|రేటు|భావం|कीमतें|कीमत|मूल्य|भाव|दाम|रेट|விலைகளை|விலைகள்|விலை/g,'price'],
    [/ఉత్పత్తి|उत्पादन|உற்பத்தி/g,'production'],[/దేశీయ సరఫరా|घरेलू आपूर्ति|உள்நாட்டு வழங்கல்/g,'domestic supply'],
    [/భారతదేశంలో|భారతదేశం|भारत|இந்தியாவில்|இந்தியா/g,'india'],
    [/మార్కెట్|మండి|మండీ|मंडी|சந்தை/g,'market']
   ]
   for(const [re,sub] of rules)line=line.replace(re,' '+sub+' ')
   line=line.split(/\s+/).filter(w=>!['లో','ఎంత','ఉంది','ఈ','రోజు','ఇవాళ','కి','కిలో','ధరను','कितनी','हैं','होगा','बताएं','ஒரு','கிலோ','எவ்வளவாக','உள்ளது','ఏమిటి','చెప్పండి','నేటి','ఈరోజు','ప్రస్తుత','కు','యొక్క','में','का','की','के','क्या','है','कितना','आज','बताओ','बताइए','और','करें','என்ன','எவ்வளவு','இன்று','இன்றைய','ல்','இல்','எனக்கு','சொல்லுங்கள்'].includes(w)).join(' ').trim()
   if(!/^[a-z ]+$/i.test(line)){
    if(/^(సాగునీరు|నీటి అవసరం|सिंचाई|பாசனம்)$/.test(s))return {guide:4}
    if(/^(రవాణా ఖర్చు|भाड़ा|போக்குவரத்துச் செலவு)$/.test(s))return {guide:3}
    return ''
   }
   if(/production|domestic supply/.test(line)&&!line.includes('india'))line='india '+line
   if(line.includes('compare')&&!/market|price/.test(line))line+=' prices'
   return line
  }
  function answer(q){
   const a=typeof q==='object'?(engine.clear(),engine.guideAnswer(q.guide)):engine.ask(q)
   if(!lang)return a
   const out=(title,text,source='',prompts=defaults)=>({title,text,source,next:prompts.map(t),tab:''})
   const ctx=engine.current(),r=ctx?.row
   if(a.source.startsWith('AGMARKNET archive')&&r)return out(t(r.crop)+' · '+a.title.split(' · ').pop(),r.state+' · '+r.market+' · '+r.last+' · ₹'+r.price+'/100 kg. '+t('Quote'),a.source,['What about 100 kg?','What if the price falls by 10%?','Compare tomato prices'])
   if(a.source.startsWith('Scenario ·')&&r)return out(t('Gross')+' · '+a.title.split(' ')[0],a.text.split('. Before')[0].replace(r.crop,t(r.crop))+'. '+t('Before'),a.source,['What about 100 kg?','What if the price falls by 10%?'])
   if(a.title.endsWith(' m³ of irrigation water'))return out(t('Water estimate')+' · '+a.title.split(' ')[0]+' m³',q.match(/\d+(?:\.\d+)?/g).map((n,i)=>n+[' ac × ',' mm × 4.0468564224 ÷ ','%'][i]).join('')+' · '+t('Quality'),'AgriConnect · '+t('Guide'))
   if(a.source.startsWith('FAOSTAT India')){
    const row=engine.series(),last=row.labels.at(-1),format=x=>x.toLocaleString('en-IN',{maximumFractionDigits:2})+' '+row.unit
    let text=last+' · '+format(row.values.at(-1))+(row.flags?.at(-1)==='I'?' ('+t('Imputed')+')':'')
    if(a.text.includes('projection for'))text+=' · '+t('Projection')+' · '+row.future.at(-1)+' · '+format(row.forecast.at(-1))
    return out(a.title.split(' · ')[0]+' · '+t(row.metric),text,a.source)
   }
   if(a.source.startsWith('AgriConnect guide ·')){
    const i=engine.topic(a.source)
    if(i>=0)return out(t(topics[2*i][0]),topics[2*i+1][lang],'AgriConnect · '+t('Guide'),i===4?['10 acres, 25 mm deficit, 80% efficiency']:defaults)
   }
   const key=a.title.includes('unavailable')?'Unavailable':a.title.includes('future')?'No future':a.title.includes('first')?'First':a.title.startsWith('Which')?'Ask a crop and state':a.title.startsWith('Check')?'Check':a.title==='No matching quote'?'Missing':'Help'
   const examples=a.title.startsWith('Which')?a.next.map(p=>{const [c,s]=p.split(' price in ');return [t(s),t(c),t('price')].join(' ')}):defaults
   return out(t(key),key==='Help'?t('Welcome'):t('Help'),'',examples)
  }
  const guideMenu=el('select','guide242')
  guideMenu.onchange=()=>{const i=+guideMenu.value;if(i>=0){input.value=topics[i*2][lang];input.focus()}guideMenu.value='-1'}
  panel.append(guideMenu)
  function rebuild(){
   guideMenu.setAttribute('aria-label',t('Try a guide question'))
   guideMenu.replaceChildren()
   for(let i=-1;i<12;i++){
    const option=el('option','',i<0?t('Try a guide question'):topics[2*i][lang]);option.value=String(i);guideMenu.append(option)
   }
   guideMenu.value='-1'
  }
  choose(Math.max(0,["English","Telugu","Hindi","Tamil"].indexOf(prefs.elements.language.value)))
  return {reset:()=>choose(lang),refresh,parse,answer,language:()=>langs[lang]}
 })()

 const voice243=(()=>{
  const copy={
   compare:['Read comparison','పోలిక వినండి','तुलना सुनें','ஒப்பீட்டைக் கேளுங்கள்'],
   speak:['Speak','మాట్లాడండి','बोलें','பேசவும்'],
   listen:['Read reply','సమాధానం వినండి','जवाब सुनें','பதிலைக் கேளுங்கள்'],
   stop:['Stop','ఆపండి','रोकें','நிறுத்து'],
   auto:['Read new replies aloud','కొత్త సమాధానాలు చదవండి','नए जवाब पढ़कर सुनाएँ','புதிய பதில்களை வாசிக்கவும்'],
   privacy:['Your browser may process speech online. Avoid private details. Review the text before asking.','బ్రౌజర్ ఆన్‌లైన్‌లో స్వరాన్ని ప్రాసెస్ చేయవచ్చు. వ్యక్తిగత వివరాలు చెప్పవద్దు. పంపే ముందు సరిచూడండి.','ब्राउज़र आवाज़ को ऑनलाइन प्रोसेस कर सकता है। निजी जानकारी न बोलें। भेजने से पहले जाँचें।','உலாவி இணையத்தில் குரலைச் செயலாக்கலாம். தனிப்பட்ட விவரங்களைச் சொல்ல வேண்டாம். அனுப்பும் முன் சரிபார்க்கவும்.'],
   denied:['Microphone blocked. Check site permissions or type.','మైక్ అనుమతి లేదు. అనుమతులు చూడండి లేదా టైప్ చేయండి.','माइक की अनुमति जाँचें या टाइप करें।','மைக் அனுமதியைச் சரிபார்க்கவும் அல்லது தட்டச்சு செய்யவும்.'],
   manual:['Voice input unavailable here. Type or use keyboard dictation.','మైక్ అందుబాటులో లేదు. టైప్ చేయండి లేదా కీబోర్డ్ మైక్ వాడండి.','वॉइस इनपुट उपलब्ध नहीं है। टाइप करें या कीबोर्ड माइक इस्तेमाल करें।','குரல் உள்ளீடு இல்லை. தட்டச்சு செய்யவும் அல்லது விசைப்பலகை மைக்கைப் பயன்படுத்தவும்.'],
   ready:['Check the text, then press Ask.','సరిచూసి అడగండి నొక్కండి.','जाँचकर पूछें दबाएँ।','சரிபார்த்து கேளுங்கள் என்பதை அழுத்தவும்.'],
   recording:['Listening… Speak one question.','వింటున్నాను… ఒక ప్రశ్న అడగండి.','सुन रहा हूँ… एक सवाल बोलें।','கேட்கிறேன்… ஒரு கேள்வி கேளுங்கள்.'],
   retry:['No clear speech. Try again or type.','సరిగ్గా వినిపించలేదు. మళ్లీ ప్రయత్నించండి.','साफ़ सुनाई नहीं दिया। फिर कोशिश करें।','தெளிவாகக் கேட்கவில்லை. மீண்டும் முயலவும்.'],
   long:['Question too long. Try a shorter one.','చిన్న ప్రశ్న అడగండి.','छोटा सवाल पूछें।','சிறிய கேள்வி கேட்கவும்.'],
   missing:['No matching voice. Check installed voices or read the text.','సరిపోయే స్వరం లేదు. పరికరంలోని స్వరాలు చూడండి.','इस भाषा की आवाज़ नहीं मिली। डिवाइस की आवाज़ें जाँचें।','இந்த மொழிக்கான குரல் இல்லை. சாதனக் குரல்களைச் சரிபார்க்கவும்.'],
   playing:['Reading reply…','చదువుతున్నాను…','जवाब पढ़ रहा हूँ…','பதில் வாசிக்கப்படுகிறது…'],
   failed:['Playback unavailable. Tap Read reply to retry.','మళ్లీ వినడానికి నొక్కండి.','सुनने के लिए फिर दबाएँ।','மீண்டும் கேட்க அழுத்தவும்.']
  }
  const codes=['en','te','hi','ta']
  const lang=()=>multi242.language()
  const text=k=>copy[k][codes.indexOf(lang())]
  const region=l=>l+'-IN'
  const w=globalThis,Rec=w.SpeechRecognition||w.webkitSpeechRecognition
  const synth=w.speechSynthesis,canRead=!!(synth?.speak&&w.SpeechSynthesisUtterance)
  const canHear=!!(Rec&&w.isSecureContext&&w.location?.protocol!=='file:')
  let active=null,reading=null,last=null,limit,playLimit
  const bar=el('div','voice243'),buttons=el('div','controls243'),state=el('div','state243'),privacy=el('p','privacy243')
  const mic=button('',record,'mic243'),read=button('',()=>play(last),'play243'),stop=button('',()=>cancel(),'stop243')
  const auto=el('input','auto243'),caption=el('span',''),labelAuto=el('label','speak243')
  auto.type='checkbox';auto.checked=false;auto.disabled=!canRead
  auto.onchange=()=>{if(!auto.checked&&reading)cancel()}
  state.setAttribute('role','status');state.setAttribute('aria-live','polite')
  labelAuto.append(auto,caption);buttons.append(mic,read,stop)
  bar.append(buttons,labelAuto,state,privacy);form.before(bar)
  const readComparison=button('',()=>play({lang:lang(),content:compare241.controls.hidden?compare241.notice.textContent:Array.from(compare241.summary.children,n=>n.textContent).join('. ')}),'play243')
  readComparison.disabled=!canRead
  compare241.body.append(readComparison)
  function show(key){
   readComparison.textContent=text('compare')
   bar.lang=lang()
   mic.textContent=text('speak')+' · '+region(lang())
   read.textContent=text('listen');stop.textContent=text('stop')
   caption.textContent=text('auto');privacy.textContent=text('privacy')
   mic.disabled=!canHear||!!active;read.disabled=!canRead||!last||!!active||!!reading
   stop.hidden=!active&&!reading
   state.textContent=key?text(key):!canHear?text('manual'):!canRead?text('missing'):''
   state.hidden=!state.textContent
  }
  function cancel(key){
   const old=active;active=null
   if(old){clearTimeout(limit);try{old.abort()}catch{}}
   if(reading){reading=null;clearTimeout(playLimit);try{synth.cancel()}catch{}}
   show(key)
  }
  function record(){
   if(active||!canHear)return
   cancel()
   const draft=input.value
   try{
    const rec=new Rec();active=rec
    rec.lang=region(lang());rec.continuous=false;rec.maxAlternatives=1;rec.interimResults=false
    rec.onresult=e=>{
     if(active!==rec)return
     const row=e.results[e.resultIndex||0]
     if(!row?.isFinal)return
     const s=String(row[0]?.transcript||'').trim().replace(/\s+/g,' ').replace(/[.।]$/,'')
     if(!s||input.value!==draft)return cancel('retry')
     const value=[draft.trim(),s].filter(Boolean).join(' ')
     if(value.length>input.maxLength)return cancel('long')
     cancel('ready');input.value=value;input.focus({preventScroll:true})
    }
    rec.onerror=e=>{if(active===rec)cancel(['not-allowed','service-not-allowed'].includes(e.error)?'denied':['audio-capture','language-not-supported','network'].includes(e.error)?'manual':'retry')}
    rec.onend=()=>{if(active===rec)cancel('retry')}
    limit=setTimeout(()=>{if(active===rec)cancel('retry')},25000)
    show('recording');rec.start()
   }catch{cancel('manual')}
  }
  function play(item){
   if(!item||!canRead)return
   cancel()
   try{
    const locale=region(item.lang),voices=synth.getVoices()
    const options=voices.filter(v=>v.lang.toLowerCase().split(/[-_]/)[0]===item.lang)
    if(voices.length&&!options.length)return show('missing')
    const units=[['rupees','kilograms','per kilogram','cubic metres'],['రూపాయలు','కిలోలు','కిలోకు','ఘన మీటర్లు'],['रुपये','किलो','प्रति किलो','घन मीटर'],['ரூபாய்','கிலோ','கிலோவுக்கு','கன மீட்டர்']][codes.indexOf(item.lang)]
    const spoken=item.content.replace(/₹([0-9,.]*[0-9])/g,(_,n)=>n.replace(/,/g,'')+' '+units[0]).replace(/\/kg\b/g,' '+units[2]).replace(/\bkg\b/g,units[1]).replace(/m³/g,units[3])
    const speech=new w.SpeechSynthesisUtterance(spoken)
    speech.lang=locale
    const score=v=>Number(v.localService)*2+Number(v.lang.replace('_','-').toLowerCase()===locale.toLowerCase())
    if(options.length)speech.voice=options.sort((a,b)=>score(b)-score(a))[0]
    reading=speech
    const done=k=>{if(reading===speech){reading=null;clearTimeout(playLimit);show(k)}}
    speech.onend=()=>done();speech.onerror=()=>done('failed')
    playLimit=setTimeout(()=>{if(reading===speech)cancel('failed')},90000)
    show('playing');synth.speak(speech)
   }catch{cancel('failed')}
  }
  function reply(content){
   last={content,lang:lang()};show()
   if(auto.checked&&!document.hidden&&!root.hidden)play(last)
  }
  input.addEventListener('input',()=>{if(active)cancel()})
  document.addEventListener('visibilitychange',()=>{if(document.hidden)cancel()},{signal})
  w.addEventListener('pagehide',()=>cancel(),{signal})
  
  show()
  return {cancel,reply,comparison(){last=null;show();if(auto.checked)readComparison.click()},reset(){last=null;auto.checked=false;cancel()}}
 })()

 changeVoice243=()=>voice243.cancel()
 function ask(){
  voice243.cancel()
  const raw=input.value.trim()
  if(!raw){input.focus();return}
  const query242=multi242.parse(raw)
  if(/^compare\s+.*(?:prices?|markets?|mandis?)\b/i.test(query242)){engine.clear();compare241.open(query242);multi242.refresh();voice243.comparison();input.value='';return}
 const result=multi242.answer(query242)
  thread.querySelector('.welcome240')?.remove()
  const turn=el('div','turn240')
  const card=el('div','answer240')
  card.append(el('h3','',result.title),el('p','',result.text))
  if(result.source)card.append(el('div','cite240',result.source))
  if(result.tab&&names[result.tab])card.append(button(names[result.tab]+' →',()=>go(result.tab),'go240'))
  turn.append(el('div','question240',raw),card)
  turn.lang=multi242.language();thread.append(turn);voice243.reply(result.title+". "+result.text)
  while(thread.children.length>10)thread.firstElementChild.remove()
  suggest(result.next.length?result.next:['Tomato price in Andhra Pradesh','Why is land unused?','How is break-even calculated?'])
  input.value='';input.focus({preventScroll:true})
  thread.scrollTop=thread.scrollHeight
 }
 form.onsubmit=e=>{e.preventDefault();ask()}
 return {stop:()=>voice243.reset(),capture(key,rows){
  if(key==='markets')compare241.capture(rows)
  const n=engine.capture(key,rows)
  report[key].textContent=(key==='markets'?'Mandi series':'India series')+' · '+(n||'unavailable');multi242.refresh()
 }}
}

let chat40,pack40,abort40,section40='desk40',pending40=false;
const tabs40=['desk40','ins40','ask40','orders40'];
function mark40(id){
 section40=id;
 for(const key of tabs40)$('#'+key).setAttribute('aria-pressed',String(key===id));
}
function close40(){
 chat40?.stop();mark40('desk40');
 for(const id of ['#pan40','#analytics40','#assistant240'])$(id).hidden=true;
}
function reset40(){
 dock.show(false);
 close40();abort40?.abort();abort40=pack40=chat40=null;pending40=false;
 for(const id of ['#analytics40','#assistant240','#context40','#loading40'])$(id).replaceChildren();
}
function overview40(){
 const focus=items.filter(x=>x.stage<specs[view][7].length-1).sort((a,b)=>a.date.localeCompare(b.date))[0];
 const [title,copy,cta]={
  Farmer:['Harvest desk','Plan a harvest and publish available produce for buyers.','Add harvest'],
  Consumer:['Shopping desk','Build a grocery list and compare prices before you buy.','Add produce'],
  Business:['Procurement desk','Plan purchases and compare landed costs across markets.','Add requirement']
 }[view];
 const t=el('div','');t.append(el('small',title.toUpperCase()),el('h3',focus?focus.item+' · '+focus.kg+' kg':copy),el('p',focus?'Next planned date '+focus.date+' · '+money(focus.cost/100):'Your personal plan is visible only to this account.'));
 const actions=el('div','','quick40');
 actions.append(button(cta,()=>openItem()),button(view==='Farmer'?'Manage listings':'Browse produce',()=>{close40();if(box.hidden)trade('market');else box.scrollIntoView();},'link'));
 $('#context40').replaceChildren(t,actions);
}
function reveal40(){
 $('#analytics40').hidden=section40!=='ins40';
 $('#assistant240').hidden=section40!=='ask40'&&!$('#dock409').open;
}
async function show40(id){
 dock.close();
 close40();mark40(id);$('#pan40').hidden=false;
 $('#nav40').scrollIntoView({block:'start'});
 await load409();
}
async function load409(){
 if(pack40){if(redraw42&&section40==='ins40'){analytics40(pack40);redraw42=false;$('#loading40').textContent='Updated archive · '+pack40.imported+' UTC'}reveal40();return}
 if(pending40){await waiting409;return}
 let finish;waiting409=new Promise(r=>finish=r);
 pending40=true;
 const control=abort40=new AbortController();
 $('#retry40').hidden=true;$('#loading40').textContent='Reading the market archive…';
 try{
  const res=await fetch('/join/api',{method:'POST',headers:{'Content-Type':'application/x-www-form-urlencoded','X-Join':'1'},body:new URLSearchParams({action:'insights408',csrf}),signal:control.signal,redirect:'error'});
  if([401,403].includes(res.status)){mode(true);msg.textContent='Session ended. Sign in again.';return}
  if(!res.ok)throw Error();
  const data=await res.json();
  if(control.signal.aborted)return;
  analytics40(data);
  chat40=newChat40(control.signal);
  chat40.capture('markets',data.markets);chat40.capture('national',data.national);
  pack40=data;signals42();
  $('#loading40').textContent='Archived evidence · '+data.markets.length+' market series · Report imported '+data.imported+' UTC. Check prices locally before trading.';
  reveal40();
 }catch(e){
  if(control.signal.aborted)return;
  control.abort();$('#assistant240').replaceChildren();$('#analytics40').replaceChildren();
  $('#loading40').textContent='Unable to open the report. Check your connection or sign in again.';
  $('#retry40').hidden=false;
 }finally{finish();if(control===abort40)pending40=false}
}
$('#retry40').onclick=()=>show40(section40);
$('#ins40').onclick=()=>route41('intel');
$('#ask40').onclick=()=>route41('ask');
$('#desk40').onclick=()=>route41('home');
$('#orders40').onclick=()=>route41('orders');
function trend40(r){
 const pts=r.weeks.filter(w=>w[1]>0&&w[2]>=2&&w[0]<r.last).slice(-12);
 const last=pts.at(-1);
 if(pts.length<6||Date.parse(r.last)-Date.parse(last[0])>14*86400000||pts.some((w,i)=>i&&Date.parse(w[0])-Date.parse(pts[i-1][0])!==604800000))return {pts};
 const average=i=>pts.slice(i-4,i).reduce((a,w)=>a+w[1],0)/4;
 const errors=pts.slice(4).map((w,i)=>Math.abs(w[1]-average(i+4)));
 return {pts,forecast:average(pts.length)/100,mae:errors.reduce((s,v)=>s+v,0)/errors.length/100};
}
function shortlist40(rows,root){
 const inputs=[];
 root.innerHTML=`<small>CROP SELECTION</small><h3>Which crop fits one acre?</h3>
 <p>Compare up to four options for the same season. Enter expected yield, full cost and irrigation need per acre. Use your own estimates for local conditions. Prices are editable historical starting points.</p>
 <div class="pair"><label>Budget (₹)<input type="number" min="0" max="100000000" id="budget40"></label><label>Available water (m³)<input type="number" min="0" max="10000000" id="water40"></label></div>
 <button id="candidate40">Add selected market crop</button>
 <div id="alternatives40"></div><div id="winner40" role="status"></div>`;
 const out=$('#winner40'),add=$('#candidate40');
 function score(){
  out.replaceChildren();
  const budget=$('#budget40'),water=$('#water40');
  if(!inputs.length)return;
  if([budget,water,...inputs.flatMap(t=>t.fields)].some(f=>!f.value||!f.checkValidity())){
   out.textContent='Complete all values to see the comparison. Enter zero for rain-fed irrigation.';return;
  }
  const ranked=inputs.map(({label,fields})=>{
    const [kg,price,cost,need]=fields.map(x=>x.valueAsNumber);
    return {label,normal:kg*price-cost,stress:kg*price*.8-cost,reason:[cost>budget.valueAsNumber?'over budget':'',need>water.valueAsNumber?'insufficient water':''].filter(Boolean).join(', ')};
  }).sort((a,b)=>b.stress-a.stress);
  const feasible=ranked.filter(x=>!x.reason&&x.stress>0);
  const best=feasible.filter(x=>x.stress===feasible[0]?.stress);
  const headline=inputs.length<2?'Add a second crop to compare.':!best.length?'No option stays profitable within limits after a 20% price fall.':(best.length>1?'Tied after price fall · ':'Highest return after price fall · ')+best.map(x=>x.label).join(', ');
  out.append(el('h4',headline));
  for(const r of ranked)out.append(el('p',r.label+' · expected net '+money(r.normal)+' · after price fall '+money(r.stress)+(r.reason?' · '+r.reason:'')));
  out.append(el('small','Financial scenario only. Check soil, water quality, planting window and buyer demand locally.'));
 }
 root.oninput=score;
 add.onclick=()=>{
  if(inputs.length>=4)return;
  const r=rows(),label=[r.crop,r.market,r.variety,r.grade,r.last].join(' · ');
  const c=el('div','','candidate40');c.append(el('h4',label));
  const fields=[],g=el('div','','pair');
  for(const [i,name] of ['Yield (kg)','Price (₹/kg)','Cost (₹)','Irrigation (m³)'].entries()){
   const l=el('label',name),n=el('input','');n.type='number';n.min=i<2?'0.01':'0';n.max='100000000';n.step='.01';if(i===1)n.value=(r.price/100).toFixed(2);fields.push(n);l.append(n);g.append(l);
  }
  const rec={label,fields};inputs.push(rec);
  c.append(g,button('Remove option',()=>{inputs.splice(inputs.indexOf(rec),1);c.remove();add.hidden=false;score()},'link'));
  $('#alternatives40').append(c);add.hidden=inputs.length===4;fields[0].focus();score();
 };
}

function analytics40(data){
 const root=$('#analytics40'),rows=data.markets;
 root.innerHTML=`
 <div class="sheet40"><small>MARKET EXPLORER</small><h3>What did produce sell for?</h3>
 <div class="pair"><label>Crop<select id="crop40"></select></label><label>State<select id="state40"></select></label></div>
 <label>District, mandi, variety &amp; grade<select id="row40"></select></label>
 <div id="quote40" aria-live="polite"></div><div id="bars40"></div><p id="model40"></p>
 <details><summary>Weekly history and method</summary><p>Each bar is a weekly price with at least two observations. For 6–12 consecutive eligible weeks, the next week estimate averages the last four. Error is the mean absolute difference in rolling one-week tests. Gaps or sparse reports suppress the estimate.</p><div id="table40"></div></details></div>
 <div class="sheet40"><small>SCENARIO LAB</small><h3 id="scenario40"></h3>
 <label>Start from your plan<select id="from40"></select></label>
 <div class="pair"><label>Quantity (kg)<input id="kg40" type="number" min="0.001" max="999999" step=".001" value="100"></label>
 <label>Price (₹/kg)<input id="price40" type="number" min=".01" max="999999" step=".01"></label></div>
 <div class="pair"><label id="expense40">Costs or budget (₹)<input id="cost40" type="number" min="0" max="999999999" step=".01" value="0"></label>
 <label>Loss (%)<input id="loss40" type="number" min="0" max="99" step=".01" value="0"></label></div>
 <div id="margin40" aria-live="polite"></div><button id="use40" class="link">Use selected market price</button>
 <p>Planning only. The selected quote is historical. Edit assumptions before using a result.</p></div>
 <div class="sheet40"><small>PLAN PRIORITIES</small><h3 id="ranktitle40"></h3><p id="ranknote40"></p><div id="rank40"></div></div>
 <div class="sheet40"><small>NATIONAL OUTLOOK</small><h3>India crop series</h3><label>Commodity and measure<select id="nat40"></select></label><p id="out40"></p><details><summary>Annual observations and projections</summary><div id="annual40"></div></details></div>
 <details class="sheet40" id="credits40"><summary>Sources and limitations</summary><p>India series adapted from FAO, <a href="https://www.fao.org/faostat/en/#data/FBS">FAOSTAT Food Balances</a> (2010–), downloaded 20 December 2026. <a href="https://creativecommons.org/licenses/by/4.0/">CC BY 4.0</a>. English labels and model projections by AgriConnect AI. No FAO endorsement is implied.</p><p>Market data adapted from <a href="https://www.data.gov.in/resource/variety-wise-daily-market-prices-data-commodity">AGMARKNET</a>, Ministry of Agriculture and Farmers Welfare, Government of India, under the <a href="https://www.data.gov.in/Godl">Government Open Data License – India</a>. Historical archive compiled by <a href="https://doi.org/10.34740/kaggle/dsv/15888319">Manas Khandelwal</a> and reprocessed by <a href="https://huggingface.co/datasets/DHIVAKARNAIDUSUNKARI/mandi-india-daily-prices-2001-2026">DHIVAKARNAIDUSUNKARI</a>. No government endorsement is implied.</p></details>`;
 const farmer=view==='Farmer',consumer=view==='Consumer';
 $('#scenario40').textContent=farmer?'Harvest profitability':consumer?'Grocery budget':'Landed procurement cost';
 $('#expense40').firstChild.nodeValue=farmer?'All costs (₹)':consumer?'Budget (₹)':'Freight & fees (₹)';
 const options=(node,arr)=>node.replaceChildren(...arr.map((x,i)=>new Option(x,String(i))));
 const unique=a=>Array.from(new Set(a)).sort();
 const crops=unique(rows.map(r=>r.crop));options($('#crop40'),crops);
 let selected,states,subset;
 const cards=(id,values)=>$(id).replaceChildren(...values.map(([k,v])=>{const n=el('div','','fact40');n.append(el('small',k),el('b',v));return n}));
 function compute(){
  const inputs=['#kg40','#price40','#cost40','#loss40'].map(x=>$(x));
  if(inputs.some(n=>!n.value||!n.checkValidity())){$('#margin40').textContent='Check quantity, price, costs and loss percentage.';return}
  const [kg,price,cost,loss]=inputs.map(n=>n.valueAsNumber);
  const usable=kg*(1-loss/100),gross=price*(farmer?usable:kg);
  cards('#margin40',farmer?[['Net return',money(gross-cost)],['Break-even / kg',money(cost/usable)],['If price falls 10%',money(.9*gross-cost)]]:[['Total',money(gross+(consumer?0:cost))],['Per usable kg',money((gross+(consumer?0:cost))/usable)],[consumer?'Budget left':'If price rises 10%',money(consumer?cost-gross:gross*1.1+cost)]]);
 }
 function use(){ $('#price40').value=(selected.price/100).toFixed(2);compute() }
 function draw(){
  selected=subset[+$('#row40').value];const r=selected;
  const {pts,forecast,mae}=trend40(r);
  cards('#quote40',[[r.last+' · modal/kg',money(r.price/100)],['Low / kg',r.low?money(r.low/100):'—'],['High / kg',r.high?money(r.high/100):'—']]);
  const max=Math.max(1,...pts.map(w=>w[1]));
  $('#bars40').replaceChildren(...pts.map(([d,v])=>{const n=el('div','','bar40');n.title=d+' · '+money(v/100);const bar=el('i','');bar.style.height=100*v/max+'%';n.append(bar);return n}));
  $('#table40').replaceChildren(...pts.map(([d,v,k])=>el('p',d+' · '+money(v/100)+'/kg · '+k+' quotes')));
  $('#model40').textContent=forecast?'Week after '+pts.at(-1)[0]+' · '+money(forecast)+'/kg estimate · historical mean error '+money(mae)+'/kg':'No weekly forecast. The archive does not have enough consecutive observations near this quote.';
  use();
 }
 function state(){
  subset=rows.filter(r=>r.crop===crops[+$('#crop40').value]&&r.state===states[+$('#state40').value]).sort((a,b)=>b.last.localeCompare(a.last));
  options($('#row40'),subset.map(r=>[r.district,r.market,r.variety,r.grade,r.last].join(' · ')));draw();
 }
 function crop(){
  states=unique(rows.filter(r=>r.crop===crops[+$('#crop40').value]).map(r=>r.state));
  options($('#state40'),states);state()
 }
 $('#crop40').onchange=crop;$('#state40').onchange=state;$('#row40').onchange=draw;$('#use40').onclick=use;
 for(const n of root.querySelectorAll('input'))n.oninput=compute;
 const open=items.filter(i=>i.stage<specs[view][7].length-1);
 options($('#from40'),['Custom scenario',...open.map(i=>i.item+' · '+i.date)]);
 $('#from40').onchange=()=>{
  const i=open[+$('#from40').value-1];if(!i){$('#kg40').value=100;use();return}
  const target=crops.findIndex(c=>c.toLowerCase()===i.item.toLowerCase());
  if(target>=0){$('#crop40').value=target;crop()}
  $('#kg40').value=i.kg;$('#price40').value=i.rate;compute();
 };
 $('#ranktitle40').textContent=farmer?'Crops to check before selling':consumer?'Lower price options':'Sourcing shortlist';
 $('#ranknote40').textContent='Matches open plans by crop name. For each crop, compare the latest available date only. Variety, grade and transport can change the best choice. These are price signals only.';
 for(const i of open){
  const matches=rows.filter(r=>r.crop.toLowerCase()===i.item.toLowerCase()).sort((a,b)=>b.last.localeCompare(a.last));
  const best=matches.filter(r=>r.last===matches[0].last).sort((a,b)=>farmer?b.price-a.price:a.price-b.price)[0];
  const label=i.item+' · '+i.kg+' kg';
  if(!best){$('#rank40').append(el('p',label+' · No exact crop match'));continue}
  const delta=(best.price/100-i.rate)*i.kg*(farmer?1:-1);
  $('#rank40').append(el('p',label+' · '+best.market+', '+best.state+' · '+best.variety+' / '+best.grade+' · '+best.last+' · '+money(best.price/100)+'/kg · '+money(delta)+' potential '+(farmer?'gain':'saving')+' vs plan, before costs'));
 }
 if(!open.length)$('#rank40').textContent='Add an open plan to see market matches.';
 options($('#nat40'),data.national.map(r=>r.crop+' · '+r.metric));
 $('#nat40').onchange=()=>{
  const r=data.national[+$('#nat40').value],lines=[];
  for(const [labels,values,kind] of [[r.labels,r.values,'Historical'],[r.future,r.forecast,'Projection']]){
   labels.forEach((y,i)=>lines.push(el('p',kind+' · '+y+' · '+(values[i]?.toLocaleString('en-IN')??'—')+' '+r.unit+(kind==='Historical'&&r.flags?.[i]==='I'?' (imputed)':''))));
  }
  $('#annual40').replaceChildren(...lines);
  $('#out40').textContent=r.source+' · '+r.labels.at(-1)+' → '+r.future.at(-1)+' · '+(r.model||'stored model')+' · '+(r.forecast.at(-1)?.toLocaleString('en-IN')??'—')+' '+r.unit+' projected';
 };
 $('#nat40').onchange();crop();
 if(farmer){
  const panel=el('div','','sheet40');panel.id='shortlist40';
  root.insertBefore(panel,$('#credits40'));shortlist40(()=>selected,panel)
 }
}
function dock409(cfg){
 const one=s=>document.querySelector(s),root=one('#assistant240');
 const make=(tag,text,id)=>{const n=document.createElement(tag);n.textContent=text;if(id)n.id=id;if(tag==='button')n.type='button';return n};
 const pin=document.createComment('assistant home');root.before(pin);
 const fab=make('button','Ask AI','ask409'),panel=make('dialog','','dock409');
 fab.setAttribute('aria-haspopup','dialog');fab.setAttribute('aria-controls','dock409');
 fab.setAttribute('aria-label','Ask AgriConnect AI');
 panel.setAttribute('aria-labelledby','title409');
 const bar=make('div','','bar409'),title=make('strong','AgriConnect AI','title409'),expand=make('button','Full view'),exit=make('button','×');
 exit.setAttribute('aria-label','Close assistant');bar.append(title,expand,exit);
 const area=make('div','','area409'),context=make('div','','context409'),status=make('p','','status409');
 status.setAttribute('role','status');area.append(context,status);
 panel.append(bar,area);document.body.append(fab,panel);
 let prior,turn=0,last='',where='',lastNode;
 const clean=x=>String(x||'').trim().slice(0,55);
 document.addEventListener('click',e=>{
  if(panel.contains(e.target)||e.target===fab)return;
  const row=e.target.closest('#list .row,#lots .row,#orders .row,#cart .row,.entry,[data-crop],#exchange341 article,#exchange341 .card');
  if(row){last=clean(row.dataset.crop||row.querySelector('h4,h3,[data-name],strong,b')?.textContent).split(' · ')[0];lastNode=row}
  else if(e.target.closest('nav,[data-tab],#nav40'))last='';
 },true);
 function paint(){
  const [who,page,selected]=cfg.context();
  if(!lastNode?.isConnected)last='';
  where=clean(selected||last);
  const q=where?where+' price':who==='Business'?'How is freight calculated?':who==='Consumer'?'Compare tomato prices':'How is irrigation estimated?';
  const prompt=make('button',q+' ↗');
  prompt.onclick=()=>{const input=root.querySelector('.form240 input');if(input){input.value=q;input.focus();input.scrollIntoView({block:'center'})}};
  context.replaceChildren(make('span',[who,page].filter(Boolean).join(' · ')),prompt);
 }
 function close(){
  if(!panel.open)return;
  turn++;cfg.stop();pin.after(root);root.hidden=prior;panel.close();fab.setAttribute('aria-expanded','false');
 }
 async function open(){
  if(panel.open||fab.hidden)return;
  prior=root.hidden;area.append(root);root.hidden=false;
  panel.showModal();fab.setAttribute('aria-expanded','true');exit.focus();area.scrollTop=0;
  const now=++turn;paint();status.textContent='Opening assistant…';
  try{
   await cfg.prepare();
   if(turn!==now)return;
   if(!root.querySelector('.form240'))throw Error();
   root.hidden=false;status.textContent='';paint();
   const t=root.querySelector('.thread240');t.scrollTop=t.scrollHeight;
   if(t.querySelector('.turn240'))t.scrollIntoView({block:'nearest'});
  }catch{
   if(turn!==now)return;
   status.textContent='Market reports unavailable. Close and retry, or sign in again.';
  }
 }
 fab.onclick=open;exit.onclick=close;expand.onclick=()=>{close();cfg.expand()};
 panel.oncancel=e=>{e.preventDefault();close()};
 panel.addEventListener('click',e=>{if(e.target.closest(".go240")&&!e.target.closest(".match241"))close()},true);
 panel.onclick=e=>{if(e.target===panel&&e.clientX<panel.getBoundingClientRect().left)close()};
 window.addEventListener('pagehide',close);
 return {close,show(ok){if(!ok){close();last=''}fab.hidden=!ok}};
}

let waiting409;
const dock=dock409({
 context:()=>[view,section40==='desk40'?'Dashboard':$('#'+section40).textContent,section40==='ins40'?$('#crop40')?.selectedOptions[0]?.textContent:''],
 prepare:load409,stop:()=>chat40?.stop(),expand:()=>{if(card.hidden)screen(card);show40('ask40')}
});
dock.show(false);
function paint41(box,crop){
  const ns='http://www.w3.org/2000/svg'
  const svg=document.createElementNS(ns,'svg')
  svg.setAttribute('viewBox','0 0 156 94')
  box.append(svg)
  function shape(tag,attrs,fill){
   const e=document.createElementNS(ns,tag)
   for(const [k,v] of Object.entries(attrs))e.setAttribute(k,v)
   e.setAttribute('fill',fill);svg.append(e)
  }
  const oval=(cx,cy,rx,ry,c,a=0)=>shape('ellipse',{cx,cy,rx,ry,transform:'rotate('+a+' '+cx+' '+cy+')'},c)
  const path=(d,c)=>shape('path',{d},c)
  const leaf=(x,y,a)=>oval(x,y,15,5,'#276446',a)
  oval(79,80,48,5,'#283b2520')
  if(/tomato/.test(crop)){
   box.style.background='#fae9d9'
   for(const [x,y,r,c] of [[96,47,28,'#cb422d'],[60,55,29,'#ed573a']]){
    oval(x,y,r,r*.88,c);oval(x-13,y-8,7,3,'#ff9772',-40)
    for(const a of [-30,30,90])leaf(x,y-21,a)
   }
  }else if(/mango/.test(crop)){
   box.style.background='#fbefcd'
   oval(93,49,23,35,'#eba52c',-31);oval(62,52,24,34,'#ffc842',35)
   oval(50,48,4,12,'#ffe599',35);leaf(89,17,22);leaf(62,14,-8)
  }else if(/grapes/.test(crop)){
   box.style.background='#eee6f3'
   for(let i=0;i<4;i++)for(let j=0;j<4-i;j++){
    const x=48+i*10+j*20,y=29+i*15
    oval(x,y,12,12,(i+j)%2?'#593968':'#73497a');oval(x-4,y-4,3,2,'#b590bb')
   }
   leaf(69,13,12);leaf(91,11,-27)
  }else if(/okra|chill/.test(crop)){
   const red=/chill/.test(crop)
   for(let i=0;i<3;i++){
    shape('path',{d:'M85 19Q113 35 42 79Q68 50 68 25Q73 16 85 19',transform:'translate('+(i*23-20)+' 0)'},red?['#ba3825','#e64a31','#b62d25'][i]:['#65913b','#86ac3a','#477539'][i])
    leaf(58+23*i,18,-48)
   }
  }else{
   const c=/gram/.test(crop)?'#69913f':/rice/.test(crop)?'#fffcdf':/Groundnut/.test(crop)?'#c98240':'#dfb45a'
   for(let i=0;i<4;i++)for(let j=0;j<4+i;j++)oval(79+(j-(3+i)/2)*11,33+i*9,7,5,c,j*43)
   path('M30 53H126Q117 85 78 85Q42 85 30 53','#ad5635')
   path('M34 61H122L119 66H37Z','#f7cd83');leaf(65,20,25);leaf(89,17,-34)
  }
 }

let category41='All';
const drawer41=$('#drawer41'),rail41=$('#rail41');
function drawerClose41(){if(drawer41.open)drawer41.close();$('#holder41').append(rail41)}
drawer41.addEventListener('close',()=>$('#holder41').append(rail41));
$('#menu41').onclick=()=>{drawer41.append(rail41);drawer41.showModal()};
$('#shut41').onclick=drawerClose41;
$('#sign41').onclick=()=>$('#out').click();
const mobile41=matchMedia('(max-width:960px)');
mobile41.addEventListener('change',drawerClose41);
$('#nav40').append($('#openMarket'));
$('#openMarket').textContent='Marketplace';
$('#orders40').textContent='Orders';
$('#ins40').textContent='Mandi prices';
$('#ask40').textContent='Ask AI';
$('#sort41').onchange=renderMarket;
function jump41(selector){
 const n=$(selector);if(!n||n.hidden)return;
 n.tabIndex=-1;n.focus({preventScroll:true});n.scrollIntoView({block:'start'});
}
function mark42(key){
 for(const n of rail41.querySelectorAll('button'))n.removeAttribute('aria-current');
 rail41.querySelector('[data-route="'+key+'"]')?.setAttribute('aria-current','page');
 $('#openMarket').setAttribute('aria-pressed',String(key==='market'));
 if(key==='market')for(const tab of tabs40)$('#'+tab).setAttribute('aria-pressed','false');
}
async function route41(key){
 drawerClose41();
 if(card.hidden)return;
 mark42(key);
 if(key==='add'){openItem();return}
 if(key==='prefs'){$('#edit').click();return}
 if(['intel','ask','returns','year'].includes(key)){
  await show40(key==='ask'?'ask40':'ins40');
  if(key==='returns')jump41('#from40');
  if(key==='year')jump41('#nat40');
  return
 }
 close40();mark42(key);
 if(key==='home'){window.scrollTo(0,0);return}
 if(key==='records'){jump41('#records41');return}
 if(box.hidden||key==='market')await trade('market');
 if(box.hidden){msg.focus();return}
 if(key==='activity')$('#newsTitle').parentElement.open=true;
 if(key==='profile')$('#personal').open=true;
 if(key==='orders')mark40('orders40');
 jump41(({orders:'#order41',market:'#shelf41',cart:'#cart',payments:'#paymentPanel',activity:'#newsTitle',profile:'#personal'})[key]);
}
for(const b of card.querySelectorAll('[data-route]'))b.onclick=()=>{
 route41(b.dataset.route)
};
function food41(s){
 return /tomato|okra|chilli|onion|carrot|potato|bean|brinjal/i.test(s)?'Vegetables':/grape|mango|apple|banana|orange|lemon/i.test(s)?'Fruit':/rice|wheat|maize|millet/i.test(s)?'Grains':/groundnut|gram|pulse|dal/i.test(s)?'Pulses & nuts':'Other'
}
function groups41(){
 const rows=group('lot'),names=['All',...new Set(rows.map(r=>food41(r[3])))];
 if(!names.includes(category41))category41='All';
 $('#group41').replaceChildren(...names.map(n=>{
  const b=button(n+' · '+rows.filter(r=>n==='All'||food41(r[3])===n).length,()=>{category41=n;renderMarket();$('#group41 [aria-pressed=true]').focus()});
  b.setAttribute('aria-pressed',String(n===category41));return b;
 }))
}
function end41(){
 current42='';redraw42=false;$('#openMarket').setAttribute('aria-pressed','false');$('#picks42').replaceChildren();$('#status42').textContent='Compare open plans with the latest matching mandi quotes.';
 drawerClose41();category41='All';delete card.dataset.role;
 $('#sort41').value='';
 for(const q of ['#week41','#next41','#badge41','#group41','#role41'])$(q).replaceChildren();
 for(const b of rail41.querySelectorAll('button'))b.removeAttribute('aria-current');
}
function layout41(){
 signals42();
 card.dataset.role=view;
 const farmer=view==='Farmer',business=view==='Business';
 const [title,cta,side,tip]=farmer?['Farm overview','+ New harvest','Harvest planner','Publish a saved harvest from Records to make it available to buyers.']:business?['Procurement','+ New request','Purchase plan','Track a private requirement here. Use Marketplace to order from suppliers.']:['My marketplace','+ Shopping item','Shopping list','Add produce to your list for later. Your cart is separate.'];
 $('#role41').textContent=view;
 card.querySelector('h2').textContent=title;
 $('#new41').textContent=cta;$('#sideTitle41').textContent=side;$('#plan41').textContent=cta;
 $('#sideLabel41').textContent=farmer?'FARMER · MEMBER':business?'BUSINESS SOURCING':'CONSUMER · MEMBER';
 $('#tip41').textContent=tip;
 const open=items.filter(x=>x.stage<specs[view][7].length-1).sort((a,b)=>a.date.localeCompare(b.date));
 const f=open[0];$('#next41').textContent=f?f.item+' · '+f.kg+' kg · '+f.date:'No open plans yet.';
 if(!rail41.querySelector('[aria-current]'))rail41.querySelector('button').setAttribute('aria-current','page');
 for(const c of card.querySelectorAll('[data-route=cart]'))c.hidden=farmer;
 const week=$('#week41');week.hidden=!business;week.replaceChildren();
 if(business){
  const start=new Date(Date.now()+19800000);
  const dates=Array.from({length:7},(_,i)=>new Date(Date.UTC(start.getUTCFullYear(),start.getUTCMonth(),start.getUTCDate()+i)));
  const sum=dates.map(d=>open.filter(x=>x.date===d.toISOString().slice(0,10)).reduce((n,x)=>n+Number(x.kg),0));
  const chart=el('div','','chart41');
  dates.forEach((d,i)=>{
   const col=el('div',''),bar=el('i','');
   bar.style.height=(sum[i]/Math.max(...sum,1)*59+2)+'px';
   col.append(el('b',+sum[i].toFixed(3)),bar,el('small',i?d.toLocaleDateString('en-IN',{day:'numeric',month:'short',timeZone:'UTC'}):'Today'));chart.append(col)
  });
  week.append(el('h3','Request deadlines'),el('small','Next 7 days · kg planned · IST'),chart)
 }
}

// Local walk-forward model selection. Weekly wholesale reference only.
function estimate42(rows){
 const xs=rows.map(r=>+r[1]);
 if(xs.length<7)return null;
 const models=[['last week',a=>a.at(-1)],['three-week median',a=>a.slice(-3).sort((a,b)=>a-b)[1]],
 ['weighted average',a=>.5*a.at(-1)+.3*a.at(-2)+.2*a.at(-3)]];
 return models.map(([name,predict])=>{
  let error=0;
  for(let i=3;i<xs.length;i++)error+=Math.abs(predict(xs.slice(0,i))-xs[i]);
  return {name,rate:predict(xs)/100,error:error/(xs.length-3)/100};
 }).sort((a,b)=>a.error-b.error)[0];
}
let current42='',polling42=false;
function signals42(){
 const list=$('#picks42');list.replaceChildren();
 if(!view||!pack40)return;
 const last=pack40.markets.map(m=>m.last).sort().at(-1);
 $('#status42').textContent='Latest quote in archive · '+last+' · Wholesale prices per kg';
 const plans=items.filter(p=>p.stage<specs[view][7].length-1).slice(0,3);
 if(!plans.length)list.append(el('p','Add a crop to your planner to compare your next three open plans.'));
 for(const p of plans){
  const a=el('div'),match=pack40.markets.filter(m=>m.crop.toLowerCase()===p.item.trim().toLowerCase()).sort((x,y)=>y.last.localeCompare(x.last)||x.market.localeCompare(y.market))[0];
  list.append(a);a.append(el('strong',p.item+' · '+p.kg+' kg'));
  if(!match){a.append(el('p','No exact crop match. Check local listings.'));continue}
  const q=match.price/100, gap=(q-Number(p.rate))*Number(p.kg);
  const age=Math.floor((Date.now()+19800000-Date.parse(match.last+'T00:00:00Z'))/86400000);
  a.append(el('p',match.market+', '+match.state+' · '+match.variety+' / '+match.grade+' · '+match.last+' · '+money(q)+'/kg'));
  a.append(el('p','Wholesale total '+money(q*p.kg)+' · '+money(Math.abs(gap))+(gap<0?' below':gap>0?' above':' difference from')+' your plan.'));
  const stale=age>7||age<0;
  const w=match.weeks.slice(-12);
  const consecutive=w.every((r,i)=>!i||Date.parse(r[0])-Date.parse(w[i-1][0])===604800000);
  const m=!stale&&consecutive&&w.length&&Date.parse(match.last)-Date.parse(w.at(-1)[0])<=14*86400000?estimate42(w):null;
  if(m)a.append(el('p','Next week estimate '+money(m.rate)+'/kg · '+m.name+' · historical mean absolute error '+money(m.error)+'/kg.'));
  else a.append(el('p',stale?'Dated quote. Get a fresh price before trading.':'Too few recent consecutive weeks for an estimate.'));
  if(!stale)a.append(el('small',view==='Farmer'?(gap>0?'Compare another buyer’s offer after transport.':'Check whether buyers will meet your target.'):view==='Business'?(gap>0?'Request an alternative supplier quote before committing.':'Compare landed cost including freight and waste.'):'Compare retail unit prices and delivery fees.'));
 }
}
async function check42(){
 if(!pack40||polling42||document.hidden)return;
 const signal=abort40.signal;polling42=true;
 async function read(action){
  const r=await fetch('/join/api',{method:'POST',headers:{'Content-Type':'application/x-www-form-urlencoded','X-Join':'1'},body:new URLSearchParams({action,csrf}),signal,redirect:'error'});
  if(!r.ok)throw Error();return r;
 }
 try{
  const stamp=await (await read('stamp420')).text();
  if(signal.aborted)return;
  if(stamp!==current42){
   const next=await (await read('insights408')).json();
   if(signal.aborted)return;
   if(next.revision!==pack40.revision){
    pack40=next;chat40.capture('markets',next.markets);
    $('#loading40').textContent='Market data updated. Reopen Crop intelligence to recalculate scenarios.';
    redraw42=true;
   }
   current42=stamp;
  }
  signals42();
 }catch(e){if(!signal.aborted)$('#status42').textContent='Refresh unavailable · showing previous prices.'}
 finally{polling42=false}
}
let redraw42=false;
$('#refresh42').onclick=async()=>{
 if(pack40)return check42();
 await load409();
 if(!pack40&&view)$('#status42').textContent='Report unavailable. Try again.';
};
setInterval(check42,60000);
document.addEventListener('visibilitychange',check42);

api('me');
