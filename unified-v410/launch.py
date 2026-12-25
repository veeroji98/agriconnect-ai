"""Read the root-owned V36.1 unit regenerated on this boot. No shell execution."""
import hashlib,ipaddress,os,re
from pathlib import Path
def command(service,template):
    if hashlib.sha256(template.encode()).hexdigest()!='151dc547e282ea9cf65bf05a9a6a58179517ecf8bd03db901a6b3d7fb7ea3ad0':
        raise RuntimeError('V36.1 unit template changed')
    java=re.search(r'^ExecStart=(/usr/lib/jvm/java-21[\w.+-]*corretto[\w.+-]*/bin/java) ',service,re.M)
    addr=re.search(r'-Djoin.kc=http://([0-9.]+):8080 ',service)
    if not java or not addr:raise RuntimeError('Unexpected member service command')
    ip=ipaddress.IPv4Address(addr[1])
    if not ip.is_private or ip.is_loopback or service!=template.replace('@JAVA@',java[1]).replace('@IP@',str(ip)):
        raise RuntimeError('Unexpected V36.1 service')
    line=next(s for s in service.splitlines() if s.startswith('ExecStart='))
    return line[10:].replace('/opt/agri361/web','/opt/agri410/web').replace('/opt/agri361:','/opt/agri410:').split()
def current():
    return command(Path('/run/systemd/system/agri361.service').read_text(),Path('/opt/agri361/unit').read_text())
if __name__=='__main__':
    args=current()
    os.execv(args[0],args)
