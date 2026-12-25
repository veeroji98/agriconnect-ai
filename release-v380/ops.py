"""Existing host only. No operator account is selected automatically."""
import sys,uuid,base64
from pathlib import Path
def commands(action,arg=''):
    if action in ('backup','drill'):
        return ["python3 -IB - "+action+" <<'VAULT380'\n"+Path('vault.py').read_text()+"\nVAULT380"]
    if action=='schedule':
        return ["""set -eu
test -f /opt/agri380/vault.py
for f in /etc/systemd/system/agri380vault.service /etc/systemd/system/agri380vault.timer; do
  if test -e "$f"; then grep -q '^Description=AgriConnect V38 member backup' "$f" || exit 1; fi
done
cat > /etc/systemd/system/agri380vault.service <<'SERVICE'
[Unit]
Description=AgriConnect V38 member backup
After=agri361.service
[Service]
Type=oneshot
UMask=0077
ExecStart=/usr/bin/python3 -IB /opt/agri380/vault.py backup
SERVICE
cat > /etc/systemd/system/agri380vault.timer <<'TIMER'
[Unit]
Description=AgriConnect V38 member backup timer
[Timer]
OnActiveSec=15min
OnUnitActiveSec=30min
[Install]
WantedBy=timers.target
TIMER
systemctl daemon-reload
systemctl enable --now agri380vault.timer
systemctl is-active --quiet agri380vault.timer
echo PASS Member backup timer enabled"""]
    if action=='admin':
        if arg!='off' and str(uuid.UUID(arg))!=arg:raise ValueError('Expected immutable member UUID')
        return ["""python3 -IB - <<'ADMIN380'
from pathlib import Path
import subprocess as sp
arg=%r
p=Path('/etc/systemd/system/agri361.service.d/99-operator380.conf')
if not p.with_name('98-release380.conf').is_file():raise SystemExit('STOP V38 inactive')
if p.is_symlink() or (p.exists() and not p.read_text().startswith('[Service]\\nEnvironment=AGRI380_ADMIN=')):raise SystemExit('STOP operator file drift')
if arg=='off':
    p.unlink(missing_ok=True)
else:
    valid=[a for a in Path('/var/lib/private/agri360/members').glob('*.acct') if a.read_text().splitlines()[:2]==['kc361',arg]]
    if len(valid)!=1:raise SystemExit('STOP member missing')
    temp=p.with_suffix('.tmp')
    temp.write_text('[Service]\\nEnvironment=AGRI380_ADMIN='+arg+'\\n')
    temp.replace(p)
for cmd in (['daemon-reload'],['restart','agri361.service'],['is-active','--quiet','agri361.service']):
    sp.run(['systemctl']+cmd,check=True)
print('PASS operator configuration changed')
ADMIN380"""%arg]
    raise ValueError()
if __name__=='__main__':
    cmds=commands(sys.argv[1],sys.argv[2] if len(sys.argv)>2 else '')
    sys.path.insert(0,str(Path('../portal-v2110c').resolve()))
    import mac
    host=mac.target()
    if host!='i-0bd3d7e64af4bfc5d':sys.exit('STOP target mismatch')
    mac.run(host,cmds)
