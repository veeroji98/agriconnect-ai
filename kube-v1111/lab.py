"""Single-node AgriConnect training lab. Run through run.sh from the project."""
import base64,json,os,secrets,shutil,socket,subprocess,sys,time
from pathlib import Path
NAME='agri-v111'
NS='agri-lab'
ROOT=Path('.local/kube-v111').resolve()
CONF=ROOT/'config'
ENV=ROOT/'secrets.env'
MARK=ROOT/'namespace.uid'
HERE=Path(__file__).resolve().parent
os.environ.update(KUBECONFIG=str(CONF),KIND_EXPERIMENTAL_PROVIDER='docker')
BASE=['kubectl','--kubeconfig',str(CONF),'--context','kind-'+NAME]
K=BASE+['-n',NS]
DOCS=json.loads((HERE/'workloads.json').read_text())['items']
DEPS={d['metadata']['name']:d for d in DOCS if d['kind']=='Deployment'}
CONTAINERS=[d['spec']['template']['spec']['containers'][0] for d in DEPS.values()]
KEYS=sorted({e['valueFrom']['secretKeyRef']['key'] for c in CONTAINERS for e in c.get('env',[]) if 'valueFrom' in e})
WAVES=['db redis broker payment','api','orders inventory relay','consumer','analytics gateway']

def need(ok,msg):
    if not ok: raise RuntimeError(msg)

def output(*args):
    return subprocess.check_output(args,text=True,timeout=65).strip()

def run(*args):
    subprocess.run(args,check=True)

def check():
    need(len(DEPS)==11 and len(KEYS)==10 and all(d['metadata']['namespace']==NS for d in DOCS),'Check package integrity')
    reports={}
    for name in ('forecast-v8','mandi-v81'):
        data=(Path('.local/docker-v11/reports')/name/'report.json').read_bytes()
        need(0<len(data)<=1000000 and json.loads(data),'Missing or oversized snapshot '+name)
        reports[name]=data.decode()
    need(Path('planner-v9/demo.json').is_file(),'Missing planner-v9/demo.json')
    for tool in ('docker','kind','kubectl'):
        need(shutil.which(tool),'Missing '+tool)
    print('Docker memory %.1f GiB'%(int(output('docker','info','--format','{{.MemTotal}}'))/2**30))
    images=[c['image'] for c in CONTAINERS]
    output('docker','image','inspect','--format','{{.Id}}',*images)
    run('kind','version')
    run('kubectl','version','--client')
    print('PASS 11 local images and both report snapshots. Cluster connectivity and scheduling checked during up.')
    return reports,images

def ports():
    for p in (18090,18095):
        with socket.socket() as s:
            try:s.bind(('127.0.0.1',p))
            except OSError:raise RuntimeError('Port %s busy. Check Docker lab or an existing forward.'%p)

def apply(obj,base=K):
    r=subprocess.run([*base,'apply','--server-side','-f','-'],input=json.dumps(obj),text=True,
                     stderr=subprocess.PIPE,timeout=100)
    if r.returncode:
        raise RuntimeError('Failed to apply lab Secret' if obj['kind']=='Secret' else r.stderr[:400])

def uid():
    return output(*BASE,'get','namespace',NS,'-o','jsonpath={.metadata.uid}')

def guard():
    need(CONF.exists() and MARK.exists() and MARK.read_text().strip() and uid()==MARK.read_text().strip(),
         'Dedicated cluster identity unavailable. Check kind get clusters and .local/kube-v111.')

def create():
    ROOT.mkdir(mode=0o700,exist_ok=True)
    if NAME not in output('kind','get','clusters').splitlines():
        need(not CONF.exists() and not MARK.exists(),'Existing state detected. Check Docker context before making a new lab.')
        run('kind','create','cluster','--name',NAME,'--kubeconfig',str(CONF),'--wait','180s')
        apply(dict(apiVersion='v1',kind='Namespace',metadata=dict(name=NS)),BASE)
        MARK.write_text(uid())
    guard()

def config(reports):
    if not ENV.exists():
        need(not output(*K,'get','secret','lab-keys','--ignore-not-found','-o','name'),'Restore the original local secrets.env')
        with ENV.open('x') as f:
            for key in KEYS:print(key+'='+secrets.token_hex(32),file=f)
    values=dict(l.split('=',1) for l in ENV.read_text().splitlines())
    need(sorted(values)==KEYS and all(len(v)==64 for v in values.values()),'Invalid lab keys')
    apply(dict(apiVersion='v1',kind='Secret',metadata=dict(name='lab-keys',namespace=NS),
               data={k:base64.b64encode(v.encode()).decode() for k,v in values.items()}))
    for name,data in reports.items():
        apply(dict(apiVersion='v1',kind='ConfigMap',metadata=dict(name=name,namespace=NS),data={'report.json':data}))

def forward():
    guard()
    ports()
    print('Keep open. Ctrl+C stops forwarding only.',flush=True)
    run(*K,'port-forward','--address','127.0.0.1','svc/gateway','18090:8090','18095:8095')

def up():
    reports,images=check()
    ports()
    create()
    from native import load_all
    load_all(NAME,images,ROOT)
    config(reports)
    for d in DOCS:
        if d['kind']!='Deployment': apply(d)
    for wave in WAVES:
        for name in wave.split():apply(DEPS[name])
        for name in wave.split():
            run(*K,'rollout','status','deployment/'+name,'--timeout=240s')
    forward()

def verify():
    ready={d['metadata']['name'] for d in json.loads(output(*K,'get','deployments','-o','json'))['items']
           if d.get('status',{}).get('readyReplicas')==1}
    need(set(DEPS)<=ready,'Waiting for '+str(sorted(set(DEPS)-ready)))
    run(sys.executable,'-B',str(HERE/'verify.py'))
    need(output(*K,'exec','deployment/redis','--','redis-cli','ping')=='PONG','Redis failed')
    kafka=[*K,'exec','deployment/broker','--','/opt/kafka/bin/']
    def broker(tool,*args):
        return output(*kafka[:-1],kafka[-1]+tool+'.sh','--bootstrap-server','broker:9092',*args)
    need('agri.orders.v1.dlq' in broker('kafka-topics','--list').splitlines(),'Missing DLQ')
    for _ in range(4):
        lines=broker('kafka-consumer-groups','--describe','--group','agri-forecast-v1','--members')
        if any(l.startswith('agri-forecast-v1') and l.split()[-1]=='3' for l in lines.splitlines()):break
        time.sleep(4)
    else:raise RuntimeError('Consumer assignment pending')
    print('PASS 11 ready deployments, Redis, Kafka DLQ and three assigned partitions')
    import order
    order.main('check')

def main(cmd):
    if cmd=='test':return run(sys.executable,'-B','-m','unittest','discover','-s',str(HERE),'-p','test*.py')
    if cmd=='check':return check()
    if cmd=='up':return up()
    if cmd=='forward':return forward()
    guard()
    if cmd=='status':run(*K,'get','pods,pvc,svc')
    elif cmd=='verify':verify()
    elif cmd in ('demo','order'):
        import order
        order.main('demo' if cmd=='demo' else 'verify')
    elif cmd=='pause':
        for wave in reversed(WAVES):
            run(*K,'scale','--field-manager=kubectl',*['deployment/'+n for n in wave.split()],'--replicas=0')
            for n in wave.split():
                if output(*K,'get','pod','-l','app='+n,'-o','name'):
                    run(*K,'wait','--for=delete','pod','-l','app='+n,'--timeout=100s')
    elif cmd=='logs' and len(sys.argv)==3 and sys.argv[2] in DEPS:
        run(*K,'logs','deployment/'+sys.argv[2],'--tail=40')
    elif cmd=='keys':
        for l in ENV.read_text().splitlines():
            if l.startswith(('V11_FARMER_KEY=','V11_CONSUMER_KEY=','V11_BUSINESS_KEY=')):print(l)
    else:raise RuntimeError('Use check, test, up, forward, status, verify, demo, order, keys, logs SERVICE or pause')

if __name__=='__main__':
    try:main(sys.argv[1] if len(sys.argv)>1 else 'status')
    except KeyboardInterrupt:sys.exit(130)
    except (RuntimeError,ValueError,KeyError,OSError,subprocess.SubprocessError) as e:
        sys.exit('STOP '+str(e)[:230])
