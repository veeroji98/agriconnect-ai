# Run inside the authenticated demo portal's service sandbox.
import sys, os, signal
os.umask(0o077)
signal.alarm(12)
def serve():
    who=int(sys.argv[1])
    payload=json.load(sys.stdin)
    need(isinstance(payload,dict) and 'user' not in payload)
    op=payload.get('op')
    need(op in ('view','profile','lot','bid','stock','reserve','move','seen','watch','remove','close'))
    root=Path('.local/ownership-v134/drafts')
    need(root.is_dir() and not root.is_symlink())
    path=root/'exchange341.sqlite'
    need(not path.is_symlink())
    init(path)
    if op=='view':
        report=Path('.local/mandi-v81/report.json')
        issue=False
        try:
            stamp=str(report.stat().st_mtime_ns)
            with closing(db(path)) as c,c:
                c.execute('create table if not exists imported(id integer primary key,stamp text)')
                if not c.execute('select 1 from imported where stamp=?',(stamp,)).fetchone():
                    ingest(path,report)
                    c.execute('insert or replace into imported values(1,?)',(stamp,))
        except Exception:issue=True
        result=snapshot(path,who)
        result['reportUnavailable']=issue
        return result
    with closing(db(path)) as c:
        need(c.execute('select count(*) from actions').fetchone()[0]<4000,'Demo storage limit reached')
    payload['user']=who
    change(path,payload)
    return {'ok':True}
try:
    print(json.dumps(serve(),ensure_ascii=True,separators=(',',':')))
except (KeyError,ValueError,TypeError,sqlite3.IntegrityError,OverflowError,RecursionError):
    print('{"error":"Request rejected. Refresh and check your role, quantity or order stage."}')
    sys.exit(4)

