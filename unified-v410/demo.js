;(()=>{
'use strict';
const intelligence=!!document.getElementById('assistant240');
const role='@ROLE@';
const one=q=>document.querySelector(q);
if(!intelligence&&!['Farmer','Business','Consumer'].includes(role))return;
if(!intelligence){
 const r=document.createElement('div');r.id='assistant240';r.hidden=true;document.body.append(r);
}
const root409=one('#assistant240');
let handle,pending,controller;
const token=intelligence?'@CSRF@':one('input[name=csrf]')?.value;
async function history409(){
 // Only display the previous questions and answers, never replay a request or restore HTML.
 if(!token||token.length<20||!globalThis.crypto?.subtle)return;
 const slot='agri-demo-409',enc=new TextEncoder();
 const key=await crypto.subtle.importKey('raw',await crypto.subtle.digest('SHA-256',enc.encode('agri409/history/'+token)),{name:'AES-GCM'},false,['encrypt','decrypt']);
 const thread=root409.querySelector('.thread240');if(!thread)return;
 try{
  const old=JSON.parse(sessionStorage.getItem(slot));
  if(old&&old.data.length<100000){
   const raw=await crypto.subtle.decrypt({name:'AES-GCM',iv:new Uint8Array(old.iv)},key,new Uint8Array(old.data));
   const {at,rows}=JSON.parse(new TextDecoder().decode(raw));
   if(Date.now()-at<600000&&!thread.querySelector('.turn240')){
    for(const [q,a] of rows.slice(-10)){
     const t=document.createElement('div');t.className='turn240';
     for(const [cls,text] of [['question240',q],['answer240',a]]){
      const n=document.createElement('div');n.className=cls;n.textContent=text;t.append(n);
     }
     thread.querySelector('.welcome240')?.remove();thread.append(t);
    }
   }
  }
 }catch{}
 let seq=0;
 const clear=()=>{seq++;try{sessionStorage.removeItem(slot)}catch{}};
 async function save(){
  const ticket=++seq,rows=Array.from(thread.querySelectorAll('.turn240')).slice(-10).map(t=>[t.querySelector('.question240').textContent.slice(0,360),t.querySelector('.answer240').innerText.slice(0,1500)]);
  if(!rows.length){clear();return}
  const iv=crypto.getRandomValues(new Uint8Array(12)),data=await crypto.subtle.encrypt({name:'AES-GCM',iv},key,enc.encode(JSON.stringify({at:Date.now(),rows})));
  if(ticket===seq)sessionStorage.setItem(slot,JSON.stringify({iv:Array.from(iv),data:Array.from(new Uint8Array(data))}));
 }
 new MutationObserver(()=>save().catch(clear)).observe(thread,{childList:true});
 document.addEventListener('submit',e=>{if(e.target.action?.includes('/auth/logout'))clear()},true);
}
if(intelligence)history409().catch(()=>{});
async function prepare(){
 if(intelligence||handle)return;
 if(pending)return pending;
 controller=new AbortController();
 const signal=controller.signal;
 pending=(async()=>{
  const t=setTimeout(()=>controller.abort(),18000);
  try{
   const data=await Promise.all(['quotes','outlook'].map(async path=>{
    const r=await fetch('/auth/'+path,{redirect:'error',signal,cache:'no-store'});
    if(!r.ok)throw Error();const rows=(await r.json()).rows;
    if(!Array.isArray(rows))throw Error();return rows;
   }));
   if(signal.aborted)throw Error();
   const chat=newChat40(signal);
   chat.capture('markets',data[0]);chat.capture('national',data[1]);
   handle=chat;await history409().catch(()=>{});
  }catch(e){controller.abort();root409.replaceChildren();handle=null;throw e}
  finally{clearTimeout(t);pending=null}
 })();
 return pending;
}
let selectedCrop='';
document.addEventListener('change',e=>{
 const field=e.target;
 if(field.matches('#market select[name=crop]'))selectedCrop=field.selectedOptions[0]?.textContent||'';
 if(field.matches('#market select[name=lot]'))selectedCrop=field.selectedOptions[0]?.textContent.split(' · ')[1]||'';
});
document.addEventListener('click',e=>{if(e.target.closest('.entry'))selectedCrop=''},true);
const panel409=dock409({
 context:()=>{
  const exchange=one('#exchange341:not([hidden])')?.shadowRoot;
  return [intelligence?(exchange?.querySelector('#role')?.textContent.split(' · ')[0]||'Demo'):role,intelligence?(one('[data-tab][aria-pressed=true]')?.textContent||'Intelligence'):'Dashboard',exchange?.querySelector('input[name=crop]')?.value||selectedCrop];
 },
 prepare,
 stop:()=>{if(handle)handle.stop();else if(intelligence)root409.querySelector('.stop243')?.click()},
 expand:()=>{if(intelligence)one('[data-tab=assistant240]')?.click();else location.assign('/auth/intelligence#assistant240')}
});
window.addEventListener('pagehide',()=>controller?.abort());
window.addEventListener('pageshow',e=>{if(e.persisted)location.reload()});
})();
