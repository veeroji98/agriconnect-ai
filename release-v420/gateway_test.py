"""Local hosted-link contract test with synthetic data. No provider or AWS connection."""
import tempfile,subprocess as sp,sys,os,hashlib
from pathlib import Path
jar=Path(sys.argv[1]).resolve()
assert hashlib.sha256(jar.read_bytes()).hexdigest()=='ffd6a3d4652ef4bc0bc3b688d63124e97a5e67f9ddd24a64f236e3c98f64d7c4'
s=Path('Join.java').read_text()
assert s.count('https://api.razorpay.com')==1
s=s.replace('https://api.razorpay.com','http://127.0.0.1:"+fixture.getAddress().getPort()+"')
s=s[:s.index('    public static void main')]+r'''
    static HttpServer fixture;
    static int creates=0;
    static String ref,paid="1";
    static void checkFailure(RunnableCheck check)throws Exception{
        try{check.run();}catch(IllegalArgumentException ok){return;}
        throw new AssertionError("Unexpected approval");
    }
    interface RunnableCheck {void run()throws Exception;}
    public static void main(String[] args)throws Exception{
        Files.createDirectories(dir);
        fixture=HttpServer.create(new InetSocketAddress("127.0.0.1",0),4);
        fixture.createContext("/v1/payment_links",x->{
          try{
            require(("Basic "+Base64.getEncoder().encodeToString("rzp_test_local:synthetic".getBytes())).equals(x.getRequestHeaders().getFirst("Authorization")));
            boolean post=x.getRequestMethod().equals("POST");
            if(post){
                creates++;
                var json=JSONObjectUtils.parse(new String(x.getRequestBody().readAllBytes(),UTF_8));
                require(json.get("reference_id").equals(ref)&&json.get("amount").toString().equals("5000")&&json.get("currency").equals("INR"));
            }else if(("reference_id="+ref).equals(x.getRequestURI().getQuery())){
                send(x,200,JSONObjectUtils.toJSONString(Map.of("payment_links",List.of(Map.of("currency","INR","amount",5000,"amount_paid",5000,"id","plink_rec","reference_id",ref,"status","paid","short_url","https://rzp.io/i/recovered")))));return;
            }else require(x.getRequestURI().getPath().endsWith("/plink_abc"));
            send(x,200,JSONObjectUtils.toJSONString(Map.of("currency","INR","amount",5000,"amount_paid",Integer.valueOf(paid),"id","plink_abc","reference_id",ref,
                 "status",post?"created":"paid","short_url","https://rzp.io/i/example")));
          }catch(Exception e){throw new RuntimeException(e);}finally{x.close();}
        });
        fixture.start();
        try{
            var m=new Market();String key=Market.id(),lot=Market.id();ref=key.replace("-","");
            m.lots.put(lot,new String[]{lot,"seller","p","Corn","5","10","2027-02-02","Open",Market.id()});
            var o=new String[]{key,lot,"buyer","Consumer","5","Accepted"};m.orders.put(key,o);m.commit();
            checkFailure(()->m.gateway(o,"gateway","live"));
            m.gateway(o,"gateway","test");require(m.external(key)&&m.has(key,"Link"));
            checkFailure(()->m.gateway(o,"gateway","test"));
            checkFailure(()->m.gateway(o,"recheck","test"));require(!m.has(key,"Collected"));
            paid="5000";m.gateway(o,"recheck","test");
            checkFailure(()->m.gateway(o,"recheck","test"));
            require(creates==1&&new Market().has(key,"Collected")&&m.events.isEmpty());
            var two=o.clone();two[0]=Market.id();ref=two[0].replace("-","");
            m.orders.put(two[0],two);m.add(two[0],"GatewayStarted","test");m.commit();
            m.gateway(two,"recheck","test");require(creates==1&&m.has(two[0],"Link")&&m.has(two[0],"Collected"));
            System.out.println("PASS recovered interrupted payment by reference without duplicate create");
            System.out.println("PASS local gateway fixture, order reference, duplicate, mode and amount checks. No provider contact.");
        }finally{fixture.stop(0);}
    }
}
'''
with tempfile.TemporaryDirectory() as tmp:
    Path(tmp,'Join.java').write_text(s)
    Path(tmp,'razorpay').write_text('rzp_test_local:synthetic')
    sp.run(['java','-cp',str(jar),'Join.java'],cwd=tmp,env=dict(os.environ,CREDENTIALS_DIRECTORY=tmp,AGRI380_GATEWAY='test'),check=True,timeout=90)
