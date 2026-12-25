from remote import run,need
import concurrent.futures as cf,statistics,time,json,urllib.request as net,sys,math
URL='https://app.agriconnectai.com/join/'
def headers(h):
    for key,required in [('Cache-Control','no-store'),('X-Content-Type-Options','nosniff'),('Referrer-Policy','no-referrer'),('Content-Security-Policy',"frame-ancestors 'none'"),('Content-Security-Policy',"default-src 'none'")]:
        need(required in h.get(key,'').lower(),'Review '+key)
def sample(i):
    start=time.monotonic()
    with net.urlopen(URL,timeout=10) as r:
        need(r.url==URL and r.status==200 and b'V38.0' in r.read(180000),'Unexpected member page')
        headers(r.headers)
    return (time.monotonic()-start)*1000
def perf(fn=sample):
    with cf.ThreadPoolExecutor(3) as ex:
        result=sorted(ex.map(fn,range(18)))
    p95=result[math.ceil(.95*len(result))-1]
    print('18 HTTPS page reads, concurrency 3, median %.1f ms, p95 %.1f ms, max %.1f ms'%(statistics.median(result),p95,result[-1]))
    need(p95<2500,'Pilot latency target missed')
audit="""import subprocess as sp,os
from pathlib import Path
def check(flag):
    if not flag:raise SystemExit(1)
for unit in ['agri361.service','agri380vault.timer','agri-stop.timer','agri228.timer']:
    sp.run(['systemctl','is-active','--quiet',unit],check=True)
def prop(key):
    return sp.check_output(['systemctl','show','agri361.service','-p',key,'--value'],text=True).strip()
for k in ['NoNewPrivileges','PrivateTmp','ProtectHome','PrivateDevices','DynamicUser']:
    check(prop(k) in ('yes','true','disconnected'))
check(prop('ProtectSystem')=='strict' and prop('Restart')=='on-failure')
check(prop('IPAddressDeny') and prop('IPAddressAllow'))
check('AGRI380_GATEWAY=' not in prop('Environment'))
check(not Path('/var/backups/agri380').stat().st_mode & 0o077)
check(not Path('/etc/agri361/key').stat().st_mode & 0o077)
check(float(Path('/proc/uptime').read_text().split()[0])<6000)
print('PASS timers, service isolation, simulation default and private file modes')
"""
if __name__=='__main__':
    if sys.argv[1]=='perf':perf()
    else:
        sample(0)
        reply=run(audit);need(reply.startswith('PASS'));print(reply)
