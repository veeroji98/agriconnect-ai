import json,tempfile,feed,schedule
from pathlib import Path
from datetime import date,timedelta
def check():
 with tempfile.TemporaryDirectory() as td:
    p=Path(td).resolve();w=p/'web';w.mkdir()
    first=json.loads(Path('fixture.json').read_text())['markets'][0]
    row=dict(first,last=(date.today()-timedelta(days=3)).isoformat(),price=1000,low=900,high=1100,customer='private',weeks=[])
    (p/'national.json').write_text('[]')
    (w/'reports.json').write_text(json.dumps({'markets':[row]}))
    source=p/'source'
    def update(rows):
        source.write_text(json.dumps({'rows':rows}))
        return feed.update(source,p)
    assert update([row]) and not update([row])
    current=w/'current.json'
    assert 'private' not in current.read_text()
    assert update([dict(row,price=1050)])
    before=current.read_bytes()
    for invalid in [[],[dict(row,price=500)],[dict(row,market='Other')],[dict(row,last='2001-01-01')]]:
        try:update(invalid)
        except ValueError:pass
        else:raise AssertionError('invalid data')
        assert current.read_bytes()==before
    for action in ['schedule','unschedule','status']:compile(schedule.script(action),'schedule','exec')
    print('PASS refresh, unchanged, corrected quote, dropped market, invalid band, stale date, privacy and schedule syntax')
if __name__=='__main__':check()

def simulate_timer():
 import shutil
 with tempfile.TemporaryDirectory() as td:
    base=Path(td).resolve()
    root=base/'app'
    units=base/'units'
    units.mkdir();root.mkdir()
    (root/'web').mkdir();(root/'web/current.json').write_text('{}')
    for f in ('agri420sync.service','agri420sync.timer','reports.py','feed.py','national.json'):shutil.copyfile(f,root/f)
    def run(action):
        s=schedule.script(action).replace("Path('/opt/agri420')","Path("+repr(str(root))+")").replace("Path('/etc/systemd/system')","Path("+repr(str(units))+")").replace('/run/agri225.lock',str(base/'lock')).replace('st_uid==0','st_uid==os.geteuid()')
        s=s.replace("return sp.check_output(['systemctl',*args],text=True,timeout=60).strip()", """if 'ExecStart' in args:return '/opt/agri420/launch.py'
    if 'FragmentPath' in args:return str(folder/args[1])
    if 'Result' in args:return 'success'
    return ''""")
        assert 'sp.check_output' not in s
        ns={}
        try:exec(s,ns)
        finally:
            if 'lock' in ns:ns['lock'].close()
    run('schedule');run('schedule');run('status')
    f=units/'agri420sync.timer';orig=f.read_bytes();f.write_bytes(b'drift')
    try:run('schedule')
    except SystemExit:pass
    else:raise AssertionError()
    f.write_bytes(orig);run('unschedule')
    assert not list(units.iterdir())
if __name__=='__main__':simulate_timer()
