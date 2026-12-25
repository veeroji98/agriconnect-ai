"""Apply theme to the ephemeral demo realm only."""
import sys,runpy
from pathlib import Path
mount='/opt/agri225/theme235:/opt/keycloak/themes/agriconnect235:ro'
def attach(h):
    narrow,docker=h.narrow,h.docker
    def styled(data):
        result=narrow(data)
        if result['realm']!='agri-demo':
            raise RuntimeError('Unexpected demo realm')
        return dict(result,loginTheme='agriconnect235')
    def mounted(*args,**kw):
        if args[:4]==('run','-d','--name','agri224-keycloak'):
            if args[-2:]!=('start','--import-realm'):
                raise RuntimeError('Unexpected demo image command')
            args=(*args[:-3],'-v',mount,*args[-3:])
        return docker(*args,**kw)
    h.narrow,h.docker=styled,mounted
if __name__=='__main__':
    sys.path.insert(0,'/opt/agri225')
    import host224
    attach(host224)
    runpy.run_path('/opt/agri225/boot2251.py',run_name='__main__')
