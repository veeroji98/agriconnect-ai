import os,pwd,sys,time,subprocess,fcntl,tempfile,uuid
from pathlib import Path
def need(ok,label):
    if not ok:raise RuntimeError(label)
def ctl(*args):
    return subprocess.check_output(['systemctl',*args],text=True,timeout=110).strip()
def prop(name,key):return ctl('show',name,'--property='+key,'--value')
def drill(policy):
    name='agri350-test-'+uuid.uuid4().hex
    unit=Path('/run/systemd/system')/(name+'.service')
    need(not unit.exists(),'Recovery check collision')
    try:
        with unit.open('x') as f:
            f.write("""[Unit]
Description=Isolated AgriConnect retry check
[Service]
Type=simple
DynamicUser=yes
PrivateNetwork=yes
RuntimeDirectory="""+name+"""
RuntimeDirectoryPreserve=restart
ExecStart=/bin/sh -c 'if [ -f /run/"""+name+"""/retry ]; then exec /bin/sleep 50; fi; touch /run/"""+name+"""/retry; exit 1'
"""+policy)
        ctl('daemon-reload')
        ctl('start',unit.name)
        for _ in range(20):
            time.sleep(1)
            if prop(unit.name,'NRestarts')=='1' and prop(unit.name,'ActiveState')=='active':
                time.sleep(1)
                need(prop(unit.name,'ActiveState')=='active' and prop(unit.name,'NRestarts')=='1','Unstable retry')
                print('PASS isolated service recovered once after failure',flush=True)
                return
        raise RuntimeError('Recovery timeout')
    finally:
        subprocess.run(['systemctl','stop',unit.name],timeout=30)
        unit.unlink(missing_ok=True)
        ctl('daemon-reload')
def operate(action,files):
    os.umask(0o077)
    with open('/run/agri225.lock','a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        for unit in ['agri-stop.timer','agri225.service','agri224.service']:
            need(prop(unit,'ActiveState')=='active',unit+' inactive')
        cutoff=prop('agri-stop.timer','NextElapseUSecMonotonic')
        need(float(Path('/proc/uptime').read_text().split()[0])<6000,'Use a fresh demo window')
        base=Path('/etc/systemd/system')
        vault=Path('/var/lib/agri350')
        account=pwd.getpwnam('agri210c')
        items={base/'agri350.service':files['agri350.service'],base/'agri350.timer':files['agri350.timer'],
               base/'agri224.service.d/70-agri350.conf':files['70-agri350.conf'],Path('/opt/agri350/vault.py'):files['vault.py']}
        for p,s in items.items():
            need(p.resolve()==p and (not p.exists() or (p.is_file() and p.stat().st_uid==0 and p.read_text()==s)),'Unexpected file '+str(p))
        if action=='remove':
            if (base/'agri350.timer').exists():ctl('disable','--now','agri350.timer')
            if (base/'agri350.service').exists():ctl('stop','agri350.service')
            for p in items:p.unlink(missing_ok=True)
            ctl('daemon-reload')
            print('PASS V35 timer and restart override removed, snapshots kept')
            return
        if action=='install':
            need(vault.resolve()==vault,'Unexpected vault path')
            if not vault.exists():
                vault.mkdir(mode=0o700)
                os.chown(vault,account.pw_uid,account.pw_gid)
            need(vault.stat().st_uid==account.pw_uid and vault.stat().st_mode&0o077==0,'Vault owner/mode')
            for p,s in items.items():
                p.parent.mkdir(mode=0o755,exist_ok=True)
                if not p.exists():
                    with p.open('x') as f:f.write(s)
                    p.chmod(0o600 if p.suffix=='.py' else 0o644)
            ctl('daemon-reload')
            ctl('enable','--now','agri350.timer')
        need(all(p.is_file() for p in items),'Missing V35 files')
        need(prop('agri350.timer','ActiveState')=='active' and ctl('is-enabled','agri350.timer')=='enabled','Backup timer')
        need(prop('agri224.service','Restart')=='on-failure' and prop('agri224.service','StartLimitBurst')=='4' and prop('agri224.service','RestartUSec')=='5s','Retry policy')
        need(Path('/var/lib/agri225/drafts/exchange341.sqlite').is_file(),'Exchange database missing')
        try:ctl('start','agri350.service')
        except subprocess.CalledProcessError:raise RuntimeError('Snapshot service failed. Check agri350.service')
        need(prop('agri350.service','Result')=='success','Snapshot failure')
        newest=max(vault.glob('snap-*.sqlite'),key=lambda p:p.stat().st_mtime)
        need(0<=time.time()-newest.stat().st_mtime<120,'Snapshot stale')
        subprocess.run(['/usr/bin/python3','-I','-B','/opt/agri350/vault.py','drill'],check=True,timeout=90)
        if action=='verify':drill(files['70-agri350.conf'])
        need(prop('agri-stop.timer','ActiveState')=='active' and prop('agri-stop.timer','NextElapseUSecMonotonic')==cutoff,'Timer changed')
        print('PASS exchange snapshot timer, bounded portal recovery and existing shutdown timer',flush=True)
