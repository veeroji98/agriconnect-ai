import base64, gzip, hashlib, json, fcntl, os, sys, tempfile, stat, subprocess
from pathlib import Path

def need(value,msg):
    if not value: raise RuntimeError(msg)

def digest(data):
    return hashlib.sha256(data).hexdigest()

def transform(text,edits,reverse=False):
    for a,b in reversed(edits) if reverse else edits:
        if reverse:a,b=b,a
        need(text.count(a)==1,'Source mismatch')
        text=text.replace(a,b)
    return text

def compile_live(work,src,jdk):
    jar=work/'jwt.jar'
    need(digest(jar.read_bytes())=='ffd6a3d4652ef4bc0bc3b688d63124e97a5e67f9ddd24a64f236e3c98f64d7c4','Unexpected JWT library')
    with tempfile.TemporaryDirectory() as tmp:
        tmp=Path(tmp)
        files=[tmp/'Insights.java']
        for p,data in zip(files,src):p.write_bytes(data)
        subprocess.run([*jdk,'-source','21','-target','21','-proc:none','-encoding','UTF-8','-cp',str(work/'classes')+':'+str(jar),'-sourcepath',str(tmp),'-d',str(tmp),*files],check=True,timeout=60,stdout=subprocess.DEVNULL)
        return [(tmp/n).read_bytes() for n in ('Insights.class',)]

def probe(local=False,enabled=True):
    import http.client
    for path,accept,html in [('intelligence','text/html',enabled),('intelligence','application/json',False),('history','text/html',False),('session-expired','text/html',enabled),('','text/html',False)]:
        c=http.client.HTTPConnection('127.0.0.1',18430,timeout=10) if local else http.client.HTTPSConnection('app.agriconnectai.com',timeout=10)
        try:
            c.request('GET','/auth/'+path,headers={'Accept':accept,'Host':'app.agriconnectai.com'})
            r=c.getresponse()
            data=r.read(2000000)
            need('microphone=()' in r.getheader('Permissions-Policy',''),'Anonymous microphone policy')
            status=200 if not path else (200 if enabled else 404) if path=='session-expired' else 401
            need(r.status==status,'Unexpected status '+path)
            if html:
                need(b'id="expired2401"' in data and b'@NONCE@' not in data and r.getheader('Content-Type','').startswith('text/html') and 'no-store' in r.getheader('Cache-Control','') and "script-src 'nonce-" in r.getheader('Content-Security-Policy',''),'Expiry page mismatch')
            elif path and status==401:
                need(data==b'{}' and r.getheader('Content-Type','').startswith('application/json'),'API mismatch')
            elif not path:need(b'/* session2401 */' not in data and b'/auth/login' in data,'Login loop risk')
        finally:c.close()
    print('PASS document, JSON, protected history and sign-in checks')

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

def switch(paths,config,action,restart,verify,compiler=None):
    edits,hashes=config
    paths=list(paths)
    need(len(paths)==len(hashes)==4,"Source count")
    need(action in ('deploy','verify','rollback'),'Unknown operation')
    old=[];new=[]
    want=int(action!='rollback')
    for p,pair in zip(paths,hashes):
        need(p.is_file() and p.resolve()==p and p.stat().st_uid==os.geteuid(),'Check template owner or path')
        raw=p.read_bytes()
        need(digest(raw) in pair,'Unknown template. No writes.')
        current=pair.index(digest(raw))
        need(action!='verify' or current==want,'V34.1 missing')
        target=raw if current==want else transform(raw.decode(),edits[len(old)%2],not want).encode()
        need(digest(target)==pair[want],'Template integrity mismatch')
        old.append(raw);new.append(target)
    if compiler and old[2:]!=new[2:]:
        work=paths[2].parents[1]
        compiled=compiler(work,new[2:])
        for name,data in zip(('Insights',),compiled):
            p=work/'classes'/(name+'.class')
            need(p.is_file() and p.resolve()==p and p.stat().st_uid==os.geteuid(),'Class owner or path')
            paths.append(p);old.append(p.read_bytes());new.append(data)
    changed=[]
    try:
        for i,p in enumerate(paths):
            if old[i]!=new[i]:
                need(p.read_bytes()==old[i],'Concurrent edit')
                put(p,new[i]);changed.append(i)
        if any(i>=2 for i in changed): restart()
        need([p.read_bytes() for p in paths]==new,'Readback failed')
        verify(bool(want))
    except BaseException:
        if changed:
            print('STOP Post-change check failed. Restoring previous templates.',flush=True)
            for i in reversed(changed):
                need(paths[i].read_bytes()==new[i],'Concurrent change. Check files.')
                put(paths[i],old[i])
            if any(i>=2 for i in changed): restart()
            print('PASS Previous templates restored. Recheck service health.',flush=True)
        raise

def verify_roles(enabled,base_voice=False):
    import host224,checks
    original=checks.timed
    seen=set()
    def observe(client,jar,role,label,*args,**kwargs):
        status,value=original(client,jar,role,label,*args,**kwargs)
        if label=='intelligence':
            import http.client,urllib.request
            req=urllib.request.Request('https://app.agriconnectai.com/auth/intelligence')
            jar.add_cookie_header(req)
            conn=http.client.HTTPConnection('127.0.0.1',18430,timeout=10)
            try:
                conn.request('GET','/auth/intelligence',headers={'Host':'app.agriconnectai.com','Cookie':req.get_header('Cookie','')})
                with conn.getresponse() as resp:
                    policy='camera=(), microphone='+('(self)' if enabled or base_voice else '()')+', payment=()'
                    need(resp.status==200 and resp.getheader('Permissions-Policy')==policy,'Voice policy mismatch')
                    print('PASS',role,'authenticated microphone policy')
                if enabled:
                    import re
                    token=re.search(r"'X-Agri-CSRF':'([a-zA-Z0-9_-]+)','X-Agri-Exchange':'341'",value)
                    need(token,'Exchange token missing')
                    conn.close()
                    conn=http.client.HTTPConnection('127.0.0.1',18430,timeout=18)
                    conn.request('POST','/auth/allocate',json.dumps(dict(op='view')),{'Host':'app.agriconnectai.com','Cookie':req.get_header('Cookie',''),'Origin':'https://app.agriconnectai.com','X-Agri-CSRF':token[1],'X-Agri-Exchange':'341','Content-Type':'application/json'})
                    with conn.getresponse() as exchange:
                        need(exchange.status==200 and json.load(exchange)['me']['role'].lower()==role,'Exchange role verification failed')
                    print('PASS exchange',role)
            finally:conn.close()
        if label in ('intelligence','dashboard'):
            need(status==200 and (value.count('/* session2401 */')==1) and '@TTL2401@' not in value,'Missing session watcher')
            if label=='intelligence':need('id=assistant240' in value and 'const multi242=' in value and ('const voice243=' in value)==(enabled or base_voice) and ('id=exchange341' in value)==enabled,'Assistant mismatch')
            seen.add((role,label))
        return status,value
    checks.timed=observe
    try:
        host224.verify()
        probe(True,True)
        need(seen=={(r,l) for r in ('farmer','consumer','business') for l in ('dashboard','intelligence')},'Role test incomplete')
    finally: checks.timed=original

def main(action,blob):
    with open('/run/agri225.lock','a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        sys.path.insert(0,'/opt/agri225')
        import boot
        boot.load()
        if action in ('deploy','diagnose'):
            need(Path('/run/agri224/app/security-v19/insights.html').is_file(),'Check portal state')
        need(Path('/run/systemd/system/agri223.service.d/224.conf').is_file(),'Start the invite-only demo first')
        for unit in ('agri-stop.timer','agri225.service','agri224.service'):
            need(subprocess.run(['systemctl','is-active','--quiet',unit]).returncode==0,unit+' inactive')
        if action in ('deploy','diagnose'):
            need(float(Path('/proc/uptime').read_text().split()[0])<6000,'Less than twenty minutes in demo window')
        paths=[Path(folder)/'security-v19'/name for folder in ('/opt/agri219/portal210c','/run/agri224/app') for name in ('Insights.java','insights.html')]
        jdk=next(p for p in Path('/usr/lib/jvm').glob('java-21*corretto*/bin/javac') if p.is_file())
        def compiler(work,src):return compile_live(work,src,[str(jdk)])
        def restart():
            subprocess.run(['systemctl','restart','agri224.service'],check=True,timeout=80)
            import time,http.client
            for _ in range(30):
                c=http.client.HTTPConnection('127.0.0.1',18430,timeout=2)
                try:
                    c.request('GET','/auth/',headers={'Host':'app.agriconnectai.com'})
                    with c.getresponse() as r:
                        if r.status==200 and b'V22.4' in r.read():return
                except (OSError,http.client.HTTPException):pass
                finally:c.close()
                time.sleep(1)
            raise RuntimeError('Portal startup timed out')
        config=json.loads(gzip.decompress(base64.b64decode(blob)))
        voice=len(config[0][0])==2
        if action=='deploy':
            pid=int(subprocess.check_output(['systemctl','show','agri224.service','-p','MainPID','--value']))
            need(pid>1 and os.path.samefile('/proc/'+str(pid)+'/root/run/agri224/app/.local/ownership-v134/drafts','/var/lib/agri225/drafts'),'Persistent demo mount missing')
            subprocess.run(['/usr/bin/python3','-I','-B','-c','import sqlite3,zoneinfo;zoneinfo.ZoneInfo("Asia/Kolkata")'],check=True)
        if action=='diagnose':
            for path,pair in zip(paths,config[1]):
                need(path.is_file() and path.resolve()==path and path.stat().st_uid==os.geteuid(),'Check portal state')
                sha=digest(path.read_bytes())
                need(sha in pair,'Unknown template')
                print('PASS',path,'V34.1' if sha==pair[1] else ('V26' if voice else 'V24.2'))
            need(b'id=assistant240' in Path('/run/agri224/app/security-v19/insights.html').read_bytes(),'Assistant missing')
            print('PASS assistant and preflight. No writes.')
            return
        switch(paths,config,action,restart,lambda on:verify_roles(on,voice),compiler)
        print('PASS V34.1 '+action+' complete')
