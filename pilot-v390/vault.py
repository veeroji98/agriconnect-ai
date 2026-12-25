"""Root-only same-host member recovery. Run via SSM or directly on the existing host."""
import sys,os,hashlib,json,zipfile,tempfile,time,subprocess,shutil,fcntl,re
from pathlib import Path
source=Path('/var/lib/private/agri360/members')
vault=Path('/var/backups/agri380')
def check(ok):
    if not ok:raise ValueError('Snapshot verification failed')
def digest(b):return hashlib.sha256(b).hexdigest()
def read(folder):
    data={}
    for f in folder.iterdir():
        if f.name.startswith('.new'):continue
        check(re.fullmatch(r'[A-Za-z0-9_-]+\.(acct|plan|cart|tsv|profile|blocked|seen|recovery)',f.name))
        check(f.is_file() and not f.is_symlink() and f.stat().st_size<32000000)
        fd=os.open(f,os.O_RDONLY|os.O_NOFOLLOW)
        with os.fdopen(fd,'rb') as stream:data[f.name]=stream.read()
    return data
def validate(data):
    lots={};orders=set()
    from decimal import Decimal
    for line in data.get('market363.tsv',b'').decode().splitlines():
        r=line.split('\t')
        if len(r)==9:
            check(r[0] not in lots);lots[r[0]]=Decimal(r[4])
        else:
            check(len(r)==6 and r[1] in lots and r[0] not in orders)
            orders.add(r[0])
            if r[5]!='Cancelled':lots[r[1]]-=Decimal(r[4])
    check(all(v>=0 for v in lots.values()))
    for file,index in [('simulation365.tsv',1),('activity380.tsv',0)]:
        for line in data.get(file,b'').decode().splitlines():
            r=line.split('\t');check(len(r)==5 and r[index] in orders)
def unpack(path,folder):
    check(path.parent==vault and not path.is_symlink() and digest(path.read_bytes())==path.stem.split('-')[-1])
    with zipfile.ZipFile(path) as z:
        manifest=json.loads(z.read('manifest'))
        check(set(z.namelist())==set(manifest)|{'manifest'})
        for k,v in manifest.items():
            check(re.fullmatch(r'[a-zA-Z0-9_-]+[.][a-z]+',k) and z.getinfo(k).file_size<32000000)
            b=z.read(k);check(digest(b)==v)
            (folder/k).write_bytes(b)
    data=read(folder);validate(data)
    check(manifest=={k:digest(v) for k,v in data.items()})
def backup():
    vault.mkdir(mode=0o700,parents=True,exist_ok=True)
    check(not vault.is_symlink() and not source.is_symlink() and source.is_dir())
    for _ in range(4):
        data=read(source)
        if data==read(source):break
    else:raise ValueError('Busy state')
    validate(data)
    with tempfile.NamedTemporaryFile(dir=vault,delete=False) as t:tmp=Path(t.name)
    try:
        with zipfile.ZipFile(tmp,'w',zipfile.ZIP_DEFLATED) as z:
            for k,v in data.items():z.writestr(k,v)
            z.writestr('manifest',json.dumps({k:digest(v) for k,v in data.items()}))
        out=vault/(str(time.time_ns())+'-'+digest(tmp.read_bytes())+'.zip')
        tmp.rename(out)
        with tempfile.TemporaryDirectory(dir=vault) as d:unpack(out,Path(d))
        for f in sorted(vault.glob('*.zip'))[:-6]:f.unlink()
        print('PASS member backup and isolated restore',out.name,len(data),'files')
        return out
    finally:
        if tmp.exists():tmp.unlink()
def restore(name):
    check(re.fullmatch(r'\d+-[a-f0-9]{64}\.zip',name))
    check(subprocess.check_output(['systemctl','show','agri361.service','-p','ActiveState','--value'],text=True).strip()=='inactive')
    check(source.is_dir() and not source.is_symlink())
    attrs=source.stat()
    stage=Path(tempfile.mkdtemp(dir=source.parent))
    previous=vault/('pre-restore-'+str(time.time_ns()))
    try:
        unpack(vault/name,stage)
        for p in list(stage.iterdir()):
            if p.suffix=='.recovery':p.unlink();continue
            p.chmod(0o600);os.chown(p,attrs.st_uid,attrs.st_gid)
        os.chown(stage,attrs.st_uid,attrs.st_gid)
        source.rename(previous)
        try:stage.rename(source)
        except Exception:previous.rename(source);raise
        print('PASS restored. Review suspended accounts before restarting. Prior folder',previous.name)
    finally:
        if stage.exists():shutil.rmtree(stage)
def main(action):
    os.umask(0o077)
    with open('/run/agri380-vault.lock','a') as f:
        fcntl.flock(f,fcntl.LOCK_EX)
        if action=='backup':backup()
        elif action=='drill':
            with tempfile.TemporaryDirectory(dir=vault) as d:unpack(sorted(vault.glob('*.zip'))[-1],Path(d))
            print('PASS isolated member restore drill')
        elif action=='restore' and len(sys.argv)==4 and sys.argv[3]=='RESTORE':restore(sys.argv[2])
        else:raise ValueError('Check operation')
if __name__=='__main__':main(sys.argv[1])
