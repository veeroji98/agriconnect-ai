import sys, json, base64, gzip, subprocess, tempfile, re, shutil, contextlib, io
from pathlib import Path
here=Path(__file__).resolve().parent
root=here.parent
sys.path[:0]=[str(here),str(root/'boot-v225'),str(root/'portal-v2110c')]
import mac,adapt,host,checks,preview
need=host.need

def build():
    rel='security-v19/portal.html'
    old=(root/'portal-v2110c/src'/rel).read_bytes()
    need(host.digest(old)=='f58353b3b9e3672af0300260e649134dbf0c52e1a30a8e415cd1f830775dbc41','Expected original V21.10c portal.html')
    css=(here/'login.css').read_text()
    art=(here/'fields.svg').read_text().replace('<svg ','<svg preserveAspectRatio="xMidYMid slice" ')
    for name in re.findall(r'id="(\w+)"',art):
        art=art.replace('id="'+name+'"','id="login235'+name+'"').replace('#'+name+')','#login235'+name+')').replace('#'+name+'"','#login235'+name+'"')
    js=(here/'welcome.html').read_text().strip().replace('SCENE',art)
    farm=root/'farmer-v231'
    oldcss,oldjs=[(farm/n).read_text(encoding='utf8') for n in ('farm.css','farm.js')]
    need(host.digest(oldcss.encode())=='dd59dc0f2d73a2df66ad480f431bd30fd0809c96b5174f70a3cca31e7e7bc7d4' and host.digest(oldjs.encode())=='6468973487f20484186c5d69e4bd006a03440b5424fc283ce3115b4dcf16e01a','Expected original farmer-v231 files')
    base=old.decode().replace('<body class=', '<body data-farm="@ROLE@" class=').replace('</style></head>',oldcss+'</style></head>').replace('</script>',oldjs+'</script>')
    shop=root/'consumer-v232'
    sc,sj=[(shop/n).read_text(encoding='utf8') for n in ('shop.css','shop.js')]
    need(host.digest(sc.encode())=='3ebd21bb14f71e61ff57ae2b7857172fb06d6bf0d6c762d76dfd7301019550cd' and host.digest(sj.encode())=='7340bb9be866bd7356e6821f468bbe71c08924eac10b32670dd6c95dc3d268a1','Expected original consumer-v232 files')
    base=base.replace('<body data-farm=', '<body data-shop="@ROLE@" data-farm=').replace('</style></head>',sc+'</style></head>').replace('</script>',sj+'</script>')
    bc,bj=[(root/'business-v233'/n).read_text() for n in ('buy.css','buy.js')]
    need(host.digest(bc.encode())=='12bf99f621ccb12e40a22dbe6016e220de297ec13418f2a77c902c540bc49509' and host.digest(bj.encode())=='21a17c527a7ae116605470f2580543962717c2aac0f516b1a2d32be7e24c2107','Expected original V23.3')
    base=base.replace('<body data-shop=', '<body data-buy="@ROLE@" data-shop=').replace('</style></head>',bc+'</style></head>').replace('</script>',bj+'</script>')
    before=[base,adapt.patch(rel,base)]
    after=[host.transform(s,css,js) for s in before]
    need(adapt.patch(rel,after[0])==after[1],'Boot adapter mismatch')
    pairs=[[host.digest(s.encode()) for s in pair] for pair in zip(before,after)]
    return before,after,[css,js,pairs]

assets=[(here/n).read_text() for n in ('launcher.py','agri235.css')]
def remote(action,config):
    payload=base64.b64encode(gzip.compress(json.dumps([config,assets]).encode())).decode()
    code=(here/'host.py').read_text()+(here/'theme.py').read_text()+f"""
try:
    main({action!r},{payload!r})
except Exception as e:
    if isinstance(e,RuntimeError) and str(e).startswith('Unknown template'): sys.exit('STOP Expected V23.3 or V23.5 portal template.')
    safe=('Less than 20 minutes left. Start a new demo window.','Unexpected shutdown timer','Start demo','Startup files changed','Check template owner or path','Wrong startup command','Unexpected boot overrides','Unknown theme file','Expected V22.5.1','Missing theme','Unsafe theme directory','Theme pending','Login screen mismatch','Theme unavailable','Theme link missing','Login update missing','Template integrity mismatch')
    reason=str(e) if isinstance(e,RuntimeError) and str(e) in safe else type(e).__name__
    sys.exit('STOP V23.5.1 '+phase+' - '+reason)
"""
    compile(code,'ssm','exec')
    script="python3 -I -B - <<'AGRI235'\n"+code+'\nAGRI235\n'
    need(len(json.dumps(dict(commands=['set -eu','umask 077',script],executionTimeout=['900'])))<30000,'Transfer too large')
    return script

def tests(before,after,config):
    for act in ('diagnose','deploy','verify','check-theme','rollback'): remote(act,config)
    for a,b in zip(before,after):
        need(host.transform(b,*config[:2],reverse=True)==a,'Reverse failed')
        need(a.count('@NONCE@')==b.count('@NONCE@')==1 and b.count('<script')==1,'Unexpected script')
    if shutil.which('node'):
        subprocess.run(['node','--check'],input=after[1].split('<script nonce="@NONCE@">')[1].split('</script>')[0],text=True,check=True)
    with tempfile.TemporaryDirectory() as td:
        paths=[Path(td).resolve()/n for n in ['base','active']]
        for p,s in zip(paths,before):p.write_bytes(s.encode())
        starts=[]
        def run(act,fail=False):
            def verify(on):
                need([p.read_text(encoding='utf8') for p in paths]==(after if on else before),'Template content mismatch')
                if fail:raise ValueError()
            host.switch(paths,config,act,lambda:starts.append(1),verify)
        try:
            with contextlib.redirect_stdout(io.StringIO()): run('deploy',True)
        except ValueError:pass
        need([p.read_bytes() for p in paths]==[s.encode() for s in before],'Recovery failed')
        for act in ['deploy','deploy','verify','rollback','rollback']:run(act)
        need(len(starts)==4,'Unexpected restarts')
        paths[1].write_bytes(b'custom')
        try:run('deploy')
        except RuntimeError:pass
        else:raise RuntimeError('Unknown template accepted')
        need(paths[0].read_bytes()==before[0].encode() and paths[1].read_bytes()==b'custom','Unexpected write')
    import test_theme
    test_theme.run(assets)
    sample=preview.sample(after[1])
    need('<form' not in sample and '<script' not in sample and sample.count(' disabled')==3,'Unsafe preview')
    need(after[1].count('id=welcome235')==1 and '<form method=post action=/auth/login><button>Continue with Keycloak →</button></form>' in config[1] and '<input' not in config[1],'Unexpected login form')
    print('PASS V23.5 offline template, boot, nonce, transfer, recovery and rollback tests')

def main(action):
    need(action in ('test','preview','diagnose','deploy','verify','check-theme','rollback'),'Choose test, preview, deploy, verify, check-theme or rollback')
    before,after,config=build()
    tests(before,after,config)
    if action=='test':return
    if action=='preview':
        page=here/'preview.html'
        page.write_bytes(preview.sample(after[1]).encode())
        subprocess.run(['open',str(page)],check=True)
        return
    need(mac.aws('sts','get-caller-identity')['Arn']=='arn:aws:iam::965952693857:user/agri-deployer','Unexpected AWS identity')
    instance=mac.target()
    need(instance=='i-0bd3d7e64af4bfc5d','Unexpected host')
    if action=='deploy':checks.outside()
    mac.run(instance,[remote(action,config)])
    if action in ('rollback','diagnose'):return
    print('Checking public HTTPS. External check failures leave the selected version installed.')
    if action!='rollback':checks.outside()
if __name__=='__main__':
    try:main(sys.argv[1] if len(sys.argv)==2 else '')
    except Exception as e:sys.exit('STOP '+(str(e) if isinstance(e,RuntimeError) else type(e).__name__))
