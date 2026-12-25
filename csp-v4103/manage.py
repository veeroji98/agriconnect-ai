import sys,os,json,tempfile,contextlib,io
from pathlib import Path
import repair as r

def command(action):
    if action not in ('diagnose','deploy','verify','rollback'):raise ValueError()
    code=Path('repair.py').read_text()+"""
try:main(%r)
except Exception as e:
    print('STOP V41.0.3',str(e)[:125] if type(e)==RuntimeError else type(e).__name__,flush=True)
    sys.exit(1)
"""%action
    compile(code,'policy','exec')
    cmd="python3 -IB - <<'END4103'\n"+code+"\nEND4103"
    r.need(len(json.dumps(cmd))<28000,'Transfer too large')
    return cmd

def test():
    s='String role="Sign in"; script-src\n        '+r.anchor
    try:r.change(s.replace(r.anchor,'byte[] bytes=template.replace('),True)
    except RuntimeError:pass
    else:raise AssertionError('unrecognized session source accepted')
    edited=r.change(s,True)
    assert r.change(edited,True)==edited and r.change(edited,False)==s
    assert edited.count(r.directive)==1 and "'self'" not in r.directive
    try:r.change(edited.replace('outlook','changed'),True)
    except RuntimeError:pass
    else:raise AssertionError('drift accepted')
    for action in ('deploy','verify','rollback','diagnose'):command(action)
    with tempfile.TemporaryDirectory() as d:
        paths=[Path(d).resolve()/str(i) for i in range(3)]
        for p in paths:p.write_bytes(b'old')
        updates=[(p,b'old',b'new') for p in paths]
        calls=[]
        def restart():calls.append(True)
        def stop():raise ValueError()
        try:
            with contextlib.redirect_stdout(io.StringIO()):r.switch(updates,restart,stop)
        except ValueError:pass
        assert len(calls)==2 and all(p.read_bytes()==b'old' for p in paths)
        r.switch(updates,restart,lambda:None)
        assert len(calls)==3 and all(p.read_bytes()==b'new' for p in paths)
        r.switch([(p,b'new',b'new') for p in paths],restart,lambda:None)
        assert len(calls)==3
    print('PASS V41.0.3 offline policy, repeat, drift, restore and transfer checks')

if __name__=='__main__':
    action=sys.argv[1]
    if not __debug__:sys.exit('STOP assertions required')
    test()
    if action!='test':
        sys.path.insert(0,str(Path('../portal-v2110c').resolve()))
        import mac
        try:
            r.need(mac.aws('sts','get-caller-identity')['Arn']=='arn:aws:iam::965952693857:user/agri-deployer','Check profile')
            iid=mac.target()
            r.need(iid=='i-0bd3d7e64af4bfc5d','Unexpected demo instance')
            mac.run(iid,[command(action)])
        except Exception as e:sys.exit('STOP '+(str(e)[:155] if type(e)==RuntimeError else type(e).__name__))
