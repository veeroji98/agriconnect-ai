import sys,tempfile,json,unittest,subprocess,shutil,contextlib,io
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parent))
import backup as b,manage as m
class Tests(unittest.TestCase):
    def setUp(self):
        td=tempfile.TemporaryDirectory()
        self.addCleanup(td.cleanup)
        self.tmp=Path(td.name)
        self.calls=[]
        self.v='version1'
        self.corrupt=False
        self.fail=False
        self.cid='a'*64
        def docker(*args,**kw):
            self.calls.append(args)
            if 'pg_dump' in args:return b'PGDMPsample'
            if 'inspect' in args:return b'sha256:'+b'b'*64
            if 'create' in args:return self.cid.encode()
            if 'cat' in args:return b'postgres'
            if 'pg_restore' in args and '-d' in args and self.fail:raise RuntimeError('fault')
            return b'3'
        def s3(op,*args):
            if op=='put-object':
                self.source=Path(args[args.index('--body')+1])
                self.sha=args[args.index('--checksum-sha256')+1]
                return {'VersionId':self.v}
            if op=='get-object':
                shutil.copyfile(self.source,args[-1])
                return {'VersionId':self.v,'ServerSideEncryption':'AES256','ChecksumSHA256':'wrong' if self.corrupt else self.sha}
            return {}
        p=patch.multiple(b,run=docker,s3=s3,log=lambda msg:None)
        p.start()
        self.addCleanup(p.stop)
    def test_payload(self):
        for action in ['install','status','disable','preflight','drill','verify','backup']:
            cmd=m.commands(action)
            self.assertLess(len(json.dumps(cmd)),28500)
            subprocess.run(['sh','-n'],input='\n'.join(cmd),text=True,check=True)
        self.assertIn('backup.py" backup',' '.join(m.commands('install')))
    def test_policy(self):
        r=json.loads(Path('AgriBackup227.json').read_text())['Resources']
        p=r['Vault']['Properties']
        self.assertTrue(all(p['PublicAccessBlockConfiguration'].values()))
        self.assertEqual(p['VersioningConfiguration']['Status'],'Enabled')
        self.assertEqual(p['LifecycleConfiguration']['Rules'][0]['ExpirationInDays'],7)
        self.assertNotIn('DeleteObject',str(r['RuntimeAccess']))
        self.assertNotIn('agri224-db',b.dbs)
    def test_corrupt(self):
        self.corrupt=True
        self.assertRaisesRegex(RuntimeError,'Checksum',b.save,self.tmp)
    def test_no_version(self):
        self.v='null'
        self.assertRaisesRegex(RuntimeError,'version',b.save,self.tmp)
    def test_missing_vault(self):self.assertRaises(RuntimeError,b.vault)
    def drill(self):
        f=b.save(self.tmp)
        with patch.object(Path,'read_text',return_value='MemAvailable: 2000000 kB'):
            b.restore(f,'sha256:'+'b'*64)
    def test_isolated(self):
        self.drill()
        create=next(c for c in self.calls if 'create' in c)
        self.assertIn('--network none',' '.join(create))
        self.assertNotIn('-v',create)
        restores=[c for c in self.calls if 'pg_restore' in c and '-d' in c]
        self.assertEqual(len(restores),4)
        for c in restores:
            self.assertIn(self.cid,c)
            self.assertNotIn('agri-db',c)
        self.assertEqual(self.calls[-1],('docker','rm','-fv',self.cid))
    def test_archive_isolation(self):
        b.save(self.tmp)
        catalogs=[c for c in self.calls if '--list' in c]
        self.assertEqual(len(catalogs),4)
        for c in catalogs:
            self.assertNotIn('agri-db',c)
            self.assertIn('--network none',' '.join(c))
    def test_cleanup(self):
        self.fail=True
        self.assertRaisesRegex(RuntimeError,'Isolated restore',self.drill)
        self.assertEqual(self.calls[-1],('docker','rm','-fv',self.cid))
    def test_timer(self):
        timer=Path('agri227.timer').read_text()
        self.assertIn('OnActiveSec=12min',timer)
        self.assertIn('OnUnitActiveSec=45min',timer)
        self.assertNotIn('agri-stop',timer)
    def test_bad_action(self):self.assertRaises(RuntimeError,m.commands,'restore-live')
if __name__=='__main__':
    if not unittest.TextTestRunner().run(unittest.defaultTestLoader.loadTestsFromTestCase(Tests)).wasSuccessful():sys.exit(1)
    print('PASS V22.7 offline tests. Simulated Docker and S3 only.')
