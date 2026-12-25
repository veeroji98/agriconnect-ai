"""Single-operator demo. Money uses integer paise and quantity uses whole kg."""
import sqlite3, json, time, statistics, datetime as dt, re
from pathlib import Path
from contextlib import closing
from decimal import Decimal
from hashlib import sha256
from zoneinfo import ZoneInfo

def need(ok,msg='Check the supplied values'):
    if not ok:raise ValueError(msg)
def text(s):
    need(isinstance(s,str) and 1<=len(s.strip())<=80 and s.isprintable())
    return s.strip()
def num(n,low=1,high=1000000):
    need(type(n)==int and low<=n<=high)
    return n
def today():
    return dt.datetime.now(ZoneInfo('Asia/Kolkata')).date()
def db(path):
    c=sqlite3.connect(path,timeout=8)
    c.row_factory=sqlite3.Row
    c.execute('pragma foreign_keys=on')
    return c
def many(c,q,args=()):
    return [dict(r) for r in c.execute(q,args)]
def one(c,q,*args):
    r=c.execute(q,args).fetchone()
    need(r,'Record unavailable')
    return dict(r)
def init(path):
    with closing(db(path)) as c,c:
        c.executescript("""
        create table if not exists people(id integer primary key,name text unique,role text,area text);
        create table if not exists lots(id integer primary key,owner references people,crop text,kg integer check(kg>=0),price integer,revision integer default 0);
        create table if not exists bids(id integer primary key,owner references people,crop text,kg integer check(kg>=0),price integer,closed integer default 0);
        create table if not exists deals(id integer primary key,lot references lots,bid references bids,seller references people,buyer references people,kg integer,amount integer,state text,tracking text default '');
        create table if not exists events(id integer primary key,deal references deals,state text,stamp integer,detail text);
        create table if not exists ledger(id integer primary key,deal references deals,kind text,amount integer,unique(deal,kind));
        create table if not exists inbox(id integer primary key,owner references people,body text,stamp integer,seen integer default 0);
        create table if not exists prices(series text,day text,price integer,primary key(series,day));
        create table if not exists weekly(series text,day text,price integer,primary key(series,day));
        create table if not exists watches(id integer primary key,owner references people,series text,op text,target integer,sent text default '',unique(owner,series,op,target));
        create table if not exists actions(token text primary key,fingerprint text);
        """)
        if not c.execute('select count(*) from people').fetchone()[0]:
            c.executemany("insert into people values(?,?,?,?)",[(1,'Sunrise Farm','Farmer','Prakasam'),(2,'Weekend kitchen','Consumer','Ongole'),(3,'Harvest Foods','Business','Ongole')])
            c.execute("insert into lots(owner,crop,kg,price) values(1,'Groundnut',800,6500)")
            c.execute("insert into bids(owner,crop,kg,price) values(3,'Groundnut',500,6800)")
def note(c,owner,msg):
    c.execute('insert into inbox(owner,body,stamp) values(?,?,?)',(owner,msg,int(time.time())))
def alerts(c):
    for w in many(c,'select * from watches'):
        r=c.execute('select * from prices where series=? order by day desc limit 1',(w['series'],)).fetchone()
        if not r or r['day']<=w['sent'] or not 0<=(today()-dt.date.fromisoformat(r['day'])).days<=7:continue
        if (r['price']>=w['target'] if w['op']=='above' else r['price']<=w['target']):
            note(c,w['owner'],f"{w['series']} · ₹{r['price']/100:.2f}/kg on {r['day']} · target met")
            c.execute('update watches set sent=? where id=?',(r['day'],w['id']))
def ingest(path,file):
    need(file.stat().st_size<=16000000)
    rows=json.loads(file.read_text(encoding='utf8'))['rows']
    need(isinstance(rows,list) and 0<len(rows)<=5000)
    with closing(db(path)) as c,c:
        c.execute('begin immediate')
        for r in rows:
            parts=[text(r[k]) for k in ('crop','market','district','state','variety','grade')]
            need(all(' · ' not in t for t in parts))
            series=' · '.join(parts)
            def add(date,v):
                day=dt.date.fromisoformat(date)
                need(day<=today() and day.isoformat()==date)
                price=num(int(Decimal(str(v)).quantize(Decimal('1'))),1,10000000)
                c.execute('insert or ignore into prices values(?,?,?)',(series,date,price))
                need(one(c,'select price from prices where series=? and day=?',series,date)['price']==price,'Conflicting observation')
            add(r['last'],r['price'])
            for day,value,count in r.get('weeks',[]):
                if value is None or count<2:continue
                if dt.date.fromisoformat(day)>=dt.date.fromisoformat(r['last']):continue
                price=num(int(Decimal(str(value)).quantize(Decimal('1'))),1,10000000)
                c.execute('insert or replace into weekly values(?,?,?)',(series,day,price))
        alerts(c)
def predict(points):
    # Next observation. Hold out a rolling window to compare a trend against persistence.
    if len(points)<8:return None
    def trend(y):
        y=y[-6:]
        return max(1,round(statistics.mean(y)+3.5*sum((i-2.5)*v for i,v in enumerate(y))/17.5))
    cuts=range(max(6,len(points)-12),len(points))
    def error(fn):return statistics.mean(abs(fn(points[:i])-points[i]) for i in cuts)
    naive=lambda y:y[-1]
    method=min((naive,trend),key=error)
    return dict(next=method(points),model='Last price' if method==naive else 'Linear trend',mae=round(error(method)),tests=len(cuts))
def snapshot(path,u):
    with closing(db(path)) as c,c:
        c.execute('begin')
        me=one(c,'select * from people where id=?',u)
        data=dict(me=me,people=many(c,'select * from people'),inbox=many(c,'select * from inbox where owner=? order by id desc limit 200',(u,)),
            watches=many(c,'select * from watches where owner=?',(u,)),
            lots=many(c,'select * from lots order by price,id'),bids=many(c,'select * from bids order by price desc,id'),
            deals=many(c,'select * from deals where seller=? or buyer=? order by id desc',(u,u)))
        for d in data['deals']:
            for name,table in [('timeline','events'),('entries','ledger')]:
                d[name]=many(c,'select * from '+table+' where deal=? order by id',(d['id'],))
        markets=[]
        for r in many(c,'select series,max(day) day from prices group by series order by day desc,series'):
            points=[v[0] for v in c.execute('select price from prices where series=? order by day desc limit 18',(r['series'],))][::-1]
            weeks=many(c,'select day,price from weekly where series=? order by day desc limit 18',(r['series'],))
            model=predict(points)
            if model:model.update(basis='daily observations',through=r['day'])
            elif weeks:
                sample=[]
                for w in weeks:
                    if sample and (dt.date.fromisoformat(sample[-1]['day'])-dt.date.fromisoformat(w['day'])).days!=7:break
                    sample.append(w)
                model=predict([w['price'] for w in reversed(sample)])
                if model:model.update(basis='weekly medians',through=weeks[0]['day'])
            markets.append(dict(**r,price=points[-1],forecast=model,age=(today()-dt.date.fromisoformat(r['day'])).days))
        return dict(**data,markets=markets)
def event(c,d,stage,detail=''):
    c.execute('insert into events(deal,state,stamp,detail) values(?,?,?,?)',(d['id'],stage,int(time.time()),detail))
    for u in (d['seller'],d['buyer']):note(c,u,f"Order #{d['id']} · {stage} · {d['kg']} kg {detail}")
def change(path,a):
    u=num(a['user']);op=a['op'];token=a['token']
    need(re.fullmatch('[a-f0-9]{32}',token))
    fp=sha256(json.dumps(a,sort_keys=True).encode()).hexdigest()
    with closing(db(path)) as c,c:
        c.execute('begin immediate')
        if not c.execute('insert or ignore into actions values(?,?)',(token,fp)).rowcount:
            need(one(c,'select fingerprint from actions where token=?',token)['fingerprint']==fp,'Duplicate request differs')
            return
        farmer=one(c,'select role from people where id=?',u)['role']=='Farmer'
        if op=='profile':
            c.execute('update people set name=?,area=? where id=?',(text(a['name']),text(a['area']),u))
        elif op in ('lot','bid'):
            need((op=='lot')==farmer,'Wrong role')
            c.execute('insert into '+('lots' if farmer else 'bids')+'(owner,crop,kg,price) values(?,?,?,?)',(u,text(a['crop']),num(a['kg']),num(a['price'],1,10000000)))
            for r in many(c,"select distinct owner from "+('bids' if farmer else 'lots')+" where lower(crop)=lower(?) and kg>0 and price "+('>=' if farmer else '<=')+"?",(text(a['crop']),a['price'])):
                note(c,r['owner'],'Matching '+op+' · '+text(a['crop']))
        elif op=='stock':
            need(farmer and c.execute('update lots set kg=?,revision=revision+1 where id=? and owner=? and revision=?',(num(a['kg'],0),num(a['lot']),u,num(a['revision'],0))).rowcount,'Refresh before editing available stock')
        elif op=='close':
            need(c.execute('update bids set kg=0,closed=1 where id=? and owner=?',(num(a['bid']),u)).rowcount,'Buyer only')
        elif op=='reserve':
            l=one(c,'select * from lots where id=?',num(a['lot']))
            b=one(c,'select * from bids where id=?',num(a['bid']))
            qty=num(a['kg'])
            need(b['owner']==u and not farmer and l['crop'].casefold()==b['crop'].casefold() and l['price']<=b['price'],'Incompatible offer')
            need(qty<=min(l['kg'],b['kg']),'Insufficient stock or demand')
            c.execute('update lots set kg=kg-?,revision=revision+1 where id=?',(qty,l['id']))
            c.execute('update bids set kg=kg-? where id=?',(qty,b['id']))
            i=c.execute("insert into deals(lot,bid,seller,buyer,kg,amount,state) values(?,?,?,?,?,?,'Reserved')",(l['id'],b['id'],l['owner'],u,qty,qty*l['price'])).lastrowid
            event(c,one(c,'select * from deals where id=?',i),'Reserved')
        elif op=='move':
            d=one(c,'select * from deals where id=?',num(a['deal']))
            old=d['state'];new=a['stage']
            rules={('Reserved','Held'):'buyer',('Reserved','Cancelled'):'buyer',('Reserved','Declined'):'buyer',('Held','Refunded'):'buyer',('Held','Dispatched'):'seller',('Dispatched','Delivered'):'buyer',('Delivered','Settled'):'seller'}
            who=rules.get((old,new))
            need(who and d[who]==u,'Invalid transition or participant')
            detail=text(a['tracking']) if new=='Dispatched' else ''
            c.execute('update deals set state=?,tracking=? where id=?',(new,detail or d['tracking'],d['id']))
            if new in ('Cancelled','Declined','Refunded'):
                c.execute('update lots set kg=kg+?,revision=revision+1 where id=?',(d['kg'],d['lot']))
                c.execute('update bids set kg=kg+? where id=? and closed=0',(d['kg'],d['bid']))
            if new in ('Held','Settled','Refunded'):
                c.execute('insert into ledger(deal,kind,amount) values(?,?,?)',(d['id'],new,d['amount']*(1 if new=='Held' else -1)))
            event(c,d,new,detail)
        elif op=='watch':
            need(a['op2'] in ('above','below'))
            need(c.execute('select 1 from prices where series=?',(a['series'],)).fetchone())
            need(one(c,'select count(*) n from watches where owner=?',u)['n']<100,'Remove a watch before adding another')
            c.execute('insert into watches(owner,series,op,target) values(?,?,?,?)',(u,a['series'],a['op2'],num(a['price'],1,10000000)))
            alerts(c)
        elif op=='remove':
            need(c.execute('delete from watches where owner=? and id=?',(u,num(a['id']))).rowcount)
        elif op=='seen':c.execute('update inbox set seen=1 where owner=?',(u,))
        else:raise ValueError('Unknown request')
