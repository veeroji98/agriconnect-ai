from orders import app,sync_playwright,guard
from remote import run,need
import uuid,subprocess as sp,sys
from pathlib import Path
def identify(b,verify):
    with b.new_context() as ctx:
        p=ctx.new_page()
        guard(p)
        p.goto(app)
        print('Sign in to your dedicated operator account in Chromium. Complete preferences if asked.',flush=True)
        p.locator('#openMarket').click(timeout=240000)
        p.wait_for_function("document.querySelector('#memberId').textContent.length===36")
        need(p.url==app)
        subject=str(uuid.UUID(p.locator('#memberId').text_content()))
        if verify:
            p.locator('#operator:not([hidden])').wait_for(state='attached')
            need(p.locator('#adminInfo h4').count()==1,'Missing administrator controls')
        return subject
def main():
    with sync_playwright() as pw,pw.chromium.launch(headless=False) as b:
        subject=identify(b,False)
        need(input('Grant portal administrator rights to the account just used? Type GRANT to restart the member portal: ')=='GRANT','Cancelled')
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
        need(run(script)=='configured')
        print('Configured. Confirm the same account in the fresh browser session.',flush=True)
        need(identify(b,True)==subject,'Account mismatch')
        print('PASS authenticated operator panel and subject')
if __name__=='__main__':
    try:main()
    except Exception as e:sys.exit('STOP operator check '+type(e).__name__+'. If already configured, check or revoke via bash release-v380/run.sh admin off')
