import unittest,tempfile
from secret_input import mounted,validate,Path
class Tests(unittest.TestCase):
    def test_input(self):
        for value in ['','sk-','sk-'+'a'*511,'sk-'+'a'*15+'\nsecond']:
            with self.assertRaises(RuntimeError) as e:validate(value)
            if value:self.assertNotIn(value,str(e.exception))
    def test_mount(self):
        with tempfile.TemporaryDirectory() as d:
            d=Path(d);p=d/'key';project=d/'repo';project.mkdir()
            fake='sk-'+'z'*20
            p.write_text(fake+'\n');p.chmod(0o400)
            self.assertEqual(mounted(p,project),fake)
            link=d/'alias';link.symlink_to(p)
            for target,base in [(link,project),(p,d),(d/'missing',project),(Path('relative'),project)]:
                with self.assertRaises(RuntimeError):mounted(target,base)
            p.chmod(0o644)
            with self.assertRaises(RuntimeError):mounted(p,project)
            p.chmod(0o600);p.write_bytes(b'\xff')
            with self.assertRaises(RuntimeError):mounted(p,project)
if __name__=='__main__':unittest.main()
