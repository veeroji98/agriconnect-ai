import os,stat
def stage(home,folder,assets,action,reload_unit,effective):
    old=home/'boot2251.py'
    base=folder/'51-reports.conf'
    conf=folder/'60-login235.conf'
    launcher=home/'launcher235.py'
    css=home/'theme235/login/resources/css/agri235.css'
    props=home/'theme235/login/theme.properties'
    files={launcher:assets[0].encode(),css:assets[1].encode(),props:b'parent=keycloak\nimport=common/keycloak\nstyles=css/login.css css/agri235.css\n'}
    checks=''.join(f"""ExecStartPre=/usr/bin/python3 -I -B -c "import hashlib,sys;sys.exit(hashlib.sha256(open('{p}','rb').read()).hexdigest()!='{digest(data)}')"\n""" for p,data in files.items())
    cfg=('[Service]\n'+checks+'ExecStart=\nExecStart=/usr/bin/python3 -I -B '+str(launcher)+' boot\n').encode()
    need(folder.resolve()==folder and set(folder.glob('*.conf'))<={base,conf},'Unexpected boot overrides')
    for p,sha in [(old,'1a1e38bc5afd49afa7bfbd6ddea6d8354cccd50c8d45ea262ca5bcc1917e895f'),(base,'bb79c11a0a40cffe902167275e3ad04ed1a0b7a2073504f37958b86b7cf13845')]:
        need(p.resolve()==p and digest(p.read_bytes())==sha,'Expected V22.5.1')
    prior=conf.exists()
    for p,data in [(conf,cfg),*files.items()]:
        need(p.resolve()==p and (not p.exists() or (p.stat().st_uid==os.geteuid() and p.read_bytes()==data)),'Unknown theme file')
    if action=='diagnose':
        need(str(launcher if prior else old)+' boot' in effective(),'Wrong startup command')
        return prior
    if action=='verify':need(prior and all(p.exists() for p in files),'Missing theme')
    desired=action!='rollback'
    def write(p,data,mode):
        with p.open('xb') as f:
            f.write(data)
            os.fchmod(f.fileno(),mode)
    def change(on):
        if on:write(conf,cfg,0o644)
        else:conf.unlink()
        reload_unit()
    try:
        if action=='deploy':
            for d in (home/'theme235',props.parent,css.parent.parent,css.parent):
                if not d.exists():
                    d.mkdir()
                    d.chmod(0o755)
                need(d.is_dir() and d.stat().st_uid==os.geteuid() and stat.S_IMODE(d.stat().st_mode)==0o755,'Unsafe theme directory')
            for p,data in files.items():
                if not p.exists():write(p,data,0o600 if p==launcher else 0o644)
        if desired!=prior:change(desired)
        need(str(launcher if desired else old)+' boot' in effective(),'Wrong startup command')
    except BaseException:
        if conf.exists()!=prior:change(prior)
        raise
    return prior
