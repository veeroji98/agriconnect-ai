"""Host-side logical backups. All restore targets are fresh, networkless containers."""
import base64,datetime,fcntl,hashlib,json,os,re,shutil,subprocess as sp,sys,tempfile,time,uuid,zipfile
from pathlib import Path
account='965952693857'
region='ap-south-1'
bucket='agri-pg227-'+account+'-'+region
prefix='pg227/'
dbs=('postgres','agriconnect_v2','agri219','agri_kc210b')
maxsize=96*1024**2
def need(v,msg):
    if not v:raise RuntimeError(msg)
def log(s):print('PASS '+s,flush=True)
def run(*args,data=None,timeout=90):
    r=sp.run(args,input=data,stdout=sp.PIPE,stderr=sp.PIPE,timeout=timeout)
    if r.returncode:
        reason=next((k for k in ('AccessDenied','NoSuchBucket','NoSuchKey','InvalidAccessKeyId','Unknown options','ExpiredToken','NoSuchVersion','PreconditionFailed') if k.encode() in r.stderr),'failed')
        raise RuntimeError(' '.join(args[:2])+' '+reason)
    return r.stdout
def aws(service,op,*args):
    return json.loads(run('/usr/bin/aws',service,op,'--region',region,'--output','json',*args) or b'{}')
def s3(op,*args):
    return aws('s3api',op,'--bucket',bucket,'--expected-bucket-owner',account,*args)
def image_id():
    image=run("docker","inspect","--format","{{.Image}}","agri-db").decode().strip()
    need(re.fullmatch("sha256:[0-9a-f]{64}",image),"Unexpected database image")
    return image
def preflight():
    a=aws('sts','get-caller-identity')['Arn']
    match=re.fullmatch('arn:aws:sts::'+account+':assumed-role/(AgriConnectRuntime218-Role-[A-Za-z0-9]+)/i-0bd3d7e64af4bfc5d',a)
    need(match,'Unexpected instance role')
    log('RuntimeRoleName '+match[1])
    image=image_id()
    need(b'PostgreSQL) 16.' in run('docker','exec','agri-db','pg_dump','--version'),'Expected PostgreSQL 16')
    names=run('docker','exec','agri-db','psql','-XAtq','-U','postgres','-d','postgres','-c','SELECT datname FROM pg_database WHERE datallowconn AND NOT datistemplate').decode().split()
    need(sorted(names)==sorted(dbs),'Database inventory changed. Review scope.')
    need(shutil.disk_usage('/run').free>384*1024**2,'Less than 384 MiB free in runtime storage')
    log('PostgreSQL 16 and four source databases')
    return image
def vault():
    need(s3('get-bucket-versioning').get('Status')=='Enabled','Check versioning')
    block=s3('get-public-access-block')['PublicAccessBlockConfiguration']
    need(all(block.get(k) is True for k in ('BlockPublicAcls','BlockPublicPolicy','IgnorePublicAcls','RestrictPublicBuckets')),'Check public access block')
    rules=s3('get-bucket-encryption')['ServerSideEncryptionConfiguration']['Rules']
    need(rules[0]['ApplyServerSideEncryptionByDefault']['SSEAlgorithm']=='AES256','Check encryption')
    rules=s3('get-bucket-lifecycle-configuration')['Rules']
    need(any(r['Status']=='Enabled' and r.get('Expiration',{}).get('Days')==7 and r.get('NoncurrentVersionExpiration',{}).get('NoncurrentDays')==7 and (r.get('Prefix')==prefix or r.get('Filter',{}).get('Prefix')==prefix) for r in rules),'Check retention')
    log('Private versioned S3 vault, AES256 and 7-day expiration')
def inventory():
    items=s3('list-objects-v2','--prefix',prefix).get('Contents',[])
    need(all(re.fullmatch(r'pg227/[0-9]{8}T[0-9]{6}Z-[a-f0-9]{32}\.zip',x['Key']) for x in items),'Unexpected backup key')
    log('Current archives %d, %.2f MiB excluding older versions'%(len(items),sum(x['Size'] for x in items)/1048576))
    return sorted(items,key=lambda x:x['LastModified'])
def checksum(f):
    return base64.b64encode(hashlib.sha256(f.read_bytes()).digest()).decode()
def fetch(tmp,key,version=None,expected=None):
    dest=tmp/'download.zip'
    opts=['--version-id',version] if version else []
    meta=s3('get-object','--key',key,'--checksum-mode','ENABLED',*opts,str(dest))
    need(meta.get('ServerSideEncryption')=='AES256' and meta.get('VersionId') not in (None,'','null'),'Missing encryption or version')
    need(not version or meta['VersionId']==version,'Wrong version')
    need(0<dest.stat().st_size<=maxsize,'Archive size invalid')
    sha=checksum(dest)
    need(sha==meta.get('ChecksumSHA256') and (not expected or sha==expected),'Checksum mismatch')
    with zipfile.ZipFile(dest) as z:
        need(sorted(z.namelist())==sorted(n+'.dump' for n in dbs),'Archive contents invalid')
        need(all(i.compress_type==zipfile.ZIP_STORED and 5<i.file_size<=maxsize for i in z.infolist()),'Invalid dump size or format')
        for n in dbs:
            raw=z.read(n+'.dump')
            need(raw.startswith(b'PGDMP'),'Invalid PostgreSQL dump')
            run('docker','run','--rm','--network','none','--user','postgres','--read-only','--cap-drop','ALL','--security-opt','no-new-privileges','--memory','128m','--pids-limit','32','--entrypoint','pg_restore','-i',image_id(),'--list',data=raw)
    log('S3 download, SHA-256 and all four dump catalogs verified')
    return dest
def save(tmp):
    stamp=datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%SZ')
    key=prefix+stamp+'-'+uuid.uuid4().hex+'.zip'
    f=tmp/'source.zip'
    with zipfile.ZipFile(f,'x') as z:
        for n in dbs:
            raw=run('docker','exec','agri-db','pg_dump','-U','postgres','-Fc','--lock-wait-timeout=5s','-d',n)
            need(raw.startswith(b'PGDMP'),'Invalid dump for '+n)
            z.writestr(n+'.dump',raw)
            log('Dump '+n)
            del raw
    need(f.stat().st_size<=maxsize,'Review archive size')
    sha=checksum(f)
    meta=s3('put-object','--key',key,'--body',str(f),'--server-side-encryption','AES256','--checksum-sha256',sha)
    need(meta.get('VersionId') not in (None,'','null'),'Missing S3 version')
    log('Uploaded '+key)
    return fetch(tmp,key,meta['VersionId'],sha)
def restore(f,image):
    mem=int(next(x.split()[1] for x in Path('/proc/meminfo').read_text().splitlines() if x.startswith('MemAvailable:')))
    need(mem>1200*1024,'Less than 1200 MiB memory available')
    name='agri227-test-'+uuid.uuid4().hex
    cid=run('docker','create','--network','none','--name',name,'--memory','512m','--cpus','1','--pids-limit','128','--tmpfs','/var/lib/postgresql/data:rw,size=256m','-e','POSTGRES_HOST_AUTH_METHOD=trust',image,'postgres','-c','listen_addresses=').decode().strip()
    need(re.fullmatch('[0-9a-f]{64}',cid),'Invalid isolated container ID')
    try:
        run('docker','start',cid)
        for _ in range(60):
            if run('docker','exec',cid,'cat','/proc/1/comm').strip()==b'postgres':
                try:
                    run('docker','exec',cid,'pg_isready','-U','postgres')
                    break
                except RuntimeError:pass
            time.sleep(1)
        else:raise RuntimeError('Isolated database not ready')
        with zipfile.ZipFile(f) as z:
            for n in dbs:
                try:
                    if n!='postgres':run('docker','exec',cid,'createdb','-U','postgres',n)
                    run('docker','exec','-i',cid,'pg_restore','-U','postgres','--exit-on-error','--no-owner','--no-acl','-d',n,data=z.read(n+'.dump'))
                    count=int(run('docker','exec',cid,'psql','-XAtq','-U','postgres','-d',n,'-c',"SELECT count(*) FROM pg_catalog.pg_tables WHERE schemaname NOT IN ('pg_catalog','information_schema')"))
                    need(count>0 or n in ('postgres','agriconnect_v2'),'Empty app database')
                except Exception:raise RuntimeError('Isolated restore failed for '+n) from None
                log('Isolated restore '+n+' tables '+str(count))
    finally:run('docker','rm','-fv',cid)
    log('V22.7 restore drill complete. Temporary database removed.')
def main(action):
    os.umask(0o077)
    lock=open('/run/agri227.lock','a')
    fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
    image=preflight()
    if action=='preflight':return
    vault()
    if action=='status':
        items=inventory()
        if items:log('Latest '+items[-1]['Key'])
        else:raise RuntimeError('No backups yet')
        return
    need(action in ('backup','verify','drill'),'Unknown action')
    run('systemctl','is-active','--quiet','agri-stop.timer')
    need(float(Path('/proc/uptime').read_text().split()[0])<6300,'Less than 15 minutes left. Use next window.')
    with tempfile.TemporaryDirectory(dir='/run',prefix='agri227-') as tmp:
        if action=='backup':
            save(Path(tmp))
            log('V22.7 backup verified')
        else:
            items=inventory()
            need(items,'No backups found')
            item=items[-1]
            need(0<item['Size']<=maxsize,'Check backup size')
            log('Checking '+item['Key'])
            f=fetch(Path(tmp),item['Key'])
            if action=='drill':restore(f,image)
if __name__=='__main__':
    try:main(sys.argv[1])
    except Exception as e:sys.exit('STOP '+(str(e) if type(e)==RuntimeError else type(e).__name__))
