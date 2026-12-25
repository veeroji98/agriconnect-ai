import sys,base64,hashlib,json,shlex
from pathlib import Path
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent/'portal-v2110c'))
import mac
need=mac.require
runner='python3 -I -B /opt/agri228/agent.py '
def commands(action):
    if action=='preflight':
        return ["export AWS_PAGER=''","python3 -I -B - who <<'PY228'\n"+(here/'agent.py').read_text()+"\nPY228", "systemctl is-active --quiet agri227.timer || { echo STOP Backup timer inactive; exit 1; }"]
    if action=='install':
        cmds=["install -d -m 700 /opt/agri228","stage=$(mktemp -d /opt/agri228/stage.XXXXXXXX)",'''trap 'rm -rf -- "$stage"' EXIT''']
        for f in ['agent.py','agri228.service','agri228.timer']:
            raw=(here/f).read_bytes()
            target=('/opt/agri228/' if f.endswith('.py') else '/etc/systemd/system/')+f
            cmds.extend(['echo '+base64.b64encode(raw).decode()+' | base64 -d > "$stage/'+f+'"',
                         'echo "'+hashlib.sha256(raw).hexdigest()+'  $stage/'+f+'" | sha256sum -c - >/dev/null',
                         'if [ -e '+target+' ]; then cmp -s "$stage/'+f+'" '+target+' || { echo STOP Existing file differs; exit 1; }; fi'])
        cmds.extend(['python3 -I -B "$stage/agent.py" who',
                     'install -m 600 "$stage/agent.py" /opt/agri228/agent.py',
                     'install -m 644 "$stage/agri228.service" "$stage/agri228.timer" /etc/systemd/system/',
                     'systemctl daemon-reload','systemctl enable --now agri228.timer','systemctl is-active --quiet agri228.timer','echo PASS V22.8 timer enabled',runner+'send'])
        return cmds
    if action=='disable':return ['systemctl disable --now agri228.timer','echo PASS Future scheduled health samples disabled']
    need(action in ('status','verify','probe'),'Use test, preflight, install, status, verify, probe or disable')
    cmd=['systemctl is-active --quiet agri228.timer || { echo STOP Monitor timer inactive; exit 1; }','echo PASS agri228.timer active']
    if action!='status':cmd.append(runner+'probe')
    if action!='probe':cmd.append(runner+'status')
    return cmd
def main(action):
    lines=commands(action)
    need(mac.aws('sts','get-caller-identity')['Arn']=='arn:aws:iam::965952693857:user/agri-deployer','Use agri-deployer')
    iid=mac.target()
    need(iid=='i-0bd3d7e64af4bfc5d','Unexpected instance')
    mac.run(iid,lines)
    if action=='verify':
        sys.path.insert(0,str(here))
        import observer
        errors=observer.routes()
        need(not errors,'External HTTPS errors '+','.join(errors))
        print('PASS V22.8 Mac HTTPS routes, protected history, admin denial and Keycloak login form')
if __name__=='__main__':
    try:main(sys.argv[1])
    except Exception as e:sys.exit('STOP '+(str(e)[:160] if type(e)==RuntimeError else type(e).__name__))
