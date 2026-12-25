import os,sys,time,hashlib,fcntl,subprocess as sp,tempfile,shutil,json,urllib.request as net
from pathlib import Path
import launch
root=Path('/opt/agri420')
base=Path('/opt/agri361')
drop=Path('/etc/systemd/system/agri361.service.d/99-unified420.conf')
unit='agri361.service'
previous='agri380'
override='[Service]\nExecStart=\nExecStart=/usr/bin/python3 -IB /opt/agri420/launch.py\n'
def check(condition,msg):
    if not condition:raise RuntimeError(msg)
def run(*args):
    p=sp.run(args,capture_output=True,text=True,timeout=90)
    check(p.returncode==0,'Failed '+str(args[0])+' '+str(args[1]))
    return p.stdout.strip()
def ctl(*args):return run('systemctl',*args)
def checkfiles(files):
    for name,s in files.items():
        f=root/name
        check(f.is_file() and not f.is_symlink() and f.read_text()==s,'Dashboard file changed '+name)
    m=json.loads((root/'classes.json').read_text())
    check('Join.class' in m and m=={f.name:hashlib.sha256(f.read_bytes()).hexdigest() for f in root.glob('*.class')},'Class inventory drift')
def ready(new):
    op=net.build_opener(net.ProxyHandler({}))
    for _ in range(22):
        try:
            with op.open('http://127.0.0.1:18360/join/',timeout=3) as r:
                page=r.read()
                if b'Join AgriConnect AI' in page and ((b'V42.0' in page) if new else b'V41.0' in page):return
        except OSError:pass
        time.sleep(1)
    raise RuntimeError('Check member service readiness')
def restart(new):
    ctl('daemon-reload');ctl('restart',unit);ready(new)
def main(action,files):
    with open('/run/agri225.lock','a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        prev=drop.with_name('98-release380.conf')
        check(prev.is_file() and not prev.is_symlink() and prev.read_text()==override.replace('agri420','agri380'),'Check V38 override')
        check(not drop.is_symlink() and (not drop.exists() or drop.read_text()==override),'Unexpected service override')
        global previous
        v408=drop.with_name('99-unified408.conf')
        check(not v408.is_symlink() and (not v408.exists() or v408.read_text()==override.replace('agri420','agri408')),'V40.8 override changed')
        v409=drop.with_name('99-unified409.conf')
        check(not v409.is_symlink() and (not v409.exists() or v409.read_text()==override.replace('agri420','agri409')),'V40.9 override changed')
        previous='agri410'
        v410=drop.with_name('99-unified410.conf')
        check(not v410.is_symlink() and v410.is_file() and v410.read_text()==override.replace('agri420','agri410'),'Requires V41.0')
        if action=='rollback':
            if drop.exists():
                drop.unlink()
                if Path('/run/systemd/system/agri361.service').exists():restart(False)
                else:ctl('daemon-reload')
            print('PASS V42.0 disabled. Profiles, plans and marketplace history retained.');return
        for u in (unit,'agri225.service','agri223.service','agri-stop.timer'):
            ctl('is-active','--quiet',u)
        ctl('is-enabled','--quiet','agri361-boot.service')
        check(hashlib.sha256((base/'Join.java').read_bytes()).hexdigest()=='67db635672a4205b8d605537e178399528db92ff315c29dad9049130c657d627','Check V36.1 source')
        check(hashlib.sha256((base/'jwt.jar').read_bytes()).hexdigest()=='ffd6a3d4652ef4bc0bc3b688d63124e97a5e67f9ddd24a64f236e3c98f64d7c4','Check V36.1 dependency')
        java=launch.current()[0]
        check('AGRI380_GATEWAY=' not in ctl('show',unit,'-p','Environment','--value'),'Requires simulation mode')
        check(not root.is_symlink(),'Invalid directory')
        if root.exists():
            report=(root/'web/reports.json').read_bytes()
            check(hashlib.sha256(report).hexdigest()==(root/'reports.sha256').read_text(),'Market archive drift')
            files['web/reports.json']=report.decode()
            files['reports.sha256']=hashlib.sha256(report).hexdigest()
        else:
            import reports
            market=Path('/opt/agri210c/.local/mandi-v81/report.json')
            check(market.is_file() and not market.is_symlink() and market.stat().st_size<=32000000,'Check mandi report')
            report=reports.make(market.read_text(),files['national.json'])
            files['web/reports.json']=report
            files['reports.sha256']=hashlib.sha256(report.encode()).hexdigest()
        rows=json.loads(files['web/reports.json'])['markets']
        print('PASS',len(rows),'dated mandi series. Latest',max(r['last'] for r in rows))
        check(not root.is_symlink(),'Invalid directory')
        if root.exists():checkfiles(files)
        ready(drop.exists())
        if not drop.exists():check('/opt/'+previous+'/launch.py' in ctl('show',unit,'-p','ExecStart','--value'),'Previous member runtime missing')
        print('PASS V36.1 member service, boot configuration, pinned dependencies and shutdown timer')
        if action in ('diagnose','deploy'):check(float(Path('/proc/uptime').read_text().split()[0])<6000,'Less than 20 minutes remaining')
        if action=='diagnose':return
        if action=='verify' or drop.exists():
            check(drop.exists() and root.exists() and '/opt/agri420/launch.py' in ctl('show',unit,'-p','ExecStart','--value'),'Dashboard inactive')
            print('PASS V42.0 active');return
        check(action=='deploy','Unknown command')
        check(float(Path('/proc/uptime').read_text().split()[0])<6000,'Less than 20 minutes remaining')
        if not root.exists():
            stage=Path(tempfile.mkdtemp(dir='/opt',prefix='stage408-'))
            try:
                for name,s in files.items():
                    p=stage/name;p.parent.mkdir(exist_ok=True)
                    p.write_text(s);p.chmod(0o644)
                (stage/'web').chmod(0o755)
                run(java+'c','--release','21','-proc:none','-encoding','UTF-8','-cp',base/'jwt.jar',stage/'Join.java')
                m={}
                for f in stage.glob('*.class'):
                    f.chmod(0o644);m[f.name]=hashlib.sha256(f.read_bytes()).hexdigest()
                (stage/'classes.json').write_text(json.dumps(m))
                stage.chmod(0o755);stage.rename(root)
            finally:
                if stage.exists():shutil.rmtree(stage)
        checkfiles(files)
        drop.parent.mkdir(exist_ok=True)
        tmp=drop.with_suffix('.tmp')
        tmp.write_text(override);tmp.chmod(0o644);tmp.replace(drop)
        try:restart(True)
        except Exception:
            drop.unlink();restart(False);raise
        print('PASS V42.0 member dashboards installed')
