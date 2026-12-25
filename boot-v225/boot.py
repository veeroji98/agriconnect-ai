"""V22.5. Bind startup to the existing 12 demo containers. Never start a rollback copy."""
import fcntl,hashlib,json,os,re,shutil,subprocess as sp,sys,time,uuid
from pathlib import Path
src=Path(__file__).resolve().parent
sys.path.insert(0,str(src))
import host224 as h
from host224 import call,docker,info,need
home=Path('/opt/agri225')
unit=Path('/etc/systemd/system/agri225.service')
state=Path('/var/lib/agri225')
marker=home/'installed.json'
roles={'farmer','consumer','business'}
apps='api inventory payment orders relay consumer analytics gateway'.split()
names=['agri-db','agri219-redis','agri219-broker','agri210b-keycloak']+['agri219-'+v for v in apps]
public={h.kc,h.pg}
files=['boot.py','agri225.service','host224.py','adapt.py','checks.py','Caddyfile']
def digest(f):return hashlib.sha256(f.read_bytes()).hexdigest()
def manifest(where):return {f:digest(where/f) for f in files}
def note(s):print('PASS '+s,flush=True)
def safe_tree(d):
    need(not d.is_symlink() and d.is_dir() and d.stat().st_uid==0 and d.stat().st_mode&0o077==0,'Check owner of '+d.name)
def load():
    safe_tree(home)
    safe_tree(state)
    data=json.loads(marker.read_text())
    need(data['files']==manifest(home) and unit.read_bytes()==(home/unit.name).read_bytes(),'Startup files changed')
    return data
def timer():
    call('systemctl','is-active','--quiet','agri-stop.timer')
    need('OnBootSec=2h' in call('systemctl','cat','agri-stop.timer'),'Unexpected shutdown timer')
    need(float(Path('/proc/uptime').read_text().split()[0])<6000,'Less than 20 minutes left. Start a new demo window.')
def network(n):
    obj=json.loads(docker('network','inspect',n))[0]
    need(obj['Internal'] and obj['Driver']=='bridge','Unsafe '+n)
    return {v['Name'] for v in obj['Containers'].values()}
def validate(name,x):
    need(x['Name']=='/'+name and not x['HostConfig']['PortBindings'] and not x['HostConfig']['Privileged'],'Check isolation '+name)
    nets={'agri-data','agri210b-id'} if name=='agri-db' else {'agri210b-id'} if name=='agri210b-keycloak' else {'agri-data'}
    need(set(x['NetworkSettings']['Networks'])==nets,'Wrong network '+name)
    if name.startswith('agri219-'):
        svc=name[8:]
        if svc in apps:
            ref=x['Config']['Image']
            need(re.fullmatch(r'965952693857\.dkr\.ecr\.ap-south-1\.amazonaws\.com/agriconnect/'+svc+'@sha256:[0-9a-f]{64}',ref),'Unpinned '+svc)
        else:
            need(x['Config']['Image']==(h.base/(svc+'.ref')).read_text().strip(),'Digest change '+name)
    return [x['Id'],x['Image'],x['Config']['Image']]
def inventory(live):
    permitted=set(names)|(public if live else set())
    need(set(docker('ps','--format','{{.Names}}').splitlines())<=permitted,'Unexpected running container. Check previous release.')
    need(network('agri-data')<=set(names)-{'agri210b-keycloak'},'Unexpected data network member')
    need(network('agri210b-id')<={'agri-db','agri210b-keycloak'},'Unexpected private identity network member')
    for name in docker('ps','-a','--format','{{.Names}}').splitlines():
        if name.endswith('-prev213'):
            x=info(name)
            need(not x['State']['Running'] and x['HostConfig']['RestartPolicy']['Name']=='no','Previous release must remain stopped with restart=no')
    if live:
        need(network(h.net)==public,'Unexpected demo identity network')
        for name in public:
            obj=info(name)
            need(obj['Config']['Labels'].get('agri.launch')=='224' and not obj['HostConfig']['PortBindings'] and obj['State']['Running'],'Unexpected public demo container')
    return {n:validate(n,info(n)) for n in names}
def mode(x):
    s=x['State']
    if s['Status']=='running':return 'running'
    need(s['Status']=='exited' and s['ExitCode']==0 and not s['OOMKilled'] and not s.get('Error'),'Unclean exit '+x['Name']+'. Inspect manually.')
    return 'start'
def confirm(ids,live):
    need(inventory(live)==ids,'Container identity changed. Review release before enabling.')
    need(all(info(n)['State']['Running'] for n in names),'Private service stopped')
    need(docker('exec','agri219-redis','redis-cli','ping')=='PONG','Redis unavailable')
    note('12 private services, pinned containers and Redis PONG')
def install():
    timer()
    need(not home.exists() and not unit.exists() and not state.exists(),'V22.5 files already exist. Use status.')
    live=h.drop.exists()
    ids=inventory(live)
    for n in names:mode(info(n))
    if live:
        confirm(ids,True)
        h.main('verify')
    else:
        need(not h.run.exists() and not h.unit.exists(),'Partial public install; inspect first')
        need('503' in (h.edge/'Caddyfile').read_text(),'Check underlying preview')
    bindings=json.loads((h.secret/'bindings.json').read_text()) if live else {k:str(uuid.uuid4()) for k in roles}
    need(set(bindings)==roles and len(set(bindings.values()))==3 and all(str(uuid.UUID(v))==v for v in bindings.values()),'Invalid demo IDs')
    os.umask(0o077)
    state.mkdir(mode=0o700)
    home.mkdir(mode=0o700)
    try:
        drafts=state/'drafts'
        drafts.mkdir(mode=0o700)
        if live:
            old=h.work/'.local/ownership-v134/drafts'
            for f in old.glob('*/*/*.draft'):
                rel=f.relative_to(old)
                sub,role,name=rel.parts
                need(bindings.get(role.lower())==sub and str(uuid.UUID(f.stem))==f.stem and f.resolve()==f and f.is_file() and f.stat().st_size<65536,'Check demo drafts')
                dst=drafts/rel
                dst.parent.mkdir(parents=True,exist_ok=True)
                shutil.copyfile(f,dst)
        for f in [drafts,*drafts.rglob('*')]:shutil.chown(f,'agri210c','agri210c')
        for name in files:shutil.copyfile(src/name,home/name)
        data=dict(ids=ids,bindings=bindings,files=manifest(src),boot=Path('/proc/sys/kernel/random/boot_id').read_text())
        marker.write_text(json.dumps(data))
        shutil.copyfile(home/unit.name,unit)
        unit.chmod(0o644)
        load()
        call('systemctl','daemon-reload')
        call('systemctl','enable',unit.name)
        call('systemctl','is-enabled','--quiet',unit.name)
    except Exception:
        if unit.exists():
            call('systemctl','disable',unit.name,optional=True)
            unit.unlink()
        shutil.rmtree(home)
        if state.exists():shutil.rmtree(state)
        raise
    note('V22.5 installed for next boot. Existing sessions unchanged. Two-hour timer retained.')
def recover(ids):
    need(inventory(False)==ids,'Release differs from installation')
    actions={n:mode(info(n)) for n in names}
    for n in names:
        if actions[n]=='start':
            x=info(n)
            need(validate(n,x)==ids[n],'Unexpected container replacement')
            if mode(x)=='start':docker('start',x['Id'])
            note('restored '+n)
        if n=='agri-db':h.wait(lambda:'accepting connections' in docker('exec',n,'pg_isready','-U','postgres'), 'Database not ready',30)
        if n=='agri219-redis':h.wait(lambda:docker('exec',n,'redis-cli','ping')=='PONG','Redis not ready',12)
    confirm(ids,False)
def refresh():
    # Reuse private systemd confinement and credentials. Rewrite only dynamic addresses.
    db=h.endpoint('agri-db','agri-data')
    gate=h.endpoint('agri219-gateway','agri-data')
    kc=h.endpoint('agri210b-keycloak','agri210b-id')
    env=h.base/'portal.env'
    def change(text,k,value):
        out,num=re.subn('(?m)^'+k+'=.*$',k+'='+value,text)
        need(num==1,'Missing or duplicate '+k)
        return out
    settings=change(change(env.read_text(),'PGHOST',db),'AGRI_GATEWAY',gate+':8090')
    for service,ips in [('identity',kc),('portal',gate+' '+db)]:
        f=unit.parent/('agri210c-'+service+'.service')
        text=f.read_text()
        need('IPAddressDeny=any' in text and 'User=agri210c' in text,'Check private unit')
        text=change(text,'IPAddressAllow','localhost '+ips)
        if service=='identity':text=change(text,'Environment','KC_TARGET='+kc)
        h.write(f,text)
    h.write(env,settings,0o600)
    call('systemctl','daemon-reload')
    for service in ('identity','portal'):call('systemctl','restart','agri210c-'+service)
    note('refreshed private service addresses')
def run_check(file):
    r=sp.run([sys.executable,'-B',str(h.base/file),'verify'],cwd=h.base,capture_output=True,timeout=200)
    return r.returncode==0
def boot():
    timer()
    data=load()
    if h.drop.exists():
        need(h.run.exists(),'Incomplete demo')
        confirm(data['ids'],True)
        h.main('verify')
        note('V22.5 already serving')
        return
    need(not h.run.exists() and not h.unit.exists(),'Incomplete previous attempt')
    recover(data['ids'])
    for n in ['reports/reports.py','identity/identity.py']:
        h.wait(lambda:run_check(n),'Private verification failed '+n,5)
        note(n+' verified')
    refresh()
    h.wait(lambda:run_check('portal210c/install.py'),'Private portal verification failed',3)
    note('all private portal roles')
    timer()
    h.main('deploy')
    note('V22.5 startup complete')
def main(action):
    need(os.geteuid()==0,'Root required')
    with open('/run/agri225.lock','a') as lock:
        if action!='status':fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        if action=='install':return install()
        if action=='boot':return boot()
        data=load()
        if action=='disable':
            call('systemctl','disable',unit.name)
            note('startup disabled. Running session and drafts retained.')
            return
        if action=='enable':
            call('systemctl','enable',unit.name)
            note('startup enabled for next boot')
            return
        print('PASS timer',call('systemctl','list-timers','agri-stop.timer','--no-legend','--no-pager'))
        print('PASS startup setting',call('systemctl','is-enabled',unit.name,optional=True))
        print('PASS boot service state',call('systemctl','is-active',unit.name,optional=True))
        print('PASS demo route configured',h.drop.exists(),'new boot since installation',data['boot']!=Path('/proc/sys/kernel/random/boot_id').read_text())
        if action=='verify':
            call('systemctl','is-active','--quiet','agri-stop.timer')
            call('systemctl','is-enabled','--quiet',unit.name)
            need(h.drop.exists(),'Public demo inactive')
            confirm(data['ids'],True)
            h.main('verify')
            note('V22.5 verified')
        elif action=='status':
            for line in call('journalctl','-b','-u',unit.name,'-o','cat','--no-pager','-n','60',optional=True).splitlines():
                if line.startswith(('PASS ','STOP ')):print(line[:165])
        else:raise RuntimeError('Unknown operation')
if __name__=='__main__':
    try:main(sys.argv[1])
    except Exception as exc:
        print('STOP',str(exc)[:150] if type(exc) is RuntimeError else type(exc).__name__,flush=True)
        sys.exit(1)
