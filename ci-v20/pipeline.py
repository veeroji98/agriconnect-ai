"""Stage only reviewed source paths. Build inside a clean temporary directory."""
from pathlib import Path
import sys,os,tempfile,hashlib,json,re,zipfile,subprocess,shutil,stat
ROOT=Path(__file__).resolve().parent.parent
CI=ROOT/'ci-v20'
OUT=ROOT/'.local/ci-v20'
JAR='ffd6a3d4652ef4bc0bc3b688d63124e97a5e67f9ddd24a64f236e3c98f64d7c4'
URL='https://repo.maven.apache.org/maven2/com/nimbusds/nimbus-jose-jwt/10.11.1/nimbus-jose-jwt-10.11.1.jar'
EXTRA=['ci-v20/'+name for name in ('pipeline.py','run.sh','sources.txt','workflow.yml','README.md','test_pipeline.py')]
BLOCK=re.compile(rb'-----BEGIN (?:[A-Z0-9 ]+ )?PRIVATE KEY-----|\bsk-(?:proj-)?[A-Za-z0-9_-]{24,}|\b(?:ghp_|github_pat_)[A-Za-z0-9_]{28,}|\bAKIA[A-Z0-9]{16}\b|(?i:\b(?:api_key|password|access_token)\s*[:=]\s*["\x27][^\s"\x27]{14,}["\x27])')
def require(ok,msg):
    if not ok:raise RuntimeError(msg)
def digest(data):return hashlib.sha256(data).hexdigest()
def read(root,name):
    require(re.fullmatch(r'(?:security-v19|accounts-v132|kube-v1111|ci-v20)/[A-Za-z0-9][A-Za-z0-9_.-]*\.(?:py|sh|java|cjs|json|html|md|txt|yml)',name),'Invalid manifest entry')
    p=root/name
    require(not p.parent.is_symlink() and not p.is_symlink() and p.is_file(),'Missing or linked source '+name)
    require(p.stat().st_size<2_000_000,'Oversized source '+name)
    data=p.read_bytes()
    require(not BLOCK.search(data),'Possible credential in '+name+' (value withheld)')
    if name.endswith('.py'):compile(data,name,'exec')
    if name.endswith('.json'):json.loads(data)
    return data
def stage(dest):
    names=read(ROOT,'ci-v20/sources.txt').decode().splitlines()
    require(len(names)==len(set(names)) and all(not n.startswith('ci-v20/') for n in names),'Invalid source list')
    for name in names+EXTRA:
        data=read(ROOT,name)
        target=dest/name
        target.parent.mkdir(parents=True,exist_ok=True)
        target.write_bytes(data)
    flow=dest/'.github/workflows/portal.yml'
    flow.parent.mkdir(parents=True)
    flow.write_bytes((dest/'ci-v20/workflow.yml').read_bytes())
    if os.getenv('GITHUB_ACTIONS')=='true':
        require((ROOT/'.github/workflows/portal.yml').read_bytes()==flow.read_bytes(),'Workflow template and active copy differ')
    (dest/'.gitignore').write_text('.local/\n.env*\n*.pem\n*.key\n*.class\n*.jar\n__pycache__/\n.DS_Store\n')
    return names
def archive(files):
    import io
    stream=io.BytesIO()
    with zipfile.ZipFile(stream,'w') as z:
        for name,data in sorted(files.items()):
            info=zipfile.ZipInfo(name,(2026,1,1,0,0,0))
            info.create_system=3
            info.external_attr=(stat.S_IFREG|0o644)<<16
            z.writestr(info,data)
    with zipfile.ZipFile(stream) as z:
        require(z.testzip() is None and set(z.namelist())==set(files),'Bad archive')
    return stream.getvalue()
def dependency():
    for folder in ['accounts-v132','security-v19','identity-v13','ci-v20']:
        file=ROOT/'.local'/folder/'jwt.jar'
        if file.is_file() and digest(file.read_bytes())==JAR:return file.read_bytes()
    print('Fetching the pinned Nimbus JWT dependency',flush=True)
    data=subprocess.check_output(['curl','-q','--fail','--silent','--show-error','--proto','=https','--max-time','60',URL],timeout=70)
    require(digest(data)==JAR,'Dependency checksum mismatch')
    with tempfile.NamedTemporaryFile(dir=OUT,delete=False) as f:f.write(data)
    Path(f.name).replace(OUT/'jwt.jar')
    return data
def run(dest,mode):
    names=stage(dest)
    snapshot={n:(dest/n).read_bytes() for n in names+EXTRA+['.gitignore','.github/workflows/portal.yml']}
    def cmd(*args):
        subprocess.run(args,cwd=dest,timeout=180,check=True,env={k:v for k,v in os.environ.items() if k in ('HOME','PATH','JAVA_HOME','TMPDIR','LANG','LC_ALL','SYSTEMROOT')})
    require(shutil.which('node'),'Node is required for dashboard tests')
    require(sys.version_info>=(3,10),'Use Python 3.10 or newer')
    cmd('node','--version')
    cmd('node','-e','if(Number(process.versions.node.split(".")[0])<18)process.exit(1)')
    version=subprocess.check_output(['java','-XshowSettings:properties','-version'],stderr=subprocess.STDOUT,text=True)
    require(re.search(r'java.specification.version = 21\s',version),'Select a Java 21 JDK')
    cmd('python3','-I','-B','ci-v20/test_pipeline.py')
    cmd('bash','security-v19/run.sh','test')
    classes=dest/'classes'
    classes.mkdir()
    base=['PaidBudget','PaidBudgetTest','Research','ResearchTest']
    tests=['PaidBudgetTest','ResearchTest']
    files=['security-v19/'+n+'.java' for n in base]
    if mode=='release':
        (dest/'jwt.jar').write_bytes(dependency())
        files=[n for n in names if n.endswith('.java')]
        tests+=['DraftTest','MarketTest','MembershipTest','OrdersTest','DemandTest']
    cmd('java','-m','jdk.compiler/com.sun.tools.javac.Main','-source','21','-target','21','-proc:none','-cp','jwt.jar','-d','classes',*files)
    for test in tests:cmd('java','-cp','classes'+os.pathsep+'jwt.jar',test)
    if mode=='test':
        print('PASS offline checks. Full portal compilation requires release.')
        return
    if mode=='release':
        snapshot.update({'classes/'+p.name:p.read_bytes() for p in classes.glob('*.class')})
        snapshot['jwt.jar']=(dest/'jwt.jar').read_bytes()
        snapshot['manifest.json']=json.dumps({n:digest(b) for n,b in snapshot.items()},sort_keys=True).encode()
    require(all((dest/n).read_bytes()==snapshot[n] for n in names+EXTRA),'Sources changed while testing')
    data=archive(snapshot)
    target=OUT/mode
    target.mkdir(exist_ok=True)
    for name,content in [('portal.zip',data),('portal.sha256',(digest(data)+'  portal.zip\n').encode())]:
        with tempfile.NamedTemporaryFile(dir=target,delete=False) as f:f.write(content)
        Path(f.name).replace(target/name)
    print('PASS',mode,len(snapshot),'files',target/'portal.zip',digest(data))
if __name__=='__main__':
    try:
        mode=sys.argv[1]
        require(mode in ('test','export','release'),'Use test, export or release')
        require(not (ROOT/'.local').is_symlink() and not OUT.is_symlink() and not (OUT/mode).is_symlink(),'Linked output directory')
        OUT.mkdir(parents=True,exist_ok=True)
        with tempfile.TemporaryDirectory() as d:run(Path(d),mode)
    except (OSError,RuntimeError,subprocess.SubprocessError) as e:sys.exit('STOP '+str(e)[:220])
