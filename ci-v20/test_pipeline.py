import unittest,sys,tempfile
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import pipeline as p
class Pipeline(unittest.TestCase):
    def test_forbidden(self):
        for name in ['.local/key.json','security-v19/../secret.py','security-v19/key.env','/tmp/example.py']:
            with self.assertRaises(RuntimeError):p.read(p.ROOT,name)
    def test_redaction(self):
        with tempfile.TemporaryDirectory() as d:
            f=Path(d)/'security-v19/test.txt';f.parent.mkdir()
            value='sk-'+'a'*32;f.write_text(value)
            with self.assertRaises(RuntimeError) as e:p.read(Path(d),'security-v19/test.txt')
            self.assertNotIn(value,str(e.exception))
            f.unlink();f.symlink_to(p.CI/'run.sh')
            with self.assertRaises(RuntimeError):p.read(Path(d),'security-v19/test.txt')
    def test_archive(self):
        self.assertEqual(p.archive({'a':b'a','b':b'b'}),p.archive({'b':b'b','a':b'a'}))
    def test_pins(self):
        import re
        flow=(p.CI/'workflow.yml').read_text()
        uses=re.findall('uses: (.*)',flow)
        self.assertEqual(len(uses),2)
        for u in uses:self.assertRegex(u,r'^actions/[a-z-]+@[0-9a-f]{40}$')
        self.assertIn('contents: read',flow)
        self.assertNotIn('pull_request_target',flow)
if __name__=='__main__':unittest.main()
