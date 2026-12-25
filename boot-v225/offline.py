from pathlib import Path
import tempfile,sys,json,contextlib,io
from unittest.mock import patch,Mock
import boot as b
def reject(f):
    try:f()
    except RuntimeError:return
    raise AssertionError('Expected refusal')
def fixture(n):
    return {'Name':'/'+n,'Id':n,'Image':'img'+n,'Config':{'Image':'965952693857.dkr.ecr.ap-south-1.amazonaws.com/agriconnect/'+n[8:]+'@sha256:'+'a'*64},'HostConfig':{'PortBindings':{},'Privileged':False},'NetworkSettings':{'Networks':{'agri-data':{}}},'State':{'Status':'running','Running':True,'ExitCode':0,'OOMKilled':False,'Error':''}}
def test():
    d=fixture('agri219-api')
    assert b.validate('agri219-api',d)[0]=='agri219-api'
    d['HostConfig']['PortBindings']={'80/tcp':[]}
    reject(lambda:b.validate('agri219-api',d))
    d=fixture('agri219-redis')
    assert b.mode(d)=='running'
    d['State'].update(Status='exited',Running=False)
    assert b.mode(d)=='start'
    d['State']['ExitCode']=1
    reject(lambda:b.mode(d))
    d['State'].update(ExitCode=0,OOMKilled=True)
    reject(lambda:b.mode(d))
    with patch.object(b,'inventory',return_value={'unexpected':1}),patch.object(b,'docker') as docker:
        reject(lambda:b.recover({}))
        docker.assert_not_called()
    with patch.object(b,'docker',return_value='agri219-orders-prev213'):
        reject(lambda:b.inventory(False))
    with patch.object(b,'call',return_value='OnBootSec=3h'):reject(b.timer)
    with tempfile.TemporaryDirectory() as tmp:
        root=Path(tmp)
        ids={'farmer':'f','consumer':'c','business':'b'}
        (root/'installed.json').write_text(json.dumps({'bindings':ids}))
        with patch.multiple(b.h,src=b.src.parent/'portal-v2110c/src',secret=root/'new',here=root),patch.object(b.h.os,'chown'):
            path=b.h.initrealm()
            demo=json.loads(path.read_text())
            assert {u['username']:u['id'] for u in demo['users']}==ids and not demo['registrationAllowed']
            assert (root/'new/accounts.json').stat().st_mode&0o077==0
        with patch.multiple(b.h,drop=root/'drop',unit=root/'unit',run=root/'run',main=Mock()),patch.multiple(b,timer=Mock(),load=Mock(return_value={'ids':{}}),recover=Mock(),refresh=Mock(),run_check=Mock(return_value=True)),contextlib.redirect_stdout(io.StringIO()):
            b.boot()
            b.h.main.assert_called_once_with('deploy')
            b.h.main.reset_mock()
            b.recover.side_effect=RuntimeError('bad inventory')
            reject(b.boot)
            b.h.main.assert_not_called()
        assert 'BindPaths=/var/lib/agri225/drafts' in (b.src/'host224.py').read_text()
    print('PASS clean recovery, crash and OOM refusal, network, timer, role continuity and fail-closed boot path')
