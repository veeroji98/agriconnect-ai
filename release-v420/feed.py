"""Validate the output of the existing mandi importer, then publish one snapshot."""
from pathlib import Path
import sys,os,tempfile,json,hashlib,fcntl
sys.path.insert(0,str(Path(__file__).resolve().parent))
import reports
def update(source,root):
    if source.is_symlink() or not source.is_file() or source.stat().st_size>32000000:raise ValueError()
    live=root/'web/current.json'
    initial=root/'web/reports.json'
    prior=json.loads((live if live.exists() else initial).read_bytes())
    raw=source.read_bytes()
    if len(raw)>32000000:raise ValueError()
    key=hashlib.sha256(raw).hexdigest()
    if prior.get('revision')==key:return False
    new=json.loads(reports.make(raw,(root/'national.json').read_text()))
    new['revision']=key
    def dates(obj):
        out={}
        for r in obj['markets']:
            k=tuple(r[f] for f in ('state','district','market','crop','grade','variety'))
            out[k]=max(out.get(k,''),r['last'])
            if not 0<r['price'] or not r.get('low',0)<=r['price']<=r.get('high',10000000):raise ValueError()
        return out
    a,b=dates(prior),dates(new)
    if any(b.get(k,'')<v for k,v in a.items()):raise ValueError('Series missing or older')
    payload=json.dumps(new,ensure_ascii=False,separators=(',',':'),allow_nan=False).encode()
    if len(payload)>6000000:raise ValueError()
    with tempfile.NamedTemporaryFile(dir=live.parent,delete=False) as f:
        try:
            f.write(payload);f.flush();os.fsync(f.fileno());os.fchmod(f.fileno(),0o644);os.replace(f.name,live)
        finally:Path(f.name).unlink(missing_ok=True)
    return True
if __name__=='__main__':
    with open('/opt/agri420/web/.sync.lock','a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX)
        try:
            changed=update(Path('/opt/agri210c/.local/mandi-v81/report.json'),Path(__file__).resolve().parent)
            print('PASS refreshed market snapshot' if changed else 'PASS market source unchanged')
        except Exception:sys.exit('STOP market update refused. Last good snapshot retained.')
