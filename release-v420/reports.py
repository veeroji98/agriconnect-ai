"""Extract only agricultural reference fields. Never copy user history."""
import json,math,datetime as dt
def check(v):
    if not v:raise ValueError('Invalid market report')
def make(report,national):
    rows=json.loads(report)['rows']
    check(isinstance(rows,list) and 0<len(rows)<=5000)
    out=[]
    def price(v):
        check(type(v) in (float,int) and 0<v<=10000000 and math.isfinite(v))
        return round(v,3)
    def date(v):
        check(dt.date.fromisoformat(v).isoformat()==v and v<=dt.datetime.now(dt.timezone(dt.timedelta(hours=5,minutes=30))).date().isoformat())
        return v
    for r in rows:
        q={k:r[k] for k in ('crop','state','market','district','grade','variety')}
        check(all(isinstance(v,str) and v.strip() and len(v)<180 for v in q.values()))
        q.update(last=date(r['last']),price=price(r['price']),weeks=[])
        for k in ['low','high']:
            if r.get(k):q[k]=price(r[k])
        for d,v,n in r.get('weeks',[])[-16:]:
            if not v or n<2 or d>=q['last']:continue
            check(type(n)==int)
            q['weeks'].append([date(d),price(v),n])
        q['weeks'].sort()
        out.append(q)
    result=json.dumps(dict(imported=dt.datetime.now(dt.timezone.utc).strftime('%Y-%m-%d %H:%M'),markets=out,national=json.loads(national)),ensure_ascii=False,separators=(',',':'),allow_nan=False)
    check(len(result.encode())<=6000000)
    return result
