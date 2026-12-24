import json,subprocess as sp,sys,os,tempfile,time,re
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from registry import SERVICES,ROLE,require

def ecr(action,*args,missing=''):
    p=sp.run(['aws','ecr',action,*args,'--output','json'],capture_output=True,text=True,timeout=80)
    if p.returncode:
        if missing and '('+missing+')' in p.stderr:return None
        raise RuntimeError(action+' '+p.stderr.strip()[:230])
    return json.loads(p.stdout)

# The previous release is diagnostic only. Never substitute its scan for the current one.
PREVIOUS = {
    'api':'74b747053a200ef287b618be1ab74ebda3c56d9fa02b5427baf7101eaf2ef540',
    'inventory':'776e25228c55c28d98b6991b7cb00c87e2f2c1f44b14a3feff3e63327333c24f',
    'orders':'60041f729133a2158a6b618380c4ee7bdd13ee6fa48e228797f7b11f8b917ab5',
    'gateway':'c413875a0dc4f0c05643686218723da0b34768ab1587b81758132287f02b1e38',
    'relay':'997ce0f3f9cba9ff65e4722a392b9d84e5ee69abf821af07b6d780582c4efb7e'
}

def field(value):
    return re.sub(r'[^A-Za-z0-9.+_~:/@-]', '_', str(value or 'unknown'))[:140]

def report(name,result,phase):
    data=result.get('imageScanFindings') or {}
    counts=data.get('findingSeverityCounts')
    require(isinstance(counts,dict),'Missing scan counts for '+name)
    rows=data.get('findings') or []
    totals=[]
    for level in ('CRITICAL','HIGH'):
        count=counts.get(level,0)
        require(type(count) is int and count>=0,'Invalid scan count for '+name)
        matches=[row for row in rows if row.get('severity')==level]
        totals.append(max(count,len(matches)))
        for item in matches:
            attrs={a.get('key'):a.get('value') for a in item.get('attributes',[])}
            print(phase,name,level,field(item.get('name')),
                  'package='+field(attrs.get('package_name')),
                  'installed='+field(attrs.get('package_version')))
        if count>len(matches):
            print(phase,name,level,'details returned',len(matches),'of',count)
    return tuple(totals)

def previous():
    for service,sha in PREVIOUS.items():
        name='agriconnect/'+service
        try:
            old=ecr('describe-image-scan-findings','--repository-name',name,
                    '--image-id','imageDigest=sha256:'+sha)
            require(old.get('imageScanStatus',{}).get('status')=='COMPLETE','Scan unavailable')
            print('BASELINE',name,'critical/high',report(name,old,'BASELINE'))
        except (RuntimeError,sp.TimeoutExpired):
            print('BASELINE',name,'prior scan unavailable')

def scan(name,digest):
    fields=['--repository-name',name,'--image-id','imageDigest='+digest]
    requested=False
    for attempt in range(24):
        r=ecr('describe-image-scan-findings',*fields,missing='ScanNotFoundException')
        if r is None:
            if attempt>=2 and not requested:
                ecr('start-image-scan',*fields)
                requested=True
        else:
            status=r['imageScanStatus']['status']
            if status=='COMPLETE':
                return report(name,r,'CURRENT')
            if status not in ('IN_PROGRESS','PENDING'):raise RuntimeError('Review ECR scan status '+status)
        time.sleep(5)
    raise RuntimeError('Scan incomplete. Review ECR before deployment.')
def publish():
    env=os.environ
    account,tag=env['ACCOUNT'],env['GITHUB_SHA']
    require(env.get('GITHUB_ACTIONS')=='true' and env.get('GITHUB_REF')=='refs/heads/main' and re.fullmatch('[0-9]{12}',account) and re.fullmatch('[a-f0-9]{40}',tag),'Unexpected context')
    arn=sp.check_output(['aws','sts','get-caller-identity','--query','Arn','--output','text'],text=True).strip()
    require(arn==f"arn:aws:sts::{account}:assumed-role/{ROLE}/AgriPublish-{env['GITHUB_RUN_ID']}",'Unexpected role')
    host=account+'.dkr.ecr.ap-south-1.amazonaws.com'
    names=['agriconnect/'+n for n in SERVICES]
    repos=ecr('describe-repositories','--repository-names',*names)['repositories']
    require({r['repositoryName'] for r in repos}==set(names) and all(r['imageTagMutability']=='IMMUTABLE' and r['repositoryUri']==host+'/'+r['repositoryName'] for r in repos),'Check private registry and tag settings')
    previous()
    images={}
    with tempfile.TemporaryDirectory() as d:
        docker=['docker','--config',d]
        pwd=sp.check_output(['aws','ecr','get-login-password','--region','ap-south-1'])
        sp.run(docker+['login','--username','AWS','--password-stdin',host],input=pwd,check=True)
        for name in names:
            args=['--repository-name',name,'--image-ids','imageTag='+tag]
            target=host+'/'+name+':'+tag
            found=ecr('describe-images',*args,missing='ImageNotFoundException')
            if not found:
                sp.run(docker+['tag',name+':candidate',target],check=True)
                sp.run(docker+['push',target],check=True,timeout=420)
                found=ecr('describe-images',*args)
            else:print('Reusing immutable commit tag',name)
            digest=found['imageDetails'][0]['imageDigest']
            require(re.fullmatch(r'sha256:[a-f0-9]{64}',digest),'Bad ECR digest')
            images[name]=digest
    blocked=False
    with open(env['GITHUB_STEP_SUMMARY'],'a') as summary:
        for name,digest in images.items():
            try:
                critical,high=scan(name,digest)
                status=f'Critical {critical}, high {high}'
                blocked|=critical>0 or high>0
            except RuntimeError as exc:
                status=str(exc);blocked=True
            print(name,digest,status)
            print(f'- {name} `{digest}` {status}',file=summary)
    require(not blocked,'Review scan failures or high/critical findings. Images remain private. No deployment performed.')
    print('PASS eight private ECR digests, completed basic scans, zero reported critical findings and zero reported high findings')
if __name__=='__main__':publish()
