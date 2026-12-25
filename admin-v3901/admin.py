import sys,uuid,time,re
from pathlib import Path
sys.path.insert(0,str(Path('../pilot-v390').resolve()))
from orders import app,sync_playwright,guard
from remote import run,need
from urllib.parse import urlsplit
stage='startup'
state='No grant sent by this run.'
def step(label):
    global stage
    stage=label
    print('CHECK',stage,flush=True)
def identify(b,verify,setup=guard):
    with b.new_context() as ctx:
        p=ctx.new_page()
        setup(p)
        step('load member portal')
        res=p.goto(app,wait_until='domcontentloaded',timeout=30000)
        need(res and res.status==200 and p.url==app)
        print('Sign in with Keycloak in THIS Chromium window. Save preferences if asked. Leave it open.',flush=True)
        step('waiting for signed-in dashboard (5 minutes)')
        deadline=time.monotonic()+300
        previous=''
        while time.monotonic()<deadline:
            if p.is_closed():raise RuntimeError('closed')
            host=urlsplit(p.url).hostname
            if host not in ('app.agriconnectai.com','auth.agriconnectai.com'):raise RuntimeError('origin')
            try:
                label='Keycloak' if host=='auth.agriconnectai.com' else 'member portal'
                if p.url==app and p.locator('#openMarket').is_visible():break
                if p.url==app and p.locator('#prefs').is_visible():label='save your dashboard preferences'
                if label!=previous:print('CHECK',label,flush=True);previous=label
            except Exception as e:
                if not any(v in str(e).lower() for v in ('navigation','execution context','frame was detached')):raise
            p.wait_for_timeout(350)
        else:raise TimeoutError()
        step('open marketplace')
        need(p.url==app)
        if not p.locator('#market').is_visible():p.locator('#openMarket').click(timeout=12000)
        p.locator('#market').wait_for(state='visible',timeout=20000)
        step('read member identity')
        member=p.locator('#memberId')
        member.wait_for(state='attached',timeout=5000)
        subject=str(uuid.UUID(member.text_content(timeout=5000).strip()))
        need(p.url==app)
        if verify:
            step('confirm administrator panel')
            p.locator('#operator:not([hidden]) #adminInfo h4').wait_for(state='attached',timeout=8000)
            if not p.locator('#operator[open]').count():p.locator('#operator summary').click(timeout=5000)
            p.locator('#adminInfo h4').wait_for(state='visible',timeout=5000)
        print('PASS member identity read',flush=True)
        return subject
def main():
    global state
    action=sys.argv[1]
    if action=='status':
        result=run("""from pathlib import Path
p=Path('/etc/systemd/system/agri361.service.d/99-operator380.conf')
if p.is_symlink():raise SystemExit(1)
print('present' if p.is_file() else 'absent')""")
        need(result in ('present','absent'))
        print('Operator configuration file',result)
        return
    need(action in ('admin','verify','login'))
    step('start Chromium')
    with sync_playwright() as pw,pw.chromium.launch(headless=False) as b:
        subject=identify(b,action=='verify')
        if action!='admin':
            print('PASS administrator panel' if action=='verify' else 'PASS login only. No changes.')
            return
        step('confirm intended account')
        if input('Type GRANT to appoint the account just used and restart the member service, or Return to cancel: ')!='GRANT':
            print('Cancelled. No changes.');return
        step('apply guarded operator assignment')
        script="""from pathlib import Path
import subprocess as sp,fcntl
subject=%r
folder=Path('/var/lib/private/agri360/members')
conf=Path('/etc/systemd/system/agri361.service.d/99-operator380.conf')
unit='agri361.service'
with open('/run/agri225.lock','a') as f:
    fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB)
    if not conf.with_name('98-release380.conf').is_file() or float(Path('/proc/uptime').read_text().split()[0])>=6000:raise SystemExit(1)
    if (folder/(subject+'.blocked')).exists():raise SystemExit(1)
    if sum(p.read_text().splitlines()[:2]==['kc361',subject] for p in folder.glob('*.acct'))!=1:raise SystemExit(1)
    desired='[Service]\\nEnvironment=AGRI380_ADMIN='+subject+'\\n'
    if conf.is_symlink() or (conf.exists() and conf.read_text()!=desired):raise SystemExit(1)
    def restart():
        sp.run(['systemctl','daemon-reload'],check=True)
        sp.run(['systemctl','restart',unit],check=True)
        import urllib.request,time
        for i in range(20):
            try:
                with urllib.request.build_opener(urllib.request.ProxyHandler({})).open('http://127.0.0.1:18360/join/',timeout=2) as r:
                    if b'V38.0' in r.read():return
            except OSError:pass
            time.sleep(1)
        raise RuntimeError()
    if not conf.exists():
        import tempfile
        with tempfile.NamedTemporaryFile(dir=conf.parent,delete=False,mode='w') as t:t.write(desired)
        Path(t.name).replace(conf)
        try:restart()
        except Exception:conf.unlink();restart();raise
    print('configured')
"""%subject
        compile(script,'operator','exec')
        state='Assignment status uncertain. Run status before retrying.'
        need(run(script)=='configured')
        state='Configured. Use verify with the same account. Do not grant again.'
        print('PASS configured. Sign in again with the same account.',flush=True)
        need(identify(b,True)==subject)
        print('PASS authenticated operator panel and matching subject')
def reason(e):
    t=str(e).lower()
    for key,msg in [('closed','window closed early'),('target crashed','browser crashed'),('content security policy','browser policy blocked a step'),('timeout','timed out'),('context was destroyed','navigation interrupted the check'),('executable doesn','Chromium not installed')]:
        if key in t:return msg
    return type(e).__name__
if __name__=='__main__':
    try:main()
    except (Exception,KeyboardInterrupt) as e:sys.exit('STOP '+stage+' ('+reason(e)+'). '+state)
