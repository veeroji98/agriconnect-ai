import base64,hashlib,os,re,subprocess as sp,tempfile,sys,secrets,shutil
from pathlib import Path
from remote import need,run
import vault
home=Path.home()/'.agriconnect-recovery'
def init():
    home.mkdir(mode=0o700,exist_ok=True)
    need(not home.is_symlink() and home.stat().st_mode&0o077==0)
def keys():
    init()
    need(not (home/'key.pem').exists() and not (home/'cert.pem').exists(),'Existing key pair. Use export or drill.')
    print('Choose a strong backup passphrase. Keep it and an independent copy of the encrypted key safe.',flush=True)
    sp.run(['openssl','req','-new','-x509','-newkey','rsa:3072','-keyout','key.pem','-out','cert.pem','-days','730','-subj','/CN=AgriConnectRecovery'],cwd=home,check=True)
def encrypt(cert,token):
    need(re.fullmatch('[a-f0-9]{32}',token))
    return f"""import subprocess as sp,hashlib,tempfile,base64
from pathlib import Path
folder=Path('/var/backups/agri380')
source=sorted(folder.glob('*.zip'))[-1]
assert not source.is_symlink() and source.stat().st_size<480000
assert hashlib.sha256(source.read_bytes()).hexdigest()==source.stem.split('-')[1]
with tempfile.TemporaryDirectory() as d:
    p=Path(d,'public.pem');p.write_bytes(base64.b64decode('{base64.b64encode(cert).decode()}'))
    data=sp.check_output(['openssl','smime','-encrypt','-binary','-aes256','-outform','DER','-in',str(source),str(p)])
    path=Path('/run/export-{token}.der')
    with path.open('xb') as out:out.write(data)
    print(source.name,len(data),hashlib.sha256(data).hexdigest())
"""
def export():
    init()
    token=secrets.token_hex(16)
    path='/run/export-'+token+'.der'
    cert=(home/'cert.pem').read_bytes()
    need(cert.startswith(b'-----BEGIN CERTIFICATE-----') and b'PRIVATE' not in cert)
    try:
        name,n,digest=run(encrypt(cert,token)).split()
        need(re.fullmatch(r'\d+-[a-f0-9]{64}\.zip',name) and 0<int(n)<500000)
        data=bytearray()
        for off in range(0,int(n),15000):
            data.extend(base64.b64decode(run(f"import base64\nwith open('{path}','rb') as f:\n f.seek({off});print(base64.b64encode(f.read(15000)).decode())"),validate=True))
        need(len(data)==int(n) and hashlib.sha256(data).hexdigest()==digest)
        target=home/(name+'.der')
        with target.open('xb') as f:f.write(data)
    finally:run(f"from pathlib import Path\nPath('{path}').unlink(missing_ok=True)")
    drill(target)
def drill(target=None,destination=None):
    init()
    if target is None:target=sorted(home.glob('*.zip.der'))[-1]
    need(target.parent==home and not target.is_symlink() and re.fullmatch(r'\d+-[a-f0-9]{64}\.zip\.der',target.name))
    with tempfile.TemporaryDirectory(dir=home) as d:
        vault.vault=Path(d);z=Path(d,target.stem)
        sp.run(['openssl','smime','-decrypt','-binary','-inform','DER','-in',str(target),'-recip',str(home/'cert.pem'),'-inkey',str(home/'key.pem'),'-out',str(z)],check=True)
        stage=Path(d,'members');stage.mkdir()
        vault.unpack(z,stage)
        if destination:
            dest=Path(destination)
            dest.mkdir(mode=0o700)
            shutil.copyfile(z,dest/z.name)
        print('PASS off-host member archive, digest, isolated restore and ledger',target.name)
if __name__=='__main__':
    os.umask(0o077)
    if sys.argv[1]=='extract':drill(destination=sys.argv[2])
    else:dict(keys=keys,export=export,drill=drill)[sys.argv[1]]()
