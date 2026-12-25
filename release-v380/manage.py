import base64,lzma,json,sys,subprocess,difflib,hashlib
from pathlib import Path
from urllib import request,error
paths=['Join.java','web/index.html','web/ui.js','web/ui.css','launch.py']
def payload(action):
    if action not in ('diagnose','deploy','verify','rollback'):raise ValueError()
    files={p:Path(p).read_text() for p in paths+['host.py','vault.py']}
    # Transport only changed Java lines. Rebuild against the previous pinned source.
    if action=='rollback':
        files={p:files[p] for p in ('host.py','launch.py')}
    else:
        files['delta']={}
        baseline=json.loads(lzma.decompress(Path('base364.xz').read_bytes()))
        for name in paths:
            prior=baseline[name]
            current=files.pop(name)
            a=prior.splitlines(True);b=current.splitlines(True)
            diff=[(i,j) if op=='equal' else ''.join(b[k:l]) for op,i,j,k,l in difflib.SequenceMatcher(None,a,b,autojunk=False).get_opcodes()]
            files['delta'][name]=[hashlib.sha256(v.encode()).hexdigest() for v in [prior,current]]+[diff]
    data=base64.b64encode(lzma.compress(json.dumps(files,sort_keys=True,ensure_ascii=False).encode(),preset=6)).decode()
    script="""import sys,tempfile,base64,lzma,json
from pathlib import Path
files=json.loads(lzma.decompress(base64.b64decode('%s')))
try:
    if 'delta' in files:
        import hashlib
        for name,(old,new,ops) in files.pop('delta').items():
            src=Path('/opt/agri364',name).read_bytes()
            if hashlib.sha256(src).hexdigest()!=old:raise RuntimeError('V36.4 source changed '+name)
            lines=src.decode().splitlines(True)
            built=''.join(v if isinstance(v,str) else ''.join(lines[v[0]:v[1]]) for v in ops)
            if hashlib.sha256(built.encode()).hexdigest()!=new:raise RuntimeError('Transfer mismatch')
            files[name]=built
    with tempfile.TemporaryDirectory(dir='/run') as folder:
        Path(folder,'launch.py').write_text(files['launch.py'])
        sys.path.insert(0,folder)
        ns={}
        exec(compile(files.pop('host.py'),'host.py','exec'),ns)
        ns['main']('%s',files)
except Exception as e:
    print('STOP V38.0',str(e)[:115] if isinstance(e,RuntimeError) else type(e).__name__)
    sys.exit(1)
"""%(data,action)
    compile(script,'remote','exec')
    cmds=["python3 -IB - <<'AGRI380'\n"+script+"\nAGRI380"]
    if len(json.dumps(cmds))>28500:raise RuntimeError('Transfer limit')
    return cmds
def public():
    app='https://app.agriconnectai.com'
    for path,code,mark in [('',200,b'V38.0'),('ui.js',200,b'drawTools'),('ui.css',200,b'#tools380'),('api',401,b'Sign in again')]:
        req=request.Request(app+'/join/'+path,data=b'action=pay&csrf=no' if path=='api' else None,
            headers={'Origin':app,'X-Join':'1','Content-Type':'application/x-www-form-urlencoded'})
        try:r=request.urlopen(req,timeout=15)
        except error.HTTPError as e:r=e
        with r:
            if r.url!=req.full_url or r.code!=code or mark not in r.read(150000):raise RuntimeError('Check HTTPS /join/'+path)
        print('PASS HTTPS /join/'+path,code)
def main(action):
    cmds=payload(action)
    sys.path.insert(0,str(Path('../portal-v2110c').resolve()))
    import mac
    target=mac.target()
    if target!='i-0bd3d7e64af4bfc5d':raise RuntimeError('Unexpected instance')
    mac.run(target,cmds)
    if action in ('deploy','verify'):public()
    if action in ('diagnose','verify','rollback'):subprocess.run(['bash','../join-v361/run.sh','verify'],check=True)
if __name__=='__main__':
    try:main(sys.argv[1])
    except Exception as e:
        print('STOP V38.0',str(e)[:120] if isinstance(e,RuntimeError) else type(e).__name__)
        sys.exit(1)
