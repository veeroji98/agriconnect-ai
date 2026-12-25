import sys,base64,hashlib,json,shlex
from pathlib import Path
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent/'portal-v2110c'))
import mac
need=mac.require
runner='python3 -I -B /opt/agri227/backup.py '
def commands(action):
    if action=='preflight':
        return ["export AWS_PAGER=''","python3 -I -B - preflight <<'PY227'\n"+(here/'backup.py').read_text()+"\nPY227"]
    if action=='install':
        cmds=["install -d -m 700 /opt/agri227","stage=$(mktemp -d /opt/agri227/stage.XXXXXXXX)",'''trap 'rm -rf -- "$stage"' EXIT''']
        for f in ['backup.py','agri227.service','agri227.timer']:
            raw=(here/f).read_bytes()
            target=('/opt/agri227/' if f.endswith('.py') else '/etc/systemd/system/')+f
            cmds.extend(['echo '+base64.b64encode(raw).decode()+' | base64 -d > "$stage/'+f+'"',
                         'echo "'+hashlib.sha256(raw).hexdigest()+'  $stage/'+f+'" | sha256sum -c - >/dev/null',
                         'if [ -e '+target+' ]; then cmp -s "$stage/'+f+'" '+target+' || { echo STOP Existing file differs; exit 1; }; fi'])
        cmds.extend(['python3 -I -B "$stage/backup.py" backup',
                     'install -m 600 "$stage/backup.py" /opt/agri227/backup.py',
                     'install -m 644 "$stage/agri227.service" "$stage/agri227.timer" /etc/systemd/system/',
                     'systemctl daemon-reload','systemctl enable --now agri227.timer','systemctl is-active --quiet agri227.timer','echo PASS V22.7 timer enabled'])
        return cmds
    if action=='disable':return ['systemctl disable --now agri227.timer','echo PASS Future scheduled backups disabled']
    if action=='status':return ['echo PASS Timer $(systemctl is-active agri227.timer)','echo PASS Last-service-result $(systemctl show agri227.service -p Result --value)','systemctl list-timers agri227.timer --no-pager --no-legend | sed "s/^/PASS /"',runner+'status','systemctl is-active --quiet agri227.timer']
    need(action in ('backup','drill','verify'),'Use test, preflight, install, status, backup, verify, drill, costs or disable')
    return [runner+action]
def main(action):
    lines=commands(action)
    need(mac.aws('sts','get-caller-identity')['Arn']=='arn:aws:iam::965952693857:user/agri-deployer','Use agri-deployer')
    iid=mac.target()
    need(iid=='i-0bd3d7e64af4bfc5d','Unexpected instance')
    mac.run(iid,lines)
if __name__=='__main__':
    try:main(sys.argv[1])
    except Exception as e:sys.exit('STOP '+(str(e)[:160] if type(e)==RuntimeError else type(e).__name__))
