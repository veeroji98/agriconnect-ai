import tempfile,shutil
from pathlib import Path
import vault,zipfile
def test():
    with tempfile.TemporaryDirectory() as d:
        vault.source=Path(d,'members');vault.source.mkdir()
        vault.vault=Path(d,'backup')
        (vault.source/'user.acct').write_text('kc361\nsynthetic')
        (vault.source/'market363.tsv').write_text('a\tf\tp\tTomato\t5\t20\t2026-10-01\tOpen\tid\nb\ta\tc\tConsumer\t3\tReceived')
        (vault.source/'simulation365.tsv').write_text('t\tb\tPaid\tnow\t6000')
        for _ in range(7):out=vault.backup()
        assert len(list(vault.vault.glob('*.zip')))==6
        out.write_bytes(b'corrupt')
        try:vault.unpack(out,Path(d))
        except ValueError:pass
        else:raise AssertionError()
        print('PASS snapshot retention, extraction and corruption refusal')
if __name__=='__main__':test()
