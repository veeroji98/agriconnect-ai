'use strict'
const $=id=>shadow.getElementById(id),h=s=>String(s).replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;').replaceAll('"','&quot;')
const money=n=>'₹'+(n/100).toLocaleString('en-IN',{minimumFractionDigits:2,maximumFractionDigits:2}),stamp=n=>new Date(n*1000).toLocaleString('en-IN')
const form=(op,fields,title)=>`<form data-op="${op}">${fields}<button>${title}</button></form>`
const key=(k,v)=>`<input type="hidden" name="${k}" value="${h(v)}">`
const str=(k,label,v='')=>`<label>${label}<input name="${k}" required maxlength="80" value="${h(v)}"></label>`
const number=(k,label,v,min=1,max=1000000)=>`<label>${label}<input required name="${k}" type="number" step="${k==='price'?'.01':1}" min="${min}" max="${max}" value="${v}"></label>`
const price=(label,v)=>number('price',label,v,.01,100000)
const opt=(v,t)=>`<option value="${h(v)}">${h(t)}</option>`
const pages=['Exchange','Orders','Markets','Inbox','Profiles']
let u=0, state, page=0,busy=false,seq=0,series=''
const person=id=>h(state.people.find(x=>x.id===id).name)
const crop=id=>h(state.lots.find(x=>x.id===id).crop)
let drafts=[];const draft=()=>drafts
function exchange(){
 const farmer=state.me.role==='Farmer',mine=(farmer?state.lots:state.bids).filter(x=>x.owner===u)
 const entry=(r={})=>form(farmer?'lot':'bid',str('crop','Crop',r.crop||'Groundnut')+number('kg','Quantity (kg)',r.kg||100)+price(farmer?'Ask (₹/kg)':'Maximum (₹/kg)',r.price||65),farmer?'List produce':'Post request')
 const matches=[]
 for(const b of state.bids)for(const l of state.lots){
  if((farmer?l.owner:b.owner)!==u||!l.kg||!b.kg||l.price>b.price||l.crop.toLowerCase()!==b.crop.toLowerCase())continue
  const limit=Math.min(b.kg,l.kg)
  matches.push(`<article><small>LOT ${l.id} · REQUEST ${b.id}</small><h3>${h(l.crop)} · ${person(farmer?b.owner:l.owner)}</h3>
  <strong>${money(l.price)}/kg</strong><p>Up to ${limit} kg · Buyer ceiling ${money(b.price)}/kg</p>
  ${farmer?'Waiting for buyer reservation':form('reserve',key('lot',l.id)+key('bid',b.id)+number('kg','Reserve kg',limit,1,limit),'Reserve stock')}</article>`)
 }
 return `<h2>${farmer?'Your farm stand':'Your buying desk'}</h2>
 ${draft().length?`<article><h3>Harvest drafts</h3>${farmer?draft().map(entry).join(''):'A farmer invitation is required.'}<button id="discard">Clear drafts</button></article>`:''}
 <article><b>${farmer?'Add available produce':'Request a crop'}</b>${entry()}</article>
 <h2>Compatible offers (${matches.length})</h2><small>Same crop and available volume within budget. Buyers reserve at the farmer’s price. Freight is excluded.</small>
 <div class="grid">${matches.join('')||'No compatible offers yet.'}</div>
 <h2>${farmer?'Available stock':'Your open requests'}</h2><div class="grid">${mine.filter(r=>!r.closed).map(r=>`<article><small>#${r.id} · ${money(r.price)}/kg</small><h3>${h(r.crop)} · ${r.kg} kg</h3>
 ${farmer?form('stock',key('lot',r.id)+key('revision',r.revision)+number('kg','Unreserved kg',r.kg,0),'Update'):form('close',key('bid',r.id),'Close request')}</article>`).join('')||'Nothing listed.'}</div>
 <h2>${farmer?'Buyer demand':'Produce directory'}</h2><div class="grid">${(farmer?state.bids:state.lots).filter(x=>x.kg).map(r=>`<article><small>${person(r.owner)}</small><b>${h(r.crop)} · ${r.kg} kg</b><p>${money(r.price)}/kg</p></article>`).join('')||'No active listings.'}</div>`
}
function orders(){
 const controls={Reserved:['Held','Declined','Cancelled'],Held:['Refunded'],Dispatched:['Delivered']}
 const labels={Held:'Simulate payment',Declined:'Simulate decline',Cancelled:'Cancel',Refunded:'Simulate refund',Dispatched:'Dispatch',Delivered:'Confirm delivery',Settled:'Simulate settlement'}
 return '<h2>Orders & delivery</h2><p>Demo transactions only. The other participant must use their own invite.</p>'+ (state.deals.map(d=>{
  const stages=(u===d.buyer?controls:{Held:['Dispatched'],Delivered:['Settled']})[d.state]||[]
  return `<article><div class="row"><h3>#${d.id} · ${crop(d.lot)} · ${d.kg} kg</h3><span class="tag">${d.state}</span></div><p>${person(d.seller)} → ${person(d.buyer)}</p><strong>${money(d.amount)}</strong>
  <ol>${d.timeline.map(t=>`<li>${t.state} ${h(t.detail)} <small>${stamp(t.stamp)}</small></li>`).join('')}</ol>
  <details><summary>Simulated receipt · Held balance ${money(d.entries.reduce((a,x)=>a+x.amount,0))}</summary>${d.entries.map(x=>`<p>${x.kind} · ${money(x.amount)}</p>`).join('')||'No funds held.'}</details>
  <div class="row">${stages.map(s=>form('move',key('deal',d.id)+key('stage',s)+(s==='Dispatched'?str('tracking','Tracking reference'):''),labels[s])).join('')}</div></article>`
 }).join('')||'No orders for this profile.')
}
function markets(){
 const r=state.markets.find(x=>x.series===series)||state.markets[0]
 if(!r)return 'No observations available.'
 series=r.series
 const f=r.forecast
 return `<h2>Mandi price monitor</h2><p>Portal market report · ${state.markets.length} series. Verify dates before using a price.</p>
 <article><label>Crop, market, district, state, variety and grade<select id="series">${state.markets.map(x=>opt(x.series,x.series)).join('')}</select></label>
 <div class="grid"><div><small>Latest observation · ${r.day}</small><strong>${money(r.price)}/kg</strong><span class="tag ${r.age>7?'muted':''}">${r.age>7?'Historical · alerts paused':'Within seven days'}</span></div>
 <div>${f?`<small>Next observation after ${f.through} · ${f.basis}</small><strong>${money(f.next)}/kg</strong>${f.model} · Mean absolute error ${money(f.mae)}/kg over ${f.tests} past predictions`:'Insufficient observations for a projection.'}</div></div>
 <small>Compares a six-point linear trend to the last value using earlier observations. Historical projections are illustrative.</small>
 ${form('watch',key('series',r.series)+'<label>Notify when<select name="op2"><option value="above">At least</option><option value="below">At most</option></select></label>'+price('Target ₹/kg',r.price/100),'Save watch')}</article>
 <h2>Saved watches</h2>${state.watches.map(w=>`<article>${h(w.series)} · ${w.op==='above'?'≥':'≤'} ${money(w.target)}/kg ${form('remove',key('id',w.id),'Remove watch')}</article>`).join('')||'No watches saved.'}`
}
function inbox(){
 return `<div class="row"><h2>Recent activity</h2>${form('seen','','Mark all read')}</div><p>Demo inbox · Email and SMS previews only. Refresh to see new events.</p>${state.inbox.map(n=>`<article><small>${n.seen?'Read':'New'} · ${stamp(n.stamp)}</small><h3>${h(n.body)}</h3><details><summary>Message previews</summary><p>Email · AgriConnect update</p><pre>Hello ${person(u)},\n${h(n.body)}</pre><p>SMS · ${h(n.body.slice(0,140))}</p></details></article>`).join('')||'No updates yet.'}`
}
function profiles(){
 return '<h2>Demo profile</h2><p>Your role is bound to your invitation. Use fictional details only. These fields are visible to other demo participants.</p>'+form('profile',str('name','Market alias',state.me.name)+str('area','District',state.me.area),'Update profile')
}
function draw(){
 $('import341').hidden=u!==1
 $('role').textContent=state.me.role+' · '+state.me.area
 $('tabs').innerHTML=pages.map((p,i)=>`<button data-page="${i}" ${page===i?'aria-current="page"':''}>${p}${i===3?' ('+state.inbox.filter(n=>!n.seen).length+')':''}</button>`).join('')+'<button id="refresh">Refresh</button>'
 $('body').innerHTML=[exchange,orders,markets,inbox,profiles][page]()
 if($('series')){$('series').value=series;$('series').onchange=e=>{series=e.target.value;draw();$('series').focus()}}
 if($('discard'))$('discard').onclick=()=>{drafts=[];draw()}
}
async function load(msg=''){
 const ticket=++seq
 try{
  const res=await exchangeRequest({op:'view'})
  if(!res.ok)throw Error('Exchange unavailable. Please refresh or sign in again.')
  const next=await res.json()
  if(ticket!==seq)return
  state=next;u=next.me.id;draw();$('msg').textContent=msg+(next.reportUnavailable?' Market update unavailable. Check dates.':'')
 }catch(e){$('body').replaceChildren();$('msg').textContent=e.message}
}
$('tabs').onclick=e=>{if(!busy&&e.target.tagName==='BUTTON'){page=+(e.target.dataset.page??page);load()}}
$('body').onsubmit=async e=>{
 e.preventDefault()
 if(busy)return
 const f=e.target,a=Object.fromEntries(new FormData(f))
 for(const k of ['kg','lot','bid','revision','id','deal'])if(k in a)a[k]=Number(a[k])
 if('price' in a)a.price=Math.round(Number(a.price)*100)
 a.op=f.dataset.op
 if(f.dataset.request!==JSON.stringify(a)){f.dataset.request=JSON.stringify(a);f.dataset.token=crypto.randomUUID().replaceAll('-','')}
 a.token=f.dataset.token
 busy=true
 try{
  const res=await exchangeRequest(a)
  if(!res.ok)throw Error((await res.json()).error||'Check the session and refresh.')
  if(a.op==='reserve')page=1
  if(a.op==='lot'&&draft().length)drafts=drafts.filter(d=>d.crop!==a.crop)
  await load('Saved in the demo exchange.')
 }catch(err){$('msg').textContent=err.message}
 finally{busy=false;$('msg').focus()}
}

async function exchangeRequest(a){
 const reply=await fetch('/auth/allocate',{method:'POST',headers:{'Content-Type':'application/json','X-Agri-CSRF':'@CSRF@','X-Agri-Exchange':'341'},body:JSON.stringify(a)})
 if(reply.status===401)location.replace('/auth/session-expired')
 return reply
}
$('planner341').onclick=()=>document.querySelector('[data-tab=farm260]').click()
$('import341').onclick=()=>{
 try{
  if(!document.getElementById('farm').checkValidity())throw Error()
  const rows=harvestEngine260().plan(read(),document.getElementById('quality').value,document.getElementById('drain').value).rows
  drafts=rows.filter(c=>c.volume).map(c=>({crop:c.name,kg:c.volume,price:c.rate}))
  if(!drafts.length)throw Error()
  page=0;draw();$('msg').textContent='Review each draft before listing.'
 }catch{$('msg').textContent='Check crop inputs and available volume.'}
}
document.querySelector('[data-tab=exchange341]').addEventListener('click',()=>{if(!busy)load()})
