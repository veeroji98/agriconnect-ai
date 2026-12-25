from pathlib import Path
import manage,hashlib,tempfile,types,json,subprocess as sp,sys,re
import reports
if not __debug__:sys.exit('Enable assertions')
sample=json.loads(Path('fixture.json').read_text())['markets']
def report():
    row=dict(sample[0],customer='DO NOT IMPORT')
    out=reports.make(json.dumps({'rows':[row]}),Path('national.json').read_text())
    assert 'DO NOT IMPORT' not in out
    for extra in ({'last':'9999-01-01'},{'price':-5},{'price':float('nan')}):
        try:reports.make(json.dumps({'rows':[dict(row,**extra)]}),'[]')
        except ValueError:pass
        else:raise AssertionError()
    print('PASS report field allowlist, dates and prices')
def transport():
    with tempfile.TemporaryDirectory() as d:
        for action in ['diagnose','deploy','rollback','verify']:
            cmds=manage.payload(action)
            for command in cmds:
                assert len(json.dumps(command))<27000
                script=command.split('\n',1)[1].rsplit('\n',1)[0].replace('/run/unified410-',d+'/transfer-')
                if command==cmds[-1]:
                    script=script[:script.index('    for name in')]+'    assert files==expected\nfinally:\n    shutil.rmtree(p)'
                exec(script,dict(expected={k:Path(k).read_text() for k in manage.files}))
        print('PASS SSM reconstruction for all commands')
def lifecycle(prior):
    with tempfile.TemporaryDirectory() as tmp:
        d=Path(tmp);drop=d/'config/99-unified410.conf';drop.parent.mkdir()
        old=d/'base';old.mkdir()
        for k in ('Join.java','jwt.jar'):(old/k).write_text('fake')
        rep=d/'source';rep.write_text(json.dumps({'rows':sample}))
        up=d/'uptime';up.write_text('6000')
        src=Path('host.py').read_text()
        for orig,path in [('/proc/uptime',up),('/run/agri225.lock',d/'lock'),('/run/systemd/system/agri361.service',rep),('/opt/agri210c/.local/mandi-v81/report.json',rep),('/opt',d)]:
            src=src.replace(repr(orig),repr(str(path)))
        src=re.sub("=='[0-9a-f]{64}'","=="+repr(manage.sha(b'fake')),src)
        scope={};exec(src,scope)
        events=[]
        def ctl(*args):
            if 'ExecStart' in args:return '/opt/agri410/launch.py' if drop.exists() else '/opt/'+prior+'/launch.py'
            return ''
        def compilejava(*args):
            assert args[0]=='javac'
            Path(args[-1]).with_suffix('.class').write_bytes(b'fixture')
        scope.update(base=old,root=d/'candidate',run=compilejava,drop=drop,launch=types.SimpleNamespace(current=lambda:['java']),ctl=ctl,ready=lambda new:None,restart=events.append)
        drop.with_name('98-release380.conf').write_text(scope['override'].replace('agri410','agri380'))
        if prior=='agri409':drop.with_name('99-unified409.conf').write_text(scope['override'].replace('agri410','agri409'))
        if prior=='agri408':
            drop.with_name('99-unified408.conf').write_text(scope['override'].replace('agri410','agri408'))
        def issue(a):
            scope['main'](a,{k:Path(k).read_text() for k in manage.files if k!='host.py'})
        def refuse(why):
            try:issue('deploy')
            except RuntimeError as e:assert why in str(e),str(e);return
            raise AssertionError('Expected refusal')
        refuse('20 minutes');up.write_text('400')
        issue('diagnose');issue('deploy');issue('deploy');issue('verify')
        assert scope['previous']==prior
        assert events==[True]
        drop.write_text('drift');refuse('override');drop.write_text(scope['override'])
        issue('rollback');assert not drop.exists() and events==[True,False]
        def fail(new):
            if new:raise RuntimeError('boot failure')
            events.append(False)
        scope['restart']=fail;refuse('boot failure')
        assert not drop.exists() and events==[True,False,False]
        print('PASS simulated cutoff, install, repeat, drift, rollback and restart failure')
if __name__=='__main__':
    for f in Path('.').glob('*.py'):compile(f.read_text(),str(f),'exec')
    report();transport();lifecycle('agri380');lifecycle('agri408');lifecycle('agri409')
