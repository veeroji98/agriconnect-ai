"""Temporary invite-only deployment; never overwrite the original portal or Caddyfile."""
from pathlib import Path
import json,os,sys,shutil,subprocess as sp,fcntl,time,hashlib,secrets,ipaddress,socket,urllib.request,urllib.error
from adapt import patch,narrow,homepage,app,auth,issuer
here=Path(__file__).resolve().parent
base=Path('/opt/agri219')
src=base/'portal210c'
edge=Path('/opt/agri223')
run=Path('/run/agri224')
work=run/'app'
secret=run/'private'
drop=Path('/run/systemd/system/agri223.service.d/224.conf')
unit=Path('/run/systemd/system/agri224.service')
net='agri224-identity'
kc='agri224-keycloak'
pg='agri224-db'
tag='agri.launch=224'
def need(ok,msg):
    if not ok:raise RuntimeError(msg)
def call(*a,env=None,optional=False,timeout=100):
    p=sp.run(a,env={**os.environ,**(env or {})},capture_output=True,text=True,timeout=timeout)
    if p.returncode and not optional:raise RuntimeError('Failed: '+' '.join(str(x) for x in a[:2]))
    return p.stdout.strip()
def write(file,data,mode=0o644):
    file.parent.mkdir(exist_ok=True,parents=True)
    tmp=file.with_name(file.name+'.new')
    tmp.write_text(data)
    tmp.chmod(mode)
    tmp.replace(file)
def docker(*a,**kw):return call('docker',*a,**kw)
def info(name):return json.loads(docker('container','inspect',name))[0]
def endpoint(name,network):
    obj=info(name)
    need(obj['State']['Running'] and not obj['HostConfig']['PortBindings'],'Check private '+name)
    return str(ipaddress.IPv4Address(obj['NetworkSettings']['Networks'][network]['IPAddress']))
def wait(fn,msg,tries=60):
    for _ in range(tries):
        try:
            if fn():return
        except Exception:pass
        time.sleep(2)
    raise RuntimeError(msg)
def initrealm():
    sys.path.insert(0,str(src))
    import realm
    secret.mkdir(mode=0o700)
    realm.generate(secret)
    path=secret/'data/import/agri-v13-realm.json'
    data=narrow(json.loads(path.read_text()))
    # Keep account-to-draft ownership stable while rotating credentials on each boot.
    ids=json.loads((here/'installed.json').read_text())['bindings']
    for user in data['users']:user['id']=ids[user['username']]
    write(secret/'bindings.json',json.dumps(ids),0o600)
    realmfile=secret/'agri-demo-realm.json'
    write(realmfile,json.dumps(data),0o400)
    os.chown(realmfile,1000,0)
    path.unlink()
    (secret/'clients.json').unlink()
    (secret/'accounts.json').chmod(0o600)
    return realmfile
def identity():
    file=initrealm()
    digest=(base/'identity/state/image').read_text().strip()
    need(digest==info('agri210b-keycloak')['Config']['Image'] and digest.startswith('quay.io/keycloak/keycloak@sha256:'),'Keycloak image mismatch')
    dbimage=info('agri-db')['Image']
    if not docker('network','inspect',net,'--format','{{.Id}}',optional=True):
        docker('network','create','--internal','--label',tag,net)
    n=json.loads(docker('network','inspect',net))[0]
    need(n['Internal'] and n['Labels'].get('agri.launch')=='224' and not n['Containers'],'Unexpected identity network')
    flags=['--rm','--network',net,'--label',tag,'--security-opt','no-new-privileges','--log-opt','max-size=5m','--log-opt','max-file=2','--pull','never']
    password=secrets.token_hex(32)
    docker('run','-d','--name',pg,*flags,'--memory','512m','--tmpfs','/var/lib/postgresql/data:rw,size=256m','-e','POSTGRES_PASSWORD','-e','POSTGRES_USER=demo',dbimage,env={'POSTGRES_PASSWORD':password})
    wait(lambda:docker('exec',pg,'pg_isready','-h','127.0.0.1','-U','demo'),'Temporary PostgreSQL unavailable',25)
    env={'KC_DB':'postgres','KC_DB_USERNAME':'demo','KC_DB_PASSWORD':password,'KC_DB_URL':'jdbc:postgresql://'+pg+':5432/demo',
         'KC_HTTP_ENABLED':'true','KC_HOSTNAME':auth,'KC_PROXY_HEADERS':'xforwarded','KC_CACHE':'local',
         'JAVA_OPTS_APPEND':'-XX:ActiveProcessorCount=2 -Xms64m -Xmx512m'}
    docker('run','-d','--name',kc,*flags,'--memory','1400m','--cap-drop','ALL','-v',str(file)+':/opt/keycloak/data/import/agri-demo-realm.json:ro',*[x for k in env for x in ('-e',k)],digest,'start','--import-realm',env=env)
    addr=endpoint(kc,net)
    def ready():
        req=urllib.request.Request('http://'+addr+':8080/realms/agri-demo/.well-known/openid-configuration',headers={'Host':auth[8:],'X-Forwarded-Proto':'https','X-Forwarded-Port':'443','X-Forwarded-Host':auth[8:]})
        with urllib.request.urlopen(req,timeout=3) as r:return json.load(r)['issuer']==issuer
    wait(ready,'Public demo issuer did not become ready',100)
    print('PASS isolated demo realm and HTTPS issuer',flush=True)
    from urllib.parse import urlencode
    from checks import Form
    def form_ready():
        params=urlencode(dict(client_id='agri-browser',response_type='code',redirect_uri=app+'/auth/callback',scope='openid',prompt='login',state=secrets.token_urlsafe(24),nonce=secrets.token_urlsafe(24),code_challenge=secrets.token_urlsafe(32),code_challenge_method='S256'))
        req=urllib.request.Request('http://'+addr+':8080/realms/agri-demo/protocol/openid-connect/auth?'+params,headers={'Host':auth[8:],'X-Forwarded-Proto':'https','X-Forwarded-Port':'443','X-Forwarded-Host':auth[8:]})
        from urllib.request import build_opener,HTTPRedirectHandler,ProxyHandler
        class Fixed(HTTPRedirectHandler):
            def redirect_request(self,*args):return None
        with build_opener(ProxyHandler({}),Fixed()).open(req,timeout=30) as r:
            f=Form();f.feed(r.read().decode())
            return f.action and f.action.startswith(issuer+'/login-actions/authenticate?')
    wait(form_ready,'Keycloak login form unavailable before switch',2)
    print('PASS Keycloak form ready before public switch',flush=True)
    return addr
def portal():
    db=endpoint('agri-db','agri-data')
    gate=endpoint('agri219-gateway','agri-data')
    env=(base/'portal.env').read_text()
    need('PGHOST='+db+'\n' in env and 'AGRI_GATEWAY='+gate+':8090\n' in env,'Refresh private portal addresses first')
    jar=src/'jwt.jar'
    need(hashlib.sha256(jar.read_bytes()).hexdigest()=='ffd6a3d4652ef4bc0bc3b688d63124e97a5e67f9ddd24a64f236e3c98f64d7c4','Unexpected JWT library')
    work.mkdir()
    security=work/'security-v19'
    security.mkdir()
    for f in [src/'ReadApi.java',*(src/'security-v19').iterdir()]:
        if f.suffix in ('.java','.py','.html','.json'):
            rel=f.relative_to(src)
            write(work/rel,patch(rel.as_posix(),f.read_text()))
    jdk=next(p.parent for p in Path('/usr/lib/jvm').glob('java-21*corretto*/bin/javac') if p.is_file())
    (work/'classes').mkdir()
    shutil.copyfile(jar,work/'jwt.jar')
    call(str(jdk/'javac'),'--release','21','-proc:none','-encoding','UTF-8','-cp',str(jar),'-d',str(work/'classes'),str(work/'ReadApi.java'),*map(str,security.glob('*.java')))
    for rel in ['.local/kube-v111/secrets.env','.local/mandi-v81/report.json']:
        write(work/rel,(Path('/opt/agri210c')/rel).read_text(),0o640)
    write(work/'account/bindings.json',(secret/'bindings.json').read_text(),0o640)
    rw=['account/profiles','.local/ownership-v134','.local/onboarding-v142']
    for rel in rw:(work/rel).mkdir(parents=True,exist_ok=True)
    import pwd
    acct=pwd.getpwnam('agri210c')
    for f in [work,*work.rglob('*')]:
        os.chown(f,acct.pw_uid if f.relative_to(work).as_posix() in rw else 0,acct.pw_gid)
        f.chmod(0o750 if f.is_dir() else 0o640)
    conf=Path('/etc/systemd/system/agri210c-portal.service').read_text()
    need('WorkingDirectory=/opt/agri210c' in conf and 'User=agri210c' in conf and 'IPAddressDeny=any' in conf and 'ReadApi account' in conf,'Unexpected private unit')
    conf+='\nBindPaths=/var/lib/agri225/drafts:'+str(work/'.local/ownership-v134/drafts')+'\n'
    (work/'.local/ownership-v134/drafts').mkdir(mode=0o700)
    write(unit,conf.replace('/opt/agri210c',str(work)).replace('private portal','invite-only demo'))
    call('systemctl','daemon-reload')
    call('systemctl','start','agri224.service')
    def ready():
        with urllib.request.urlopen(urllib.request.Request('http://127.0.0.1:18430/auth/',headers={'Host':app[8:]}),timeout=3) as r:
            return b'V22.4' in r.read()
    wait(ready,'Public portal listener failed',15)
    print('PASS separate Java portal on loopback',flush=True)
def expose(addr):
    (run/'site').mkdir(mode=0o755)
    write(run/'site/index.html',homepage((edge/'site/index.html').read_text()))
    write(run/'Caddyfile',(here/'Caddyfile').read_text().replace('KCIP',addr))
    call(str(edge/'caddy'),'validate','--config',str(run/'Caddyfile'),'--adapter','caddyfile')
    drop.parent.mkdir(exist_ok=True,mode=0o755)
    write(drop,'[Service]\nExecStart=\nExecStart=/opt/agri223/caddy run --config /run/agri224/Caddyfile --adapter caddyfile\n')
    call('systemctl','daemon-reload')
    call('systemctl','restart','agri223.service')
    print('PASS Caddy switched to invite-only demo',flush=True)
def rollback():
    if drop.exists():
        need('/run/agri224/Caddyfile' in drop.read_text(),'Unexpected Caddy override')
        drop.unlink()
        call('systemctl','daemon-reload')
        call('systemctl','restart','agri223.service')
    if unit.exists():
        need('WorkingDirectory=/run/agri224/app' in unit.read_text(),'Unexpected portal unit')
        call('systemctl','stop','agri224.service')
        unit.unlink()
        call('systemctl','daemon-reload')
    for name in [kc,pg]:
        if docker('ps','-aq','--filter','name=^/'+name+'$','--filter','label='+tag):
            docker('stop','-t','20',name)
    if docker('network','ls','-q','--filter','name=^'+net+'$','--filter','label='+tag):
        docker('network','rm',net)
    if run.exists() and (run/'.managed').is_file():shutil.rmtree(run)
    print('PASS removed temporary demo; verify original preview',flush=True)
def verify():
    # Route the HTTPS tests over loopback, keeping normal TLS hostname and CA checks.
    original=socket.getaddrinfo
    socket.getaddrinfo=lambda h,*a,**k:original('127.0.0.1' if h in [app[8:],auth[8:],'agriconnectai.com'] else h,*a,**k)
    try:
        wait(lambda:urllib.request.urlopen(app+'/auth/',timeout=4).status==200,'HTTPS portal unavailable',12)
        from checks import verify_roles,keys
        def jwks():
            keys()
            return True
        wait(jwks,'Loopback signing-key route failed',4)
        print('PASS private Keycloak signing keys',flush=True)
        verify_roles(secret)
    finally:socket.getaddrinfo=original
def main(action):
    os.umask(0o022)
    lock=open(base/'lock','a')
    fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
    if action=='rollback':return rollback()
    if action=='verify':return verify()
    need(action=='deploy','Unknown action')
    need(not any(f.exists() for f in [run,unit,drop]),'Already staged. Verify or roll back first')
    for u in ['agri-stop.timer','agri223.service','agri210c-portal','agri210c-identity']:call('systemctl','is-active','--quiet',u)
    need(float(Path('/proc/uptime').read_text().split()[0])<6000,'Under 20 minutes left. Use a fresh demo window')
    need(not docker('ps','-q','--filter','name=prev213'),'Previous release still running')
    need(len(docker('ps','-q').splitlines())==12,'Expected exactly 12 private containers before deploy')
    need('503' in (edge/'Caddyfile').read_text() and 'reverse_proxy' not in (edge/'Caddyfile').read_text(),'Expected V22.3 preview')
    need('agri224' not in call('systemctl','cat','agri223.service'),'Existing Caddy override')
    need('PONG'==docker('exec','agri219-redis','redis-cli','ping'),'Check Redis')
    need(int(Path('/proc/meminfo').read_text().split('MemAvailable:')[1].split()[0])>2400000,'Need 2.4 GB available memory')
    for port in [18430,18481]:
        with socket.socket() as s:s.bind(('127.0.0.1',port))
    run.mkdir(mode=0o755)
    (run/'.managed').touch()
    try:
        addr=identity()
        portal()
        expose(addr)
        verify()
    except BaseException as exc:
        print('STOP Launch check failed.', str(exc)[:145] if type(exc) is RuntimeError else type(exc).__name__, 'Rolling back',flush=True)
        rollback()
        raise
if __name__=='__main__':
    try:main(sys.argv[1])
    except Exception as e:
        print('STOP',str(e)[:145] if type(e) is RuntimeError else type(e).__name__)
        sys.exit(1)
