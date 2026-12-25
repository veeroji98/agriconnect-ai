import sys,hashlib,gzip,base64,json,time,subprocess as sp
from pathlib import Path
root=Path(__file__).resolve().parent
sys.path[:0]=[str(root),str(root.parent/'portal-v2110c'),str(root.parent/'launch-v2241')]
import mac,boot
from checks import outside
need=mac.require
iid='i-0bd3d7e64af4bfc5d'
def package():
    bundle={f:(root/f).read_text() for f in boot.files}
    for f,s in bundle.items():
        if f.endswith('.py'):compile(s,f,'exec')
    data=gzip.compress(json.dumps(bundle).encode())
    s="""cd /opt/agri219
tmp=$(mktemp -d /opt/agri219/boot225.XXXXXXXX)
trap 'rm -rf -- "$tmp"' EXIT
cd "$tmp"
python3 -I -B - <<'PY225'
import base64,gzip,json,hashlib,pathlib
b=base64.b64decode('PAYLOAD')
if hashlib.sha256(b).hexdigest()!='DIGEST':raise SystemExit('STOP checksum')
for f,data in json.loads(gzip.decompress(b)).items():pathlib.Path(f).write_text(data)
PY225
python3 -I -B boot.py install
""".replace('PAYLOAD',base64.b64encode(data).decode()).replace('DIGEST',hashlib.sha256(data).hexdigest())
    need(len(json.dumps(s))<27500,'SSM size')
    return s
def state():
    d=mac.aws('ec2','describe-instances','--instance-ids',iid)['Reservations'][0]['Instances'][0]
    tags={x['Key']:x['Value'] for x in d['Tags']}
    need(d['InstanceId']==iid and tags.get('Name')=='agri-demo-v218' and tags.get('Project')=='AgriConnect' and tags.get('aws:cloudformation:stack-name')=='AgriConnectRuntime218','Unexpected instance')
    return d
def main(action):
    if action=='test':
        import offline
        offline.test()
        sp.run(['sh','-n'],input=package(),text=True,check=True)
        print('PASS payload, syntax and offline startup checks. No AWS calls.')
        return
    need(action in ('status','usage','install','verify','activate','disable','enable','start','stop','rollback','farmer','consumer','business'),'Unknown action')
    need(mac.aws('sts','get-caller-identity')['Arn']=='arn:aws:iam::965952693857:user/agri-deployer','Use agri-deployer')
    d=state()
    current=d['State']['Name']
    print('Mumbai',iid,current,flush=True)
    if action=='stop':
        if current=='stopped':return
        need(current=='running','Check transitional state')
        mac.aws('ec2','stop-instances','--instance-ids',iid)
        print('Normal EC2 stop requested. Use status to confirm.')
        return
    if action=='start':
        need(current in ('running','stopped'),'Check transitional state')
        if current=='stopped':
            print('Starting metered demo host. Allow several minutes.',flush=True)
            mac.aws('ec2','start-instances','--instance-ids',iid)
            for _ in range(70):
                time.sleep(5)
                d=state()
                if d['State']['Name']=='running':break
            else:raise RuntimeError('EC2 not yet running')
        current=d['State']['Name']
    if action=='status' and current!='running':return
    if action=='usage':
        print('Instance type',d['InstanceType'],'| EBS devices',len(d.get('BlockDeviceMappings',[])))
        print('Static public IP 3.110.251.177 | monthly compute hours at 2 hours/day: 60, continuous: 720 (30 days)')
        if current=='running':mac.run(iid,['echo PASS uptime-seconds $(cut -d. -f1 /proc/uptime)','echo PASS cutoff $(systemctl list-timers agri-stop.timer --no-pager --no-legend)'])
        return
    need(current=='running' and mac.target()==iid,'Check existing host')
    if action not in ('rollback','disable','status'):
        need(d.get('PublicIpAddress')=='3.110.251.177' and [v['GroupId'] for v in d['SecurityGroups']]==['sg-086b1ab087767724e'],'Unexpected network')
    if action in ('farmer','consumer','business'):
        from launch import password
        password(iid,action)
        return
    host='python3 -I -B /opt/agri225/boot.py '
    if action=='install':
        mac.run(iid,[package()])
        return
    if action=='rollback':
        mac.run(iid,[host+'disable','python3 -B /opt/agri225/host224.py rollback'])
        sp.run(['bash','edge-v223/run.sh','verify'],check=True)
        return
    if action in ('activate','start'):
        script="""test -f /opt/agri225/installed.json || { echo 'STOP Run install first'; exit 1; }
systemctl is-enabled --quiet agri225.service || { echo 'STOP Startup disabled'; exit 1; }
if systemctl is-active --quiet agri225.service && ! test -f /run/systemd/system/agri223.service.d/224.conf; then
    systemctl restart --no-block agri225.service
else
    systemctl start --no-block agri225.service
fi
echo 'PASS Requested startup. Check status and verify when ready.'
"""
        for i in range(32):
            try:mac.run(iid,[script]);break
            except RuntimeError as e:
                if i==31 or 'InvalidInstanceId' not in str(e):raise
                time.sleep(6)
        print('Waiting for the boot checks...',flush=True)
        mac.run(iid,["""
for attempt in $(seq 1 167); do
  state=$(systemctl show agri225.service -p ActiveState --value)
  case "$state" in
    active) echo 'PASS startup service active'; exit 0 ;;
    failed) python3 -I -B /opt/agri225/boot.py status; echo 'STOP startup failed'; exit 1 ;;
  esac
  sleep 5
done
echo 'STOP Still waiting for startup. Check status.'
exit 1
"""])
        outside()
        return
    if action=='status':
        mac.run(iid,['if test -f /opt/agri225/installed.json; then '+host+'status; else echo PASS V22.5 not installed; echo PASS Timer $(systemctl list-timers agri-stop.timer --no-pager --no-legend); fi'])
        return
    mac.run(iid,[host+action])
    if action=='verify':outside()
if __name__=='__main__':
    try:main(sys.argv[1])
    except Exception as e:sys.exit('STOP '+(str(e)[:220] if isinstance(e,RuntimeError) else type(e).__name__))
