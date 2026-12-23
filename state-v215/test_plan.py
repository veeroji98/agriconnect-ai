from pathlib import Path
import unittest,json,os,sys,subprocess,tempfile
sys.path.insert(0,str(Path(__file__).resolve().parent))
from check_plan import check

def fixture():
    names=['aws_vpc.demo','aws_route_table.private','aws_route_table.edge','aws_internet_gateway.edge']
    for kind in ['aws_subnet','aws_route_table_association']:
        names.extend(kind+'.segment["'+segment+'"]' for segment in ('edge-a','edge-b','private-a','private-b'))
    return {'resource_changes':[dict(address=n,type=n.split('.')[0],change=dict(actions=['create'],after={'map_public_ip_on_launch':False})) for n in names]}

class TestPlan(unittest.TestCase):
    def test_actions(self):
        check(fixture())
        for action in [['delete'],['update'],['no-op'],['delete','create']]:
            f=fixture()
            f['resource_changes'][0]['change']['actions']=action
            with self.assertRaises(ValueError):check(f)
    def test_addresses(self):
        f=fixture()
        f['resource_changes'][0]['address']='aws_instance.unexpected'
        with self.assertRaises(ValueError):check(f)
        f=fixture()
        f['resource_changes'].pop()
        with self.assertRaises(ValueError):check(f)
    def test_ips(self):
        f=fixture()
        f['resource_changes'][4]['change']['after']['map_public_ip_on_launch']=True
        with self.assertRaises(ValueError):check(f)
    def test_mock_job(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)
            (p/'aws').write_text("""#!/bin/bash
case "$2" in
 get-caller-identity) echo arn:aws:sts::000000000000:assumed-role/AgriConnectNetworkPlan/AgriPlan-5;;
 get-bucket-versioning) echo Enabled;;
 get-bucket-encryption) echo AES256;;
 get-public-access-block) echo True;;
 *) exit 1;;
esac
""")
            (p/'terraform').write_text("""#!/bin/bash
case "$1" in
 init|validate|plan) grep -q 'use_lockfile = true' backend.tf;;
 show) cat "$FAKE_PLAN";;
 *) exit 1;;
esac
""")
            for tool in ['aws','terraform']:(p/tool).chmod(0o700)
            (p/'fixture').write_text(json.dumps(fixture()))
            env=dict(PATH=d+os.pathsep+os.environ['PATH'],GITHUB_ACTIONS='true',GITHUB_REF='refs/heads/main',ACCOUNT='000000000000',GITHUB_RUN_ID='5',GITHUB_WORKSPACE=str(Path.cwd()),GITHUB_STEP_SUMMARY=str(p/'summary'),FAKE_PLAN=str(p/'fixture'))
            subprocess.run(['bash','state-v215/plan.sh'],env=env,capture_output=True,check=True)
            self.assertIn('12 to add',(p/'summary').read_text())
if __name__=='__main__':unittest.main()
