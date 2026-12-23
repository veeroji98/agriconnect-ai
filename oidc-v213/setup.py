import sys,subprocess,json,secrets,re,time
from pathlib import Path
from getpass import getpass
REPO='veeroji98/agriconnect-ai'
ISS='token.actions.githubusercontent.com'
ROLE='AgriConnectGitHubProof'
FLOW='aws-identity.yml'
SRC=Path('oidc-v213')/FLOW
DST=Path('.github/workflows')/FLOW
def require(ok,msg):
    if not ok:raise RuntimeError(msg)
def output(*args):
    return subprocess.check_output(args,text=True,timeout=60).strip()
def generate(info):
    require(info['full_name']==REPO and info['private'] is True and info['default_branch']=='main','Expected private '+REPO+' with main')
    owner,repo=REPO.split('/')
    a,b=info['owner']['id'],info['id']
    require(all(type(i)==int and i>0 for i in [a,b]),'Invalid repository IDs')
    subject=f'repo:{owner}@{a}/{repo}@{b}:ref:refs/heads/main'
    cond={ISS+':aud':'sts.amazonaws.com',ISS+':sub':subject}
    principal={'Fn::If':['NewProvider',{'Ref':'GitHubProvider'},{'Fn::Sub':'arn:aws:iam::${AWS::AccountId}:oidc-provider/'+ISS}]}
    trust={'Effect':'Allow','Action':'sts:AssumeRoleWithWebIdentity','Principal':{'Federated':principal},'Condition':{'StringEquals':cond}}
    return {'AWSTemplateFormatVersion':'2010-09-09','Description':'AgriConnect V21.3 GitHub identity proof only',
      'Parameters':{'ProviderMode':{'Type':'String','Default':'Create','AllowedValues':['Create','Reuse'],'Description':'Reuse only if GitHub provider already exists with audience sts.amazonaws.com'}},
      'Conditions':{'NewProvider':{'Fn::Equals':[{'Ref':'ProviderMode'},'Create']}},
      'Resources':{
        'GitHubProvider':{'Type':'AWS::IAM::OIDCProvider','Condition':'NewProvider','Properties':{'Url':'https://'+ISS,'ClientIdList':['sts.amazonaws.com']}},
        'ProofRole':{'Type':'AWS::IAM::Role','Properties':{'RoleName':ROLE,
          'AssumeRolePolicyDocument':{'Version':'2012-10-17','Statement':[trust]},
          'Policies':[{'PolicyName':'IdentityProofOnly','PolicyDocument':{'Version':'2012-10-17','Statement':[{'Effect':'Deny','Action':'*','Resource':'*'}]}}]}}},
      'Outputs':{'ProofRoleArn':{'Value':{'Fn::GetAtt':['ProofRole','Arn']}}}}
def checkrepo():
    remote=output('git','remote','get-url','origin')
    require(remote.removesuffix('.git') in ['https://github.com/'+REPO,'git@github.com:'+REPO],'Check origin and project directory')
    require(output('git','branch','--show-current')=='main','Switch to main first')
    return generate(json.loads(output('gh','api','--hostname','github.com','repos/'+REPO)))
def tests():
    sample=dict(full_name=REPO,private=True,default_branch='main',owner={'id':12},id=34)
    doc=generate(sample)
    res=doc['Resources']
    require(set(res)=={'ProofRole','GitHubProvider'},'Unexpected resources')
    role=res['ProofRole']['Properties']
    trust=role['AssumeRolePolicyDocument']['Statement'][0]
    require(trust['Condition']=={'StringEquals':{ISS+':aud':'sts.amazonaws.com',ISS+':sub':'repo:veeroji98@12/agriconnect-ai@34:ref:refs/heads/main'}},'Trust mismatch')
    require(role['Policies'][0]['PolicyDocument']['Statement']==[dict(Effect='Deny',Action='*',Resource='*')],'Expected explicit deny')
    for changes in [dict(private=False),dict(default_branch='other'),dict(full_name='other/repo'),dict(id=0)]:
        try:generate({**sample,**changes})
        except RuntimeError:continue
        raise RuntimeError('Metadata validation failed')
    s=SRC.read_text()
    require('id-token: write' in s and 'refs/heads/main' in s and 'workflow_dispatch:' in s and 'secrets.' not in s and 'checkout@' not in s and 'get-caller-identity' in s and ROLE in s,'Workflow mismatch')
    print('PASS local trust and workflow checks. No AWS calls.')
def prepare():
    doc=checkrepo()
    require(not DST.is_symlink() and (not DST.exists() or DST.read_bytes()==SRC.read_bytes()),'Existing workflow differs. Review it first.')
    DST.parent.mkdir(parents=True,exist_ok=True)
    if not DST.exists():DST.write_bytes(SRC.read_bytes())
    folder=Path('.local/oidc-v213')
    folder.mkdir(parents=True,exist_ok=True)
    path=folder/'AgriConnectProof.json'
    require(not path.is_symlink(),'Unexpected link')
    path.write_text(json.dumps(doc,indent=2)+'\n')
    print('Upload to AWS CloudFormation:',path.resolve())
    if sys.platform=='darwin':subprocess.run(['open','-R',str(path.resolve())],check=False)
def verify():
    checkrepo()
    require(output('gh','api','repos/'+REPO+'/commits/main','--jq','.sha')==output('git','rev-parse','HEAD'),'Push main first')
    require(output('git','show','HEAD:'+str(DST))==SRC.read_text().strip(),'Workflow not committed or differs')
    require(sys.stdin.isatty(),'Use a terminal')
    arn=getpass('Paste ProofRoleArn from AWS Outputs (hidden): ').strip()
    m=re.fullmatch('arn:aws:iam::([0-9]{12}):role/'+ROLE,arn)
    require(m,'Wrong proof role ARN')
    subprocess.run(['gh','variable','set','AGRI_PROOF_ACCOUNT_ID','-R',REPO],input=m.group(1),text=True,check=True)
    label=secrets.token_hex(8)
    output('gh','workflow','run',FLOW,'-R',REPO,'--ref','main','-f','check_id='+label)
    for _ in range(25):
        time.sleep(3)
        runs=json.loads(output('gh','run','list','-R',REPO,'--workflow',FLOW,'--branch','main','--json','databaseId,displayTitle'))
        for run in runs:
            if run['displayTitle']=='AWS identity '+label:
                rid=str(run['databaseId'])
                print('Watching GitHub run',rid,flush=True)
                subprocess.run(['gh','run','watch',rid,'-R',REPO,'--exit-status'],check=True)
                result=json.loads(output('gh','run','view',rid,'-R',REPO,'--json','conclusion,jobs'))
                require(result['conclusion']=='success' and any(j['conclusion']=='success' and j['name']=='identity' for j in result['jobs']),'Proof job did not succeed')
                print('PASS V21.3 GitHub to AWS identity verified')
                return
    raise RuntimeError('Check Actions for AWS identity '+label)
if __name__=='__main__':
    try:
        tests()
        {'test':lambda:None,'prepare':prepare,'verify':verify}[sys.argv[1]]()
    except (RuntimeError,OSError,KeyError,ValueError,subprocess.SubprocessError) as e:sys.exit('STOP '+str(e))
