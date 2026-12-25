import json,time,sys
from pathlib import Path
def need(ok,msg='Check failed'):
    if not ok:raise RuntimeError(msg)
def run(script):
    sys.path.insert(0,str(Path('../portal-v2110c').resolve()))
    import mac
    target=mac.target()
    need(target=='i-0bd3d7e64af4bfc5d','Wrong host')
    params=json.dumps({'commands':['set -eu','umask 077',"python3 -IB - <<'AGRI390'\n"+script+"\nAGRI390"]})
    need(len(params)<28000)
    cmd=mac.aws('ssm','send-command','--instance-ids',target,'--document-name','AWS-RunShellScript','--parameters',params)['Command']['CommandId']
    print('SSM',cmd,flush=True)
    for _ in range(60):
        time.sleep(3)
        r=mac.aws('ssm','get-command-invocation','--command-id',cmd,'--instance-id',target)
        if r.get('Status','Pending') in ('Pending','InProgress','Delayed'):continue
        need(r['Status']=='Success','SSM failed. Check command privately.')
        return r['StandardOutputContent'].strip()
    raise RuntimeError('SSM timeout')
