import tempfile,subprocess as sp,socket,time,urllib.request as net,urllib.error,urllib.parse
from pathlib import Path
import hashlib,sys
jar=Path(sys.argv[1]).resolve()
if hashlib.sha256(jar.read_bytes()).hexdigest()!='ffd6a3d4652ef4bc0bc3b688d63124e97a5e67f9ddd24a64f236e3c98f64d7c4':raise RuntimeError("Expected the pinned V36.1 Nimbus jar")
net.install_opener(net.build_opener(net.ProxyHandler({})))
import os,uuid,statistics
os.environ['AGRI380_ADMIN']=str(uuid.UUID(bytes=hashlib.md5(b'user2').digest(),version=3))
s=Path('Join.java').read_text().replace('Files.createDirectories(dir);init();','''Files.createDirectories(dir);
for(int i=1;i<=4;i++){
 String sub=UUID.nameUUIDFromBytes(("user"+i).getBytes()).toString();
 save(dir.resolve("user"+i+".acct"),List.of("kc361",sub,"pilot",i<=2?"Farmer":i==3?"Consumer":"Business","Fruit","Telugu"));
 sessions.put("sid"+i,new Session("user"+i,sub,"csrf"+i,now()+900,""));
}''')
with tempfile.TemporaryDirectory() as td:
 with socket.socket() as sk:
    sk.bind(('127.0.0.1',0));port=sk.getsockname()[1]
 Path(td,'web').mkdir()
 Path(td,'web','reports.json').write_text('{"markets":[],"test":true}')
 Path(td,'Join.java').write_text(s.replace('18360',str(port)))
 p=sp.Popen(['java','-cp',str(jar),'Join.java'],cwd=td)
 try:
    def call(i,status,action='board',**kw):
        req=net.Request('http://127.0.0.1:%d/join/api'%port,urllib.parse.urlencode(dict({'csrf':'csrf'+str(i),'action':action},**kw)).encode(),headers={'X-Join':'1','Origin':'https://app.agriconnectai.com','Cookie':'__Host-agri361=sid'+str(i)})
        try:r=net.urlopen(req)
        except urllib.error.HTTPError as e:r=e
        assert r.status==status,(r.status,status)
        return r.read().decode()
    for j in range(100):
        try:call(0,401);break
        except urllib.error.URLError:time.sleep(.25)
    call(0,401,'stamp420')
    call(1,400,'stamp420',extra='1')
    assert ':' in call(1,200,'stamp420')
    call(0,401,'insights408')
    call(2,403,'insights408',csrf='csrf1')
    call(1,400,'insights408',owner='user2')
    assert all(call(i,200,'insights408')=='{"markets":[],"test":true}' for i in range(1,5))
    stamp=call(1,200,'stamp420')
    live=Path(td,'web','current.json')
    live.write_text('{"markets":[],"revision":"fixture"}')
    assert call(1,200,'stamp420')!=stamp and call(1,200,'insights408')==live.read_text()
    live.unlink()
    print('PASS reports require bound session, valid CSRF and no user override')
    call(2,403,csrf='csrf1')
    f=dict(item="Millet",detail='',rate='89',kg='6',date='2027-02-01',id='',version='0',view='Farmer')
    a=call(1,200,'put',**f);call(1,409,'put',**f)
    f['id']=a.splitlines()[2].split('\t')[0]
    call(2,404,'put',**f)
    call(2,400,owner='user1')
    assert call(2,200)=='Farmer\n0' and call(1,200)==a
    call(1,200,'publish',view='Farmer',id=f['id'],rev=a.splitlines()[1])
    def market(i):
        return call(i,200,'market',view=['','Farmer','Farmer','Consumer','Business'][i],id='',rev='')
    lot=market(3).splitlines()[1].split('\t')
    import concurrent.futures as cf
    versions={}
    for i,role in [(3,'Consumer'),(4,'Business')]:
        snap=call(i,200,'cartSet',id=lot[1],rev='0',view=role,kg='6')
        versions[i]=snap.splitlines()[-1].split('\t')[1]
    def reserve(i):
        try:
            call(i,200,'checkout',id='',rev=versions[i],view='Consumer' if i==3 else 'Business')
            return 200
        except AssertionError as e:
            assert e.args[0]==(409,200)
            return 409
    with cf.ThreadPoolExecutor(2) as ex:assert sorted(ex.map(reserve,[3,4]))==[200,409]
    before=market(1)
    assert before.count('order\t')==1 and 'Requested' not in market(2)
    buyer=3 if 'Requested' in market(3) else 4
    role='Consumer' if buyer==3 else 'Business'
    key=next(line.split('\t')[1] for line in before.splitlines() if line.startswith('order\t'))
    call(1,200,'accept',id=key,view='Farmer',rev='Requested')
    def duplicate(i,view,action,rev):
        def attempt(_):
            try:
                call(i,200,action,id=key,view=view,rev=rev)
                return 200
            except AssertionError as e:
                assert e.args[0]==(409,200)
                return 409
        with cf.ThreadPoolExecutor(2) as ex:assert sorted(ex.map(attempt,[0,1]))==[200,409]
    call(buyer,403,'pay',view=role,id=key,rev='Accepted-Unpaid',csrf='bad')
    call(buyer,400,'pay',view=role,id=key,rev='Accepted-Unpaid',amount='0')
    duplicate(buyer,role,'pay','Accepted-Unpaid')
    call(1,200,'dispatch',id=key,view='Farmer',rev='Local carrier')
    call(buyer,200,'receive',id=key,view=role,rev='Accepted')
    duplicate(1,'Farmer','refund','Received-Paid')
    call(buyer,200,'dispute',id=key,view=role,rev='Late')
    call(2,200,'resolve',id=key,view='Farmer',rev='Closed by operator')
    call(2,200,'suspend',id=market(1).split('member\t')[1].split('\t')[0],view='Farmer',rev='')
    call(1,401)
    call(2,200,'resume',id=before.split('member\t')[1].split('\t')[0],view='Farmer',rev='')
    print('PASS operator resolution and suspension session invalidation')
    before=market(buyer)
    original=[market(3),market(4)]
    assert before.count('event\t')==2 and 'event\t' not in market(2)
    print('PASS concurrent payment and refund submission and forged amount refusal')
    p.terminate();p.wait()
    p=sp.Popen(['java','-cp',str(jar),'Join.java'],cwd=td)
    # Replace new synthetic bindings with the pre-restart accounts via a stable test subject.
    for j in range(120):
        try:call(0,401);break
        except urllib.error.URLError:time.sleep(.25)
    assert market(buyer)==before and original==[market(3),market(4)]
    def bench(_):
        t=time.monotonic();market(buyer);return (time.monotonic()-t)*1000
    for concurrency in (1,3,8,12):
     with cf.ThreadPoolExecutor(concurrency) as ex:times=sorted(ex.map(bench,range(60)))
     print(f'60 local authenticated market reads, concurrency {concurrency}, median %.1f ms p95 %.1f ms max %.1f ms'%(statistics.median(times),times[56],times[-1]))
    print('PASS concurrent last stock, role isolation, HTTP CSRF, server restart persistence')
 finally:p.terminate();p.wait()
