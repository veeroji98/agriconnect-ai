import fcntl,hashlib,json,os,secrets,signal,socket,subprocess,sys,tempfile,time
from pathlib import Path
BASE=Path('accounts-v132').resolve()
sys.path.insert(1,str(BASE))
OUT=Path('.local/security-v19/classes').resolve()
from realm import ISS
from verify import verify,client
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'kube-v1111'))
import lab,order
ROOT=Path('.local/accounts-v132').resolve()
VERSION='26.8.4'
KC='keycloak-'+VERSION
ACTIVE=ROOT/'active'
def download(name,resource,sha):
    dest=ROOT/name
    if dest.is_file() and hashlib.sha256(dest.read_bytes()).hexdigest()==sha:return dest
    cached=Path('.local/identity-v13')/name
    if cached.is_file() and hashlib.sha256(cached.read_bytes()).hexdigest()==sha:return cached.resolve()
    tmp=dest.with_suffix('.partial')
    lab.run('curl','-q','-fL','--proto','=https','--retry','2','--max-time','600','https://repo.maven.apache.org/maven2/'+resource,'-o',str(tmp))
    if hashlib.sha256(tmp.read_bytes()).hexdigest()!=sha:raise RuntimeError('Unexpected checksum for '+name)
    tmp.replace(dest)
    return dest
def prepare(starting):
    for port in ((18180,18130) if starting else ()):
        with socket.socket() as s:
            s.setsockopt(socket.SOL_SOCKET,socket.SO_REUSEADDR,1)
            s.bind(('127.0.0.1',port))
    zipfile=download('kc.zip',f'org/keycloak/keycloak-quarkus-dist/{VERSION}/keycloak-quarkus-dist-{VERSION}.zip','4e9aad1a4beed29335f2b4e0880cbf63409c9e87ec99ae2de89a44870e88b1d0')
    jar=download('jwt.jar','com/nimbusds/nimbus-jose-jwt/10.11.1/nimbus-jose-jwt-10.11.1.jar','ffd6a3d4652ef4bc0bc3b688d63124e97a5e67f9ddd24a64f236e3c98f64d7c4')
    OUT.mkdir(parents=True,exist_ok=True)
    lab.run('javac' ,'--release','21','-proc:none','-cp',str(jar),'-d',str(OUT),str(BASE/'ReadApi.java'),str(HERE/'Membership.java'),str(HERE/'MembershipTest.java'),str(HERE/'Insights.java'),str(HERE/'PaidBudget.java'),str(HERE/'PaidBudgetTest.java'),str(HERE/'Research.java'),str(HERE/'ResearchTest.java'),str(HERE/'Demand.java'),str(HERE/'DemandTest.java'),str(HERE/'Orders.java'),str(HERE/'OrdersTest.java'),str(HERE/'Market.java'),str(HERE/'MarketTest.java'),str(HERE/'Records.java'),str(HERE/'Drafts.java'),str(HERE/'DraftTest.java'),str(HERE/'Portal.java'))
    lab.run('java','-cp',str(OUT)+os.pathsep+str(jar),'DraftTest')
    lab.run('java','-cp',str(OUT)+os.pathsep+str(jar),'MarketTest')
    lab.run('java','-cp',str(OUT)+os.pathsep+str(jar),'MembershipTest')
    lab.run('java','-cp',str(OUT)+os.pathsep+str(jar),'OrdersTest')
    lab.run('java','-cp',str(OUT)+os.pathsep+str(jar),'DemandTest')
    lab.run('java','-cp',str(OUT),'PaidBudgetTest')
    lab.run('java','-cp',str(OUT),'ResearchTest')
    lab.run('python3','-B',str(HERE/'test_research.py'))
    lab.run('python3','-B',str(HERE/'test_vectors.py'))
    print('PASS dependency checksums and Java compilation',flush=True)
    return zipfile,jar
def baseline():
    order.main('check')
    import records
    return records.baseline()
def wait_ready(p,url,timeout):
    end=time.monotonic()+timeout
    while time.monotonic()<end:
        if p.poll() is not None:raise RuntimeError('Process stopped during startup. Inspect local logs.')
        try:
            with client.open(url,timeout=3) as r:
                if json.load(r)['issuer']==ISS:return
        except OSError:time.sleep(1)
    raise RuntimeError('Keycloak readiness timeout')
def start(zipfile,jar,ai=False):
    home=ROOT/KC
    if not (home/'initialized').is_file():
        raise RuntimeError('Existing initialized V13.2 realm required')
    for name in ('accounts.json','clients.json','bindings.json'):
        if not (home/name).is_file():raise RuntimeError('Incomplete persistent realm. Restore your V13.2 directory.')
    if not (home/'data/h2/keycloakdb.mv.db').exists():
        raise RuntimeError('Persistent Keycloak database missing. Restore the V13.2 directory.')
    env={k:v for k,v in os.environ.items() if not k.startswith(('KC_','JAVA_OPTS'))}
    env.update(
               JAVA_OPTS_APPEND='-XX:ActiveProcessorCount=2 -Xmx512m -Xms64m -XX:TieredStopAtLevel=1')
    key=''
    if ai:
        from secret_input import mounted,prompt
        key=mounted(os.environ.get('AGRI_AI_KEY_FILE',''),HERE.parent) if ai=='file' else prompt()
        ai=True
    jobs=[]
    try:
        with (ROOT/'keycloak.log').open('w') as log:
            jobs.append(subprocess.Popen(['bash',str(home/'bin/kc.sh'),'start-dev','--http-host','127.0.0.1','--http-port','18180','--hostname','http://127.0.0.1:18180'],env=env,stdout=log,stderr=subprocess.STDOUT,start_new_session=True))
        print('Waiting for Keycloak. Log at .local/accounts-v132/keycloak.log',flush=True)
        wait_ready(jobs[0],ISS+'/.well-known/openid-configuration',360)
        jobs.append(subprocess.Popen(['java','-Xmx96m','-Dagri.generate='+str(ai).lower(),'-cp',str(OUT)+os.pathsep+str(jar),'ReadApi',str(home)],stdin=subprocess.PIPE,start_new_session=True))
        jobs[1].stdin.write((key+'\n').encode())
        jobs[1].stdin.close()
        key=''
        for _ in range(45):
            if jobs[1].poll() is not None:raise RuntimeError('Java API startup failed')
            try:
                with socket.create_connection(('127.0.0.1',18130),timeout=1):break
            except OSError:time.sleep(1)
        else:raise RuntimeError('Java API did not start')
        ACTIVE.write_text(str(home))
        verify(home,baseline())
        print('Open http://127.0.0.1:18130/auth/ • Keep this terminal open. Ctrl+C stops V19.',flush=True)
        while all(p.poll() is None for p in jobs):time.sleep(1)
        raise RuntimeError('A V13 process ended')
    finally:
        ACTIVE.unlink(missing_ok=True)
        for p in reversed(jobs):
            if p.poll() is None:
                try:os.killpg(p.pid,signal.SIGTERM)
                except ProcessLookupError:pass
                try:p.wait(15)
                except subprocess.TimeoutExpired:p.kill();p.wait()
def stop(*_):raise KeyboardInterrupt
if __name__=='__main__':
    signal.signal(signal.SIGTERM,stop);signal.signal(signal.SIGHUP,stop)
    ROOT.mkdir(parents=True,exist_ok=True,mode=0o700)
    try:
        cmd=sys.argv[1]
        if cmd in ('verify','accounts'):
            if not ACTIVE.exists():raise RuntimeError('Start V13 first')
            home=Path(ACTIVE.read_text()).resolve()
            if home.parent!=ROOT or home.name!=KC:raise RuntimeError('Unknown runtime')
            if cmd=='accounts':
                if not sys.stdout.isatty():raise RuntimeError('Display demo credentials only in an interactive terminal')
                print('Local demo credentials. Do not share or paste this output.')
                for username,password in json.loads((home/'accounts.json').read_text()).items():
                    print(username,password)
            else:
                verify(home,baseline())
                print('Saved personal profiles',len(list((home/'profiles').glob('*.json'))))
        elif cmd in ('check','start','start-ai','start-file'):
            with (ROOT/'lock').open('a') as lock:
                fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
                baseline()
                paths=prepare(cmd!='check')
                if cmd!='check':start(*paths,ai='file' if cmd=='start-file' else cmd=='start-ai')
        else:sys.exit('Use check, start, start-ai, start-file, accounts or verify')
    except KeyboardInterrupt:print('Stopped V19')
    except (OSError,KeyError,ValueError,RuntimeError,subprocess.SubprocessError) as e:sys.exit('STOP '+str(e)[:180])
