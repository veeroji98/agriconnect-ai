import sys,tempfile,types
from pathlib import Path
import launcher,theme,host
def run(assets):
    sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'boot-v2251'))
    import update
    theme.need,theme.digest=host.need,host.digest
    fake=types.SimpleNamespace(narrow=lambda d:d,docker=lambda *a,**kw:(a,kw))
    launcher.attach(fake)
    assert fake.narrow(dict(realm='agri-demo',registrationAllowed=False))==dict(realm='agri-demo',registrationAllowed=False,loginTheme='agriconnect235')
    args=('run','-d','--name','agri224-keycloak','--rm','image','start','--import-realm')
    assert fake.docker(*args,env={})==(args[:-3]+('-v',launcher.mount)+args[-3:],dict(env={}))
    private=(*args[:3],'agri210b-keycloak',*args[4:])
    assert fake.docker(*private)==(private,{})
    with tempfile.TemporaryDirectory() as td:
        home=Path(td).resolve()
        folder=home/'conf'
        folder.mkdir()
        (folder/'51-reports.conf').write_text(update.conf)
        (home/'boot2251.py').write_text(update.src)
        def stage(act):
            def current():
                return sorted(folder.glob('*.conf'))[-1].read_text().replace('/opt/agri225',str(home))
            return theme.stage(home,folder,assets,act,lambda:None,current)
        assert not stage('diagnose')
        assert not (home/'theme235').exists() and not (folder/'60-login235.conf').exists()
        assert not stage('deploy')
        assert stage('diagnose')
        assert stage('deploy') and stage('verify')
        assert stage('rollback') and not stage('rollback')
        assert not (folder/'60-login235.conf').exists()
        assert (folder/'51-reports.conf').read_text()==update.conf
        (home/'launcher235.py').write_text('other')
        try:stage('deploy')
        except RuntimeError:pass
        else:raise AssertionError('Unrecognised file overwritten')
    print('PASS demo-only mount, realm, startup override, repeat staging, rollback and drift refusal')
