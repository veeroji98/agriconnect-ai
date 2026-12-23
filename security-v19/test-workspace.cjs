const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict')
const read=f=>fs.readFileSync(__dirname+'/'+f,'utf8')
const js=html=>html.split('<script nonce="@NONCE@">')[1].split('</script>')[0]
const portal=read('portal.html'),insights=read('insights.html')
new vm.Script(js(insights))
const dashboard=new vm.Script(js(portal))
function element(textContent=''){
 return {textContent,value:'',hidden:false,children:[],style:{},options:[{}],
 add(o){this.options.push(o)},append(...children){this.children.push(...children)},
 replaceChildren(){this.children=[]},focus(){},click(){this.onclick()},setAttribute(){},removeAttribute(){},querySelector(){return element('Submit request')}}
}
function row(name,kg,status){
 const r=element()
 r.children=[element(),element(kg+' kg')]
 r.firstElementChild=element(name+'#1');r.lastElementChild=element(status)
 r.querySelector=()=>element(name)
 return r
}
function test(rows){
 const ids={},get=id=>id==='menu18'?null:(ids[id]??=element())
 const document={getElementById:get,createElement:()=>element(),querySelector:()=>element(),querySelectorAll:s=>s==='#rows .entry'?rows:[element()]}
 dashboard.runInNewContext({document,Option:function(text){this.text=text},window:{addEventListener(){}},location:{hash:''}})
 return ids
}
const empty=test([])
assert.ok(empty.notice18.textContent.includes('Submit request'))
assert.equal(empty.unit18.hidden,true)
const d=test([row('Rice',10,'Delivered'),row('Rice',5,'Cancelled'),row('Rice bran',12,'Delivered')])
const bars=d.crop18.children
assert.equal(bars.length,2)
assert.equal(bars[0].children[2].textContent,'15 kg')
d.unit18.value='count';d.unit18.onchange()
assert.equal(d.crop18.children[0].children[2].textContent,'2')
d.crop18.children[0].onclick()
assert.equal(d.crop18.children.length,1)
d.filter.value='Delivered';d.filter.onchange()
assert.equal(d.crop18.children[0].children[2].textContent,'1')
d.find.value='millet';d.find.oninput()
assert.equal(d.crop18.children.length,0)
d.reset18.onclick();assert.equal(d.crop18.children.length,2)
assert.equal(test(Array.from({length:7},(_,i)=>row('crop'+i,i+1,'Active'))).crop18.children.length,5)
const tabs=[...portal.matchAll(/auth\/intelligence#(\w+)/g)].map(m=>m[1])
assert.equal(new Set(tabs).size,8)
const code=js(insights),switcher=code.slice(code.indexOf("for(const btn of document.querySelectorAll('[data-tab]'))"),code.indexOf('async function get(path)'))
for(const id of tabs){
 assert.ok(insights.includes('data-tab='+id))
 assert.match(insights,new RegExp('<section id='+id+'[ >]'))
 const buttons=tabs.map(tab=>({...element(),dataset:{tab}})),panels=Object.fromEntries(tabs.map(k=>[k,element()]))
 const context={document:{querySelectorAll:()=>buttons},location:{hash:'#'+id},window:{history:{replaceState(){}},addEventListener(){},scrollTo(){}},$:k=>panels[k]}
 vm.runInNewContext(switcher+'\nselectTab18()',context)
 for(const k of tabs)assert.equal(panels[k].hidden,k!==id)
}
console.log('PASS V19 empty workspace, crop totals, count, exact selection, status, reset, top five and eight intelligence links')
