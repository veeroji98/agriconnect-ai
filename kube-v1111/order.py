"""Opt-in test fixture for agri-v111. No fallback to native endpoints."""
import os,sys,sqlite3,subprocess,secrets,json,string,urllib.request as u,urllib.error,time,fcntl,re
from pathlib import Path
ROOT=Path('.local/kube-v111')
HERE=Path(__file__).resolve().parent
BASE='http://127.0.0.1:18090'
FLOW=['Reserved','Paid','Dispatched','Delivered']
def require(value,msg):
    if not value:raise RuntimeError(msg)
def dc(*args,script=None):
    from lab import K
    require(args[:2]==('exec','-T'),'Unexpected read command')
    if args[2]=='-e' and args[4:6]==('db','psql'):
        cmd=[*K,'exec','deployment/db','--','env',args[3],*args[5:]]
    elif args[2] in ('payment','consumer') and args[3:5]==('python','-'):
        cmd=[*K,'exec','-i','deployment/'+args[2],'--',*args[3:]]
    else:raise RuntimeError('Unrecognized service')
    return subprocess.check_output(cmd,text=True,input=script,timeout=40,env={k:v for k,v in os.environ.items() if not k.startswith('V11_')}).strip()
def sql(q):
    return json.loads(dc('exec','-T','-e','PGOPTIONS=-c default_transaction_read_only=on -c statement_timeout=5000','db','psql','-XqAt','-v','ON_ERROR_STOP=1','-U','agri','-d','agriconnect_v2','-c',q))
def dbstate():
    return sql("select json_build_array((select coalesce(sum(kg),0) from trade where status='Delivered'),(select count(*) from outbox where processed_at is null))")
class NoRedirect(u.HTTPRedirectHandler):
    def redirect_request(self,*args):return None
def api(role,body=None,path='/api/market'):
    key=keys['V11_'+role.upper()+'_KEY']
    req=u.Request(BASE+path,data=json.dumps(body).encode() if body else None,headers={'Authorization':'Bearer '+key,'Content-Type':'application/json'})
    client=u.build_opener(u.ProxyHandler({}),NoRedirect())
    with client.open(req,timeout=15) as r:return json.load(r)
def dashboard():
    return sum(r['kg'] for r in api('Consumer',path='/api/insights')['rows'])
def scenario(tag,write):
    place='Prakasam Demo '+tag
    def command(role,action,**fields):
        print('V11',role,action,flush=True)
        return api(role,dict(type=action,role=role,key='v11_'+tag+'_'+action,**fields))
    def find(data):
        items=[l for l in data['lots'] if l['place']==place]
        require(len(items)<=1,'Duplicate demo lot. Stopped.')
        return items[0] if items else None
    lot=find(api('Farmer'))
    if not lot and write:lot=find(command('Farmer','list',crop=2,kg=10,grade='A',price=68,place=place))
    require(lot and (lot['crop'],lot['price'],lot['grade'])==(2,68,'A'),'Demo lot missing or changed')
    def current():
        items=[o for o in api('Farmer')['orders'] if o['lot']==lot['id']]
        require(len(items)<=1,'Unexpected orders for this lot')
        if not items:return None
        o=items[0]
        require((o['kg'],o['role'],o['crop'],o['price'])==(10,'Consumer',2,68),'Unexpected demo order')
        return o
    obj=current()
    if not obj and write:
        require(lot['kg']==10 and lot['active'],'Unexpected stock')
        command('Consumer','buy',id=lot['id'],kg=10)
        obj=current()
    require(obj,'No matching V11.1 order')
    order=int(obj['id'])
    require(any(o['id']==order for o in api('Consumer')['orders']),'Demo buyer mismatch')
    deadline=time.monotonic()+75
    sent=set()
    while obj['status']!='Delivered':
        state=obj['status']
        require(write and state in FLOW,'Order is '+state+'. No further changes.')
        require(time.monotonic()<deadline,'Payment still pending. Check status before retrying.')
        if state not in sent and not obj['payment'].startswith('Processing'):
            role,action={'Reserved':('Consumer','pay'),'Paid':('Farmer','ship'),'Dispatched':('Consumer','receive')}[state]
            command(role,action,id=order)
            sent.add(state)
        else:time.sleep(2)
        obj=current()
        require(obj and obj['id']==order,'Order changed')
    require(obj['payment']=='Settled' and [e[0] for e in obj['events']]==FLOW,'Unexpected payment or transitions')
    require(find(api('Farmer'))['kg']==0,'Unexpected remaining stock')
    print('PASS order',order,'· 10 kg foxtail millet · payment settled · stock 0')
    return order
def verify(order):
    q=f"select json_agg(json_build_array(id,event,processed_at is not null) order by id) from outbox where trade_id={int(order)}"
    for i in range(24):
        rows=sql(q) or []
        amount,pending=dbstate()
        if [e[1] for e in rows]==FLOW and all(e[2] for e in rows) and amount==dashboard():break
        time.sleep(2)
    else:raise RuntimeError('Awaiting relay or analytics. Run order again.')
    require(not pending,'Other V11.1 events still pending. Run order again.')
    src=(HERE/'read.py').read_text()
    receipts=json.loads(dc('exec','-T','payment','python','-',str(order),script=src))
    require(receipts==[['pay','HELD',680],['receive','SETTLED',680]],'Check simulator receipts')
    data=json.loads(dc('exec','-T','consumer','python','-',str(order),json.dumps([e[:2] for e in rows]),script=src))
    require(data['total']==amount==dashboard(),'Aggregate mismatch. Recheck after other orders settle.')
    for e,(p,o) in zip(rows,data['positions']):print(e[1],f'· event {e[0]} · P{p} / {o} · acknowledged and applied')
    print('PASS V11.1 simulator receipts, Kafka order, outbox and inbox. Delivered kg:',amount)
def main(cmd):
    global keys
    from lab import guard
    guard()
    keys=dict(l.split('=',1) for l in (ROOT/'secrets.env').read_text().splitlines() if '=' in l)
    before=dashboard();pg,pending=dbstate()
    require(api('Farmer')['role']=='Farmer' and api('Consumer')['role']=='Consumer','Demo identity mismatch')
    print('V11.1 delivered kg · gateway',before,'· PostgreSQL',pg,'· outbox pending',pending)
    if cmd=='check':
        require(before==pg and not pending,'Allow the relay to catch up.')
        print('PASS read-only lab checks. Use demo to create or resume the 10 kg test.')
        return
    with (ROOT/'order-demo.lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        tagfile=ROOT/'order-demo.tag'
        if cmd=='demo' and not tagfile.exists():
            require(before==pg and not pending,'Wait for the existing lab orders to settle.')
            with tagfile.open('x') as f:f.write(''.join(secrets.choice(string.ascii_lowercase) for _ in range(12)))
        require(tagfile.exists(),'No saved test. Use demo first.')
        tag=tagfile.read_text()
        require(re.fullmatch('[a-z]{12}',tag),'Invalid test identifier')
        verify(scenario(tag,cmd=='demo'))
if __name__=='__main__':
    try:main(sys.argv[1])
    except (RuntimeError,ValueError,KeyError,OSError,subprocess.SubprocessError) as e:
        sys.exit('STOP '+str(e)[:220])
