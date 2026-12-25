"""Chunked transfer of source files only."""
from pathlib import Path
import sys,hashlib,json,base64,gzip,textwrap,tempfile,os,subprocess
here=Path(__file__).resolve().parent
def sha(b):return hashlib.sha256(b).hexdigest()
def build(data,root='/opt/agri219',owner=0,size=4500):
    raw=gzip.compress(json.dumps(data).encode(),mtime=0)
    body,digest=base64.b64encode(raw).decode(),sha(raw)
    chunks=textwrap.wrap(body,size)
    init=f'''import os,sys,hashlib,pathlib,base64
os.umask(0o077)
root=pathlib.Path("{root}")
def require(ok,msg):
 if not ok:sys.exit("STOP "+msg)
def safe(p):
 require(not p.is_symlink() and p.is_dir() and p.stat().st_uid=={owner} and not p.stat().st_mode&0o077,"unexpected directory")
safe(root)
d=root/"parts-{digest[:24]}"
d.mkdir(exist_ok=True)
safe(d)
'''
    commands=[]
    for i,chunk in enumerate(chunks,1):
        code=init+f'''b=base64.b64decode(sys.stdin.read())
require(hashlib.sha256(b).hexdigest()=="{sha(base64.b64decode(chunk))}","incomplete part {i}, retry")
t=d/"{i}.tmp"
t.write_bytes(b)
t.replace(d/"{i}")
print("PASS part {i}/{len(chunks)}")'''
        commands.append("sudo python3 -c '"+code+"' <<'PART219'\n"+'\n'.join(textwrap.wrap(chunk,90))+"\nPART219")
    end=init+f'''import gzip,json,fcntl
lock=open(root/"lock","a")
fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
parts=[d/str(i) for i in range(1,{len(chunks)+1})]
for p in parts:require(p.is_file(),"missing part "+p.name)
raw=b"".join(p.read_bytes() for p in parts)
require(hashlib.sha256(raw).hexdigest()=="{digest}","combined checksum mismatch")
files=json.loads(gzip.decompress(raw))
dest=root/"identity"
dest.mkdir(exist_ok=True)
safe(dest)
for name in ("identity.py","realm.py"):
 value=files[name]
 tmp=dest/(name+".new")
 tmp.write_text(value)
 tmp.replace(dest/name)
print("PASS transfer complete")'''
    return commands+["sudo python3 -c '"+end+"'"]
def test(data):
    with tempfile.TemporaryDirectory() as d:
        cmds=build(data,d,os.getuid())
        def run(s,ok=True):
            p=subprocess.run(['sh'],input=s.replace('sudo python3','python3',1)+'\n',text=True,capture_output=True)
            if (p.returncode==0)!=ok:raise RuntimeError(p.stderr[:150])
        run(cmds[-1],False)
        run(cmds[0].replace('H4sI','AAAA',1),False)
        for c in reversed(cmds[:-1]):run(c)
        run(cmds[0])
        run(cmds[-1])
        path=Path(d)/'identity'
        if any((path/k).read_text()!=v for k,v in data.items()):raise ValueError('Round trip failed')
        print('PASS missing, damaged, duplicate and out-of-order transfer tests')
def main():
    mode=sys.argv[1]
    if mode=='resume':
        cmds=json.loads(cache.read_text())
    elif mode in ('test','send'):
        data={n:(here/n).read_text() for n in ("identity.py","realm.py")}
        subprocess.run([sys.executable,"-B",str(here/"tests.py")],check=True)
        test(data)
        if mode=='test':return
        cmds=build(data)
        cache.parent.mkdir(parents=True,exist_ok=True)
        cache.write_text(json.dumps(cmds))
    else:sys.exit('Use send, test or resume')
    n=len(cmds)-1
    i=1
    if mode=='resume':i=int(input(f'Enter next part 1 to {n}, or {n+1} for finish: '))
    print('Paste each part in the AWS shell, press Return and wait for PASS before continuing here.')
    while 1<=i<=n+1:
        command=cmds[i-1]
        subprocess.run(['pbcopy'],input=command,text=True,check=True)
        label=f'part {i}/{n}' if i<=n else 'transfer complete'
        print('Copied',f'part {i}/{n}' if i<=n else 'final assembly command')
        a=input(f'After AWS prints PASS {label}, press Return here. r repeats, number jumps, q pauses: ').strip()
        if a=='q':return
        if not a:
            if i==n+1:
                print('Next in AWS: sudo python3 /opt/agri219/identity/identity.py up')
                return
            i+=1
        elif a.isdigit() and 1<=int(a)<=n+1:i=int(a)
    sys.exit('Invalid part number')
os.umask(0o077)
cache=Path('.local/identity-v2110b/session.json')
if __name__=='__main__':main()
