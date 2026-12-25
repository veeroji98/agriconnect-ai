"""Isolated file and control-flow tests. Docker and systemctl are simulated."""
from pathlib import Path
import tempfile,contextlib,io,json,uuid,sys
from unittest.mock import patch,Mock
sys.path.insert(0,str(Path(__file__).resolve().parent))
import boot as b
import manage
def simulate():
    with tempfile.TemporaryDirectory() as tmp:
        p=Path(tmp)
        unit=p/'agri225.service'
        home=p/'installed'
        state=p/'state'
        secret=p/'private'
        secret.mkdir()
        bindings={k:str(uuid.uuid4()) for k in b.roles}
        (secret/'bindings.json').write_text(json.dumps(bindings))
        live=p/'live'
        live.touch()
        old=p/'app/.local/ownership-v134/drafts'/bindings['farmer']/'Farmer'
        old.mkdir(parents=True)
        name=str(uuid.uuid4())+'.draft'
        (old/name).write_text('Rice\n2')
        fake=Mock(return_value='')
        ids={n:['x','y','z'] for n in b.names}
        with patch.multiple(b,safe_tree=lambda d:b.need(d.stat().st_mode&0o077==0,'permissions'),home=home,unit=unit,state=state,marker=home/'installed.json',timer=Mock(),inventory=Mock(return_value=ids),call=fake,info=Mock(return_value={'State':{'Status':'running'}}),confirm=Mock()),patch.multiple(b.h,drop=live,main=Mock(),secret=secret,work=p/'app'),patch.object(b.shutil,'chown'),contextlib.redirect_stdout(io.StringIO()):
            b.install()
            assert b.load()['bindings']==bindings
            assert (state/'drafts'/bindings['farmer']/'Farmer'/name).read_text()=='Rice\n2'
            assert ('systemctl','enable',unit.name) in [c.args for c in fake.call_args_list]
            assert not any('restart' in c.args for c in fake.call_args_list)
            try:b.install()
            except RuntimeError:pass
            else:raise AssertionError('duplicate install')
            (home/'boot.py').write_text('changed')
            try:b.load()
            except RuntimeError:pass
            else:raise AssertionError('tamper')
            assert live.exists()
        script=manage.package()
        code=script.split("<<'PY225'\n")[1].split('\nPY225')[0]
        import subprocess
        subprocess.run([sys.executable,'-I','-B','-'],cwd=p,input=code,text=True,check=True)
        assert b.manifest(p)==b.manifest(b.src)
    print('PASS SSM bundle round trip, active install, draft snapshot, double-install guard and manifest mismatch')
if __name__=='__main__':simulate()
