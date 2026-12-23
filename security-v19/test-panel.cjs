const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict')
const html=fs.readFileSync(__dirname+'/insights.html','utf8')
const code=html.slice(html.lastIndexOf(';(()=>{'),html.lastIndexOf('</script>'))
async function test(enabled){
 const fields={},calls=[]
 const create=()=>({style:{},children:[],append(el){this.children.push(el)},replaceChildren(){this.children=[]},focus(){}})
 const $=key=>fields[key]??=create()
 const fetch=async(url,req)=>{
  calls.push(req)
  assert.equal(url,'/auth/research')
  assert.equal(req.headers['X-Agri-CSRF'],'testing')
  return {ok:true,json:async()=>({mode:'local',answer:'Read the source',elapsedMs:12,cited:[],sources:[{title:'Test',text:'<b>raw text</b>'}]})}
 }
 vm.runInNewContext(code.replace('@AI_ON@',String(enabled)).replace('@CSRF@','testing'),{$,document:{createElement:create},fetch})
 assert.equal($('optIn').hidden,!enabled)
 $('ragExamples').children[0].onclick()
 const submit=()=> $('ragForm').onsubmit({preventDefault(){}})
 await submit()
 assert.equal(calls[0].headers['X-Agri-Generate'],'0')
 assert.equal(calls[0].headers['X-Agri-Hybrid'],'0')
 assert.equal($('ragAnswer').children[2].children[0].children[2].textContent,'<b>raw text</b>')
 $('useModel').checked=true
 $('useModel').onchange();$('useVectors').checked=true
 await submit()
 assert.equal(calls[1].headers['X-Agri-Generate'],enabled?'1':'0')
 assert.equal(calls[1].headers['X-Agri-Hybrid'],enabled?'1':'0')
 assert.equal($('useVectors').checked,false)
 assert.equal($('useModel').checked,false)
 $('ragClear').onclick()
 assert.equal($('ragAnswer').children.length,0)
}
test(false).then(()=>test(true)).then(()=>console.log('PASS local default, opt-in, evidence rendering and clear'))
