"""Build or run the member application with no AWS dependencies."""
from pathlib import Path
import hashlib, os, shutil, subprocess as sp, sys, tempfile, time, urllib.request as net, urllib.error, socket
here=Path(__file__).resolve().parent
root=here.parent
src=root/'release-v420'
home=Path(os.environ.get('AGRI_HOME',Path.home()/'.agriconnect-portable')).resolve()
os.umask(0o077)
if home.is_relative_to(root):sys.exit('Keep runtime files outside source')
home.mkdir(parents=True,exist_ok=True)
if home.stat().st_mode&0o077:sys.exit('AGRI_HOME must be private (0700)')
def build():
    sys.path.insert(0,str(src))
    import sandbox
    jar=home/'nimbus.jar'
    if jar.exists():os.environ['NIMBUS_JAR']=str(jar)
    if not jar.exists():sandbox.jar(home)
    if hashlib.sha256(jar.read_bytes()).hexdigest()!=sandbox.sha:sys.exit('Unexpected jar')
    out=Path(tempfile.mkdtemp(dir=home,prefix='build-'))
    sp.run(['java','-m','jdk.compiler/com.sun.tools.javac.Main','-source','21','-target','21','-encoding','UTF-8','-proc:none','-cp',jar,'-d',out,src/'Join.java'],check=True)
    for name in ['index.html','ui.js','ui.css']:shutil.copyfile(src/'web'/name,out/name)
    if os.environ.get('AGRI_REPORT'):
        import reports
        (out/'reports.json').write_text(reports.make(Path(os.environ['AGRI_REPORT']).read_text(),(src/'national.json').read_text()))
    print('PASS compiled member service',out,flush=True)
    return ['java','-Djdk.httpclient.allowRestrictedHeaders=host','-Djoin.web='+str(out),'-Djoin.kc=http://127.0.0.1:18182','-cp',str(out)+os.pathsep+str(jar),'Join']
def smoke(cmd):
    with socket.socket() as s:s.bind(('127.0.0.1',18360))
    op=net.build_opener(net.ProxyHandler({}))
    with tempfile.TemporaryDirectory(dir=home) as tmp:
        p=sp.Popen(cmd,cwd=tmp)
        try:
            for _ in range(80):
                if p.poll() is not None:sys.exit('Java exited')
                try:
                    with op.open('http://127.0.0.1:18360/join/',timeout=2) as r:
                        if r.read()!=(src/'web/index.html').read_bytes():sys.exit('Wrong application')
                    break
                except net.URLError:time.sleep(.2)
            else:sys.exit('No response')
            for name in ['ui.js','ui.css']:
                with op.open('http://127.0.0.1:18360/join/'+name,timeout=3) as r:
                    if r.read()!=(src/'web'/name).read_bytes():sys.exit('Wrong asset')
            try:op.open(net.Request('http://127.0.0.1:18360/join/api',data=b'action=me',headers={'Origin':'https://app.agriconnectai.com','X-Join':'1'}),timeout=3)
            except urllib.error.HTTPError as e:
                if e.code!=401:raise
            else:sys.exit('Unexpected anonymous API access')
            print('PASS local Java, HTML, CSS, JS and anonymous API denial')
        finally:
            p.terminate();p.wait(timeout=10)
if __name__=='__main__':
    action=sys.argv[1]
    os.environ.pop('AGRI380_GATEWAY',None)
    if action=='smoke':smoke(build())
    elif action=='build':build()
    elif action=='init':
        import secrets,getpass
        sys.path.insert(0,str(root/'join-v361'))
        import realm
        key=home/'key'
        if key.exists():sys.exit('Preserve existing provisioner. Never initialize over restored identity data.')
        secret=secrets.token_urlsafe(40)
        with key.open('x') as f:f.write(secret)
        realm.provision('http://127.0.0.1:18182',input('Local Keycloak administrator username > '),getpass.getpass('Local administrator password > '),secret,True,True)
    elif action=='run':
        if not (home/'key').is_file():sys.exit('Restore the matching provisioner key or initialize a fresh realm first')
        cmd=build();os.chdir(home);os.environ['CREDENTIALS_DIRECTORY']=str(home)
        os.execvp('java',cmd)
    else:sys.exit('Use smoke, build, init or run')
