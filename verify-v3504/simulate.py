"""Exercise the operations installer in a temporary filesystem with a mock service manager."""
import os,tempfile,types
from pathlib import Path
from unittest.mock import patch
import operations as ops
def run():
    files={p.name:p.read_text() for p in map(Path,['agri350.service','agri350.timer','70-agri350.conf','vault.py'])}
    with tempfile.TemporaryDirectory() as tmp:
        base=Path(tmp).resolve()
        def path(name):return base/name.lstrip('/')
        for name in ['/opt','/var/lib/agri225/drafts','/proc','/run/systemd/system','/etc/systemd/system']:
            path(name).mkdir(parents=True,exist_ok=True)
        path('/proc/uptime').write_text('200 42')
        path('/var/lib/agri225/drafts/exchange341.sqlite').touch()
        calls=[]
        def ctl(*args):
            calls.append(args)
            if args==('start','agri350.service'):path('/var/lib/agri350/snap-1.sqlite').touch()
            if args[0]=='is-enabled':return 'enabled'
            if args[0]=='show':
                return dict(ActiveState='active',NextElapseUSecMonotonic='2h',Restart='on-failure',StartLimitBurst='4',RestartUSec='5s',Result='success',NRestarts='1')[args[2].split('=')[1]]
        code=Path('operations.py').read_text().replace('def operate(', 'def simulated(').replace("open('/run/agri225.lock'","open(path('/run/agri225.lock')").replace('st_uid==0','st_uid==os.getuid()')
        scope={'path':path}
        exec(code,scope)
        scope.update(Path=path,ctl=ctl,subprocess=types.SimpleNamespace(run=lambda *a,**kw:None),time=types.SimpleNamespace(time=ops.time.time,sleep=lambda t:None),pwd=types.SimpleNamespace(getpwnam=lambda n:types.SimpleNamespace(pw_uid=os.getuid(),pw_gid=os.getgid())))
        mask=os.umask(0o077)
        try:
            with patch.object(os,'chown'):
                for a in ['install','install','verify']:scope['simulated'](a,files)
                p=path('/etc/systemd/system/agri350.timer')
                p.write_text('local customisation')
                try:scope['simulated']('install',files)
                except RuntimeError as e:assert 'Unexpected file' in str(e)
                else:raise AssertionError('Accepted timer drift')
                p.write_text(files[p.name])
                scope['simulated']('remove',files)
                assert not p.exists() and path('/var/lib/agri350/snap-1.sqlite').exists()
                assert all('agri-stop.timer' not in c or c[0]=='show' for c in calls)
        finally:os.umask(mask)
        print('PASS simulated operations lifecycle, drift refusal and shutdown isolation')
if __name__=='__main__':run()
