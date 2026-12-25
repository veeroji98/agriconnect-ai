/*js*/
'use strict';
const $=q=>document.querySelector(q), entry=$('#entry'), prefs=$('#prefs'), card=$('article'), msg=$('#msg');
let register=true, csrf='',busy=false;
function screen(view){
  for(const v of [entry,prefs,card])v.hidden=v!==view;
  $('footer').hidden=view===entry;
  if(view===entry){csrf='';card.querySelector('h2').textContent='';$('#summary').textContent='';$('#next').textContent='';prefs.reset();}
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
    if(res.status===401){mode(action==='me');if(action!=='me')msg.textContent=text;return;}
    if(!res.ok){msg.textContent=text.length<120?text:'Try again later.';return;}
    if(action==='begin'){
      if(!text.startsWith('https://auth.agriconnectai.com/realms/agri-members/protocol/openid-connect/auth?'))throw Error();
      location.assign(text);return;
    }
    if(text==='enrolled'){entry.reset();msg.textContent='Account ready. Sign in with Keycloak above.';return;}
    if(text==='local-only'){mode(true);msg.textContent='Portal signed out. Close this private window to clear remaining sign-in cookies.';return;}
    if(text==='signed-out'){mode(true);msg.textContent=action==='delete'?'Account deleted.':'Signed out.';return;}
    let [name,key,interest,topic,language]=text.split('\n');
    if(!key||!/^[a-f0-9]{64}$/.test(key))throw Error();
    csrf=key;entry.reset();
    if(!interest){screen(prefs);return;}
    for(const [k,v] of Object.entries({interest,topic,language}))prefs.elements[k].value=v;
    card.querySelector('h2').textContent='Welcome, '+name;
    $('#summary').textContent=[interest,topic,language].join(' · ');
    $('#next').textContent={Farmer:'Prepare your harvest date, available quantity and expected price per kilogram.',Consumer:'List the quantities you need this week and compare prices by weight.',Business:'Prepare your purchase volume, grade requirements and delivery schedule.'}[interest];
    screen(card);
  }catch{msg.textContent='Connection interrupted. Refresh to check your account before retrying.';}
  finally{busy=false;document.querySelectorAll('button').forEach(b=>b.disabled=false);}
}
entry.onsubmit=e=>{e.preventDefault();api(register?'register':'login',entry);};
prefs.onsubmit=e=>{e.preventDefault();api('save',prefs);};
$('#switch').onclick=()=>{msg.textContent='';mode(!register);};
$('#edit').onclick=()=>screen(prefs);
$('#out').onclick=()=>api('logout');
$('#remove').onclick=()=>{if(prompt('Type DELETE to permanently remove this pilot account.')==='DELETE')api('delete',null,{confirm:'DELETE'});};
$('#sso').onclick=()=>api('begin');
if(location.search){history.replaceState({},'',location.pathname);msg.textContent='Sign-in did not finish. Try again.';}
api('me');
