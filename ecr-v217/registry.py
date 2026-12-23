from pathlib import Path
import sys,subprocess,hashlib,json,re,xml.etree.ElementTree as xml
sys.path.insert(0,str(Path('oidc-v213').resolve()))
import setup as proof
from setup import checkrepo,require
SERVICES='api inventory orders gateway relay analytics consumer payment'.split()
ROOT=Path('ecr-v217/context')
ROLE='AgriConnectImagePublisher'
def template(base):
    trust=base['Resources']['ProofRole']['Properties']['AssumeRolePolicyDocument']
    st=trust['Statement'][0]
    st['Principal']={'Federated':{'Fn::Sub':'arn:aws:iam::${AWS::AccountId}:oidc-provider/'+proof.ISS}}
    cond=st['Condition']['StringEquals']
    cond[proof.ISS+':actor_id']=cond[proof.ISS+':sub'].split('@')[1].split('/')[0]
    cond[proof.ISS+':job_workflow_ref']=proof.REPO+'/.github/workflows/agri-images-job.yml@refs/heads/main'
    resources={}
    policy=json.dumps({'rules':[{'rulePriority':1,'description':'Expire untagged layers after seven days','selection':{'tagStatus':'untagged','countType':'sinceImagePushed','countUnit':'days','countNumber':7},'action':{'type':'expire'}}]})
    for name in SERVICES:
        resources[name.title()+'Repo']=dict(Type='AWS::ECR::Repository',DeletionPolicy='Retain',UpdateReplacePolicy='Retain',Properties=dict(
            RepositoryName='agriconnect/'+name,ImageTagMutability='IMMUTABLE',
            EncryptionConfiguration=dict(EncryptionType='AES256'),ImageScanningConfiguration=dict(ScanOnPush=True),
            LifecyclePolicy=dict(LifecyclePolicyText=policy),Tags=[dict(Key='Project',Value='AgriConnect')]))
    rules=[dict(Effect='Allow',Action='ecr:GetAuthorizationToken',Resource='*',Condition={'StringEquals':{'aws:RequestedRegion':'ap-south-1'}}),
        dict(Effect='Allow',Action=['ecr:'+a for a in 'BatchCheckLayerAvailability CompleteLayerUpload InitiateLayerUpload UploadLayerPart PutImage BatchGetImage DescribeImages DescribeImageScanFindings DescribeRepositories StartImageScan'.split()],
            Resource=[{'Fn::GetAtt':[k,'Arn']} for k in resources])]
    resources['Publisher']=dict(Type='AWS::IAM::Role',Properties=dict(RoleName=ROLE,AssumeRolePolicyDocument=trust,Policies=[dict(PolicyName='PublishAgriImages',PolicyDocument=dict(Version='2012-10-17',Statement=rules))]))
    return dict(AWSTemplateFormatVersion='2010-09-09',Description='AgriConnect private container registry in Mumbai',Rules={'MumbaiOnly':{'Assertions':[{'Assert':{'Fn::Equals':[{'Ref':'AWS::Region'},'ap-south-1']},'AssertDescription':'Choose Mumbai'}]}},Resources=resources)
def tests():
    doc=template(proof.generate(dict(full_name=proof.REPO,private=True,default_branch='main',owner={'id':12},id=34)))
    r=doc['Resources']
    require(len(r)==9 and all(r[n.title()+'Repo']['Properties']['ImageTagMutability']=='IMMUTABLE' for n in SERVICES),'Unsafe registry configuration')
    actions=r['Publisher']['Properties']['Policies'][0]['PolicyDocument']['Statement'][1]
    require(len(actions['Resource'])==8 and all('*' not in a and 'Delete' not in a for a in actions['Action']),'Unexpected ECR scope')
    manifest=json.loads(Path('ecr-v217/files.json').read_text())
    files={}
    for p in ROOT.rglob('*'):
        require(not p.is_symlink(),'Linked build input')
        if not p.is_file():continue
        name=str(p.relative_to(ROOT))
        require(name in manifest,'Unexpected file in Docker context: '+name)
        data=p.read_bytes()
        files[name]=hashlib.sha256(data).hexdigest()
        if name.endswith('.py'):compile(data,name,'exec')
        if name.endswith('.xml'):xml.fromstring(data)
        require(not re.search(rb'-----BEGIN (?:RSA |EC )?PRIVATE KEY|\bsk-(?:proj-)?[A-Za-z0-9_-]{22,}|\bAKIA[A-Z0-9]{16}|\bghp_[A-Za-z0-9]{24,}',data),'Check credential pattern in '+name)
    require(files==manifest,'Source manifest mismatch. Review local changes first.')
    targets=re.findall(r'^FROM \S+ AS (\S+)',(ROOT/'Dockerfile').read_text(),re.M)
    require(set(SERVICES)<=set(targets),'Docker target missing')
    print('PASS',len(files),'reviewed build inputs, eight image targets and repository-scoped IAM permissions')
    return doc
def main(cmd):
    tests()
    if cmd=='test':return
    require(cmd=='prepare','Use test or prepare')
    doc=template(checkrepo())
    p=Path('.local/ecr-v217/AgriConnectRegistry.json')
    p.parent.mkdir(parents=True,exist_ok=True)
    require(not p.is_symlink(),'Unexpected link')
    p.write_text(json.dumps(doc,indent=2)+'\n')
    print('Mumbai CloudFormation template:',p.resolve())
    if sys.platform=='darwin':subprocess.run(['open','-R',str(p.resolve())],check=False)
if __name__=='__main__':
    try:main(sys.argv[1])
    except (OSError,RuntimeError,subprocess.SubprocessError) as e:sys.exit('STOP '+str(e))
