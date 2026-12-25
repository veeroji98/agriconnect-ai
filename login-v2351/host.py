import base64, gzip, hashlib, json, fcntl, os, sys, tempfile, stat, subprocess
from pathlib import Path

def need(value,msg):
    if not value: raise RuntimeError(msg)

def digest(data):
    return hashlib.sha256(data).hexdigest()

old_form='<div class=welcome><form method=post action=/auth/login><button>Continue with Keycloak →</button></form><p>Use your assigned farmer, consumer or business demo account.</p></div>'
def transform(text,css,js,reverse=False):
    for token,replacement in [
        (old_form,js),
        ('</style></head>',css+'</style></head>')]:
        if reverse: token,replacement=replacement,token
        need(text.count(token)==1,'Template extension point mismatch')
        text=text.replace(token,replacement)
    return text

def put(p,buf):
    st=p.stat()
    temp=tempfile.NamedTemporaryFile(dir=p.parent,delete=False)
    try:
        with temp:
            temp.write(buf)
            temp.flush()
            os.fchown(temp.fileno(),st.st_uid,st.st_gid)
            os.fchmod(temp.fileno(),stat.S_IMODE(st.st_mode))
            os.fsync(temp.fileno())
        os.replace(temp.name,p)
    finally:
        if os.path.exists(temp.name): os.unlink(temp.name)

def switch(paths,config,action,restart,verify):
    css,js,hashes=config
    need(action in ('deploy','verify','rollback'),'Unknown operation')
    old=[];new=[]
    want=int(action!='rollback')
    for p,pair in zip(paths,hashes):
        need(p.is_file() and p.resolve()==p and p.stat().st_uid==os.geteuid(),'Check template owner or path')
        raw=p.read_bytes()
        need(digest(raw) in pair,'Unknown template. No writes.')
        current=pair.index(digest(raw))
        need(action!='verify' or current==want,'Login update missing')
        target=raw if current==want else transform(raw.decode(),css,js,not want).encode()
        need(digest(target)==pair[want],'Template integrity mismatch')
        old.append(raw);new.append(target)
    changed=[]
    try:
        for i,p in enumerate(paths):
            if old[i]!=new[i]:
                need(p.read_bytes()==old[i],'Concurrent edit')
                put(p,new[i]);changed.append(i)
        if 1 in changed: restart()
        need([p.read_bytes() for p in paths]==new,'Readback failed')
        verify(bool(want))
    except BaseException:
        if changed:
            print('STOP Post-change check failed. Restoring previous templates.',flush=True)
            for i in reversed(changed):
                need(paths[i].read_bytes()==new[i],'Concurrent change. Check files.')
                put(paths[i],old[i])
            if 1 in changed: restart()
            print('PASS Previous templates restored. Recheck service health.',flush=True)
        raise

def verify_roles(enabled,strict=False):
    import host224,checks
    import urllib.request,urllib.parse,http.client,re
    original=checks.timed
    themed=set()
    seen=set()
    def observe(client,jar,role,label,*args,**kwargs):
        status,value=original(client,jar,role,label,*args,**kwargs)
        if label=='form' and '/login/agriconnect235/' in value:
            match=re.search(r'href="([^"]*/login/agriconnect235/css/agri235.css)"',value)
            need(match,'Theme link missing')
            url=urllib.parse.urlsplit(urllib.parse.urljoin(checks.auth,match[1]))
            need(url.scheme=='https' and url.netloc==checks.auth[8:] and url.path.startswith('/resources/'),'Unexpected theme URL')
            if not themed:
                conn=http.client.HTTPSConnection(url.hostname,timeout=8)
                try:
                    conn.request('GET',url.path)
                    r=conn.getresponse()
                    need(r.status==200 and b'AgriConnect 235' in r.read(10000),'Theme unavailable')
                finally:conn.close()
            themed.add(role)
        if label=='dashboard':
            if not seen:
                with urllib.request.urlopen(checks.app+'/auth/',timeout=8) as r:
                    page=r.read().decode()
                need(('id=welcome235' in page)==enabled and 'action=/auth/login' in page,'Login screen mismatch')
            marker='data-buy="'+role.title()+'"'
            need(marker in value and "classList.add('buy233')" in value,'Business marker mismatch')
            need('data-farm="'+role.title()+'"' in value and "classList.add('farm231')" in value,'Farmer release mismatch')
            need('data-shop="'+role.title()+'"' in value and "classList.add('shop232')" in value,'Consumer release mismatch')
            if role in ('farmer','consumer','business'):
                need(all(t in value for t in ['id=market','id=records','id=orders','id=drafts','id=crop18']),'Dashboard panel missing')
            seen.add(role)
        return status,value
    checks.timed=observe
    try:
        host224.verify()
        need(seen=={'farmer','consumer','business'},'Role test incomplete')
        need(not themed or themed==seen,'Mixed theme')
        if enabled:
            print('PASS Keycloak theme active' if themed else 'PASS Keycloak theme staged only. Verify after next EC2 start.',flush=True)
            need(not strict or themed==seen,'Theme pending')
        elif themed:print('PASS Keycloak default scheduled for next start')
    finally: checks.timed=original

phase='startup lock'
def main(action,blob):
    global phase
    with open('/run/agri225.lock','a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        sys.path.insert(0,'/opt/agri225')
        import boot
        phase='startup integrity'
        boot.load()
        uptime=int(float(Path('/proc/uptime').read_text().split()[0]))
        print('PASS Uptime seconds',uptime,'| Deploy requires under 6000',flush=True)
        phase='demo route'
        config,assets=json.loads(gzip.decompress(base64.b64decode(blob)))
        paths=[Path(folder)/'security-v19/portal.html' for folder in ('/opt/agri219/portal210c','/run/agri224/app')]
        live=Path('/run/systemd/system/agri223.service.d/224.conf').is_file()
        if action!='rollback' or live:
            need(live,'Start demo')
            for unit in ('agri-stop.timer','agri225.service','agri224.service'):
                phase=unit+' status'
                boot.call('systemctl','is-active','--quiet',unit)
        phase='deployment window'
        if action in ('deploy','diagnose'):boot.timer()
        phase='portal templates'
        for path,pair in zip(paths,config[2]):
            if not live and path==paths[1]:continue
            need(path.is_file() and path.resolve()==path and path.stat().st_uid==os.geteuid(),'Check template owner or path')
            sha=digest(path.read_bytes())
            need(sha in pair,'Unknown template. No writes.')
            print('PASS', 'persistent' if path==paths[0] else 'running', 'template', ['V23.3','V23.5'][pair.index(sha)],flush=True)
        phase='theme and systemd checks'
        def restart():
            subprocess.run(['systemctl','restart','agri224.service'],check=True,timeout=80)
        def schedule(act):
            return stage(boot.home,boot.unit.parent/'agri225.service.d',assets,act,
                lambda:boot.call('systemctl','daemon-reload'),
                lambda:boot.call('systemctl','show','agri225.service','-p','ExecStart','--value'))
        act='verify' if action=='check-theme' else action
        prior=schedule(act)
        if action=='diagnose':
            print('PASS Read-only preflight. Theme override', 'present' if prior else 'absent')
            return
        phase='portal update and role checks'
        try:
            switch(paths if live else paths[:1],config,act,restart,lambda on:verify_roles(on,action=='check-theme') if live else None)
        except BaseException:
            if act=='deploy' and not prior:schedule('rollback')
            raise
        print('PASS V23.5 login '+action+' complete')
