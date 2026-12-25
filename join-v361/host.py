from pathlib import Path
import os,subprocess as sp,urllib.request as net,urllib.error as err,time,shutil,fcntl
root=Path('/opt/agri361')
conf=Path('/run/agri224/Caddyfile')
unit=Path('/run/systemd/system/agri361.service')
caddy='/opt/agri223/caddy'
route="""    handle /join/* {
        request_body {
            max_size 2KB
        }
        reverse_proxy 127.0.0.1:18360 {
            header_up X-Join-IP {remote_host}
            header_up -Authorization
        }
    }
"""
def need(value,msg):
    if not value:raise RuntimeError(msg)
import ipaddress,sys,hashlib,json,secrets,stat
from urllib.parse import urlencode
sys.path.insert(0,str(Path(__file__).resolve().parent))
import realm
old=Path('/run/agri360')
prev=unit.with_name('agri360.service')
state=Path('/run/agri361')
store=Path('/etc/agri361')
key=store/'key'
boot=Path('/etc/systemd/system/agri361-boot.service')
jar=Path('/opt/agri219/portal210c/jwt.jar')
def need(ok,msg):
    if not ok:raise RuntimeError(msg)
def run(*args):
    proc=sp.run(args,capture_output=True,timeout=75)
    need(proc.returncode==0,'Check '+' '.join(map(str,args[:3])))
    return proc.stdout.decode().strip()
def ctl(*args):return run('systemctl',*args)
def atomic(p,data,mode=0o644):
    tmp=p.with_name(p.name+'.tmp361')
    tmp.write_text(data);tmp.chmod(mode);tmp.replace(p)
def active(service):
    return ctl('show',service,'-p','ActiveState','--value')=='active'
def proxy(ip):
    ip=str(ipaddress.IPv4Address(ip))
    # Only the login endpoints for this client. Never forward a client-supplied path.
    lines=[]
    for i,(path,verb) in enumerate([('protocol/openid-connect/auth','GET'),('login-actions/authenticate','POST'),('login-actions/restart','GET')]):
        uri='/realms/agri-members/'+path
        lines.append('''    @member%d {
        path %s
        method %s
        query client_id=agri-member
    }
    handle @member%d {
        rewrite * %s
        reverse_proxy %s:8080 {
            header_up Host auth.agriconnectai.com
            header_up -Authorization
            header_up -Forwarded
            header_up -X-Forwarded-Prefix
            header_down Set-Cookie "$" "; Secure"
            header_down Cache-Control "no-store"
        }
    }
'''%(i,uri,verb,i,uri,ip))
    return ''.join(lines)
def patch(s,ip):
    mark='    handle /auth/* {'
    other='    @login {'
    need(s.count(mark)==s.count(other)==1 and 'app.agriconnectai.com {' in s and 'auth.agriconnectai.com {' in s and '127.0.0.1:18430' in s and all(v not in s for v in ('/join/','18360','agri-members','@member')),'Unexpected proxy configuration')
    return s.replace(mark,route+mark).replace(other,proxy(ip)+other)
def inspect():
    for svc in ['agri-stop.timer','agri225.service','agri223.service','agri224.service']:
        need(active(svc),'Check '+svc)
    need('/run/agri224/Caddyfile' in ctl('show','agri223.service','-p','ExecStart','--value'),'Check edge service')
    info=json.loads(run('docker','container','inspect','agri210b-keycloak'))[0]
    env=dict(v.split('=',1) for v in info['Config']['Env'] if '=' in v)
    image=Path('/opt/agri219/identity/state/image').read_text().strip()
    need(image.startswith('quay.io/keycloak/keycloak@sha256:') and info['Config']['Image']==image and info['State']['Running'] and not info['HostConfig']['PortBindings'],'Private identity service mismatch')
    need(env.get('KC_DB_URL')=='jdbc:postgresql://identity-db:5432/agri_kc210b' and env.get('KC_HOSTNAME')=='http://127.0.0.1:18180','Private issuer or storage changed')
    ip=ipaddress.IPv4Address(info['NetworkSettings']['Networks']['agri210b-id']['IPAddress'])
    need(ip.is_private and not ip.is_loopback,'Unexpected identity address')
    need(run('docker','exec','agri-db','psql','-XAtq','-U','postgres','-d','agri_kc210b','-c',"SELECT count(*) FROM realm WHERE name='agri-v13'")=='1','Private identity database check')
    return str(ip),env
def checkform(ip):
    url='http://'+ip+':8080/realms/agri-members/protocol/openid-connect/auth?'+urlencode(dict(client_id=realm.client,scope='openid',response_type='code',redirect_uri=realm.cb,prompt='login',state=secrets.token_urlsafe(),nonce=secrets.token_urlsafe(),code_challenge=secrets.token_urlsafe(32),code_challenge_method='S256'))
    with realm.op.open(net.Request(url,headers={'Host':'auth.agriconnectai.com'}),timeout=12) as response:
        body=response.read(150000).decode()
        need(realm.issuer+'/login-actions/authenticate?' in body and 'kc-form-login' in body and 'client_id=agri-member' in body,'Check member form and issuer')
def close():
    if state.exists():
        before=(state/'base').read_text()
        need(conf.read_text() in (before,(state/'live').read_text()),'Edge drift, inspect before closing')
        atomic(conf,before);ctl('restart','agri223.service')
        if unit.exists():
            need(unit.read_text()==(state/'unit').read_text(),'Member unit drift')
            ctl('stop',unit.name);unit.unlink();ctl('daemon-reload')
        shutil.rmtree(state)
    print('PASS member route closed, profiles and realm retained')
def ready():
    for _ in range(20):
        try:
            with realm.op.open('http://127.0.0.1:18360/join/',timeout=2) as r:
                if b'V36.1' in r.read():return
        except OSError:pass
        time.sleep(1)
    raise RuntimeError('Member service readiness')
def main(action):
    if action=='rollback':
        if boot.exists():
            need(boot.read_text()==(root/'boot.service').read_text(),'Startup drift')
            ctl('disable','--now',boot.name);boot.unlink();ctl('daemon-reload')
        close();return
    ip,env=inspect()
    if action=='verify':
        need(conf.read_text()==(state/'live').read_text()==patch((state/'base').read_text(),ip),'Route mismatch')
        need(active(unit.name) and ctl('is-enabled',boot.name)=='enabled','Service inactive')
        ready();checkform(ip)
        print('PASS V36.1 Java, member form, boot setting and shutdown timer');return
    need(action in ('deploy','diagnose','boot'),'Unknown action')
    need(float(Path('/proc/uptime').read_text().split()[0])<6000,'Less than twenty minutes remaining')
    need(not state.exists() and not unit.exists(),'Already active, run verify')
    orig=conf.read_text()
    upgrade=route in orig
    before=orig.replace(route,'')
    if upgrade:
        need(active(prev.name) and prev.read_text()==(old/'unit').read_text() and before==(old/'original').read_text(),'V36.0.1 drift')
    else:need(not prev.exists(),'Check old member service')
    live=patch(before,ip)
    java=next(v.parent for v in Path('/usr/lib/jvm').glob('java-21*corretto*/bin/javac') if v.is_file())
    need(hashlib.sha256(jar.read_bytes()).hexdigest()=='ffd6a3d4652ef4bc0bc3b688d63124e97a5e67f9ddd24a64f236e3c98f64d7c4','JWT dependency mismatch')
    need(shutil.disk_usage('/var/lib').free>1024**3,'Disk space low')
    healthy=run('docker','exec','agri-db','psql','-XAtq','-U','postgres','-d','agri_kc210b','-c',"SELECT count(*) FROM realm WHERE name='agri-members'")
    need(healthy=='0' or key.is_file(),'Member realm present without key')
    need(key.is_file() or 'KC_BOOTSTRAP_ADMIN_PASSWORD' in env,'Private Keycloak setup unavailable')
    if action=='diagnose':
        print('PASS persistent database, pinned Keycloak, JDK, route, timer and upgrade checks');return
    checkunit=(root/'unit').read_text().replace('@JAVA@',str(java/'java')).replace('@IP@',ip)
    need(not boot.exists() or boot.read_text()==(root/'boot.service').read_text(),'Boot definition conflict')
    if action=='deploy':
        shutil.copyfile(jar,root/'jwt.jar');(root/'jwt.jar').chmod(0o644)
        run(java/'javac','-proc:none','--release','21','-encoding','UTF-8','-cp',root/'jwt.jar',root/'Join.java')
        for f in root.glob('*.class'):f.chmod(0o644)
        store.mkdir(mode=0o700,exist_ok=True)
        first=not key.exists()
        if first:atomic(key,secrets.token_hex(32),0o600)
        realm.provision('http://'+ip+':8080',env['KC_BOOTSTRAP_ADMIN_USERNAME'],env['KC_BOOTSTRAP_ADMIN_PASSWORD'],key.read_text(),True,first)
    checkform(ip)
    check=state.with_name('candidate361')
    atomic(check,live,0o600)
    try:run(caddy,'validate','--config',check,'--adapter','caddyfile')
    finally:check.unlink(missing_ok=True)
    need(conf.read_text()==orig,'Edge changed during preparation')
    state.mkdir(mode=0o700)
    for k,v in [('base',before),('live',live),('unit',checkunit)]:atomic(state/k,v,0o600)
    try:
        if upgrade:ctl('stop',prev.name)
        atomic(unit,checkunit);ctl('daemon-reload');ctl('start',unit.name);ready()
        if action=='deploy':
            atomic(boot,(root/'boot.service').read_text())
            ctl('daemon-reload');ctl('enable',boot.name)
        atomic(conf,live);ctl('restart','agri223.service')
        print('PASS V36.1 member route activated')
    except Exception:
        if conf.read_text()==orig and upgrade:
            if unit.exists():
                ctl('stop',unit.name);unit.unlink();ctl('daemon-reload')
            ctl('start',prev.name);shutil.rmtree(state)
        else:close()
        if action=='deploy' and boot.exists():ctl('disable',boot.name)
        raise
if __name__=='__main__':
    try:
        with open('/run/agri225.lock','a') as lock:
            fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
            main(sys.argv[1])
    except Exception as e:
        print('STOP V36.1',str(e)[:110] if isinstance(e,RuntimeError) else type(e).__name__)
        sys.exit(1)
