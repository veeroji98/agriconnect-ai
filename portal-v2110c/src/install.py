"""Private rehearsal. Run as root from a verified, root-owned source tree."""
import os,sys,subprocess as sp,shutil,time,hashlib,fcntl,socket,ipaddress,pwd,secrets,json,re,urllib.request
from pathlib import Path
base=Path('/opt/agri219')
src=Path(__file__).resolve().parent
dest=Path('/opt/agri210c')
identity=base/'identity/state'
user='agri210c'
def require(ok,msg):
    if not ok:raise RuntimeError(msg)
def call(*args,body=None,timeout=180):
    p=sp.run(args,input=body,capture_output=True,text=True,timeout=timeout)
    if p.returncode:raise RuntimeError('Command failed: '+' '.join(str(x) for x in args[:2])+' '+('check DB access' if body else p.stderr[-190:]))
    return p.stdout.strip()
def endpoint(name,net):
    d=json.loads(call('docker','container','inspect',name))[0]
    require(d['State']['Running'] and not d['HostConfig']['PortBindings'],'Check '+name)
    networks=d['NetworkSettings']['Networks']
    require(net in networks and json.loads(call('docker','network','inspect',net))[0]['Internal'],'Check internal bridge')
    return str(ipaddress.IPv4Address(networks[net]['IPAddress']))
def sql(text):
    return call('docker','exec','-i','agri-db','psql','-X','-U','postgres','-d','agri219','-Atq','-v','ON_ERROR_STOP=1',body=text+'\n')
def database():
    key=base/'portal-reader'
    role=sql("SELECT 1 FROM pg_roles WHERE rolname='agri210c';")
    if not key.exists():
        require(not role,'Existing reader role has no local key')
        key.write_text(secrets.token_hex(32))
    pw=key.read_text()
    require(re.fullmatch('[a-f0-9]{64}',pw),'Check reader file')
    if not role:sql("CREATE ROLE agri210c LOGIN NOINHERIT NOSUPERUSER NOCREATEDB NOCREATEROLE PASSWORD '"+pw+"';")
    require(sql("SELECT 1 FROM pg_roles WHERE rolname='agri210c' AND NOT rolsuper AND NOT rolcreaterole AND NOT rolcreatedb AND NOT rolbypassrls;")=='1','Unexpected reader privileges')
    sql("""BEGIN;
    CREATE SCHEMA IF NOT EXISTS agri210c AUTHORIZATION postgres;
    REVOKE ALL ON SCHEMA agri210c FROM PUBLIC;
    CREATE OR REPLACE VIEW agri210c.principal AS SELECT id,role FROM public.account WHERE email IS NULL AND id=role;
    GRANT USAGE ON SCHEMA agri210c TO agri210c;
    GRANT SELECT ON agri210c.principal TO agri210c;
    GRANT SELECT(id,seller,crop,kg,active) ON public.lot TO agri210c;
    GRANT SELECT(id,buyer,lot,kg,status) ON public.trade TO agri210c;
    GRANT SELECT(id,requester,crop,kg,deadline) ON public.demand TO agri210c;
    GRANT SELECT(id,name) ON public.crop TO agri210c;
    ALTER ROLE agri210c SET default_transaction_read_only=on;
    COMMIT;""")
    return pw
def unit(name,cmd,addresses,extra):
    cfg=f"""[Unit]
Description=AgriConnect private {name}
After=docker.service network-online.target
[Service]
User=agri210c
Group=agri210c
WorkingDirectory=/opt/agri210c
ExecStart={cmd}
UMask=0077
NoNewPrivileges=true
PrivateTmp=true
ProtectHome=true
ProtectSystem=strict
ProtectKernelTunables=true
ProtectControlGroups=true
RestrictSUIDSGID=true
CapabilityBoundingSet=
IPAddressDeny=any
IPAddressAllow=localhost {addresses}
Restart=on-failure
RestartSec=3
{extra}
"""
    Path('/etc/systemd/system/agri210c-'+name+'.service').write_text(cfg)
def wait(url):
    client=urllib.request.build_opener(urllib.request.ProxyHandler({}))
    for _ in range(45):
        try:
            with client.open(url,timeout=3) as r:
                if r.status==200:return
        except OSError:pass
        time.sleep(1)
    raise RuntimeError('Service failed to start on '+url.split('/')[2])
def install():
    require(float(Path('/proc/uptime').read_text().split()[0])<6300,'Less than 15 minutes remain. Restart the demo first.')
    call('systemctl','is-active','agri-stop.timer')
    gate=endpoint('agri219-gateway','agri-data')
    db=endpoint('agri-db','agri-data')
    kc=endpoint('agri210b-keycloak','agri210b-id')
    keys=json.loads((base/'keys.json').read_text())
    reports=json.loads((base/'reports/current.json').read_text())
    require((identity/'bindings.json').is_file(),'Missing identity bindings')
    for port,service in [(18180,'identity'),(18130,'portal')]:
        if sp.run(['systemctl','is-active','--quiet','agri210c-'+service]).returncode!=0:
            with socket.socket() as s:
                s.setsockopt(socket.SOL_SOCKET,socket.SO_REUSEADDR,1)
                s.bind(('127.0.0.1',port))
    print('PASS private targets. Preparing Java 21 and PostgreSQL client',flush=True)
    call('dnf','-y','install','java-21-amazon-corretto-devel','postgresql16',timeout=420)
    jdk=next(p.parent for p in Path('/usr/lib/jvm').glob('java-21*corretto*/bin/javac') if p.is_file())
    jar=src/'jwt.jar'
    checksum='ffd6a3d4652ef4bc0bc3b688d63124e97a5e67f9ddd24a64f236e3c98f64d7c4'
    if not jar.exists():
        call('curl','-q','-fsSL','--proto','=https','--retry','2','-o',str(jar),'https://repo.maven.apache.org/maven2/com/nimbusds/nimbus-jose-jwt/10.11.1/nimbus-jose-jwt-10.11.1.jar')
    require(hashlib.sha256(jar.read_bytes()).hexdigest()==checksum,'Nimbus JAR checksum mismatch')
    classes=src/'classes'
    classes.mkdir(exist_ok=True)
    call(str(jdk/'javac'),'--release','21','-encoding','UTF-8','-proc:none','-cp',str(jar),'-d',str(classes),str(src/'ReadApi.java'),*map(str,(src/'security-v19').glob('*.java')))
    try:acct=pwd.getpwnam(user)
    except KeyError:
        call('useradd','--system','--user-group','--no-create-home','--shell','/sbin/nologin',user)
        acct=pwd.getpwnam(user)
    require(acct.pw_uid!=0 and acct.pw_shell=='/sbin/nologin','Unexpected service account')
    pw=database()
    require(not dest.is_symlink() and (not dest.exists() or (dest.stat().st_uid==0 and (dest/'.managed').exists())),'Unexpected portal path')
    dest.mkdir(exist_ok=True)
    (dest/'.managed').touch()
    def write(rel,value=None,writable=False):
        path=dest/rel
        require(not path.is_symlink(),'Unexpected link')
        if value is None:path.mkdir(exist_ok=True)
        else:path.write_bytes(value if isinstance(value,bytes) else value.encode())
        os.chown(path,acct.pw_uid if writable else 0,acct.pw_gid)
        path.chmod((0o700 if writable else 0o750) if value is None else 0o640)
    for folder in ['.','classes','security-v19','.local','.local/kube-v111','.local/mandi-v81','account']:write(folder)
    for folder in ['account/profiles','.local/ownership-v134','.local/onboarding-v142']:write(folder,writable=True)
    for p in [jar,src/'bridge.py',*classes.glob('*.class'),*(src/'security-v19').glob('*.html'),*(src/'security-v19').glob('*.py')]:
        write(p.relative_to(src),p.read_bytes())
    write('account/bindings.json',(identity/'bindings.json').read_bytes())
    write('.local/mandi-v81/report.json',json.dumps(reports['mandi']))
    write('.local/kube-v111/secrets.env',''.join('V11_'+k+'='+keys[k]+'\n' for k in ['FARMER_KEY','CONSUMER_KEY','BUSINESS_KEY']))
    env=base/'portal.env'
    env.write_text(f'AGRI_GATEWAY={gate}:8090\nPGHOST={db}\nPGDATABASE=agri219\nPGUSER=agri210c\nPGPASSWORD={pw}\nPGCONNECT_TIMEOUT=4\n')
    env.chmod(0o600)
    unit('identity','/usr/bin/python3 -I -B bridge.py',kc,'Environment=KC_TARGET='+kc)
    unit('portal',f'{jdk}/java -Xmx256m -XX:ActiveProcessorCount=2 -Dfile.encoding=UTF-8 -cp classes:jwt.jar ReadApi account',gate+' '+db,
         'EnvironmentFile=/opt/agri219/portal.env\nReadWritePaths=/opt/agri210c/account/profiles /opt/agri210c/.local/ownership-v134 /opt/agri210c/.local/onboarding-v142')
    call('systemctl','daemon-reload')
    call('systemctl','restart','agri210c-identity')
    wait('http://127.0.0.1:18180/realms/agri-v13/.well-known/openid-configuration')
    call('systemctl','restart','agri210c-portal')
    wait('http://127.0.0.1:18130/auth/')
    print('PASS Java portal and private login listeners',flush=True)
def main(action):
    os.umask(0o077)
    require(os.geteuid()==0,'Use sudo')
    lock=open(base/'lock','a')
    fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
    if action=='stop':
        call('systemctl','stop','agri210c-portal','agri210c-identity')
        return
    require(action in ('up','verify'),'Use up, verify or stop')
    if action=='up':install()
    result=sp.run(['/usr/bin/python3','-B',str(src/'verify.py')],cwd=src,timeout=180,capture_output=True,text=True)
    for line in result.stdout.splitlines():
        if line.startswith(('PASS','STOP')):print(line[:160])
    require(result.returncode==0,'Portal checks failed')
if __name__=='__main__':
    try:main(sys.argv[1])
    except Exception as e:sys.exit('STOP '+(str(e) if isinstance(e,RuntimeError) else type(e).__name__))
