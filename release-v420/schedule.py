"""Manage the market reader on the existing host. No AWS resources are provisioned."""
from pathlib import Path
from remote import run,need
import sys,hashlib
def script(action):
    need(action in ('schedule','unschedule','status'))
    pins={name:hashlib.sha256(Path(name).read_bytes()).hexdigest() for name in ('agri420sync.service','agri420sync.timer','reports.py','feed.py','national.json')}
    return 'action='+repr(action)+'\npins='+repr(pins)+'\n'+r'''
from pathlib import Path
import os,hashlib,fcntl,subprocess as sp,tempfile
root=Path('/opt/agri420')
folder=Path('/etc/systemd/system')
lock=open('/run/agri225.lock','a')
fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
def check(b):
    if not b:raise SystemExit(1)
def ctl(*args):
    return sp.check_output(['systemctl',*args],text=True,timeout=60).strip()
def valid(p):
    return p.resolve()==p and p.is_file() and p.stat().st_uid==0 and not p.stat().st_mode&0o022 and hashlib.sha256(p.read_bytes()).hexdigest()==pins[p.name]
units=[folder/n for n in pins if n.startswith('agri420sync.')]
for u in units:
    check(not u.is_symlink() and (not u.exists() or valid(u)))
if action=='unschedule':
    if units[1].exists():ctl('disable','--now',units[1].name)
    if units[0].exists():ctl('stop',units[0].name)
    for u in units:u.unlink(missing_ok=True)
    ctl('daemon-reload')
    print('PASS market timer removed')
else:
    check(all(valid(root/n) for n in pins))
    check('/opt/agri420/launch.py' in ctl('show','agri361.service','-p','ExecStart','--value'))
    ctl('is-active','--quiet','agri-stop.timer')
    if action=='schedule':
        for u in units:
            if u.exists():continue
            with tempfile.NamedTemporaryFile(dir=folder) as tmp:
                tmp.write((root/u.name).read_bytes());tmp.flush();os.fchmod(tmp.fileno(),0o644)
                os.link(tmp.name,u)
        ctl('daemon-reload')
        ctl('start',units[0].name)
        ctl('enable','--now',units[1].name)
    for u in units:
        check(valid(u) and ctl('show',u.name,'-p','FragmentPath','--value')==str(u))
    ctl('is-active','--quiet',units[1].name)
    ctl('is-enabled','--quiet',units[1].name)
    check(ctl('show',units[0].name,'-p','Result','--value')=='success')
    check((root/'web/current.json').is_file())
    print('PASS current market snapshot, service and timer')
'''
if __name__=='__main__':
    result=run(script(sys.argv[1]));need(result.startswith('PASS'));print(result)
