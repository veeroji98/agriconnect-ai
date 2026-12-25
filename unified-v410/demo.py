"""Compose self-contained inline additions inside the existing nonce and style tags."""
import os,sys,fcntl,stat,tempfile,subprocess,time
from pathlib import Path
def need(ok,msg):
    if not ok:raise RuntimeError(msg)
def edits(files,intel):
    css=files['web/ui.css']
    js=files['web/ui.js']
    engine=js[js.index('function createAssistant240()'):js.index('let chat40,pack40')]
    engine=engine.replace('prefs.elements.language.value',"'English'")
    old=next(line for line in engine.splitlines() if 'const go=id=>' in line)
    engine=engine.replace(old," const go=id=>location.assign('/auth/intelligence#'+id)")
    code=files['demo.js'].replace("'@ROLE@'","''") if intel else files['demo.js'].replace("'@CSRF@'","''")
    if not intel:
        code=code.replace('const intelligence=',engine+'\nconst intelligence=')
    code=code.replace("const intelligence=",js[js.index('function dock409(cfg)'):js.index('let waiting409;')]+'\nconst intelligence=')
    theme=css[css.index('#ask409,#dock409'):].split('\n/* V41 member */')[0]
    if not intel:theme=css[css.index('#assistant240[hidden]'):css.index('/* Member workspace */')]+theme
    need('</script' not in code.lower() and '</style' not in theme.lower(),'Invalid inline block')
    return [ ('</style>','\n/* agri409 style */\n'+theme+'\n</style>'),('</script>','\n/* agri409 active */\n'+code+'\n</script>')]
def base409(s,files,intel,enabled):
    changes=edits(files,intel)
    need(s.count('nonce="@NONCE@"')==1 and s.count('</script>')==1,'Unknown nonce layout')
    need(('id=assistant240' in s and 'const voice243=' in s and '@CSRF@' in s and 'id=exchange341' in s) if intel else ('@ROLE@' in s and 'id=rail18' in s),'Unknown demo layout')
    if '/* agri409 active */' in s:
        for before,after in changes:
            need(s.count(after)==1,'Demo change detected')
            s=s.replace(after,before)
    need('agri409 style' not in s and 'agri409 active' not in s,'Incomplete demo change')
    if enabled:
        for before,after in changes:
            need(before in s,'Template anchor missing')
            s=s.replace(before,after,1)
    return s
def apply(s,files,intel,enabled):
    marker='/* experience410 */'
    extra=""";(()=>{
 const rail=document.querySelector('#rail18 .foot');
 if(rail)rail.textContent='Invite-only demo · '+rail.textContent;
 const entry=document.querySelector('#welcome235 .entry235');
 if(entry&&!document.querySelector('#members410')){
 const a=document.createElement('a');a.id='members410';a.href='/join/';a.textContent='Use a public member account';entry.append(a);
 }
})();"""
    def fragment(prev):
        return '\n'+marker+('/* prior409 */' if prev else '/* original */')+'\n'+extra+'\n'
    active=marker in s
    prior='/* prior409 */' in s if active else '/* agri409 active */' in s
    if active:
        block=fragment(prior)+'</script>'
        need(s.count(block)==1 and s.count(marker)==1 and '/* agri409 active */' in s,'V41 demo drift')
        s=s.replace(block,'</script>')
    out=base409(s,files,intel,enabled or prior)
    return out.replace('</script>',fragment(prior)+'</script>') if enabled else out
def put(p,data):
    st=p.stat()
    with tempfile.NamedTemporaryFile(dir=p.parent,delete=False) as t:
        try:
            t.write(data);t.flush();os.fchown(t.fileno(),st.st_uid,st.st_gid);os.fchmod(t.fileno(),stat.S_IMODE(st.st_mode));os.fsync(t.fileno())
            os.replace(t.name,p)
        finally:Path(t.name).unlink(missing_ok=True)
def restart():
    subprocess.run(['systemctl','restart','agri224.service'],check=True,timeout=90)
    import http.client
    for _ in range(35):
        c=http.client.HTTPConnection('127.0.0.1',18430,timeout=2)
        try:
            c.request('GET','/auth/',headers={'Host':'app.agriconnectai.com'})
            with c.getresponse() as r:
                if r.status==200 and b'/auth/login' in r.read():return
        except (OSError,http.client.HTTPException):pass
        finally:c.close()
        time.sleep(1)
    raise RuntimeError('Demo not ready')
def verify(on):
    import checks,host224
    timed=checks.timed
    seen=set()
    def trace(client,jar,role,label,*args,**kw):
        status,value=timed(client,jar,role,label,*args,**kw)
        if label in ('dashboard','intelligence'):
            need(status==200 and value.count('/* experience410 */')==int(on) and '@ROLE@' not in value and '@CSRF@' not in value,'Demo render mismatch '+label)
            seen.add((role,label))
        return status,value
    checks.timed=trace
    try:
        host224.verify()
        need(len(seen)==6,'Incomplete demo role checks')
    finally:checks.timed=timed
def switch(paths,files,action):
    on=action!='rollback'
    changes=[]
    for p in paths:
        need(p.is_file() and p.resolve()==p and p.stat().st_uid==os.geteuid(),'Unsafe demo path')
        a=p.read_bytes();b=apply(a.decode(),files,p.name=='insights.html',on).encode()
        if a!=b:changes.append((p,a,b))
    if action=='diagnose':
        print('PASS demo template anchors and voice controls');return
    need(action!='verify' or not changes,'Demo patch missing')
    done=[]
    try:
        for p,a,b in changes:
            need(p.read_bytes()==a,'Concurrent edit')
            put(p,b);done.append((p,a,b))
        if done:restart()
        verify(on)
    except BaseException:
        for p,a,b in reversed(done):
            need(p.read_bytes()==b,'Concurrent change during restore')
            put(p,a)
        if done:restart()
        raise
    print('PASS demo dashboard and intelligence for three roles',action)
    return bool(done)
def main(action,files):
    with open('/run/agri225.lock','a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        sys.path.insert(0,'/opt/agri225')
        import boot
        boot.load()
        for u in ('agri-stop.timer','agri225.service','agri224.service'):boot.call('systemctl','is-active','--quiet',u)
        if action in ('deploy','diagnose'):boot.timer()
        paths=[Path(folder)/'security-v19'/n for folder in ('/opt/agri219/portal210c','/run/agri224/app') for n in ('portal.html','insights.html')]
        return switch(paths,files,action)
