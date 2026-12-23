const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict')
const html=fs.readFileSync(__dirname+'/insights.html','utf8')
const script=html.split(/<script[^>]*>/)[1].split('</script>')[0]
new vm.Script(script)
let result
const row={crop:'Tomato',state:'Andhra Pradesh',market:'Test A',last:'2025-04-10',variety:'Local',grade:'FAQ',price:2400}
const ctx={useMatchedPrices:()=>{},markets:[row,{...row,price:9000,last:'2025-04-09'},{...row,price:6000,last:'2099-12-01'},{...row,price:7000,last:'2025-02-30'},{...row,state:'Karnataka',price:1000},{...row,crop:'Onion',price:5000}],
 names:JSON.parse(script.match(/,names=(\[.*?\]),\$=/)[1]),answer:{querySelector:()=>({style:{}})},$:id=>({region:{value:'Karnataka'},commodity:{value:'Tomato'},out:{hidden:false}}[id]),lastAllocation:{d:{acres:30,state:'Andhra Pradesh',season:'Kharif'},z:{margin:360600,cost:546000}},rs:n=>'₹'+n,fmt:String,say:(...args)=>result=args.join(' ')}
vm.createContext(ctx)
vm.runInContext(script.slice(script.indexOf(' const prompts='),script.indexOf(' const answer=$(\'answer\')'))+script.slice(script.indexOf(' function lookupMandi'),script.indexOf(' for(const [k,[prompt]]')),ctx)
function check(q,expected,exclude){
 result='';ctx.ask(q)
 assert.ok(result.includes(expected)&&(!exclude||!result.includes(exclude)),q+' => '+result)
}
check("What's the tomato price in Andhra Pradesh?",'₹24/kg','₹90')
check('tomatoes price AP','₹24/kg','₹10')
check('selected mandi price','₹10/kg')
check('rice rate in Telangana','No stored quote','₹')
check('tomato price in Gujarat','specify one crop','₹')
check('tomato and onion prices in AP','specify one crop','₹')
check('tomato rate in AP Karnataka','specify one crop','₹')
check('Onion price','Include both','₹')
check('What if prices fall by 20%?','179280')
check('tomato price tomorrow in AP','specify one crop','₹')
const compare='Compare tomato prices in AP and Karnataka'
check(compare,'Andhra Pradesh higher by ₹14/kg')
check('Tomatoes KA vs AP','Andhra Pradesh higher by ₹14/kg')
check('Compare tomato in AP and AP','Specify one crop','₹')
check('Compare tomato and onion in AP and Karnataka','Specify one crop','₹')
check('Compare tomato prices in AP and Telangana','Missing state quote','₹')
const other={...row,state:'Karnataka',price:2000}
for(const mismatch of [{grade:'A'},{variety:'Red'},{last:'2025-04-11'},{grade:'unknown'}]){
 ctx.markets=[row,{...other,...mismatch}]
 check(compare,'No comparable quotes','₹')
}
ctx.markets=[row,{...row,market:'Test B',price:2600},other,{...other,last:'2025-04-11',price:100}]
check(compare,'Andhra Pradesh higher by ₹5/kg','₹1/kg')
ctx.markets=[row,{...other,price:2400}]
check(compare,'Equal medians')
console.log('PASS 11 two-state checks')
ctx.markets=[]
check('tomato price in AP','unavailable','₹')
console.log('PASS 11 advisor checks')
if(process.argv[2]){
 ctx.markets=JSON.parse(fs.readFileSync(process.argv[2])).rows
 const pairs=new Set(ctx.markets.map(r=>r.crop+'|'+r.state))
 for(const pair of pairs){
  const [crop,state]=pair.split('|')
  check(crop+' price in '+state,crop+' · '+state+' · ')
 }
 console.log('PASS',pairs.size,'stored pairs')
}
