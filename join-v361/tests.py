import tempfile,os,sys,hashlib,subprocess
from pathlib import Path
from unittest.mock import patch
from types import SimpleNamespace
import host as h,manage,realm

for action in ('deploy','diagnose','verify','rollback'):
    manage.payload(action)
r=realm.realm('offline')
c,w=realm.clients('offline')
assert c['redirectUris']==[realm.cb] and c['attributes']['pkce.code.challenge.method']=='S256'
assert not c['directAccessGrantsEnabled'] and not w['publicClient'] and not w['fullScopeAllowed']
assert not r['registrationAllowed'] and r['bruteForceProtected']
print('PASS offline realm, PKCE, role and SSM payload checks')

source=Path.cwd()
with tempfile.TemporaryDirectory() as tmp:
    lab=Path(tmp)
    for name in ('root','state','unit','conf','boot','prev','old','store','key','jar'):
        p=lab/getattr(h,name).relative_to('/')
        p.parent.mkdir(parents=True,exist_ok=True)
        setattr(h,name,p)
    h.root.mkdir(exist_ok=True)
    for f in ['boot.service','unit']:(h.root/f).write_bytes((source/f).read_bytes())
    h.jar.write_bytes(b'placeholder')
    jdk=lab/'usr/lib/jvm/java-21-test-corretto/bin'
    jdk.mkdir(parents=True);(jdk/'javac').touch()
    uptime=lab/'proc/uptime';uptime.parent.mkdir();uptime.write_text('500 1')
    def path(name):return lab/name.lstrip('/')
    h.Path=path
    h.inspect=lambda:('10.5.0.3',dict(KC_BOOTSTRAP_ADMIN_USERNAME='test',KC_BOOTSTRAP_ADMIN_PASSWORD='test'))
    h.checkform=lambda ip:None
    h.realm.provision=lambda *args:None
    h.active=lambda *args:True
    h.ctl=lambda *args:'enabled'
    h.ready=lambda:None
    h.run=lambda *args:'0'
    h.hashlib=SimpleNamespace(sha256=lambda _:SimpleNamespace(hexdigest=lambda:'ffd6a3d4652ef4bc0bc3b688d63124e97a5e67f9ddd24a64f236e3c98f64d7c4'))
    before='app.agriconnectai.com {\n    handle /auth/* {\n        reverse_proxy 127.0.0.1:18430\n    }\n}\nauth.agriconnectai.com {\n    @login {\n    }\n}\n'
    h.conf.write_text(before.replace('    handle /auth/* {',h.route+'    handle /auth/* {'))
    h.old.mkdir(exist_ok=True);(h.old/'original').write_text(before)
    h.prev.write_text('original');(h.old/'unit').write_text('original')
    with patch.object(h.shutil,'disk_usage',lambda p:SimpleNamespace(free=2**32)),patch('builtins.print'):
        h.main('diagnose');h.main('deploy');h.main('verify')
        assert h.conf.read_text().count(h.route)==1 and '/admin/' not in h.conf.read_text()
        h.main('rollback')
        assert h.conf.read_text()==before and h.key.exists()
        h.prev.unlink()
        h.main('deploy')
        h.shutil.rmtree(h.state);h.unit.unlink();h.conf.write_text(before)
        h.main('boot');h.main('verify')
        h.main('rollback')
        uptime.write_text('6500 0')
        try:h.main('deploy')
        except RuntimeError as e:assert 'twenty' in str(e)
        else:raise AssertionError()
print('PASS simulated V36.0.1 upgrade, clean install, reboot, cutoff and rollback')
