"""Private demo only. Never outputs credentials, cookies, callback URLs or tokens."""
import os,sys,subprocess,json,time,re,secrets,base64,hashlib,fcntl,ipaddress,shutil,tempfile
from pathlib import Path
from urllib.parse import urlsplit,parse_qs,urlencode
import urllib.request as u,urllib.error as err
from html.parser import HTMLParser
from http.cookiejar import CookieJar,DefaultCookiePolicy
import realm
from realm import ISS,ROLES
home=Path('/opt/agri219/identity')
state=home/'state'
name='agri210b-keycloak'
net='agri210b-id'
label='agri.identity'
image='quay.io/keycloak/keycloak:26.8.4'
origin='http://127.0.0.1:18180'
cb='http://127.0.0.1:18130/auth/callback'
oidc=ISS+'/protocol/openid-connect/'
def need(ok,msg):
    if not ok:raise RuntimeError(msg)
def docker(*args,env=None,body=None,optional=False):
    r=subprocess.run(['docker',*args],capture_output=True,text=True,input=body,timeout=300,env={**os.environ,**(env or {})})
    if r.returncode:
        if optional and 'no such' in r.stderr.lower():return ''
        raise RuntimeError('Docker '+args[0]+' failed. '+('Check disk and registry access.' if args[0]=='pull' else 'Check private server state.'))
    return r.stdout.strip()
def inspect(kind,key):
    out=docker(kind,'inspect',key,optional=True)
    return json.loads(out)[0] if out else None
def sql(text):
    return docker('exec','-i','agri-db','psql','-X','-Atq','-U','postgres','-d','postgres','-v','ON_ERROR_STOP=1',body=text+'\n')
def credentials(target):
    realm.generate(target)
    (target/'dbkey').write_text(secrets.token_hex(32))
def network():
    info=inspect('network',net)
    need(info and info['Internal'] and info['Driver']=='bridge' and info['Labels'].get(label)=='b','Unmanaged identity network')
    members={v['Name'] for v in info['Containers'].values()}
    need(members<={name,'agri-db'},'Unexpected identity network member')
    return members
def owned():
    info=inspect('container',name)
    if info:
        need((info['Config']['Labels'] or {}).get(label)=='b' and not info['HostConfig']['PortBindings'] and info['HostConfig']['NetworkMode']==net and info['Config']['Image']==(state/'image').read_text(),'Unexpected identity container')
    return info
def up():
    need(float(Path('/proc/uptime').read_text().split()[0])<6300,'Restart EC2 first. Less than 15 minutes remain.')
    need(subprocess.run(['systemctl','is-active','--quiet','agri-stop.timer']).returncode==0,'Check EC2 timer')
    need(shutil.disk_usage('/').free>3*1024**3,'Need 3 GiB free')
    need((home.parent/'reports/current.json').is_file(),'Check V21.10a')
    db=inspect('container','agri-db')
    need(db and db['State']['Running'] and 'agri-data' in db['NetworkSettings']['Networks'] and not db['HostConfig']['PortBindings'],'Check V21.8 database')
    role=sql("SELECT 1 FROM pg_roles WHERE rolname='agri_kc210b';")
    exists=sql("SELECT 1 FROM pg_database WHERE datname='agri_kc210b';")
    if not state.exists():
        need(not role and not exists and not inspect('container',name),'Existing identity resources without state')
        print('Pulling Keycloak 26.8.4',flush=True)
        docker('pull',image)
        digest=docker('image','inspect','--format','{{index .RepoDigests 0}}',image)
        need(re.fullmatch(r'quay.io/keycloak/keycloak@sha256:[0-9a-f]{64}',digest),'Unexpected image reference')
        tmp=Path(tempfile.mkdtemp(dir=home))
        credentials(tmp)
        (tmp/'image').write_text(digest)
        tmp.rename(state)
    password=(state/'dbkey').read_text()
    need(re.fullmatch('[a-f0-9]{64}',password),'Invalid DB key')
    if not role:sql("CREATE ROLE agri_kc210b LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE PASSWORD '"+password+"';")
    if not exists:sql('CREATE DATABASE agri_kc210b OWNER agri_kc210b;')
    need(sql("SELECT 1 FROM pg_database d JOIN pg_roles r ON d.datdba=r.oid WHERE d.datname='agri_kc210b' AND rolname='agri_kc210b' AND NOT rolsuper;")=='1','Unexpected identity DB owner')
    if not inspect('network',net):docker('network','create','--internal','--label',label+'=b',net)
    if 'agri-db' not in network():docker('network','connect','--alias','identity-db',net,'agri-db')
    item=owned()
    if not item:
        # A private bind directory, readable by Keycloak uid 1000 only inside the container.
        imp=state/'data/import'
        for path in [imp,imp/'agri-v13-realm.json']:os.chown(path,1000,0)
        env=dict(KC_DB='postgres',KC_DB_URL='jdbc:postgresql://identity-db:5432/agri_kc210b',KC_DB_USERNAME='agri_kc210b',KC_DB_PASSWORD=password,
          KC_HOSTNAME=origin,KC_HTTP_ENABLED='true',KC_HTTP_PORT='8080',KC_CACHE='local',
          JAVA_OPTS_APPEND='-XX:ActiveProcessorCount=2 -Xms64m -Xmx512m',KC_BOOTSTRAP_ADMIN_USERNAME='temporary-admin',KC_BOOTSTRAP_ADMIN_PASSWORD=secrets.token_urlsafe(40))
        flags=[v for key in env for v in ('-e',key)]
        docker('run','-d','--name',name,'--network',net,'--pull','never','--label',label+'=b','--memory','1400m',
          '--cap-drop','ALL','--security-opt','no-new-privileges','--restart','on-failure:2','--log-opt','max-size=6m','--log-opt','max-file=2',
          '-v',str(imp)+':/opt/keycloak/data/import:ro',*flags,(state/'image').read_text(),'start','--import-realm',env=env)
    elif not item['State']['Running']:docker('start',name)
    print('Waiting for private identity service',flush=True)
class NoRedirect(u.HTTPRedirectHandler):
    def redirect_request(self,*args):return None
class Cookies(DefaultCookiePolicy):
    def return_ok_secure(self,cookie,request):
        if request.full_url.startswith(ISS+'/') and cookie.domain=='127.0.0.1':return True
        return super().return_ok_secure(cookie,request)
class Form(HTMLParser):
    action=None
    def handle_starttag(self,tag,attrs):
        a=dict(attrs)
        if tag=='form' and a.get('id')=='kc-form-login':self.action=a.get('action')
def client(ip,port=8080):
    op=u.build_opener(u.ProxyHandler({}),NoRedirect(),u.HTTPCookieProcessor(CookieJar(Cookies())))
    def request(url,data=None):
        need(url.startswith(ISS+'/'),'Unexpected login destination')
        req=u.Request(url,data=None if data is None else urlencode(data).encode())
        # Keep logical URL for cookie scoping while connecting to the private bridge IP.
        req.host=ip+':'+str(port)
        req.add_header('Host','127.0.0.1:18180')
        if data is not None:req.add_header('Origin',origin)
        try:r=op.open(req,timeout=10)
        except err.HTTPError as e:r=e
        with r:return r.status,r.headers.get('Location',''),r.read().decode()
    return request
def flow(request,role,password,subject):
    verifier=secrets.token_urlsafe(48)
    challenge=base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest()).decode().rstrip('=')
    nonce,st=secrets.token_urlsafe(24),secrets.token_urlsafe(24)
    params=dict(client_id='agri-browser',response_type='code',redirect_uri=cb,scope='openid',state=st,nonce=nonce,code_challenge_method='S256',code_challenge=challenge)
    status,_,body=request(oidc+'auth?'+urlencode(params))
    form=Form();form.feed(body)
    need(status==200 and form.action and form.action.startswith(ISS+'/login-actions/authenticate?'),'Login form unavailable '+str(status))
    status,loc,_=request(form.action,dict(username=role,password=password,credentialId=''))
    need(status in (302,303) and loc.startswith(cb+'?'),'Login failed for '+role+' HTTP '+str(status))
    q=parse_qs(urlsplit(loc).query)
    need(q.get('state')==[st] and len(q.get('code',[]))==1 and q.get('iss',[ISS])==[ISS],'Unexpected callback')
    grant=dict(client_id='agri-browser',grant_type='authorization_code',redirect_uri=cb,code=q['code'][0],code_verifier=verifier)
    status,_,body=request(oidc+'token',grant)
    need(status==200,'PKCE exchange failed '+str(status))
    tokens=json.loads(body)
    # Diagnostic decoding of a direct token response only. Never authorize application access here.
    def payload(key):
        b=tokens[key].split('.')[1]
        return json.loads(base64.urlsafe_b64decode(b+'='*(-len(b)%4)))
    ident,access=payload('id_token'),payload('access_token')
    for claims in (ident,access):need(claims['iss']==ISS and claims['sub']==subject and claims['azp']=='agri-browser','Issuer or binding mismatch')
    aud=access['aud']
    need(ident['nonce']==nonce and 'agri-read' in ([aud] if isinstance(aud,str) else aud),'Nonce or audience mismatch')
    need(set(access['agri_roles'])&{'agri-'+k for k in ROLES}=={'agri-'+role},'Role mismatch')
    need(request(oidc+'token',grant)[0]==400,'Reused code was not rejected')
def verify(wait=False):
    for i in range(90 if wait else 1):
        item=owned()
        need(item and item['State']['Running'],'Keycloak stopped or absent')
        need(network()=={name,'agri-db'},'Network is incomplete')
        ip=str(ipaddress.IPv4Address(item['NetworkSettings']['Networks'][net]['IPAddress']))
        try:
            status,_,body=client(ip)(ISS+'/.well-known/openid-configuration')
            if status==200:break
        except OSError:pass
        if wait:time.sleep(3)
    else:raise RuntimeError('Discovery unavailable. Check Keycloak startup.')
    doc=json.loads(body)
    need(doc['issuer']==ISS and doc['authorization_endpoint']==oidc+'auth' and doc['token_endpoint']==oidc+'token' and 'S256' in doc['code_challenge_methods_supported'],'Discovery mismatch')
    print('PASS discovery and private network')
    ids=json.loads((state/'bindings.json').read_text())
    users=json.loads((state/'accounts.json').read_text())
    need(len(set(ids.values()))==3,'Duplicate IDs')
    for role in ROLES:
        flow(client(ip),role,users[role],ids[role])
        print('PASS',role,'PKCE, account binding and code reuse rejection')
    print('PASS V21.10b private Keycloak. No host ports published.')
def main(action):
    need(os.geteuid()==0,'Use sudo')
    os.umask(0o077)
    lock=open(home.parent/'lock','a')
    fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
    if action=='up':up();verify(True)
    elif action=='verify':verify()
    elif action=='stop':
        if owned():docker('stop','-t','30',name)
    else:raise RuntimeError('Use up, verify or stop')
if __name__=='__main__':
    try:main(sys.argv[1])
    except Exception as e:sys.exit('STOP '+(str(e) if isinstance(e,RuntimeError) else type(e).__name__))
