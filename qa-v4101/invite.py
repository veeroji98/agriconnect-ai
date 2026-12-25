"""V22.4.1 invitation helper adapted for in-memory local testing."""
from pathlib import Path
import subprocess as sp,base64,json,tempfile
import mac
def password(i,role):
    mac.require(role in ('farmer','consumer','business'),'Invalid demo role')
    # Only a short-lived public key and ciphertext travel through SSM.
    def openssl(*args,data=None):return sp.run(['openssl',*args],input=data,capture_output=True,check=True).stdout
    with tempfile.TemporaryDirectory() as temp:
        key=str(Path(temp)/'ephemeral.pem')
        openssl('genrsa','-out',key,'3072')
        pub=base64.b64encode(openssl('rsa','-in',key,'-pubout')).decode()
        cmd="""set -eu
umask 077
python3 -B - <<'END'
import base64,json,subprocess,tempfile
from pathlib import Path
with tempfile.NamedTemporaryFile() as f:
    f.write(base64.b64decode('PUB'));f.flush()
    data=json.loads(Path('/run/agri224/private/accounts.json').read_text())['ROLE'].encode()
    result=subprocess.run(['openssl','pkeyutl','-encrypt','-pubin','-inkey',f.name,'-pkeyopt','rsa_padding_mode:oaep'],input=data,capture_output=True,check=True)
    print(base64.b64encode(result.stdout).decode())
END""".replace('PUB',pub).replace('ROLE',role)
        import time
        cid=mac.aws('ssm','send-command','--instance-ids',i,'--document-name','AWS-RunShellScript','--parameters',json.dumps({'commands':[cmd]}))['Command']['CommandId']
        for _ in range(30):
            time.sleep(2)
            r=mac.aws('ssm','get-command-invocation','--command-id',cid,'--instance-id',i)
            if not r or r['Status'] in ('Pending','Delayed','InProgress'):continue
            mac.require(r['Status']=='Success','Cannot retrieve demo invitation')
            value=openssl('pkeyutl','-decrypt','-inkey',key,'-pkeyopt','rsa_padding_mode:oaep',data=base64.b64decode(r['StandardOutputContent'].strip(),validate=True))
            return value.decode()
        raise RuntimeError('Invitation timed out')
