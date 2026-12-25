"""Read-only probes with a single standard Parameter Store heartbeat."""
import json,os,shutil,subprocess as sp,sys,time,http.client
from pathlib import Path
beat='/agriconnect/monitor228/heartbeat'
state='/agriconnect/monitor228/state'
names=['agri-db','agri210b-keycloak']+['agri219-'+n for n in 'redis broker api inventory orders payment relay consumer analytics gateway'.split()]
extra=['agri224-keycloak','agri224-db']
def run(*cmd,timeout=8):
    return sp.run(cmd,timeout=timeout,capture_output=True,check=True,text=True).stdout.strip()
def aws(*args):
    return json.loads(run('/usr/bin/aws','--region','ap-south-1','--output','json',*args,timeout=20))
def ticks():
    a=list(map(int,Path('/proc/stat').read_text().splitlines()[0].split()[1:9]))
    return sum(a),a[3]+a[4]
def load():
    t,i=ticks()
    time.sleep(2)
    u,j=ticks()
    mem={line.split(':')[0]:int(line.split()[1]) for line in Path('/proc/meminfo').read_text().splitlines() if ':' in line}
    disk=shutil.disk_usage('/')
    return {'cpu':round(100*(1-(j-i)/(u-t)),1),'memory':round(100*(1-mem['MemAvailable']/mem['MemTotal']),1),'disk':round(100*(1-disk.free/disk.total),1)}
def containers():
    fmt='{{.Name}} {{.State.Status}} {{if .State.Health}}{{.State.Health.Status}}{{else}}none{{end}} {{len .HostConfig.PortBindings}}'
    found={}
    for row in run('docker','inspect','--format',fmt,*names,*extra).splitlines():
        n,status,health,ports=row.split()
        found[n.lstrip('/')]=status=='running' and health in ('none','healthy') and ports=='0'
    return found
def signing():
    c=http.client.HTTPConnection('127.0.0.1',18481,timeout=5)
    try:
        c.request('GET','/realms/agri-demo/protocol/openid-connect/certs')
        r=c.getresponse()
        return r.status==200 and bool(json.loads(r.read(120000))['keys'])
    finally:c.close()
def active(unit):return run('systemctl','is-active',unit)=='active'
def backups():
    if not active('agri227.timer'):return False
    props=dict(s.split('=',1) for s in run('systemctl','show','agri227.service','-p','Result','-p','ExecMainStartTimestampMonotonic','-p','ActiveState').splitlines())
    if props['Result']!='success':return False
    started=int(props['ExecMainStartTimestampMonotonic'])/1000000
    if props['ActiveState']=='activating':return time.monotonic()-started<620
    if started and time.monotonic()-started>3600:return False
    items=aws('s3api','list-objects-v2','--bucket','agri-pg227-965952693857-ap-south-1','--prefix','pg227/','--expected-bucket-owner','965952693857').get('Contents',[])
    from datetime import datetime
    last=max(datetime.fromisoformat(x['LastModified'].replace('Z','+00:00')).timestamp() for x in items if x['Size']>0)
    return -60<=time.time()-last<=3600
def sample():
    failed=[]
    metrics={}
    try:
        metrics=load()
        failed.extend(k for k,v in metrics.items() if v>=90)
    except Exception:failed.append('resources')
    try:
        got=containers()
        failed.extend(n for n in names+extra if not got.get(n))
    except Exception:failed.append('container-inventory')
    for key,fn in [
        ('postgres',lambda:run('docker','exec','agri-db','psql','-XAtq','-U','postgres','-d','agri219','-c','SELECT 1')=='1'),
        ('redis',lambda:run('docker','exec','agri219-redis','redis-cli','ping')=='PONG'),
        ('kafka',lambda:'broker:9092' in run('docker','exec','agri219-broker','/opt/kafka/bin/kafka-broker-api-versions.sh','--bootstrap-server','broker:9092',timeout=25)),
        ('keycloak',signing),('startup',lambda:active('agri225.service')),
        ('shutdown-timer',lambda:active('agri-stop.timer')),('backup',backups)]:
        try:ok=fn()
        except Exception:ok=False
        if not ok:failed.append(key)
    return {'failed':sorted(failed),'usage':metrics,'uptime':int(time.monotonic())}
def main(action):
    if action=='who':
        arn=aws('sts','get-caller-identity')['Arn']
        if arn!='arn:aws:sts::965952693857:assumed-role/AgriConnectRuntime218-Role-pi5UdxM98eWw/i-0bd3d7e64af4bfc5d':raise RuntimeError()
        print('PASS Runtime role and host verified')
        return
    if action=='status':
        x=json.loads(aws('ssm','get-parameter','--name',state)['Parameter']['Value'])
        print('PASS External monitor last evaluation UTC',time.strftime('%Y-%m-%d %H:%M:%S',time.gmtime(x.get('at',0))))
        print('PASS Evaluation state',x['mode'],'issues',','.join(x.get('bad',[])) or 'none')
        if time.time()-x.get('at',0)>720 or x['mode']!='healthy':sys.exit('STOP External check pending, stale or unhealthy. See monitor guide.')
        return
    if action not in ('send','probe'):raise RuntimeError()
    x=sample()
    if action=='send':
        aws('ssm','put-parameter','--name',beat,'--type','String','--tier','Standard','--overwrite','--value',json.dumps(x))
        print('PASS Heartbeat written')
    if x['usage']:print('PASS Sample CPU {cpu}% memory {memory}% disk {disk}%'.format(**x['usage']))
    if x['failed']:
        print('STOP Health issues '+','.join(x['failed']))
        if action=='probe':sys.exit(1)
    else:print('PASS 12 private containers, two demo containers, SQL, Redis, Kafka, signing keys, startup, shutdown timer and backup')
if __name__=='__main__':
    try:main(sys.argv[1])
    except Exception as e:sys.exit('STOP Monitor '+type(e).__name__+' Check the stack, instance role and SSM access.')
