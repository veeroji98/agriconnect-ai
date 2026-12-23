from pathlib import Path
import sys,unittest,json,subprocess,tempfile,os
sys.path.insert(0,str(Path(__file__).resolve().parent))
from gate import token
sha='a'*40
def fixture():
    names=['aws_vpc.demo','aws_route_table.private','aws_route_table.edge','aws_internet_gateway.edge']
    tags=dict(Project="AgriConnect",Environment="demo",ManagedBy="Terraform")
    rows=[]
    def add(n,i=None,index=None):
        a={'tags':tags.copy()}
        if n=='aws_vpc.demo':a['cidr_block']='10.42.0.0/16'
        if n.startswith('aws_subnet.'):a.update(cidr_block=f'10.42.{i}.0/24',availability_zone=['ap-south-1a','ap-south-1b'][i%2],map_public_ip_on_launch=False)
        rows.append(dict(type=n.split('.')[0],address=n,index=index,change=dict(actions=['create'],after=a)))
    for n in names:add(n)
    for kind in ['aws_subnet','aws_route_table_association']:
        for i,name in enumerate(['edge-a','edge-b','private-a','private-b']):add(kind+'.segment["'+name+'"]',i,name)
    return dict(variables={},resource_changes=rows)
class Checks(unittest.TestCase):
    def test_binding(self):
        f=fixture()
        first=token(f,sha)
        f['resource_changes'].reverse()
        self.assertEqual(first,token(f,sha))
        self.assertNotEqual(first,token(f,'b'*40))
        f['resource_changes'][0]['change']['after']['name']='modified'
        self.assertNotEqual(first,token(f,sha))
    def test_reject(self):
        for key,value in [('map_public_ip_on_launch',True),('availability_zone','us-east-1a'),('tags',{}),('cidr_block','0.0.0.0/0')]:
            f=fixture()
            f['resource_changes'][4]['change']['after'][key]=value
            with self.assertRaises(ValueError):token(f,sha)
        for action in ['delete','update','no-op']:
            f=fixture()
            f['resource_changes'][1]['change']['actions']=[action]
            with self.assertRaises(ValueError):token(f,sha)
    def test_workflow_simulation(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)
            (p/'aws').write_text("""#!/bin/bash
case "$2" in
 get-caller-identity) echo arn:aws:sts::000000000000:assumed-role/AgriConnectNetworkCreate/AgriCreate-5;;
 get-bucket-versioning) echo Enabled;;
 get-bucket-encryption) echo AES256;;
 get-public-access-block) echo True;;
 describe-vpcs) echo "$VPCS";;
 *) exit 1;;
esac
""")
            (p/'gh').write_text('#!/bin/bash\necho "$GITHUB_SHA"\n')
            (p/'terraform').write_text("""#!/bin/bash
case "$1" in
 init|validate|plan) grep -q 'use_lockfile = true' backend.tf;;
 show) cat "$FAKE_PLAN";;
 apply) [[ "$4" == -no-color && "$5" == network.plan ]] && touch "$MARK";;
 *) exit 1;;
esac
""")
            for tool in ['aws','gh','terraform']:(p/tool).chmod(0o700)
            (p/'fixture').write_text(json.dumps(fixture()))
            env=dict(PATH=d+':/usr/bin:/bin',GITHUB_ACTIONS='true',GITHUB_REF='refs/heads/main',ACCOUNT='000000000000',GITHUB_RUN_ID='5',GITHUB_WORKSPACE=str(Path.cwd()),GITHUB_STEP_SUMMARY=str(p/'summary'),FAKE_PLAN=str(p/'fixture'),MARK=str(p/'mark'),GITHUB_REPOSITORY='veeroji98/agriconnect-ai',GITHUB_SHA=sha)
            (p/'python3').symlink_to(sys.executable)
            ok=token(fixture(),sha)
            for approval,attempt,vpcs,success in [('PREVIEW','1','0',True),('bad','1','0',False),(ok,'2','0',False),(ok,'1','1',False),(ok,'1','0',True)]:
                result=subprocess.run(['bash','deploy-v216/network.sh'],env=dict(env,APPROVAL=approval,GITHUB_RUN_ATTEMPT=attempt,VPCS=vpcs),capture_output=True)
                self.assertEqual(result.returncode==0,success,result.stderr)
                self.assertEqual((p/'mark').exists(),success and approval==ok)
if __name__=='__main__':unittest.main()
