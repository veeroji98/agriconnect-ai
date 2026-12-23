const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict')
const html=fs.readFileSync(__dirname+'/insights.html','utf8')
const source=html.slice(html.indexOf('function routeReturns'),html.indexOf(' const prompts='))
const fields={}
const $=id=>fields[id]??={replaceChildren(){this.innerHTML=''},focus(){},reset(){},append(button){this.button=button}}
const ctx={$,document:{createElement:()=>({}),getElementById:$,querySelector:()=>({click(){}})},esc:String,fmt:String,rs:v=>'₹'+v}
vm.runInNewContext(source,ctx)
const a={price:18,transport:500,other:0,fee:0,loss:0},b={...a,price:19,transport:2000}
const run=(x,y,kg=1000,cost=null)=>ctx.routeReturns(kg,cost,[x,y])
assert.equal(run(a,b).delta,50000)
assert.equal(run(b,a).delta,-50000)
assert.equal(run(a,a).delta,0)
assert.equal(run(a,b).rows[0].profit,null)
assert.equal(run(a,b,1000,18000).rows[0].profit,-50000)
assert.equal(run({...a,loss:100},b).rows[0].net,-50000)
assert.equal(run({...a,fee:10,loss:20,other:50},b).rows[0].net,1241000)
for(const bad of [{fee:101},{loss:-1},{other:NaN},{transport:-1},{price:Infinity}])assert.throws(()=>run({...a,...bad},b))
assert.throws(()=>run(a,b,0))
assert.throws(()=>run(a,b,1,-1))
ctx.useMatchedPrices(['AP','TN'],[18,19],'sample')
$('answer').button.onclick()
assert.equal($('transport1').value,'')
assert.equal($('price0').value,'18.000')
assert.equal($('destination1').textContent,'TN')
$('loadKg').valueAsNumber=1000
$('growing').value=''
for(const [i,r] of [a,b].entries())for(const [key,val] of Object.entries(r))$(key+i).valueAsNumber=val
$('routeForm').onsubmit({preventDefault(){}})
assert.match($('routeResults').innerHTML,/AP returns ₹500 more/)
$('routeForm').oninput({target:{id:'price1'}})
assert.equal($('routeResults').innerHTML,'')
console.log('PASS net returns, validation, matched price transfer and result clearing')
const road={mode:'road',capacity:500,km:40,rate:20,fixed:100,back:50}
const cost=ctx.freightCost
assert.equal(cost(1000,road).total,2600)
assert.equal(cost(1000.01,road).trips,3)
assert.equal(cost(500,road).trips,1)
assert.equal(cost(500,{...road,back:0}).total,900)
assert.equal(cost(500,{...road,back:100}).total,1700)
const geo={...road,mode:'point',lat1:0,lon1:0,lat2:1,lon2:0,factor:1.25}
assert.ok(Math.abs(cost(500,geo).km-138.994)<.001)
for(const x of [{...geo,lat2:0},{...geo,lat2:91},{...geo,factor:0},{...road,capacity:0},{...road,back:101},{...road,km:NaN}])assert.throws(()=>cost(500,x))
$('transport0').value='425'
$('method0').value='road'
for(const [k,v] of Object.entries(road))$(k+0).valueAsNumber=v
ctx.updateFreight(0)
assert.equal($('transport0').value,'2600.00')
assert.equal($('lat10').disabled,true)
$('loadKg').valueAsNumber=1000.01
$('routeForm').oninput({target:{id:'loadKg'}})
assert.equal($('transport0').value,'3900.00')
$('method0').value='manual'
ctx.updateFreight(0)
assert.equal($('transport0').value,'425')
assert.equal($('km0').disabled,true)
console.log('PASS distance, multiple trips, return charges, input bounds and manual restoration')
const demo=run(a,b,1000,15000)
assert.equal(demo.rows[0].costBid,1550)
assert.equal(demo.rows[1].costBid,1700)
assert.equal(demo.rows[0].matchBid,1750)
assert.equal(demo.rows[1].matchBid,1950)
assert.equal(demo.rows[0].freightCap,100000)
assert.equal(demo.rows[1].freightCap,150000)
assert.equal(run(a,b).rows[0].costBid,50)
assert.equal(run({...a,loss:100},b).rows[0].costBid,null)
assert.equal(run({...a,fee:100},b).rows[0].matchBid,null)
assert.ok(run({...a,price:1},b).rows[0].freightCap<0)
assert.equal(run({...a,fee:100,transport:0},b).rows[0].costBid,0)
for(const kg of [1,90.25,4000])for(const loss of [0,5.5,80])for(const fee of [0,3.25,75]){
 const x={...a,fee,loss,other:27.64}
 const check=price=>run({...x,price},b,kg,1000).rows[0]
 for(const [key,target] of [['costBid',100000],['matchBid',run(x,b,kg).rows[1].net]]){
  const bid=check(18)[key]
  assert.ok(bid!==null&&check(bid/100).net>=target)
  if(bid>0)assert.ok(check((bid-1)/100).net<target)
 }
}
console.log('PASS 54 minimum price boundaries and route limits')
const target=(goal,first=a,second=b,kg=1000,production=15000)=>ctx.routeReturns(kg,production,[first,second],goal).rows
const [left,right]=target(3000)
assert.deepEqual([left.goalBid,left.goalGap,left.goalFreight],[1850,-50000,0])
assert.deepEqual([right.goalBid,right.goalGap,right.goalFreight],[2000,-100000,100000])
assert.equal(target(2500)[0].goalGap,0)
assert.equal(target(0)[0].goalBid,demo.rows[0].costBid)
assert.equal(target(3000.01)[0].goalFreight,-1)
assert.equal(target(3000,{...a,fee:100})[0].goalBid,null)
assert.equal(target(1,{...a,loss:100})[0].goalBid,null)
assert.throws(()=>target(-1))
assert.throws(()=>target(1,a,b,1000,null))
for(const kg of [35.25,452,3000])for(const loss of [0,3,20])for(const fee of [0,2.5,15]){
 const x={...a,loss,fee,other:327.15}
 const check=price=>target(2590.58,{...x,price},b,kg)[0]
 const p=check(0).goalBid
 assert.ok(p>0&&check(p/100).goalGap>=0&&check((p-1)/100).goalGap<0)
}
$('profitGoal').value='3000'
$('profitGoal').valueAsNumber=3000
$('loadKg').valueAsNumber=1000
$('growing').value=''
$('routeForm').onsubmit({preventDefault(){}})
assert.match($('routeResults').textContent,/Enter production cost/)
$('growing').value='15000'
$('growing').valueAsNumber=15000
$('routeForm').onsubmit({preventDefault(){}})
assert.match($('routeResults').innerHTML,/₹18.5\/kg/)
assert.match($('routeResults').innerHTML,/₹1000 below target/)
console.log('PASS profit targets, freight limits, form and 27 minimum-offer boundaries')
const c={...a,price:20,transport:1200}
const ranked=ctx.rankOffers(1000,15000,[a,b,c],3000)
assert.equal(ranked[0].index,2)
assert.equal(ranked[0].profit,380000)
assert.equal(ranked[0].goalGap,80000)
assert.equal(ranked[0].goalBid,1920)
assert.equal(ranked[1].net,left.net)
assert.equal(ranked[2].net,right.net)
assert.equal(ctx.rankOffers(1000,null,[a,b,{...c,fee:15}])[0].index,0)
assert.equal(ctx.rankOffers(1000,null,[a,b,{...c,loss:25}])[0].index,0)
assert.equal(ctx.rankOffers(1000,null,[a,b,a]).map(v=>v.rank).join(','),'1,1,3')
assert.equal(ctx.rankOffers(1000,null,Array(8).fill(a)).length,8)
assert.throws(()=>ctx.rankOffers(1000,null,Array(9).fill(a)))
assert.throws(()=>ctx.rankOffers(1000,null,[a]))
assert.throws(()=>ctx.rankOffers(1000,null,[a,b,{...c,fee:101}]))
$('addOffer').onclick()
$('buyerLabel2').value='Buyer C'
for(const [k,v] of Object.entries(c))$(k+2).valueAsNumber=v
function submit(){ $('routeForm').onsubmit({preventDefault(){}});return $('routeResults').innerHTML }
assert.match(submit(),/#1 · Buyer C/)
$('growing').valueAsNumber=30000
assert.match(submit(),/Every offer produces a loss/)
$('buyerLabel2').value=$('destination0').textContent
submit()
assert.match($('routeResults').textContent,/distinct name/)
$('routeForm').onreset()
assert.doesNotMatch(submit(),/Buyer ranking/)
console.log('PASS ranking, ties, costs, limits, duplicate labels, loss warning and reset')
const split=ctx.splitPlan
const pair=[{...a,cap:600},{...b,cap:700}]
const plan=split(1000,100,pair,15000,3000)
assert.equal(plan.rows.map(r=>r.weight).join(','),'300,700')
assert.equal(plan.net,1620000)
assert.equal(plan.profit,120000)
assert.equal(plan.gap,-180000)
assert.equal(split(1000,500,[{...a,cap:490},{...b,cap:700}]).shortage,500)
assert.throws(()=>split(1000,3,pair))
assert.throws(()=>split(1000,1,pair))
assert.equal(split(1000,100,[{...a,cap:1000},{...b,cap:700}]).rows[1].net,0)
assert.equal(split(1000,100,[{...a,cap:500,truck:road},{...b,cap:500}]).rows[0].freight,1300)
for(let seed=0;seed<100;seed++){
 const v=[0,1,2].map(i=>({price:10+(seed*(i+2))%13,cap:10*(2+((seed+3*i)%9)),fee:(seed*i)%9,loss:(seed+2*i)%11,transport:(seed*(i+1))%200,other:i*10}))
 let best=-Infinity
 for(let x=0;x<=10;x++)for(let y=0;y<=10-x;y++){
  const weights=[x*10,y*10,(10-x-y)*10]
  if(weights.some((q,i)=>q>v[i].cap))continue
  const net=weights.reduce((acc,q,i)=>acc+(q?ctx.offerResults(q,null,[v[i]],null)[0].net:0),0)
  best=Math.max(best,net)
 }
 const p=split(100,10,v)
 assert.equal(p.net,best)
 assert.equal(p.rows.reduce((sum,r)=>sum+r.weight,0),100)
}
for(const [key,value] of Object.entries({splitLot:100,maxBuy0:600,maxBuy1:700,growing:15000})){
 $(key).valueAsNumber=value;$(key).value=String(value)
}
assert.match(submit(),/Split shipment/)
assert.match(submit(),/Ship 700 kg/)
console.log('PASS split form, freight, shortage, limits and 100 exhaustive comparisons')
const csv=(d,planData=plan,data=pair,names=['A, "Farm"','=Buyer'])=>ctx.shipmentCsv(planData,data,names,100,15000,3000,d,'2026-01-01T00:00:00Z')
assert.match(csv(false),/16200.00/)
assert.ok(csv(false).includes('"A, ""Farm"""'))
assert.ok(csv(false).includes("'=Buyer"))
assert.ok(!/INR|16200|15000|Freight|Profit/.test(csv(true)))
assert.throws(()=>csv(true,{shortage:10}))
const extended=[...pair,{...a,cap:0}]
const three=split(1000,100,extended,15000,3000)
assert.ok(!csv(true,three,extended,['A','B','Unused offer']).includes('Unused offer'))
assert.ok(csv(false,three,extended,['A','B','Unused offer']).includes('Unused offer'))
const changed=plan.rows.map(r=>({...r}))
changed[1].net++
assert.throws(()=>csv(false,{...plan,rows:changed}))
assert.equal($('routeResults').button.textContent,'Export dispatch CSV')
if(process.env.SHIP_TEST_DIR)for(const d of [true,false])fs.writeFileSync(process.env.SHIP_TEST_DIR+'/'+d+'.csv',csv(d))
console.log('PASS financial and dispatch CSV, quoting, unused offers and mismatch rejection')
