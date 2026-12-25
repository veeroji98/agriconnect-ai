"""Run the actual planner methods with synthetic subjects in a private temp directory."""
import subprocess as sp,tempfile,sys,json,shutil
from pathlib import Path
import manage,launch
def java():
    src=Path('Join.java').read_text()
    def part(a,b):return src[src.index(a):src.index(b,src.index(a))]
    src=src[:src.index('        static Map<String,Object> provider')]+"""
        static void gateway(String[] o,String a,String m){throw new IllegalArgumentException();}
"""+src[src.index('        Market()throws Exception'): ]
    s=part('import java.time' ,'public class Join') if 'public class Join' in src else part('import java.time','class Join')
    s=s.split('public final class')[0]+"""
class PlannerTest {
    static String reply;
    static void send(HttpExchange x,int code,String body){reply=code+" "+body;}
    static void require(boolean ok){if(!ok)throw new IllegalArgumentException();}
"""+part('    static final SecureRandom','    static void logoutKC')+part('    static String token()', '    static byte[] derive')+part('    static void save(Path','    static long now')+r"""
    static Session member(String name)throws Exception{
        var sub=UUID.randomUUID().toString();
        save(dir.resolve(name+".acct"),List.of("kc361",sub,"pilot","Farmer","Fruit","Hindi"));
        return new Session(name,sub,token(),1,"");
    }
    static String call(Session s,Map<String,String> f,int expected)throws Exception{
        reply="";
        try{dashboard(null,s,bound(s),f);}catch(IllegalArgumentException e){reply="400 ";}
        if(!reply.startsWith(expected+" "))throw new AssertionError("Expected "+expected);
        return reply.substring(4);
    }
    static String trade(Session s,int code,String act,String id,String rev,String... kg)throws Exception{
        var profile=bound(s);
        Map<String,String> f=new HashMap<>(Map.of("action",act,"id",id,"rev",rev,"view",profile.get(3),"csrf",s.csrf));
        if(kg.length>0)f.put("kg",kg[0]);
        reply="";
        new Market().handleMarket(null,s,profile,f);
        if(!reply.startsWith(code+" "))throw new AssertionError(act+" expected "+code+" got "+reply.substring(0,3));
        return reply.substring(4);
    }
    static void checkMarket(Session a,Session b,String id,String version)throws Exception{
        var c=member("consumer");var d=member("business");
        save(dir.resolve("consumer.acct"),List.of("kc361",c.subject,"pilot","Consumer","Fruit","Hindi"));
        save(dir.resolve("business.acct"),List.of("kc361",d.subject,"pilot","Business","Fruit","Hindi"));
        trade(c,403,"publish",id,version);
        trade(a,200,"publish",id,version);
        trade(a,409,"publish",id,version);
        String feed=trade(c,200,"market","","");
        require(feed.contains("Lemon")&&!feed.contains("North")&&!feed.contains(a.subject));
        var lot=feed.split("\n")[1].split("\t");
        trade(b,403,"close",lot[1],lot[8]);
        trade(c,409,"reserve",lot[1],lot[8],"13");
        trade(c,200,"reserve",lot[1],lot[8],"12.5");
        trade(d,409,"reserve",lot[1],lot[8],"1");
        require(trade(d,200,"market","","").startsWith("Business\nmember"));
        String o=new Market().orders.keySet().iterator().next();
        trade(d,404,"cancel",o,"Requested");
        trade(c,403,"accept",o,"Requested");
        trade(c,200,"cancel",o,"Requested");
        trade(c,409,"cancel",o,"Requested");
        lot=trade(d,200,"market","","").split("\n")[1].split("\t");
        require(lot[4].equals("12.5"));
        trade(d,200,"reserve",lot[1],lot[8],"4");
        String order=new ArrayList<>(new Market().orders.keySet()).get(1);
        trade(a,200,"accept",order,"Requested");
        trade(a,409,"receive",order,"Accepted");
        trade(a,409,"pay",order,"Accepted-Unpaid");
        trade(c,404,"pay",order,"Accepted-Unpaid");
        trade(d,200,"decline",order,"Accepted-Unpaid");
        trade(d,409,"decline",order,"Accepted-Declined");
        trade(d,409,"receipt",new Market().events.keySet().iterator().next(),"");
        trade(d,200,"pay",order,"Accepted-Declined");
        trade(d,409,"pay",order,"Accepted-Paid");
        String ref=new ArrayList<>(new Market().events.keySet()).get(1);
        trade(c,404,"receipt",ref,"");
        require(trade(a,200,"receipt",ref,"").contains("INR 92.00"));
        trade(a,409,"refund",order,"Accepted-Paid");
        trade(d,409,"receive",order,"Accepted");
        trade(d,409,"dispatch",order,"Truck");
        trade(a,200,"dispatch",order,"Truck 123");
        trade(a,409,"dispatch",order,"Truck 123");
        trade(a,200,"route",order,"Arriving");
        trade(d,409,"cancel",order,"Accepted");
        trade(d,200,"receive",order,"Accepted");
        trade(d,200,"rate",order,"5 Excellent");
        trade(d,409,"rate",order,"5 Great");
        trade(d,200,"dispute",order,"Late arrival");
        require(trade(a,200,"market","","").contains("Late arrival"));
        require(!trade(b,200,"market","","").contains("Late arrival"));
        System.out.println("PASS delivery transitions, verified review and private dispute");
        trade(d,409,"cancel",order,"Received");
        trade(d,409,"refund",order,"Received-Paid");
        trade(a,200,"refund",order,"Received-Paid");
        trade(a,409,"refund",order,"Received-Paid");
        require(trade(d,200,"receipt",ref,"").contains("status  Refunded"));
        require(new Market().events.size()==3);
        System.out.println("PASS simulated decline, payment, full refund, duplicate and receipt access checks");
        require(!trade(c,200,"market","","").contains(order));
        var m=new Market();require(m.stock.get(lot[1])==8500);
        trade(c,200,"reserve",lot[1],m.lots.get(lot[1])[8],"1");
        var last=new ArrayList<>(new Market().orders.keySet()).get(2);
        trade(a,200,"accept",last,"Requested");
        trade(c,200,"pay",last,"Accepted-Unpaid");
        var before=new Market();
        byte[] backup=Files.readAllBytes(before.ledger);
        trade(c,200,"cancel",last,"Accepted");
        require(new Market().events.size()==5);
        Files.write(before.ledger,backup);
        require(new Market().state(last).equals("Refunded")&&new Market().events.size()==5);
        new Market().forget(c.subject);
        require(new Market().events.size()==5);
        System.out.println("PASS interrupted cancellation recovery and no repeated refund");
        require(new Market().stock.get(lot[1])==8500);
        trade(a,200,"close",lot[1],new Market().lots.get(lot[1])[8]);
        require(!trade(d,200,"market","","").contains("offer"));
        System.out.println("PASS market privacy, stock, duplicate refusal, cancellation, acceptance, receipt, deletion and closing");
    }
    static void checkoutTest(Session a,Session b)throws Exception{
        var c=member("carol");var d=member("david");
        save(dir.resolve("carol.acct"),List.of("kc361",c.subject,"pilot","Consumer","Fruit","Hindi"));
        save(dir.resolve("david.acct"),List.of("kc361",d.subject,"pilot","Business","Fruit","Hindi"));
        var m=new Market();
        String x=Market.id(),y=Market.id();
        m.lots.put(x,new String[]{x,a.subject,Market.id(),"Corn","5","11","2027-01-01","Open",Market.id()});
        m.lots.put(y,new String[]{y,b.subject,Market.id(),"Beans","2","20","2027-01-01","Open",Market.id()});
        m.commit();
        trade(a,403,"cartSet",x,"0","1");
        trade(c,200,"cartSet",x,"0","2");
        trade(c,409,"cartSet",x,"0","4");
        var cart=new Market().new Basket(c.subject,"Consumer");
        trade(c,200,"cartSet",y,cart.version,"2");
        cart=new Market().new Basket(c.subject,"Consumer");
        require(!trade(d,200,"market","","").contains("summary"));
        trade(d,409,"checkout","",cart.version);
        trade(d,200,"cartSet",y,"0","1");
        trade(d,200,"checkout","",new Market().new Basket(d.subject,"Business").version);
        trade(c,409,"checkout","",cart.version);
        require(new Market().stock.get(x)==5000&&new Market().new Basket(c.subject,"Consumer").lines.size()==2);
        trade(c,200,"drop",y,cart.version);
        String res=trade(c,200,"cartSet",y,new Market().new Basket(c.subject,"Consumer").version,"1");
        cart=new Market().new Basket(c.subject,"Consumer");
        require(res.contains("summary\t"+cart.version+"\t4200"));
        String saved=Files.readString(cart.path);
        trade(c,200,"checkout","",cart.version);
        Files.writeString(cart.path,saved);
        trade(c,409,"checkout","",cart.version);
        require(new Market().new Basket(c.subject,"Consumer").lines.isEmpty());
        require(new Market().stock.get(x)==3000&&new Market().stock.get(y)==0);
        require(!trade(b,200,"market","","").contains(cart.lines.get(x)[2]));
        require(!trade(a,200,"market","","").contains(cart.lines.get(y)[2]));
        require(Market.cents("0.125","2.04")==26);
        System.out.println("PASS private carts, totals, stale edits, partial stock refusal, multi-farmer checkout, interrupted cleanup and replay");
    }
    public static void main(String[] args)throws Exception{
        Files.createDirectory(dir);
        var a=member("alice");var b=member("bobby");
        var f=new HashMap<>(Map.of("action","put","csrf",a.csrf,"view","Farmer","version","0","id","","item","Lemon","detail","North","kg","12.5","rate","23","date","2027-01-21"));
        String record=call(a,f,200);
        call(a,f,409);
        String id=record.split("\n")[2].split("\t")[0];
        var read=Map.of("action","board","csrf",b.csrf);
        require(call(b,read,200).equals("Farmer\n0"));
        f.put("csrf",b.csrf);f.put("id",id);call(b,f,404);
        for(String action:List.of("erase","step"))
            call(b,Map.of("action",action,"id",id,"version","0","view","Farmer","csrf",b.csrf),404);
        f.put("id","");f.put("owner",a.subject);call(b,f,400);f.remove("owner");
        f.put("kg","-1");call(b,f,400);
        require(call(a,Map.of("action","board","csrf",a.csrf),200).equals(record));
        checkMarket(a,b,id,record.split("\n")[1]);
        checkoutTest(a,b);
        for(String role:List.of("Business","Consumer")){
            save(dir.resolve("alice.acct"),List.of("kc361",a.subject,"pilot",role,"Fruit","Hindi"));
            require(call(a,read,200).equals(role+"\n0"));
            call(a,f,409);
        }
        member("alice");call(a,read,400);
        System.out.println("PASS planner methods, two farmers, record ownership, revision conflicts, view separation and account replacement");
    }
}
"""
    with tempfile.TemporaryDirectory() as td:
        Path(td,'PlannerTest.java').write_text(s)
        sp.run(['java','-Dfile.encoding=UTF-8','PlannerTest.java'],cwd=td,check=True)
def lifecycle():
    with tempfile.TemporaryDirectory() as td:
        d=Path(td); drop=d/"service.d/98-release380.conf"
        old=d/"base";old.mkdir();(old/"Join.java").write_text("source");(old/"jwt.jar").write_text("jar")
        up=d/"uptime";up.write_text("6000 0")
        svc=d/"svc";svc.touch()
        sim=Path("host.py").read_text()
        for original,tmp in [("/run/agri225.lock",d/"lock"),("/proc/uptime",up),("/run/systemd/system/agri361.service",svc)]:
            sim=sim.replace(repr(original),repr(str(tmp)))
        import hashlib,types
        for f in old.iterdir():
            h=hashlib.sha256(f.read_bytes()).hexdigest()
            line=next(row for row in sim.splitlines() if "(base/" + repr(f.name) in row)
            sim=sim.replace(line.split("==")[1].split(",")[0],repr(h))
        env={};exec(sim,env)
        events=[]
        drop.parent.mkdir()
        (drop.parent/'96-pay365.conf').write_text(env['override'].replace('agri380','agri365'))
        env.update(base=old,root=d/"dashboard",drop=drop,launch=types.SimpleNamespace(current=lambda:["java"]),ctl=lambda *a: "/opt/agri380/launch.py",ready=lambda new:None,restart=events.append,checkfiles=lambda f:None)
        env["root"].mkdir()
        def expect_stop(msg):
            try:env["main"]("deploy",{})
            except RuntimeError as e:assert msg in str(e);return
            raise AssertionError()
        expect_stop("20 minutes");up.write_text("450 0")
        env["main"]("deploy",{});env["main"]("deploy",{});env["main"]("verify",{})
        assert events==[True] and drop.exists()
        drop.write_text("changed");expect_stop("override");drop.write_text(env["override"])
        env["main"]("rollback",{});assert not drop.exists() and events==[True,False]
        def fail(new):
            if new:raise RuntimeError("startup failed")
            events.append(False)
        env["restart"]=fail;expect_stop("startup failed");assert not drop.exists() and events==[True,False,False]
        print("PASS simulated cutoff, activation, repeat, drift refusal, rollback and startup failure")
def test():
    for p in Path('.').glob('*.py'):compile(p.read_text(),str(p),'exec')
    if shutil.which('node'):sp.run(['node','--check','web/ui.js'],check=True)
    t=Path('base.unit').read_text()
    for ip in ('172.19.0.3','172.19.0.51'):
        u=t.replace('@IP@',ip).replace('@JAVA@','/usr/lib/jvm/java-21-amazon-corretto.x86_64/bin/java')
        cmd=launch.command(u,t)
        assert '/opt/agri380:/opt/agri361/jwt.jar' in cmd and '-Djoin.kc=http://'+ip+':8080' in cmd
        for bad in [u+'extra',u.replace(ip,'127.0.0.1')]:
            try:launch.command(bad,t)
            except RuntimeError:continue
            raise AssertionError()
    for action in ('deploy','diagnose','verify','rollback'):
        assert 'PlannerTest' not in manage.payload(action)[0]
    print('PASS boot address changes, drift refusal and transfer size',len(json.dumps(manage.payload('deploy'))))
    java()
    print("SIMULATION ONLY")
    lifecycle()
if __name__=='__main__':test()
