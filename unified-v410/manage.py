"""Chunked, digest-checked transport for the existing Mumbai service."""
from pathlib import Path
import hashlib,sys,json,lzma,base64,secrets
from urllib.request import urlopen,Request
from urllib.error import HTTPError
files=['demo.py','demo.js','Join.java','host.py','launch.py','reports.py','national.json','web/index.html','web/ui.js','web/ui.css']
def sha(b):return hashlib.sha256(b).hexdigest()
def payload(action):
    if action not in ('diagnose','verify','deploy','rollback'):raise ValueError()
    source={n:Path(n).read_text() for n in files}
    raw=lzma.compress(json.dumps(source,ensure_ascii=False).encode())
    chunks=[raw[i:i+16500] for i in range(0,len(raw),16500)]
    stage='/run/unified410-'+secrets.token_hex(16)
    commands=[]
    for i,piece in enumerate(chunks):
        code="""import base64
from pathlib import Path
p=Path(%r)
if %d==0:p.mkdir(mode=0o700)
with (p/'%d').open('xb') as f:f.write(base64.b64decode('%s'))
"""%(stage,i,i,base64.b64encode(piece).decode())
        commands.append(code)
    code="""import tempfile,sys,json,lzma,shutil,hashlib
from pathlib import Path
p=Path(%r)
try:
    raw=b''.join((p/str(i)).read_bytes() for i in range(%d))
    if hashlib.sha256(raw).hexdigest()!=%r:raise RuntimeError('Transfer mismatch')
    files=json.loads(lzma.decompress(raw))
    for name in ('launch.py','reports.py','demo.py'):(p/name).write_text(files[name])
    sys.path.insert(0,str(p))
    import launch,reports
    ns={}
    exec(compile(files.pop('host.py'),'host.py','exec'),ns)
    import demo
    action=%r
    if action=='rollback':
        ns['main']('rollback',files)
        demo.main(action,files)
    else:
        if action=='deploy':ns['main']('diagnose',files.copy())
        changed=demo.main(action,files)
        try:ns['main'](action,files)
        except BaseException:
            if action=='deploy' and changed:demo.main('rollback',files)
            raise
except Exception as e:
    print('STOP V41.0',str(e)[:115] if isinstance(e,RuntimeError) else type(e).__name__)
    sys.exit(1)
finally:
    shutil.rmtree(p,ignore_errors=True)
"""%(stage,len(chunks),sha(raw),action)
    commands.append(code)
    for script in commands:compile(script,'transport','exec')
    return ["python3 -IB - <<'UNIFIED408'\n"+script+"\nUNIFIED408" for script in commands]
def public():
    origin='https://app.agriconnectai.com'
    for name,code in [('',200),('ui.js',200),('ui.css',200),('api',401)]:
        req=Request(origin+'/join/'+name,data=b'action=insights408&csrf=invalid' if name=='api' else None,headers={'Origin':origin,'X-Join':'1','Content-Type':'application/x-www-form-urlencoded'})
        try:res=urlopen(req,timeout=18)
        except HTTPError as e:res=e
        with res:
            if res.status!=code or res.url!=req.full_url:raise RuntimeError('Unexpected HTTPS route '+name)
            if code==200 and sha(res.read(500000))!=sha(Path('web',name or 'index.html').read_bytes()):raise RuntimeError('Unexpected member asset '+name)
            if not name:
                policies=res.headers.get_all('Permissions-Policy') or []
                if not any('microphone=(self)' in s for s in policies) or any('microphone=()' in s for s in policies):raise RuntimeError('Check microphone policy')
        print('PASS HTTPS /join/'+name,code)
def main(action):
    sys.path.insert(0,str(Path('../portal-v2110c').resolve()))
    import mac
    target=mac.target()
    if target!='i-0bd3d7e64af4bfc5d':raise RuntimeError('Unexpected instance')
    for cmd in payload(action):mac.run(target,[cmd])
    if action in ('deploy','verify'):public()
if __name__=='__main__':
    try:main(sys.argv[1])
    except Exception as e:sys.exit('STOP '+(str(e)[:135] if isinstance(e,RuntimeError) else type(e).__name__))
