import sys,os,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parent))
import publish as p
class Tests(unittest.TestCase):
    def test_finding_details(self):
        result={'imageScanFindings':{'findingSeverityCounts':{'CRITICAL':1,'HIGH':3},
            'findings':[{'severity':'CRITICAL','name':'CVE-TEST','attributes':[
                {'key':'package_name','value':'sample'},{'key':'package_version','value':'1.2'}]}]}}
        with patch('builtins.print') as log:
            self.assertEqual(p.report('api',result,'CURRENT'),(1,3))
            log.assert_any_call('CURRENT','api','CRITICAL','CVE-TEST','package=sample','installed=1.2')
    def test_missing_counts(self):
        with self.assertRaises(RuntimeError):p.report('api',{},'CURRENT')
    def test_unexpected_critical(self):
        with patch('builtins.print'):
            self.assertEqual(p.report('api',{'imageScanFindings':{'findingSeverityCounts':{},
                'findings':[{'severity':'CRITICAL'}]}},'CURRENT'),(1,0))
    def test_baseline(self):
        self.assertEqual(len(p.PREVIOUS),5)
        for sha in p.PREVIOUS.values():self.assertRegex(sha,'^[a-f0-9]{64}$')
        with patch.object(p,'ecr',side_effect=RuntimeError('missing')) as api,patch('builtins.print'):
            p.previous()
            self.assertEqual(api.call_count,5)
            for call in api.call_args_list:self.assertEqual(call.args[0],'describe-image-scan-findings')
    def test_scan(self):
        with patch.object(p,'ecr',return_value={'imageScanStatus':{'status':'UNSUPPORTED_IMAGE'}}):
            with self.assertRaises(RuntimeError):p.scan('a','b')
    def test_resume(self):
        self.exercise(True,0)
    def test_upload(self):
        self.exercise(False,0)
    def test_block(self):
        self.exercise(True,1)
    def test_block_high(self):
        self.exercise(True,0,15)
    def test_block_mixed(self):
        self.exercise(False,1,2)
    def test_unexpected_high(self):
        with patch('builtins.print'):
            self.assertEqual(p.report('api',{'imageScanFindings':{'findingSeverityCounts':{},
                'findings':[{'severity':'HIGH'}]}},'CURRENT'),(0,1))
    def exercise(self,exists,critical,high=0):
        names=['agriconnect/'+s for s in p.SERVICES]
        account='000000000000'
        host=account+'.dkr.ecr.ap-south-1.amazonaws.com'
        def api(action,*args,**kwargs):
            if action=='describe-repositories':
                return {'repositories':[dict(repositoryName=n,repositoryUri=host+'/'+n,imageTagMutability='IMMUTABLE') for n in names]}
            if action=='describe-images':
                if not exists and kwargs:return None
                return {'imageDetails':[{'imageDigest':'sha256:'+'a'*64}]}
            if action=='describe-image-scan-findings':return {'imageScanStatus':{'status':'COMPLETE'},'imageScanFindings':{'findingSeverityCounts':{'CRITICAL':critical,'HIGH':high}}}
            raise AssertionError(action)
        arn=f'arn:aws:sts::{account}:assumed-role/AgriConnectImagePublisher/AgriPublish-4'
        with tempfile.TemporaryDirectory() as d,patch.dict(os.environ,dict(ACCOUNT=account,GITHUB_ACTIONS='true',GITHUB_REF='refs/heads/main',GITHUB_SHA='b'*40,GITHUB_RUN_ID='4',GITHUB_STEP_SUMMARY=d+'/summary')),patch.object(p,'ecr',side_effect=api),patch.object(p.sp,'check_output',side_effect=[arn,b'dummy']),patch.object(p.sp,'run') as docker,patch('builtins.print'):
            if critical or high:
                with self.assertRaises(RuntimeError):p.publish()
            else:p.publish()
            self.assertEqual(sum('push' in c.args[0] for c in docker.call_args_list),0 if exists else 8)
if __name__=='__main__':unittest.main()
