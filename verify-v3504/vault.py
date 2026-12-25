"""Run SQLite operations as the application user, with a private local vault."""
import os,sqlite3,tempfile,hashlib,time,shutil,sys,fcntl,pwd
from contextlib import closing
from pathlib import Path
def need(ok,msg):
    if not ok:raise RuntimeError(msg)
def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()
def inspect(c):
    c.execute('pragma trusted_schema=off')
    need(c.execute('pragma integrity_check').fetchall()==[('ok',)] and not c.execute('pragma foreign_key_check').fetchall(),'Database integrity')
    need(c.execute('select id,role from people order by id').fetchall()==[(1,'Farmer'),(2,'Consumer'),(3,'Business')],'Role mapping')
    need(not c.execute("""select d.id from deals d left join ledger l on d.id=l.deal group by d.id
        having coalesce(sum(l.amount),0)<>case when d.state in ('Held','Dispatched','Delivered') then d.amount else 0 end""").fetchall(),'Ledger imbalance')
    return tuple(c.execute('select count(*) from '+n).fetchone()[0] for n in 'people lots bids deals events ledger actions watches prices inbox weekly'.split())
def copydb(src,dest):
    need(src.is_file() and not src.is_symlink() and src.stat().st_nlink==1 and 0<src.stat().st_size<128*1024**2,'Missing or oversized exchange')
    need(shutil.disk_usage(dest.parent).free>512*1024**2,'Low disk space')
    with closing(sqlite3.connect('file:'+src.as_posix()+'?mode=ro',uri=True)) as a, closing(sqlite3.connect(dest)) as b:
        a.execute('begin')
        counts=inspect(a)
        a.backup(b)
        need(inspect(b)==counts,'Snapshot count mismatch')
    with dest.open('rb') as stream:os.fsync(stream.fileno())
    return counts
def operate(src,folder,action):
    need(folder.is_dir() and not folder.is_symlink() and folder.stat().st_uid==os.geteuid() and folder.stat().st_mode&0o077==0,'Vault permissions')
    with (folder/'lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        def archives():return sorted(folder.glob('snap-*.sqlite'))
        if action=='backup':
            with tempfile.TemporaryDirectory(dir=folder) as tmp:
                p=Path(tmp)/'copy'
                counts=copydb(src,p)
                final=folder/('snap-%020d-%s.sqlite'%(time.time_ns(),digest(p)))
                os.replace(p,final)
            for old in archives()[:-6]:old.unlink()
            print('PASS exchange snapshot verified, orders',counts[3],flush=True)
        elif action=='drill':
            need(archives(),'No snapshot')
            p=archives()[-1]
            need(not p.is_symlink() and p.stat().st_size<128*1024**2 and digest(p)==p.stem.split('-')[-1],'Snapshot checksum')
            with tempfile.TemporaryDirectory(dir=folder) as tmp:
                counts=copydb(p,Path(tmp)/'restored.sqlite')
            print('PASS isolated exchange restore, integrity, roles, foreign keys and ledger, orders',counts[3],flush=True)
        else:raise RuntimeError('Unknown vault action')
if __name__=='__main__':
    os.umask(0o077)
    acct=pwd.getpwnam('agri210c')
    root=Path('/run/agri350mount/source')
    if sys.argv[1]=='backup':need(root.resolve()==root and root.stat().st_uid==acct.pw_uid,'Draft directory')

    os.setgroups([])
    os.setgid(acct.pw_gid)
    os.setuid(acct.pw_uid)
    operate(root/'exchange341.sqlite',Path('/var/lib/agri350'),sys.argv[1])
