import sys,os,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parent))
import publish as p
class Tests(unittest.TestCase):
    def test_scan(self):
        with patch.object(p,'ecr',return_value={'imageScanStatus':{'status':'UNSUPPORTED_IMAGE'}}):
            with self.assertRaises(RuntimeError):p.scan('a','b')
    def test_resume(self):
        self.exercise(True,0)
    def test_upload(self):
        self.exercise(False,0)
    def test_block(self):
        self.exercise(True,1)
    def exercise(self,exists,critical):
        names=['agriconnect/'+s for s in p.SERVICES]
        account='000000000000'
        host=account+'.dkr.ecr.ap-south-1.amazonaws.com'
        def api(action,*args,**kwargs):
            if action=='describe-repositories':
                return {'repositories':[dict(repositoryName=n,repositoryUri=host+'/'+n,imageTagMutability='IMMUTABLE') for n in names]}
            if action=='describe-images':
                if not exists and kwargs:return None
                return {'imageDetails':[{'imageDigest':'sha256:'+'a'*64}]}
            if action=='describe-image-scan-findings':return {'imageScanStatus':{'status':'COMPLETE'},'imageScanFindings':{'findingSeverityCounts':{'CRITICAL':critical}}}
            raise AssertionError(action)
        arn=f'arn:aws:sts::{account}:assumed-role/AgriConnectImagePublisher/AgriPublish-4'
        with tempfile.TemporaryDirectory() as d,patch.dict(os.environ,dict(ACCOUNT=account,GITHUB_ACTIONS='true',GITHUB_REF='refs/heads/main',GITHUB_SHA='b'*40,GITHUB_RUN_ID='4',GITHUB_STEP_SUMMARY=d+'/summary')),patch.object(p,'ecr',side_effect=api),patch.object(p.sp,'check_output',side_effect=[arn,b'dummy']),patch.object(p.sp,'run') as docker,patch('builtins.print'):
            if critical:
                with self.assertRaises(RuntimeError):p.publish()
            else:p.publish()
            self.assertEqual(sum('push' in c.args[0] for c in docker.call_args_list),0 if exists else 8)
if __name__=='__main__':unittest.main()
