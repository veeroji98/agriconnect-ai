import json,sys,subprocess,hashlib
from pathlib import Path
sys.path.insert(0,str(Path('state-v215').resolve()))
import setup as previous
from setup import proof,check,statement,sub
ROLE="AgriConnectNetworkCreate"
def template(base):
    trust=base["Resources"]["ProofRole"]["Properties"]["AssumeRolePolicyDocument"]
    cond=trust["Statement"][0]["Condition"]["StringEquals"]
    owner=cond[proof.ISS+":sub"].split("@")[1].split("/")[0]
    cond.update({proof.ISS+":actor_id":owner,proof.ISS+":job_workflow_ref":proof.REPO+"/.github/workflows/agri-create-job.yml@refs/heads/main"})
    trust["Statement"][0]["Principal"]={"Federated":sub("arn:aws:iam::${AWS::AccountId}:oidc-provider/"+proof.ISS)}
    bucket="arn:aws:s3:::agri-tf-${AWS::AccountId}-ap-south-1-v215"
    key=bucket+"/"+previous.KEY
    read=previous.stack(base)["Resources"]["PlanRole"]["Properties"]["Policies"][0]["PolicyDocument"]["Statement"][-1]
    read['Action']+=['ec2:DescribeTags','ec2:DescribeDhcpOptions']
    rules=[read,statement(["s3:ListBucket","s3:GetBucketVersioning","s3:GetBucketPublicAccessBlock","s3:GetEncryptionConfiguration"],sub(bucket)),
           statement(["s3:GetObject","s3:PutObject"],sub(key)),
           statement(["s3:GetObject","s3:PutObject","s3:DeleteObject"],sub(key+".tflock"))]
    arn=lambda t:sub("arn:aws:ec2:ap-south-1:${AWS::AccountId}:"+t+"/*")
    types={"vpc":"CreateVpc","subnet":"CreateSubnet","internet-gateway":"CreateInternetGateway","route-table":"CreateRouteTable"}
    tags={"Project":"AgriConnect","Environment":"demo","ManagedBy":"Terraform"}
    def tagged(actions,resources,kind):
        return statement(["ec2:"+a for a in actions],[arn(t) for t in resources],Condition={"StringEquals":{"aws:"+kind+"Tag/"+k:v for k,v in tags.items()}})
    for t,a in types.items():rules.append(tagged([a],[t],"Request"))
    rules.append(statement(["ec2:CreateTags"],[arn(t) for t in types],Condition={"StringEquals":{"ec2:CreateAction":list(types.values())}}))
    rules+=[tagged(["CreateRouteTable","CreateSubnet","ModifyVpcAttribute"],["vpc"],"Resource"),
            tagged(["AttachInternetGateway"],["vpc","internet-gateway"],"Resource"),
            tagged(["CreateRoute"],["route-table"],"Resource"),
            tagged(["AssociateRouteTable"],["subnet","route-table"],"Resource")]
    role=dict(RoleName=ROLE,AssumeRolePolicyDocument=trust,Policies=[dict(PolicyName="CreateDemoNetwork",PolicyDocument=dict(Version="2012-10-17",Statement=rules))])
    return dict(AWSTemplateFormatVersion="2010-09-09",Description="Temporary AgriConnect network provisioning role only",Resources=dict(Creator=dict(Type="AWS::IAM::Role",Properties=role)))
def sources():
    for n,digest in json.loads(Path("deploy-v216/reviewed.json").read_text()).items():
        p=Path(n)
        check(p.is_file() and not p.is_symlink() and hashlib.sha256(p.read_bytes()).hexdigest()==digest,"Unexpected source "+n+"; review before proceeding.")
def test():
    sources()
    d=template(proof.generate(dict(full_name=proof.REPO,private=True,default_branch="main",owner={"id":12},id=34)))
    role=d["Resources"]["Creator"]["Properties"]
    cond=role['AssumeRolePolicyDocument']['Statement'][0]['Condition']['StringEquals']
    check(cond[proof.ISS+':actor_id']=='12' and cond[proof.ISS+':sub'].endswith(':ref:refs/heads/main') and cond[proof.ISS+':job_workflow_ref'].endswith('agri-create-job.yml@refs/heads/main'),'Bad trust')
    for r in role["Policies"][0]["PolicyDocument"]["Statement"]:
        for action in r["Action"]:
            check('*' not in action and not action.startswith(('iam:','ec2:Delete','ec2:Run','ec2:Terminate','ec2:Allocate')),'Unexpected permissions')
            if action=='s3:DeleteObject':check(r['Resource']['Fn::Sub'].endswith('.tflock'),'No state deletion')
            if action.startswith('ec2:') and not action.startswith('ec2:Describe'):check('Condition' in r and 'ap-south-1' in str(r['Resource']),'Unrestricted mutation')
    print("PASS reviewed sources and provisioning permissions")
    return d
def prepare():
    doc=template(proof.checkrepo())
    p=Path('.local/deploy-v216/AgriConnectCreate.json')
    p.parent.mkdir(parents=True,exist_ok=True)
    check(not p.is_symlink(),'Linked file')
    p.write_text(json.dumps(doc,indent=2)+'\n')
    print("Mumbai CloudFormation role template",p.resolve())
    if sys.platform=='darwin':subprocess.run(['open','-R',str(p.resolve())],check=False)
if __name__=='__main__':
    try:
        test()
        subprocess.run([sys.executable,'-I','-B','deploy-v216/test.py'],check=True)
        if sys.argv[1]=='prepare':prepare()
        elif sys.argv[1]!='test':sys.exit("Use prepare or test")
    except (RuntimeError,OSError,subprocess.SubprocessError) as e:sys.exit("STOP "+str(e))
