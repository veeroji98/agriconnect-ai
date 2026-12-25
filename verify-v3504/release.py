import sys,subprocess,hashlib,os,json,shutil
from pathlib import Path
here=Path(__file__).resolve().parent
root=here.parent
sys.path.insert(0,str(here))
import manage
from manage import mac,need
def target():
    need(mac.aws('sts','get-caller-identity')['Arn']=='arn:aws:iam::965952693857:user/agri-deployer','Unexpected account')
    iid=mac.target()
    need(iid=='i-0bd3d7e64af4bfc5d','Unexpected instance')
    return iid
def batch(action):
    files={f:(here/f).read_text() for f in ['agri350.service','agri350.timer','70-agri350.conf','vault.py']}
    code=(here/'operations.py').read_text()+"\ntry:operate("+repr(action)+","+repr(files)+")\nexcept Exception as e:sys.exit('STOP operations '+(str(e) if type(e)==RuntimeError else type(e).__name__))"
    compile(code,'ops','exec')
    need(len(json.dumps(code))<28000,'Oversize SSM')
    return "python3 -I -B - <<'PY350'\n"+code+"\nPY350"
def ops(action):mac.run(target(),[batch(action)])
def test(core):
    for action in ('install','verify','remove'):batch(action)
    import io,contextlib,simulate
    with contextlib.redirect_stdout(io.StringIO()):simulate.run()
    print('PASS simulated systemd install, repeat, recovery, drift and removal')
    manage.main('test')
    subprocess.run([sys.executable,'-u','-B','integration.py']+(['--core'] if core else []),cwd=here,check=True)
def live_browser():
    import browser,invite
    iid=target()
    browser.run(password=lambda role:invite.password(iid,role))
def verify():
    manage.main('verify')
    live_browser()
    subprocess.run(['bash',str(root/'e2e-v3411/run.sh'),'live'],check=True,cwd=root)
    ops('verify')
    manage.checks.outside()
    print('PASS V35.0 live demo gates, browser, simulated orders, backup and recovery')
def main(a):
    if not __debug__:raise RuntimeError('Optimized Python is unsupported')
    for name,expected in json.loads((here/'manifest.json').read_text()).items():
        path=here/name
        need(path.is_file() and not path.is_symlink() and hashlib.sha256(path.read_bytes()).hexdigest()==expected,'Check package file '+name)
    if a=='verify':verify()
    elif a=='browser':live_browser()
    else:raise RuntimeError('Verification only')
if __name__=='__main__':
    try:main(sys.argv[1])
    except Exception as e:
        sys.exit('STOP V35 '+(str(e)[:120] if type(e)==RuntimeError else type(e).__name__)+' | check the last completed step before retrying')
