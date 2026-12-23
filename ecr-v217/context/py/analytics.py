import datetime as dt,json,os,secrets,sqlite3,sys
from pathlib import Path
from contextlib import closing
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
sys.path.insert(0,str(Path('ai-engine').resolve()))
from worker import estimate
import time,re
sys.path.insert(0,str(Path('planner-v9').resolve()))
KEY=os.environ['V6_INTERNAL'].encode()
if len(KEY)<32:raise SystemExit('Use run.sh')
def summary():
    now=dt.datetime.now(dt.timezone(dt.timedelta(hours=5,minutes=30)))
    cutoff=now.year*12+now.month-1
    with closing(sqlite3.connect('file:.local/delivery/deliveries.sqlite?mode=ro',uri=True,timeout=.5)) as db:
        data=db.execute('SELECT crop,month,kg FROM monthly ORDER BY month').fetchall()
    rows=[]
    for crop in range(9):
        totals={int(m[:4])*12+int(m[5:])-1:k for c,m,k in data if c==crop}
        history=[]
        while cutoff-1-len(history) in totals:
            history.append(totals[cutoff-1-len(history)])
        rows.append(dict(crop=crop,kg=sum(totals.values()),current=totals.get(cutoff,0),
                         months=len(history),forecast=estimate(history[::-1])))
    return dict(asOf=now.isoformat(timespec='seconds'),rows=rows)
class Handler(BaseHTTPRequestHandler):
    def handle_one_request(self):
        self.began=time.monotonic_ns()
        return super().handle_one_request()
    def end_headers(self):
        headers=getattr(self,'headers',{})
        match=re.fullmatch('00-([0-9a-f]{32})-([0-9a-f]{16})-01',headers.get('traceparent',''))
        if match and secrets.compare_digest(headers.get('X-Internal-Key','').encode(),KEY):
            self.send_header('X-Agri-Trace',match[1])
            self.send_header('X-Agri-Parent',match[2])
            self.send_header('X-Agri-Span',secrets.token_hex(8))
            self.send_header('X-Agri-Us',str((time.monotonic_ns()-self.began)//1000))
        super().end_headers()
    def do_POST(self):
        from planner import plan,load
        if self.path!='/plan':return self.send_error(404)
        if not secrets.compare_digest(self.headers.get('X-Internal-Key','').encode(),KEY):
            return self.send_error(401)
        try:
            size=int(self.headers.get('Content-Length','0'))
            if size<1 or size>65536:raise ValueError()
            obj=json.loads(self.rfile.read(size))
            result=plan(obj)
        except (ValueError,KeyError,TypeError,RecursionError,OverflowError):
            return self.send_error(400)
        try:load(result,obj)
        except (OSError,ValueError,KeyError,TypeError):return self.send_error(503)
        data=json.dumps(result,allow_nan=False).encode()
        self.send_response(200)
        self.send_header('Content-Type','application/json')
        self.send_header('Cache-Control','no-store')
        self.send_header('Content-Length',str(len(data)))
        self.end_headers()
        self.wfile.write(data)
    def do_GET(self):
        if self.path not in ('/summary','/forecast','/mandi'):return self.send_error(404)
        if not secrets.compare_digest(self.headers.get('X-Internal-Key','').encode(),KEY):
            return self.send_error(401)
        try:
            if self.path=='/mandi':
                body=json.loads(Path('.local/mandi-v81/report.json').read_text(encoding='utf-8'))
                code=200
            elif self.path=='/forecast':
                body=json.loads(Path('.local/forecast-v8/report.json').read_text(encoding='utf-8'))
                code=200
            else:code,body=200,summary()
        except (OSError,ValueError):code,body=503,{'error':'Train the forecast models first.'}
        except sqlite3.Error:code,body=503,{'error':'Delivery history unavailable. Check the V4 worker.'}
        out=json.dumps(body).encode()
        self.send_response(code)
        self.send_header('Content-Type','application/json')
        self.send_header('Content-Length',str(len(out)))
        self.send_header('Cache-Control','no-store')
        self.end_headers()
        self.wfile.write(out)
    def log_message(self,*args):pass
ThreadingHTTPServer(('0.0.0.0',8091),Handler).serve_forever()
