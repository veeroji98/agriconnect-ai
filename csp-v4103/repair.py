from pathlib import Path
import fcntl,sys,os,stat,hashlib,tempfile,subprocess as sp
base='https://app.agriconnectai.com'
directive='connect-src '+base+'/auth/quotes '+base+'/auth/outlook'
anchor='byte[] bytes=(role.equals("Sign in")?template:watch2401(template,session)).replace('
block='''/* dashboard4103 */
        if ("https://app.agriconnectai.com".equals(BASE) &&
            ("Farmer".equals(role) || "Consumer".equals(role) || "Business".equals(role))) {
            String csp4103 = x.getResponseHeaders().getFirst("Content-Security-Policy");
            if (csp4103 == null || csp4103.contains("connect-src")) throw new IllegalStateException();
            x.getResponseHeaders().set("Content-Security-Policy", csp4103 + "; '''+directive+'''");
        }
        '''
def need(ok,msg):
    if not ok: raise RuntimeError(msg)
def change(s,on):
    need(s.count(anchor)==1 and 'String role=' in s and 'script-src' in s,'Unexpected Java page template')
    if 'dashboard4103' in s:
        need(s.count(block+anchor)==1,'Modified dashboard patch')
        s=s.replace(block+anchor,anchor)
    need('4103' not in s and 'connect-src' not in s,'Review existing policy')
    return s.replace(anchor,block+anchor) if on else s
def read(p):
    need(p.resolve()==p and p.is_file() and p.stat().st_uid==os.geteuid() and not p.stat().st_mode&0o022,'Unsafe path '+p.name)
    return p.read_bytes()
def write(p,b):
    st=p.stat()
    with tempfile.NamedTemporaryFile(dir=p.parent,delete=False) as f:
        try:
            f.write(b);f.flush();os.fchown(f.fileno(),st.st_uid,st.st_gid);os.fchmod(f.fileno(),stat.S_IMODE(st.st_mode));os.fsync(f.fileno())
            os.replace(f.name,p)
        finally:Path(f.name).unlink(missing_ok=True)
def compile_one(work,s,jdk):
    jar=work/'jwt.jar'
    need(hashlib.sha256(read(jar)).hexdigest()=='ffd6a3d4652ef4bc0bc3b688d63124e97a5e67f9ddd24a64f236e3c98f64d7c4','Unexpected JWT dependency')
    with tempfile.TemporaryDirectory() as d:
        temp=Path(d);src=temp/'Portal.java';src.write_text(s)
        run=sp.run([*jdk,'-source','21','-target','21','-proc:none','-encoding','UTF-8','-cp',str(work/'classes')+':'+str(jar),'-sourcepath',d,'-d',d,str(src)],capture_output=True,timeout=60)
        need(run.returncode==0,'Java compilation failed')
        return {p.name:p.read_bytes() for p in temp.glob('Portal*.class')}
def switch(updates,restart,verify):
    changes=[]
    try:
        for p,a,b in updates:
            need(read(p)==a,'Concurrent change '+p.name)
            if a!=b:
                write(p,b);changes.append((p,a,b))
        if changes:restart()
        for p,a,b in updates:need(read(p)==b,'Readback failed')
        verify()
    except BaseException:
        if changes:
            print('CHECK restoring previous dashboard',flush=True)
            for p,a,b in reversed(changes):
                need(read(p)==b,'Concurrent edit during rollback')
                write(p,a)
            restart()
            print('PASS previous files restored and demo restarted',flush=True)
        raise
def verify(on):
    import checks,host224
    seen=set()
    orig=checks.timed
    def timed(client,jar,role,label,*args,**kw):
        if label!='dashboard':return orig(client,jar,role,label,*args,**kw)
        class Client(client):
            def getresponse(self):
                r=super().getresponse()
                policies=r.headers.get_all('Content-Security-Policy') or []
                need(len(policies)==1,'Expected one dashboard policy')
                policy=policies[0]
                need("default-src 'none'" in policy and "script-src 'nonce-" in policy and "frame-ancestors 'none'" in policy,'Dashboard headers changed')
                rules=[k.strip() for k in policy.split(';') if k.strip().startswith('connect-src')]
                need(rules==([directive] if on else []),'Unexpected dashboard report policy')
                return r
        status,page=orig(Client,jar,role,label,*args,**kw)
        need(status==200 and '/* experience410 */' in page,'V41 demo missing')
        seen.add(role.lower())
        return status,page
    checks.timed=timed
    try:
        host224.verify()
        need(seen=={'farmer','consumer','business'},'Missing demo role')
    finally:checks.timed=orig
    print('PASS three authenticated dashboard policies',flush=True)
def main(action):
    need(action in ('diagnose','deploy','verify','rollback'),'Invalid action')
    sys.path.insert(0,'/opt/agri225')
    import boot,host224,adapt
    with open('/run/agri225.lock','a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        boot.load()
        for unit in ('agri225.service','agri224.service','agri-stop.timer'):boot.call('systemctl','is-active','--quiet',unit)
        if action in ('diagnose','deploy'):boot.timer()
        work=Path('/run/agri224/app')
        rel='security-v19/Portal.java'
        a=Path('/opt/agri219/portal210c')/rel;b=work/rel
        for path in (a,b):need(b'/* experience410 */' in read(path.with_name('portal.html')),'V41 required')
        old=read(a);live=read(b)
        baseline=change(old.decode(),False).encode()
        need(hashlib.sha256(baseline).hexdigest()=='2f6aeb293cc61dcdffce0b20f6cce2fd0626ab93f9a0a17d8eb0a9332ea23c47','Unrecognized session Java source. No writes.')
        need(adapt.patch(rel,old.decode()).encode()==live,'Runtime and startup Java sources differ')
        active='dashboard4103' in old.decode()
        if action=='verify':need(active,'V41.0.3 absent')
        on=action!='rollback'
        source=change(old.decode(),on)
        target=adapt.patch(rel,source)
        need(change(live.decode(),on)==target and 'BASE="'+base+'"' in target,'Unexpected HTTPS adaptation')
        compiler=[str(next(Path('/usr/lib/jvm').glob('java-21*corretto*/bin/javac')))]
        before=compile_one(work,live.decode(),compiler)
        after=compile_one(work,target,compiler) if active!=on else before
        need('Portal.class' in before and before.keys()==after.keys(),'Unexpected Java class set')
        updates=[(a,old,source.encode()),(b,live,target.encode())]
        for name,data in before.items():
            p=work/'classes'/name
            need(read(p)==data,'Class drift '+name)
            updates.append((p,data,after[name]))
        print('PASS demo sources, Java 21, compiled classes and policy preflight. Active',active,flush=True)
        if action=='diagnose':return
        if action=='deploy':boot.timer()
        def restart():sp.run(['systemctl','restart','agri224.service'],check=True,timeout=90)
        switch(updates,restart,lambda:verify(on))
        print('PASS V41.0.3 demo report policy',action,flush=True)
