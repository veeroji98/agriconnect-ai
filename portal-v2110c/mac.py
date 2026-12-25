"""Local AWS orchestration. Only the named V21.8 stack in Mumbai."""
import json,subprocess as sp,os,time,sys,hashlib,gzip,base64,shutil,socket,webbrowser,urllib.request,tempfile,re
from pathlib import Path
src=Path(__file__).resolve().parent/'src'
stack='AgriConnectRuntime218'
profile=os.environ.get('AGRI_PROFILE','agri-demo')
opts=['aws','--profile',profile,'--region','ap-south-1','--no-cli-pager']
def require(ok,msg):
    if not ok:raise RuntimeError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def aws(*args):
    r=sp.run(opts+list(args)+['--output','json'],text=True,capture_output=True,timeout=80)
    if r.returncode:
        if 'InvocationDoesNotExist' in r.stderr:return {}
        raise RuntimeError(r.stderr[:400])
    return json.loads(r.stdout)
def target():
    info=aws('cloudformation','describe-stacks','--stack-name',stack)['Stacks'][0]
    require(info['StackStatus'] in ('CREATE_COMPLETE','UPDATE_COMPLETE'),'Stack is not ready')
    instance=next(v['OutputValue'] for v in info['Outputs'] if v['OutputKey']=='InstanceId')
    d=aws('ec2','describe-instances','--instance-ids',instance)['Reservations'][0]['Instances'][0]
    tags={x['Key']:x['Value'] for x in d['Tags']}
    require(tags.get('Name')=='agri-demo-v218' and tags.get('Project')=='AgriConnect' and tags.get('aws:cloudformation:stack-id')==info['StackId'],'Wrong deployment target')
    require(d['State']['Name']=='running','Start the existing demo host first')
    print('PASS Mumbai target',stack,instance,flush=True)
    return instance
def run(instance,lines):
    params=json.dumps({'commands':['set -eu','umask 077',*lines],'executionTimeout':['900']})
    require(len(params)<30000,'SSM batch exceeds local limit')
    resp=aws('ssm','send-command','--instance-ids',instance,'--document-name','AWS-RunShellScript','--comment','AgriConnect private dashboard 21.10c','--timeout-seconds','120','--parameters',params)
    cmd=resp['Command']['CommandId']
    print('SSM command',cmd,flush=True)
    for _ in range(335):
        time.sleep(3)
        r=aws('ssm','get-command-invocation','--command-id',cmd,'--instance-id',instance)
        if not r or r['Status'] in ('InProgress','Pending','Delayed','Cancelling'):continue
        for line in r.get('StandardOutputContent','').splitlines():
            if line.startswith(('PASS','STOP')):print(line[:180])
        if r['Status']!='Success':
            for line in r.get('StandardErrorContent','').splitlines():
                if line.startswith('STOP'):print(line[:180])
            raise RuntimeError('SSM '+r['Status']+'. Check this command in AWS Systems Manager. Do not share raw credentials.')
        return
    raise RuntimeError('Check command status before retrying.')
def payload():
    names=json.loads((src.parent/'files.json').read_text())
    files={}
    for name,h in names.items():
        f=src/name
        require(f.resolve().is_relative_to(src) and not f.is_symlink() and sha(f.read_bytes())==h,'Source mismatch '+name)
        files[name]=f.read_text()
        if name.endswith('.py'):compile(files[name],name,'exec')
    return files
def chunks(files,root='/opt/agri219'):
    data=gzip.compress(json.dumps(files,sort_keys=True).encode(),mtime=0)
    body=base64.b64encode(data).decode()
    digest=sha(data)
    path=root+'/portal210c'
    command=['test -f host.py && test -f identity/state/bindings.json && test -f reports/current.json || { echo "STOP Check V21.10a/b"; exit 1; }',
             'systemctl is-active --quiet agri-stop.timer || { echo "STOP Check timer"; exit 1; }',
             'awk \'$1>=6300 {exit 1}\' /proc/uptime || { echo "STOP Restart the demo first"; exit 1; }']
    start=['cd '+root]
    batches=[]
    for i in range(0,len(body),17000):
        block=body[i:i+17000]
        part=str(i//17000).zfill(3)
        lines=start+(command if not batches else [])+['mkdir -p portal210c/'+digest,'cd portal210c/'+digest]
        for j in range(0,len(block),2200):
            lines.append('printf %s '+block[j:j+2200]+(' > ' if not j else ' >> ')+part+'.part')
        batches.append(lines)
    extract="""import base64,pathlib,gzip,hashlib,json,sys
p=pathlib.Path("DIGEST")
data=base64.b64decode(b"".join((p/("%03d.part"%i)).read_bytes() for i in range(COUNT)),validate=True)
if hashlib.sha256(data).hexdigest()!=p.name:sys.exit("STOP Transfer integrity error")
for name,s in json.loads(gzip.decompress(data)).items():
 f=pathlib.Path(name)
 if f.is_absolute() or ".." in f.parts or f.is_symlink() or f.resolve().parent not in (pathlib.Path.cwd(),pathlib.Path.cwd()/"security-v19"):sys.exit("STOP Invalid file")
 f.parent.mkdir(exist_ok=True)
 t=f.with_suffix(".stage")
 t.write_text(s)
 t.replace(f)
print("PASS portal sources verified")
""".replace('DIGEST',digest).replace('COUNT',str(len(batches)))
    batches[-1]+=['cd '+path,"python3 - <<'PY'\n"+extract+"PY"]
    return batches
def tests():
    files=payload()
    with tempfile.TemporaryDirectory() as tmp:
        groups=chunks(files,tmp)
        for i,lines in enumerate(groups):
            require(len(json.dumps(lines))<29000,'Oversized transfer')
            if i==0:lines=lines[:1]+lines[4:]
            sp.run(['sh','-eu'],input='\n'.join(lines)+'\n',text=True,check=True)
        for name,value in files.items():require((Path(tmp)/'portal210c'/name).read_text()==value,'Transfer mismatch')
    print('PASS',len(files),'reviewed sources,',len(groups),'transfer batches. No AWS calls during test.')
def tunnels(instance):
    require(shutil.which('session-manager-plugin'),'Install session-manager-plugin first')
    ports=(18180,18130)
    for port in ports:
        with socket.socket() as s:
            try:s.bind(('127.0.0.1',port))
            except OSError:raise RuntimeError('Free local port '+str(port)+' by stopping the old local portal or tunnel first')
    procs=[]
    try:
        for port in ports:
            params=json.dumps(dict(portNumber=[str(port)],localPortNumber=[str(port)]))
            procs.append(sp.Popen(opts+['ssm','start-session','--target',instance,'--document-name','AWS-StartPortForwardingSession','--parameters',params]))
        client=urllib.request.build_opener(urllib.request.ProxyHandler({}))
        url='http://127.0.0.1:18130/auth/'
        for _ in range(50):
            require(all(p.poll() is None for p in procs),'A tunnel stopped. Check the AWS CLI error.')
            try:
                with client.open('http://127.0.0.1:18180/realms/agri-v13/.well-known/openid-configuration',timeout=3) as r:
                    require(json.load(r)['issuer']=='http://127.0.0.1:18180/realms/agri-v13','Unexpected issuer')
                with client.open(url,timeout=5) as r:
                    require('Private AWS demo' in r.read().decode(),'Wrong portal')
                break
            except OSError:time.sleep(1)
        else:raise RuntimeError('Tunnel readiness timed out')
        print('PASS private portal at',url,'Keep this terminal open. Ctrl+C closes the tunnels.',flush=True)
        webbrowser.open(url)
        while all(p.poll() is None for p in procs):time.sleep(1)
        raise RuntimeError('A session ended. Run open again.')
    finally:
        for p in procs:
            if p.poll() is None:p.terminate()
def main(action):
    if action=='test':tests();return
    require(action in ('deploy','verify','open','restart','stop'),'Use test, deploy, verify, open, restart or stop')
    if action=='deploy':tests()
    instance=target()
    if action=='open':tunnels(instance);return
    if action=='deploy':
        for i,batch in enumerate(chunks(payload())):
            print('Sending batch',i+1,flush=True)
            run(instance,batch)
    action='up' if action in ('deploy','restart') else action
    run(instance,['cd /opt/agri219/portal210c','python3 -B install.py '+action])
if __name__=='__main__':
    try:main(sys.argv[1])
    except KeyboardInterrupt:pass
    except Exception as e:sys.exit('STOP '+(str(e) if isinstance(e,(RuntimeError,FileNotFoundError)) else type(e).__name__))
