"""Small diagnostic set. No user inputs. Live mode is explicitly requested."""
from research import retrieve,search
import sys,getpass
cases=[
 ('How do buyer limits affect split shipments?',0),
 ('How is irrigation water estimated?',4),
 ('Why is the delivery forecast withheld?',9),
 ('How does the minimum offer cover target profit?',2),
 ('What happens to unused acres?',6),
 ('How does rainfall affect the seasonal median?',5),
 ('How can I divide my harvest among customers?',0),
 ('How many journeys will my lorry make?',3),
 ('Why are fields left idle?',6),
 ('Can I download a spreadsheet?',11),
 ('What is the lowest bid for my earnings goal?',2),
 ('What do artificial demand forecasts mean?',8)]
def evaluate():
    key=''
    if '--live' in sys.argv:
        if not sys.stdin.isatty():raise SystemExit('Use an interactive terminal')
        key=getpass.getpass('12 paid embedding requests. API key (hidden, blank cancels): ')
        if not key:raise SystemExit('Cancelled')
    from research import GUIDE
    counts=[0]*(3 if key else 2)
    for q,i in cases:
        rows=[retrieve(q),search(q)[0]]
        if key:
            docs,method=search(q,key=key)
            if not method.startswith('Hybrid'):raise SystemExit('Embedding service unavailable. No hybrid score reported.')
            rows.append(docs)
        scores=[int(bool(r) and r[0]['title']==GUIDE[i][0]) for r in rows]
        counts=[x+y for x,y in zip(counts,scores)]
        print(*scores,q)
    print('First result matches expected guide entry')
    for title,count in zip(['V17 keywords','V19 synonyms','V19 hybrid'],counts):
        print(title,count,'/',len(cases))
if __name__=='__main__':evaluate()
