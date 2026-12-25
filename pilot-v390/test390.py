import tempfile,os,subprocess as sp,sys,ast,contextlib,io
from pathlib import Path
import checks,copy390 as cp,vault
os.umask(0o077)
if not __debug__:sys.exit('Disabled assertions')
for f in Path('.').glob('*.py'):compile(f.read_text(),str(f),'exec')
compile(checks.audit,'audit','exec')
for n in ast.walk(ast.parse(Path('activate390.py').read_text())):
    if isinstance(n,ast.Constant) and isinstance(n.value,str) and 'import subprocess as sp,fcntl' in n.value:compile(n.value%'sample','remote','exec')
h={'Cache-Control':'no-store','X-Content-Type-Options':'nosniff','Referrer-Policy':'no-referrer','Content-Security-Policy':"default-src 'none'; frame-ancestors 'none'"}
checks.headers(h)
for k in h:
    try:checks.headers({i:v for i,v in h.items() if i!=k})
    except RuntimeError:continue
    raise AssertionError(k)
print('PASS missing header refusals and remote syntax')
with tempfile.TemporaryDirectory() as d:
    root=Path(d)
    cp.home=root/'offline';cp.init()
    sp.run(['openssl','req','-nodes','-new','-x509','-newkey','rsa:3072','-keyout','key.pem','-out','cert.pem','-days','1','-subj','/CN=fixture'],cwd=cp.home,check=True,stderr=sp.DEVNULL)
    vault.source=root/'members';vault.source.mkdir()
    vault.vault=root/'archives'
    (vault.source/'member.acct').write_bytes(os.urandom(36502))
    (vault.source/'market363.tsv').write_text('a\tf\tp\tTomato\t5\t20\t2026-10-01\tOpen\tid\nb\ta\tc\tConsumer\t3\tReceived')
    (vault.source/'simulation365.tsv').write_text('t\tb\tPaid\tnow\t6000')
    out=vault.backup()
    def fake(script):
        code=script.replace('/var/backups/agri380',str(root/'archives')).replace('/run/export-',str(root/'export-'))
        return sp.check_output([sys.executable,'-IB','-c',code],text=True).strip()
    cp.run=fake
    cp.export()
    cp.drill(destination=root/'restored')
    assert (root/'restored'/out.name).read_bytes()==out.read_bytes()
    path=next(cp.home.glob('*.der'))
    v=bytearray(path.read_bytes());v[-100]^=42;path.write_bytes(v)
    try:cp.drill()
    except (ValueError,sp.CalledProcessError):pass
    else:raise AssertionError()
    assert not list(root.glob('export-*'))
    print('PASS multi-chunk encrypted transfer, recovery, corruption rejection and temporary cleanup')
# Test the actual operator change on an isolated filesystem without systemd or AWS.
from unittest.mock import patch,MagicMock
import uuid
for n in ast.walk(ast.parse(Path('activate390.py').read_text())):
    if not isinstance(n,ast.Constant) or not isinstance(n.value,str) or 'import subprocess as sp,fcntl' not in n.value:continue
    with tempfile.TemporaryDirectory() as tmp:
        d=Path(tmp);uid=str(uuid.uuid4())
        script=n.value.replace('/run/agri225.lock',tmp+'/lock').replace('/proc/uptime',tmp+'/uptime').replace('/etc/systemd/system/agri361.service.d',tmp).replace('/var/lib/private/agri360/members',tmp)
        (d/'98-release380.conf').touch();(d/'uptime').write_text('600')
        (d/'principal.acct').write_text('kc361\n'+uid)
        f=d/'99-operator380.conf'
        def denied():
            try:exec(script%uid,{})
            except SystemExit:return
            raise AssertionError('Expected refusal')
        blocker=d/(uid+'.blocked');blocker.touch();denied();blocker.unlink()
        with patch('subprocess.run',side_effect=RuntimeError('test')):
            try:exec(script%uid,{})
            except RuntimeError:pass
            assert not f.exists()
        with patch('subprocess.run'),patch('urllib.request.build_opener') as op:
            op.return_value.open.return_value.__enter__.return_value.read.return_value=b'V38.0'
            exec(script%uid,{})
            assert f.read_text().split('=')[-1].strip()==uid
            exec(script%uid,{})
            f.write_text('different operator')
            denied()
            assert f.read_text()=='different operator'
        print('PASS operator activation, retry, suspension, restart failure and no replacement')
