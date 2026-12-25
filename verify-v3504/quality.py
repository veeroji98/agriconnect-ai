from concurrent.futures import ThreadPoolExecutor
import http.client,time,statistics,threading,secrets,tempfile,os,sqlite3
from pathlib import Path
from contextlib import closing
import vault
def run(call,port,work):
    def raw(data,code,ctype='application/json'):
        c=http.client.HTTPConnection('127.0.0.1',port,timeout=10)
        c.request('POST','/auth/allocate',data,{'Host':'app.agriconnectai.com','Cookie':'__Host-agri_sid='+'s'*43,'Origin':'https://app.agriconnectai.com','Content-Type':ctype,'X-Agri-CSRF':'dummy','X-Agri-Exchange':'341'})
        r=c.getresponse()
        r.read()
        c.close()
        assert r.status==code,(code,r.status)
    raw('{"op":"view","op":"view"}',400)
    raw('{"op":"view","x":NaN}',400)
    raw(' '*4097,413)
    raw('{}',415,'text/plain')
    call('c','lot',400,crop='Rice',kg=2,price=200)
    call('s','stock',400,lot=1,kg=1,revision=999)
    print('PASS duplicate keys, invalid numbers, size, media type, owner and stale revision checks')
    with ThreadPoolExecutor(max_workers=3) as pool:
        def measure(actor):
            start=time.monotonic()
            assert call(actor)['me']['id']=={'s':1,'c':2,'b':3}[actor]
            return round(1000*(time.monotonic()-start))
        times=sorted(pool.map(measure,'scb'*10))
        print('Local Java exchange 30 reads, concurrency 3, median',statistics.median(times),'ms, p95',times[28],'ms, max',times[-1],'ms')
        assert times[28]<3000
        call('s','lot',crop='Race',kg=1,price=10)
        lot=next(x['id'] for x in call('s')['lots'] if x['crop']=='Race')
        for a in 'cb':call(a,'bid',crop='Race',kg=1,price=10)
        bids={a:next(x['id'] for x in call(a)['bids'] if x['crop']=='Race' and x['owner']==i) for a,i in [('c',2),('b',3)]}
        gate=threading.Barrier(2)
        def race(a):
            gate.wait(timeout=10)
            return call(a,'reserve',(200,400),lot=lot,bid=bids[a],kg=1)
        results=list(pool.map(race,'cb'))
        assert sum(x.get('ok')==True for x in results)==1
        view=call('s')
        assert len([d for d in view['deals'] if d['lot']==lot])==1 and next(x['kg'] for x in view['lots'] if x['id']==lot)==0
        print('PASS concurrent reservations for last kg, one winner')
    folder=work/'vault'
    folder.mkdir(mode=0o700)
    db=work/'.local/ownership-v134/drafts/exchange341.sqlite'
    original=vault.digest(db)
    for _ in range(7):vault.operate(db,folder,'backup')
    assert len(list(folder.glob('*.sqlite')))==6
    vault.operate(db,folder,'drill')
    latest=sorted(folder.glob('*.sqlite'))[-1]
    with latest.open('ab') as stream:stream.write(b'corrupt')
    try:vault.operate(db,folder,'drill')
    except RuntimeError as ex:assert str(ex)=='Snapshot checksum'
    else:raise AssertionError('Corruption accepted')
    assert original==vault.digest(db)
    print('PASS retention, corruption refusal and unchanged source')
