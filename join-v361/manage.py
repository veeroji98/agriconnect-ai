import sys,base64,gzip,json,hashlib,time
from pathlib import Path
import realm,host
paths=['Join.java','web/index.html','web/ui.js','web/ui.css','unit','boot.service','realm.py','host.py']
def payload(action):
    files={p:Path(p).read_text() for p in paths}
    for name in ['realm.py','host.py']:compile(files[name],name,'exec')
    if action in ('rollback','verify'):
        return ['python3 -IB /opt/agri361/host.py '+action]
    # Stage only immutable source. The persistent systemd startup reads the same files.
    data=base64.b64encode(gzip.compress(json.dumps(files,sort_keys=True).encode(),mtime=0)).decode()
    script="""import sys,os,gzip,json,base64,runpy,tempfile,shutil
from pathlib import Path
files=json.loads(gzip.decompress(base64.b64decode('%s')))
action='%s'
root=Path('/opt/agri361')
with tempfile.TemporaryDirectory(dir='/run') as td:
    work=Path(td)
    if action=='deploy' and root.exists():
        if root.is_symlink() or any((root/k).read_text()!=v for k,v in files.items()):
            sys.exit('STOP deployment source drift')
    if action=='deploy' and not root.exists():work=Path(tempfile.mkdtemp(dir='/opt',prefix='stage361-'))
    for name,v in files.items():
        p=work/name
        p.parent.mkdir(exist_ok=True)
        p.write_text(v)
        p.chmod(0o644)
    (work/'web').chmod(0o755)
    if action=='deploy':
        if work!=Path(td):work.chmod(0o755);work.rename(root)
        work=root
    sys.argv=[str(work/'host.py'),action]
    runpy.run_path(sys.argv[0],run_name='__main__')
"""%(data,action)
    compile(script,'transfer','exec')
    cmds=["python3 -IB - <<'AGRI361'\n"+script+"\nAGRI361"]
    if len(json.dumps(cmds))>28500:raise RuntimeError('Transfer limit')
    return cmds
def public():
    for url,status,marker in [(realm.app+'/join/',200,b'V36.1'),(realm.app+'/join/ui.js',200,b'Keycloak'),(realm.app+'/join/ui.css',200,b'/*css*/'),(realm.app+'/auth/',200,b'AgriConnect'),(realm.app+'/auth/history',401,b''),(realm.issuer+realm.oidc+'token',404,b''),(realm.origin+'/admin/',404,b''),(realm.origin+'/realms/master/',404,b'')]:
        for _ in range(4):
            try:
                try:r=realm.op.open(url,timeout=10)
                except realm.err.HTTPError as e:r=e
                with r:ok=r.status==status and marker in r.read(180000)
                if ok:break
            except OSError:pass
            time.sleep(2)
        else:raise RuntimeError('Public route '+url.split('.com')[1])
        print('PASS HTTPS',url.split('.com')[1],status)
    req=realm.net.Request(realm.app+'/join/api',data=b'action=begin',headers={'Origin':realm.app,'X-Join':'1','Content-Type':'application/x-www-form-urlencoded'})
    with realm.op.open(req,timeout=10) as r:
        url=r.read(4096).decode()
    realm.check(url.startswith(realm.issuer+realm.oidc+'auth?') and 'code_challenge_method=S256' in url,'Login redirect')
    with realm.op.open(url,timeout=15) as r:
        body=r.read(150000).decode()
        realm.check('kc-form-login' in body and realm.issuer+'/login-actions/authenticate?' in body,'Login form')
        cookies=r.headers.get_all('Set-Cookie',[])
        realm.check(cookies and all('secure' in [v.strip() for v in k.lower().split(';')[1:]] for k in cookies),'Secure member cookies')
    print('PASS public Keycloak member form and cookie policy')
def main(action):
    if action not in ('deploy','diagnose','verify','rollback'):raise RuntimeError('Check operation')
    sys.path.insert(0,str(Path('../portal-v2110c').resolve()))
    import mac
    target=mac.target()
    realm.check(target=='i-0bd3d7e64af4bfc5d','Wrong host')
    mac.run(target,payload(action))
    if action in ('deploy','verify'):
        try:public()
        except Exception:
            if action=='deploy':
                print('STOP external check failed. Closing member route.')
                mac.run(target,payload('rollback'))
            raise
if __name__=='__main__':
    try:main(sys.argv[1])
    except Exception as e:
        print('STOP V36.1',str(e)[:125] if isinstance(e,RuntimeError) else type(e).__name__)
        sys.exit(1)
