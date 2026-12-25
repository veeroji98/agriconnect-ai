"""Rehearse the exact V38 adapter on a Mac with synthetic data and test credentials only."""
from pathlib import Path
import os,sys,tempfile,subprocess as sp,hashlib,urllib.request as net
from remote import need
sha='ffd6a3d4652ef4bc0bc3b688d63124e97a5e67f9ddd24a64f236e3c98f64d7c4'
def jar(folder):
    p=Path(folder,'nimbus.jar')
    if os.environ.get('NIMBUS_JAR'):data=Path(os.environ['NIMBUS_JAR']).read_bytes()
    else:
        with net.urlopen('https://repo.maven.apache.org/maven2/com/nimbusds/nimbus-jose-jwt/10.11.1/nimbus-jose-jwt-10.11.1.jar',timeout=30) as r:data=r.read(3000000)
    need(hashlib.sha256(data).hexdigest()==sha,'Check pinned Nimbus dependency')
    p.write_bytes(data)
    return p
def build(s):
    original='Files.readString(Path.of(System.getenv("CREDENTIALS_DIRECTORY"),"razorpay")).strip()'
    need(s.count(original)==1 and s.count('https://api.razorpay.com')==1)
    return s[:s.index('    public static void main')].replace(original,'sandboxKeys')+r'''
    static String sandboxKeys;
    public static void main(String[] args)throws Exception{
        if(args.length==1 && args[0].equals("compile"))return;
        var c=System.console();
        if(c==null||!"test".equals(Market.gatewayMode()))throw new IllegalArgumentException();
        String id=c.readLine("Razorpay TEST key ID only > ").strip();
        require(id.matches("rzp_test_[A-Za-z0-9]+"));
        char[] secret=c.readPassword("TEST secret (hidden) > ");
        sandboxKeys=id+":"+new String(secret);Arrays.fill(secret,' ');
        Files.createDirectories(dir);
        var m=new Market();String key=Market.id(),lot=Market.id();
        m.lots.put(lot,new String[]{lot,"seller","p","QA Corn","5","10",java.time.LocalDate.now().toString(),"Open",Market.id()});
        var o=new String[]{key,lot,"buyer","Consumer","5","Accepted"};m.orders.put(key,o);m.commit();
        c.printf("Synthetic INR 50 test order. Reference %s%n",key.replace("-",""));
        m.gateway(o,"gateway","test");
        String link=m.value(key,"Link").split(" ")[1];
        c.printf("Use only test payment details in this TEST checkout %s%n",link);
        for(int i=0;i<4;i++){
            c.readLine("After completing the simulated payment press Return to verify > ");
            m.gateway(o,"recheck","test");
            if(new Market().has(key,"Collected")){
                c.printf("PASS provider TEST collection verified against order, currency and amount%n");return;
            }
            if(m.has(key,"Expired"))break;
        }
        throw new IllegalStateException("Unconfirmed sandbox result");
    }
}
'''
def execute(action):
    with tempfile.TemporaryDirectory() as folder:
        p=jar(folder)
        root=Path('../release-v380').resolve()
        src=Path(folder,'Join.java')
        src.write_text(build((root/'Join.java').read_text()))
        sp.run(['java','-cp',str(p),'Join.java','compile'],cwd=folder,check=True)
        if action=='lab':
            for test in ('gateway_test.py','race_test.py'):
                sp.run([sys.executable,'-B',test,str(p)],cwd=root,check=True)
        else:
            env={k:v for k,v in os.environ.items() if k in ('PATH','HOME','LANG','JAVA_HOME','TERM')}
            env['AGRI380_GATEWAY']='test'
            sp.run(['java','-cp',str(p),'Join.java'],cwd=folder,env=env,check=True)
if __name__=='__main__':
    need(sys.argv[1] in ('lab','sandbox'))
    execute(sys.argv[1])
