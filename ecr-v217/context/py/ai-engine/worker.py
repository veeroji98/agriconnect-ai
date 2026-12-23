"""Local outbox consumer. Python 3.10+, standard library only."""
import datetime as dt
import json
import math
import os
import sqlite3
import sys
import time
import urllib.request
from pathlib import Path

def request(path,method='GET'):
    req=urllib.request.Request('http://127.0.0.1:8080/api/events'+path,method=method,
        headers={'Authorization':'Bearer '+os.environ['WORKER_KEY']})
    with urllib.request.urlopen(req,timeout=5) as res:
        return json.load(res)

def init(path):
    db=sqlite3.connect(path)
    db.executescript("""
        CREATE TABLE IF NOT EXISTS inbox(id INTEGER PRIMARY KEY,event TEXT);
        CREATE TABLE IF NOT EXISTS monthly(crop INTEGER,month TEXT,kg INTEGER,PRIMARY KEY(crop,month));
    """)
    return db

def consume(db,e):
    with db:
        inserted=db.execute('INSERT OR IGNORE INTO inbox VALUES(?,?)',(e['id'],e['event'])).rowcount
        if inserted and e['event']=='Delivered':
            stamp=dt.datetime.fromisoformat(e['occurred']).astimezone(dt.timezone(dt.timedelta(hours=5,minutes=30)))
            db.execute("""INSERT INTO monthly VALUES(?,?,?)
                ON CONFLICT(crop,month) DO UPDATE SET kg=kg+excluded.kg""",
                (e['crop'],stamp.strftime('%Y-%m'),e['kg']))
    return inserted

def estimate(history):
    # Fit year-over-year drift. Select against a seasonal baseline on an earlier year.
    if len(history)<48:
        return {'status':'insufficient history','months':len(history),'required':48}
    def model(train,drift):
        step=(sum(train[-12:])-sum(train[-24:-12]))/12 if drift else 0
        return [max(0,round(x+step,2)) for x in train[-12:]]
    def mae(series,drift):
        predicted=model(series[:-12],drift)
        return sum(abs(x-y) for x,y in zip(series[-12:],predicted))/12
    use_drift=mae(history[:-12],True)<mae(history[:-12],False)
    return {'status':'ok','model':'seasonal drift' if use_drift else 'seasonal naive',
            'holdout_mae_kg':round(mae(history,use_drift),2),
            'baseline_mae_kg':round(mae(history,False),2),
            'next_12_months_kg':model(history,use_drift)}

def report(db):
    now=dt.datetime.now(dt.timezone(dt.timedelta(hours=5,minutes=30)))
    cutoff=now.year*12+now.month-1
    for crop,total in db.execute('SELECT crop,sum(kg) FROM monthly GROUP BY crop'):
        values={int(m[:4])*12+int(m[5:])-1:v for m,v in db.execute(
            'SELECT month,kg FROM monthly WHERE crop=?',(crop,))}
        closed=[]
        while cutoff-len(closed)-1 in values:
            closed.append(values[cutoff-len(closed)-1])
        print(json.dumps({'crop_id':crop,'delivered_kg':total,'forecast':estimate(closed[::-1])}),flush=True)

def drain(db):
    count=0
    while True:
        events=request('')
        for e in events:
            consume(db,e)
            request('/'+str(e['id'])+'/ack','POST')
            count+=1
        if len(events)<100:
            return count

if __name__=='__main__':
    if '--example' in sys.argv:
        print('Synthetic series only',estimate([100+2*i+round(15*math.sin(i*math.pi/6)) for i in range(60)]))
        sys.exit()
    Path('.local').mkdir(exist_ok=True)
    db=init('.local/deliveries.sqlite')
    while True:
        try:
            if drain(db) or '--once' in sys.argv:
                report(db)
        except OSError as exc:
            if '--once' in sys.argv:
                raise
            print('API unavailable, retrying:',exc,flush=True)
        if '--once' in sys.argv:
            break
        time.sleep(3)
