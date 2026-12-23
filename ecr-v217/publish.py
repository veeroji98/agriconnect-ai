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
                counts=r['imageScanFindings'].get('findingSeverityCounts',{})
                return counts.get('CRITICAL',0),counts.get('HIGH',0)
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
                blocked|=critical>0
            except RuntimeError as exc:
                status=str(exc);blocked=True
            print(name,digest,status)
            print(f'- {name} `{digest}` {status}',file=summary)
    require(not blocked,'Review scan failures or critical findings. Images remain private. No deployment performed.')
    print('PASS eight private ECR digests, completed basic scans, zero reported critical findings')
if __name__=='__main__':publish()
