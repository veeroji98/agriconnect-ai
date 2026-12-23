"""Constrained one-season scenario comparison. All farm figures are user assumptions."""
from pathlib import Path
from itertools import product
import datetime as dt,json
CROPS={'Groundnut':'Groundnuts','Bajra (Pearl Millet/Cumbu)':'Millet and products','Jowar (Sorghum)':'Sorghum and products','Maize':'Maize and products','Tomato':'Tomatoes and products','Onion':'Onions','Banana':'Bananas','Mango':None,'Grapes':'Grapes and products (excl wine)','Rice':'Rice and products','Wheat':'Wheat and products','Potato':'Potatoes and products','Green Gram (Moong)(Whole)':'Pulses','Ragi (Finger Millet)':'Millet and products','Lemon':'Lemons, Limes and products','Foxtail Millet (Navane)':'Millet and products'}
def num(o,k,lo,hi):
    n=o[k]
    if type(n)!=int or not lo<=n<=hi:raise ValueError(k)
    return n
def plan(d):
    acres=num(d,'acres',1,60)
    budget=num(d,'budget',0,100000000)
    water=num(d,'water',0,10000000)
    price=num(d,'priceDrop',0,100)
    loss=num(d,'yieldDrop',0,100)
    risk=num(d,'risk',0,100)
    if d['state'] not in ['Andhra Pradesh','Karnataka','Tamil Nadu','Telangana']:raise ValueError()
    if d['season'] not in ['Kharif','Rabi','Summer']:raise ValueError()
    if d['soil'] not in ['Light red','Black','Alluvial','Other']:raise ValueError()
    crops=d['crops']
    if not isinstance(crops,list) or not 1<=len(crops)<=3:raise ValueError()
    rows=[]
    for c in crops:
        name=c['name']
        if name not in CROPS or any(r['name']==name for r in rows):raise ValueError()
        qty=num(c,'kg',1,100000)
        rate=num(c,'rate',1,10000)
        cost=num(c,'cost',1,10000000)
        need=num(c,'water',0,100000)
        demand=num(c,'buyer',0,100000000)
        if type(c['fit'])!=bool:raise ValueError()
        base=qty*rate-cost
        stressed=round(qty*rate*(100-price)*(100-loss)/10000)-cost
        score=base*(100-risk)+stressed*risk
        cap=min(acres,budget//cost,water//need if need else acres,demand//qty)
        issues=[]
        if not c['fit']:issues.append('Soil and season fit unconfirmed')
        if demand<qty:issues.append('Buyer quantity below one acre of output')
        if need>water:issues.append('Insufficient irrigation')
        if cost>budget:issues.append('Over budget')
        if score<=0:issues.append('Nonpositive weighted margin')
        rows.append(dict(name=name,base=base,stress=stressed,score=score,cost=cost,water=need,kg=qty,
            limit=0 if issues else cap,issues=issues,breakEven=round(cost/qty,2)))
    best=(0,0,0,0)
    chosen=[0]*len(rows)
    for x in product(*(range(r['limit']+1) for r in rows)):
        if sum(x)>acres:continue
        spent=used=score=down=0
        for n,r in zip(x,rows):
            spent+=n*r['cost'];used+=n*r['water'];score+=n*r['score'];down+=n*r['stress']
        if spent>budget or used>water:continue
        rank=(score,down,-used,-spent)
        if rank>best:best,chosen=rank,x
    for n,r in zip(chosen,rows):
        r.update(acres=n,output=n*r['kg'])
        if not n and not r['issues']:r['issues'].append('Other mix wins or ties under shared limits')
    return dict(rows=rows,unused=acres-sum(chosen),cost=-best[3],water=-best[2],stress=best[1],
        margin=sum(r['base']*r['acres'] for r in rows),weighted=best[0]/100)
def load(out,d):
    national=json.loads(Path('.local/forecast-v8/report.json').read_text())['rows']
    markets=json.loads(Path('.local/mandi-v81/report.json').read_text())['rows']
    today=dt.datetime.now(dt.timezone(dt.timedelta(hours=5,minutes=30))).date()
    for row in out['rows']:
        row['national']=[dict(group=r['crop'],year=r['future'][-1],supply=r['forecast'][-1],model=r['model'],cutoff=r['labels'][-1],mae=r['test'][r['model']])
            for r in national if r['source']=='FAOSTAT India' and r['metric']=='Domestic supply' and r['crop']==CROPS[row['name']]]
        matches=[m for m in markets if m['crop']==row['name'] and m['state']==d['state']]
        row['quote']=None
        if matches:
            x=max(matches,key=lambda m:m['last'])
            row['quote']=dict(market=x['market'],variety=x['variety'],grade=x['grade'],date=x['last'],price=x['price']/100,
                age=(today-dt.date.fromisoformat(x['last'])).days)
