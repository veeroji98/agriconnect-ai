"""Build against the pinned portal. This launcher never starts or stops EC2."""
import sys,json,os,base64,gzip,subprocess,tempfile,secrets,hashlib,re
from pathlib import Path
here=Path(__file__).resolve().parent
root=here.parent
sys.path[:0]=[str(here),str(root/'boot-v225'),str(root/'portal-v2110c')]
import host,mac,checks,adapt
need=host.need
def read(name):return (root/'java-v3411'/name).read_text(encoding='utf8')
def previous(folder):
    code="import sys,json;sys.path.insert(0,'.');import manage;print(json.dumps(manage.build()[1]))"
    return json.loads(subprocess.check_output([sys.executable,'-I','-B','-c',code],cwd=root/folder))
def baseline():
    java=previous('session-v2401')
    web=previous('multi-v242')
    start=[java[1],web[0],java[3],web[1]]
    first,pins=json.loads(read('base.json'))
    v26=[host.transform(t,first[i%2]) for i,t in enumerate(start)]
    need([[host.digest(v.encode()) for v in pair] for pair in zip(start,v26)]==pins,'Unexpected V24.2 or V26 source')
    worker=read('store34.py')+'\n'+read('bridge.py')
    compile(worker,'exchange','exec')
    # Base64 text is stable across local platforms.
    # Use uncompressed source to make the release digest independent of zlib versions.
    inc=read('Exchange.java.inc').replace("gzip.decompress(base64.b64decode('WORKER341'))","base64.b64decode('WORKER341')").replace('WORKER341',base64.b64encode(worker.encode()).decode())
    entry='    void serve(HttpExchange x)throws Exception{'
    path='if(path.equals("/auth/research"))'
    tabs='<div class=tabs>'
    pane='<section id=farm260 hidden>'
    ui='<style>'+read('style.css')+'</style>'+read('index.html')
    js=";(()=>{const shadow=document.getElementById('exchange341').attachShadow({mode:'open'});shadow.innerHTML="+json.dumps(ui,ensure_ascii=False)+";\n"+read('app.js')+"\n})();\n"
    hook='function createAssistant240()'
    delta=[[[entry,inc+entry],[path,'''if(path.equals("/auth/allocate") && "341".equals(x.getRequestHeaders().getFirst("X-Agri-Exchange"))){
            exchange341(x,session);return;
        }
        '''+path]],[[tabs,tabs+'<button type=button data-tab=exchange341 aria-pressed=false>Field exchange</button>'],[pane,'<section id=exchange341 hidden></section>'+pane],[hook,js+hook],["'Intelligence · V26.0'","'Intelligence · V34.1'"],["'AgriConnect AI · V26.0'","'AgriConnect AI · V34.1'"]]]
    base=os.environ.get('AGRI_BASE','242')
    need(base in ('242','26'),'AGRI_BASE must be 242 or 26')
    before=v26 if base=='26' else start
    edits=delta if base=='26' else [a+b for a,b in zip(first,delta)]
    after=[host.transform(t,edits[i%2]) for i,t in enumerate(before)]
    need([adapt.patch('security-v19/'+n,t) for n,t in zip(['Insights.java','insights.html'],after)]==after[2:],'Boot adapter mismatch')
    hashes=[[host.digest(t.encode()) for t in pair] for pair in zip(before,after)]
    return before,after,[edits,hashes]
def scripts(action,config):
    raw=base64.b64encode(gzip.compress(json.dumps(config,ensure_ascii=False).encode())).decode()
    code=(here/'host.py').read_text()+"\ntry:main("+repr(action)+","+repr(raw)+")\nexcept Exception as e:sys.exit('STOP '+(str(e)[:100] if isinstance(e,RuntimeError) else type(e).__name__))"
    compile(code,'ssm','exec')
    packed=base64.b64encode(gzip.compress(code.encode())).decode()
    sha=host.digest(packed.encode())
    path='/run/agri341-'+secrets.token_hex(16)
    chunks=[packed[i:i+22000] for i in range(0,len(packed),22000)]
    lines=[]
    for i,chunk in enumerate(chunks):
        op='xb' if not i else 'ab'
        script=f"p={path!r}\nwith open(p,{op!r}) as f:f.write({chunk.encode()!r})\n"
        if i==len(chunks)-1:
            script+="""import gzip,hashlib,base64,os
with open(p,'rb') as f:data=f.read()
os.unlink(p)
if hashlib.sha256(data).hexdigest()!='SHA':raise SystemExit('STOP Transfer mismatch')
exec(gzip.decompress(base64.b64decode(data)))
""".replace('SHA',sha)
        compile(script,'transfer','exec')
        need(len(json.dumps(script))<29000,'Oversize batch')
        lines.append("python3 -I -B - <<'PY341'\n"+script+"\nPY341")
    return lines
def test(before,after,config):
    for i,(a,b) in enumerate(zip(before,after)):
        need(host.transform(b,config[0][i%2],True)==a,'Reverse mismatch')
    for script in re.findall(r'<script[^>]*>(.*?)</script>',after[3],re.S):
        subprocess.run(['node','--check'],input=script,text=True,check=True)
    for name in ['deploy','verify','diagnose','rollback']:scripts(name,config)
    with tempfile.TemporaryDirectory() as tmp:
        paths=[Path(tmp).resolve()/str(i) for i in range(4)]
        for p,s in zip(paths,before):p.write_bytes(s.encode())
        def check(on):
            need([p.read_text() for p in paths]==(after if on else before),'Switch mismatch')
        import contextlib,io
        try:
            with contextlib.redirect_stdout(io.StringIO()):
                host.switch(paths,config,'deploy',lambda:None,lambda on:need(False,'injected error'))
        except RuntimeError as e:need(str(e)=='injected error','Unexpected test failure: '+str(e))
        check(False)
        for act in ('deploy','deploy','verify','rollback'):host.switch(paths,config,act,lambda:None,check)
        paths[0].write_text('custom')
        try:host.switch(paths,config,'deploy',lambda:None,check)
        except RuntimeError as e:need('Unknown template' in str(e),'Unexpected test failure: '+str(e))
        else:raise RuntimeError('Accepted drift')
    print('PASS offline boot, scripts, rollback and drift refusal')
def main(action):
    if action=='test':
        test(*build())
        return
    need(action in ('deploy','diagnose','verify','rollback','restart'),'Use test, diagnose, deploy, verify, rollback or restart')
    need(mac.aws('sts','get-caller-identity')['Arn']=='arn:aws:iam::965952693857:user/agri-deployer','Unexpected account')
    instance=mac.target()
    need(instance=='i-0bd3d7e64af4bfc5d','Unexpected host')
    if action=='restart':
        mac.run(instance,["""systemctl is-active --quiet agri-stop.timer
systemctl is-active --quiet agri225.service
test -f /run/systemd/system/agri223.service.d/224.conf
flock -n /run/agri225.lock systemctl restart agri224.service
systemctl is-active --quiet agri224.service
echo PASS Java portal restarted"""])
        checks.outside()
        return
    a,b,c=build()
    if action=='deploy':
        test(a,b,c)
        checks.outside()
    for script in scripts(action,c):mac.run(instance,[script])
    if action!='diagnose':
        checks.outside()
        host.probe(False,True)
from patch35 import upgrade
def build():
    result=upgrade(baseline()[1],host,read,adapt)
    need(result[2][1]==json.loads((here/'pins.json').read_text()),'V34.1.1 or V35 sources changed')
    return result
if __name__=='__main__':
    try:main(sys.argv[1])
    except Exception as e:sys.exit('STOP '+(str(e) if isinstance(e,RuntimeError) else type(e).__name__))

