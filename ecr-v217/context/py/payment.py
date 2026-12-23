"""Loopback demo payment ledger. No external payments or card data."""
import json,os,secrets,sqlite3,sys
from pathlib import Path
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from contextlib import closing
base=Path('.local/v7')
base.mkdir(parents=True,exist_ok=True)
ledger=base/'payments.sqlite'
key=os.environ['V7_KEY'].encode()
if len(key)<32:raise SystemExit('Missing service key')
with closing(sqlite3.connect(ledger)) as db:
    db.execute('CREATE TABLE IF NOT EXISTS receipt(id TEXT PRIMARY KEY,ref TEXT,trade INTEGER,amount INTEGER,action TEXT,result TEXT)')
    db.execute("CREATE UNIQUE INDEX IF NOT EXISTS one_terminal ON receipt(ref) WHERE action!='pay'")
def charge(req):
    i,ref,t,a,op=[req[k] for k in ('id','ref','trade','amount','action')]
    if type(t)!=int or type(a)!=int or a<=0 or op not in ('pay','cancel','receive'):raise ValueError()
    fault=base/f'fault-{t}'
    drop=False
    with closing(sqlite3.connect(ledger,timeout=1)) as db:
        db.execute('BEGIN IMMEDIATE')
        old=db.execute('SELECT ref,trade,amount,action,result FROM receipt WHERE id=?',(i,)).fetchone()
        if old:
            if old[:4]!=(ref,t,a,op):raise ValueError()
            return old[4],False
        if op=='pay':
            if ref!=i:raise ValueError()
            mode=fault.read_text().strip() if fault.exists() else ''
            result='DECLINED' if mode=='decline' else 'HELD'
            drop=mode=='drop'
        else:
            if db.execute('SELECT trade,amount,result FROM receipt WHERE id=?',(ref,)).fetchone()!=(t,a,'HELD'):raise ValueError()
            result='REFUNDED' if op=='cancel' else 'SETTLED'
        db.execute('INSERT INTO receipt VALUES (?,?,?,?,?,?)',(i,ref,t,a,op,result))
        db.commit()
        if op=='pay':fault.unlink(missing_ok=True)
    return result,drop
class Handler(BaseHTTPRequestHandler):
    def reply(self,code,body):
        self.send_response(code);self.end_headers();self.wfile.write(body.encode())
    def do_GET(self):
        if self.path=='/health':self.reply(200,'SIMULATED')
        else:self.reply(404,'')
    def do_POST(self):
        if self.path!='/payment' or not secrets.compare_digest(self.headers.get('X-Service-Key','').encode(),key):
            return self.reply(401,'')
        try:
            n=int(self.headers.get('Content-Length',0))
            if not 0<n<4096:raise ValueError()
            result,drop=charge(json.loads(self.rfile.read(n)))
        except (KeyError,ValueError,TypeError,sqlite3.Error):return self.reply(409,'')
        if drop:self.close_connection=True;return
        self.reply(200,result)
    def log_message(self,*args):pass
ThreadingHTTPServer(('0.0.0.0',8094),Handler).serve_forever()
