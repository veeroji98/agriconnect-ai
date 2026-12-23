from pathlib import Path
import sys, json, subprocess, importlib.util
spec=importlib.util.spec_from_file_location("proof",Path("oidc-v213/setup.py"))
proof=importlib.util.module_from_spec(spec)
spec.loader.exec_module(proof)
check=proof.require
KEY="network/demo/terraform.tfstate"
def statement(actions,resource,**kwargs):
    return dict(Effect="Allow",Action=actions,Resource=resource,**kwargs)
def sub(text):return {"Fn::Sub":text}
def stack(proof_stack):
    policy=proof_stack["Resources"]["ProofRole"]["Properties"]["AssumeRolePolicyDocument"]
    trust=policy["Statement"][0]
    trust["Principal"]={"Federated":sub("arn:aws:iam::${AWS::AccountId}:oidc-provider/token.actions.githubusercontent.com")}
    bucket={"Fn::GetAtt":["StateBucket","Arn"]}
    objects="${StateBucket.Arn}/"
    block={k:True for k in ("BlockPublicAcls","BlockPublicPolicy","IgnorePublicAcls","RestrictPublicBuckets")}
    s3=dict(BucketName=sub("agri-tf-${AWS::AccountId}-${AWS::Region}-v215"),
        PublicAccessBlockConfiguration=block,VersioningConfiguration={"Status":"Enabled"},
        OwnershipControls={"Rules":[{"ObjectOwnership":"BucketOwnerEnforced"}]},
        BucketEncryption={"ServerSideEncryptionConfiguration":[{"ServerSideEncryptionByDefault":{"SSEAlgorithm":"AES256"}}]},
        Tags=[{"Key":"Project","Value":"AgriConnect"}])
    rules=[
        statement(["s3:ListBucket","s3:GetBucketVersioning","s3:GetBucketPublicAccessBlock","s3:GetEncryptionConfiguration"],bucket),
        statement(["s3:GetObject"],sub(objects+KEY)),
        statement(["s3:GetObject","s3:PutObject","s3:DeleteObject"],sub(objects+KEY+".tflock")),
        statement(["ec2:DescribeVpcs","ec2:DescribeVpcAttribute","ec2:DescribeSubnets","ec2:DescribeRouteTables","ec2:DescribeInternetGateways","ec2:DescribeAvailabilityZones","ec2:DescribeNetworkAcls","ec2:DescribeSecurityGroups"],"*",Condition={"StringEquals":{"aws:RequestedRegion":"ap-south-1"}})]
    role=dict(RoleName="AgriConnectNetworkPlan",AssumeRolePolicyDocument=policy,
        Policies=[dict(PolicyName="PlanNetworkOnly",PolicyDocument=dict(Version="2012-10-17",Statement=rules))])
    tls=dict(Effect="Deny",Principal="*",Action="s3:*",Resource=[bucket,sub(objects+"*")],Condition={"Bool":{"aws:SecureTransport":"false"}})
    return {"AWSTemplateFormatVersion":"2010-09-09","Description":"AgriConnect V21.5 Mumbai network state and plan role",
        "Rules":{"MumbaiOnly":{"Assertions":[{"Assert":{"Fn::Equals":[{"Ref":"AWS::Region"},"ap-south-1"]},"AssertDescription":"Choose Mumbai."}]}},
        "Resources":{
        "StateBucket":dict(Type="AWS::S3::Bucket",DeletionPolicy="Retain",UpdateReplacePolicy="Retain",Properties=s3),
        "SecureTransport":dict(Type="AWS::S3::BucketPolicy",DeletionPolicy="Retain",UpdateReplacePolicy="Retain",Properties={"Bucket":{"Ref":"StateBucket"},"PolicyDocument":dict(Version="2012-10-17",Statement=[tls])}),
        "PlanRole":dict(Type="AWS::IAM::Role",Properties=role)},
        "Outputs":{"BucketName":{"Value":{"Ref":"StateBucket"}},"PlanRoleArn":{"Value":{"Fn::GetAtt":["PlanRole","Arn"]}}}}
def test():
    proof.tests()
    data=stack(proof.generate(dict(full_name=proof.REPO,private=True,default_branch='main',owner={'id':12},id=34)))
    r=data["Resources"]
    check(len(r)==3 and r["StateBucket"]["DeletionPolicy"]=="Retain","Unexpected resources")
    props=r["StateBucket"]["Properties"]
    check(all(props["PublicAccessBlockConfiguration"].values()) and props["VersioningConfiguration"]["Status"]=="Enabled","Storage protection missing")
    role=r["PlanRole"]["Properties"]
    check(role["AssumeRolePolicyDocument"]["Statement"][0]["Condition"]["StringEquals"][proof.ISS+":sub"]=="repo:veeroji98@12/agriconnect-ai@34:ref:refs/heads/main","Unexpected trust")
    for rule in role["Policies"][0]["PolicyDocument"]["Statement"]:
        for a in rule["Action"]:
            if a in ("s3:PutObject","s3:DeleteObject"):
                check(rule["Resource"]==sub("${StateBucket.Arn}/"+KEY+".tflock"),"Unsafe write scope")
            else:check(a.startswith(("ec2:Describe","s3:Get","s3:List")),"Unexpected permissions")
    print("PASS V21.5 storage, role trust and lock-only write checks")
def prepare():
    doc=stack(proof.checkrepo())
    for name in ("infra-v214/.terraform.lock.hcl","infra-v214/network.tf","infra-v214/layout/main.tf"):
        check(Path(name).is_file(),"Missing "+name)
    p=Path(".local/state-v215/AgriConnectState.json")
    p.parent.mkdir(parents=True,exist_ok=True)
    check(not p.is_symlink(),"Linked template")
    p.write_text(json.dumps(doc,indent=2)+"\n")
    print("Upload in Mumbai:",p.resolve())
    if sys.platform=="darwin":subprocess.run(["open","-R",str(p.resolve())],check=False)
if __name__=="__main__":
    try:
        test()
        if sys.argv[1]=="prepare":prepare()
        elif sys.argv[1]!="test":sys.exit("Use test or prepare")
    except (RuntimeError,ValueError,KeyError,OSError,subprocess.SubprocessError) as e:sys.exit("STOP "+str(e))
