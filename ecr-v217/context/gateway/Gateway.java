import com.sun.net.httpserver.*;
import java.io.*;
import java.net.*;
import java.net.http.*;
import java.nio.file.*;
import java.time.Duration;
import java.util.*;
import java.util.concurrent.*;

class Gateway {
    static final String MARKET="http://api:8080";
    static final String STATS="http://analytics:8091";
    static final String KEY=System.getenv("V6_INTERNAL");
    static final HttpClient HTTP=HttpClient.newBuilder().connectTimeout(Duration.ofMillis(750)).build();
    static final Set<String> routes=Set.of("/","/index.html","/app.js","/style.css","/produce.webp","/farm.webp",
        "/api/market","/api/accounts","/api/login","/api/session","/api/refresh","/api/end-session",
        "/api/google","/api/google-config","/api/forgot","/api/reset","/api/verification","/api/verify");
    static final ThreadLocal<Trace> current=new ThreadLocal<>();
    static final ArrayDeque<String> recent=new ArrayDeque<>();
    static final Map<String,Sample> counts=new TreeMap<>();
    static final long[] bounds={5,10,25,50,100,250,500,1000,2500,5000,10000};
    static final long started=System.currentTimeMillis();
    static String span(){return UUID.randomUUID().toString().replace("-","").substring(0,16);}
    static class Trace {
        long start=System.nanoTime(),at=System.currentTimeMillis();
        String id,root=span(),route;
        List<String> calls=new ArrayList<>();
        Trace(String id,String path){
            this.id=id.replace("-","");
            route=Set.of("/api/forecast","/api/mandi","/api/plan","/api/insights","/api/market").contains(path)?path:
                routes.contains(path)?(path.startsWith("/api/")?"other_api":"page"):
                Set.of("/planner","/mandi","/insights","/forecast").contains(path)?"page":"unknown";
        }
    }
    static class Sample{
        long count,nanos;
        long[] buckets=new long[bounds.length];
        void add(long n){
            count++;nanos+=n;
            for(int i=0;i<bounds.length;i++)if(n<=bounds[i]*1000000L)buckets[i]++;
        }
    }
    static synchronized void record(Trace t,int code){
        long n=System.nanoTime()-t.start;
        if(code<100)code=500;
        String key="route=\""+t.route+"\",class=\""+code/100+"xx\"";
        counts.computeIfAbsent(key,k->new Sample()).add(n);
        if(recent.size()>=100)recent.removeLast();
        recent.addFirst("{\"id\":\""+t.id+"\",\"root\":\""+t.root+"\",\"route\":\""+t.route+"\",\"code\":"+code+
           ",\"at\":"+t.at+",\"us\":"+n/1000+",\"calls\":["+String.join(",",t.calls)+"]}");
    }
    static synchronized String report(){
        return "{\"started\":"+started+",\"requests\":"+counts.values().stream().mapToLong(s->s.count).sum()+
           ",\"busy\":"+(32-slots.availablePermits())+",\"traces\":["+String.join(",",recent)+"]}";
    }
    static synchronized String metrics(){
        StringBuilder b=new StringBuilder("# TYPE agri_inflight gauge\nagri_inflight "+(32-slots.availablePermits())+"\n# TYPE agri_requests_total counter\n");
        counts.forEach((k,s)->b.append("agri_requests_total{"+k+"} "+s.count+"\n"));
        b.append("# TYPE agri_duration_seconds histogram\n");
        counts.forEach((k,s)->{
            for(int i=0;i<bounds.length;i++)
                b.append("agri_duration_seconds_bucket{"+k+",le=\""+bounds[i]/1000.0+"\"} "+s.buckets[i]+"\n");
            b.append("agri_duration_seconds_bucket{"+k+",le=\"+Inf\"} "+s.count+"\n");
            b.append("agri_duration_seconds_sum{"+k+"} "+s.nanos/1e9+"\n");
            b.append("agri_duration_seconds_count{"+k+"} "+s.count+"\n");
        });
        return b.toString();
    }
    static void observe(HttpExchange x)throws IOException{
        try{
            String path=x.getRequestURI().getRawPath(),host=x.getRequestHeaders().getFirst("Host");
            if(!"GET".equals(x.getRequestMethod())){error(x,405,"GET only");return;}
            boolean local="127.0.0.1:18095".equals(host)||"localhost:18095".equals(host);
            if(!local&&!(path.equals("/metrics")&&"host.docker.internal:18095".equals(host))){error(x,403,"Local only");return;}
            x.getResponseHeaders().set("Cache-Control","no-store");
            x.getResponseHeaders().set("X-Frame-Options","DENY");
            x.getResponseHeaders().set("X-Content-Type-Options","nosniff");
            switch(path){
                case "/" -> send(x,200,"text/html; charset=utf-8",Files.readAllBytes(Path.of("trace-v101/ops.html")));
                case "/metrics" -> send(x,200,"text/plain; version=0.0.4; charset=utf-8",metrics().getBytes());
                case "/traces" -> send(x,200,"application/json",report().getBytes());
                default -> error(x,404,"Unknown route");
            }
        }finally{x.close();}
    }
    static final Semaphore slots=new Semaphore(32);
    static final byte[] insights=read();
    static byte[] read(){
        try{return Files.readAllBytes(Path.of("mandi-v81/insights.html"));}
        catch(IOException e){throw new UncheckedIOException(e);}
    }
    static void send(HttpExchange x,int status,String type,byte[] data)throws IOException{
        x.getResponseHeaders().set("Content-Type",type);
        x.sendResponseHeaders(status,status==204||status==304||data.length==0?-1:data.length);
        if(data.length>0)x.getResponseBody().write(data);
    }
    static void error(HttpExchange x,int status,String message)throws IOException{
        send(x,status,"application/json",("{\"error\":\""+message+"\"}").getBytes());
    }
    static String details(HttpHeaders h){
        var values=h.firstValue("X-Agri-Details").orElse("").split(",",-1);
        if(values.length!=10||!values[0].matches("none|hit|miss|bypass|fallback")||
           !values[3].matches("none|INVENTORY|ORDERS")||!values[4].matches("[0-9a-f]{16}")||
           !values[5].matches("none|[0-9a-f]{16}"))return "null";
        for(int i:new int[]{1,2,6,7,8,9})if(!values[i].matches("0|[1-9][0-9]{0,11}"))return "null";
        return "{\"cache\":\""+values[0]+"\",\"revision\":"+values[1]+",\"view\":"+values[2]+
            ",\"node\":\""+values[3]+"\",\"client\":\""+values[4]+"\",\"remote\":\""+values[5]+
            "\",\"roundtrip\":"+values[6]+",\"processing\":"+values[7]+",\"payment\":"+values[8]+",\"status\":"+values[9]+"}";
    }
    static HttpResponse<byte[]> call(HttpExchange x,String uri,String method,byte[] data,boolean analytics)throws Exception {
        var req=HttpRequest.newBuilder(URI.create(uri)).timeout(Duration.ofSeconds(analytics?3:10));
        req.header("X-Request-Id",x.getResponseHeaders().getFirst("X-Request-Id"));
        if(analytics)req.header("X-Internal-Key",KEY);
        else for(String name:List.of("Authorization","Content-Type")){
            String value=x.getRequestHeaders().getFirst(name);
            if(value!=null)req.header(name,value);
        }
        var t=current.get();
        String child=span(),service=analytics?"analytics":"marketplace";
        req.header("traceparent","00-"+t.id+"-"+child+"-01");
        long start=System.nanoTime();
        int status=0;
        String server="null",serverUs="null",detail="null";
        try{
            var response=HTTP.send(req.method(method,data.length==0?HttpRequest.BodyPublishers.noBody():
                HttpRequest.BodyPublishers.ofByteArray(data)).build(),HttpResponse.BodyHandlers.ofByteArray());
            status=response.statusCode();
            {
                var h=response.headers();
                if(h.firstValue("X-Agri-Parent").orElse("").equals(child)&&h.firstValue("X-Agri-Trace").orElse("").equals(t.id)){
                    if(!analytics)detail=details(h);
                    server=h.firstValue("X-Agri-Span").filter(v->v.matches("[a-f0-9]{16}")).map(v->"\""+v+"\"").orElse("null");
                    serverUs=h.firstValue("X-Agri-Us").filter(v->v.matches("0|[1-9][0-9]{0,11}")).orElse("null");
                }
            }
            return response;
        }finally{
            t.calls.add("{\"service\":\""+service+"\",\"span\":\""+child+"\",\"start\":"+(start-t.start)/1000+
                ",\"us\":"+(System.nanoTime()-start)/1000+",\"code\":"+status+",\"server\":"+server+",\"serverUs\":"+serverUs+",\"details\":"+detail+"}");
        }
    }
    static void route(HttpExchange x)throws Exception{
        var uri=x.getRequestURI();
        String path=uri.getRawPath(), method=x.getRequestMethod();
        if(uri.isAbsolute()||uri.getRawAuthority()!=null||path==null){error(x,400,"Invalid request");return;}
        if(path.equals("/insights") && method.equals("GET")){
            send(x,200,"text/html; charset=utf-8",insights);return;
        }
        if(path.equals("/forecast") && method.equals("GET")){
            send(x,200,"text/html; charset=utf-8",Files.readAllBytes(Path.of("mandi-v81/forecast.html")));return;
        }
        if(path.equals("/mandi") && method.equals("GET")){
            send(x,200,"text/html; charset=utf-8",Files.readAllBytes(Path.of("mandi-v81/mandi.html")));return;
        }
        if(path.equals("/planner") && method.equals("GET")){
            send(x,200,"text/html; charset=utf-8",Files.readAllBytes(Path.of("planner-v9/planner.html")));return;
        }
        boolean plan=path.equals("/api/plan");
        boolean mandi=path.equals("/api/mandi");
        boolean forecast=path.equals("/api/forecast");
        boolean stats=path.equals("/api/insights")||forecast||mandi||plan;
        if(!stats&&!routes.contains(path)){error(x,404,"Unknown route");return;}
        if(!Set.of("GET","POST","DELETE").contains(method)||(stats&&!method.equals(plan?"POST":"GET"))){
            error(x,405,"Unsupported method");return;
        }
        byte[] data=x.getRequestBody().readNBytes(65537);
        if(data.length>65536){error(x,413,"Body too large");return;}
        HttpResponse<byte[]> reply;
        if(stats){
            // V5 authenticates and authorizes. Never pass a user's bearer token to analytics.
            if(x.getRequestHeaders().getFirst("Authorization")==null){error(x,401,"Sign in first");return;}
            var auth=call(x,MARKET+"/api/market","GET",new byte[0],false);
            if(auth.statusCode()!=200){
                error(x,auth.statusCode()==401||auth.statusCode()==403?401:503,"Could not validate session");return;
            }
            reply=plan?call(x,STATS+"/plan","POST",data,true):call(x,STATS+(mandi?"/mandi":forecast?"/forecast":"/summary"),"GET",new byte[0],true);
        }else{
            reply=call(x,MARKET+uri.toASCIIString(),method,data,false);
        }
        for(String h:List.of("X-Market-Revision","Retry-After","X-Frame-Options","Referrer-Policy"))
            reply.headers().firstValue(h).ifPresent(v->x.getResponseHeaders().set(h,v));
        byte[] body=reply.body();
        if((path.equals("/")||path.equals("/index.html"))&&reply.statusCode()==200)
            body=new String(body,java.nio.charset.StandardCharsets.UTF_8).replace("</body>",
               "<footer style='text-align:center;padding:24px'><a style='color:#15553f;font-weight:700' href='/insights'>Delivery insights ↗</a> &nbsp; · &nbsp; <a style='color:#15553f;font-weight:700' href='/forecast'>Crop forecasts ↗</a> &nbsp; · &nbsp; <a style='color:#15553f;font-weight:700' href='/mandi'>Mandi prices ↗</a> &nbsp; · &nbsp; <a style='color:#15553f;font-weight:700' href='/planner'>Crop planner ↗</a></footer></body>").getBytes(java.nio.charset.StandardCharsets.UTF_8);
        send(x,reply.statusCode(),reply.headers().firstValue("Content-Type").orElse("application/octet-stream"),body);
    }
    static void handle(HttpExchange x)throws IOException{
        String id=UUID.randomUUID().toString();
        var out=x.getResponseHeaders();
        out.set("X-Request-Id",id);out.set("Cache-Control","no-store");out.set("X-Content-Type-Options","nosniff");
        current.set(new Trace(id,x.getRequestURI().getRawPath()));
        boolean acquired=slots.tryAcquire();
        try{
            if(!acquired)error(x,503,"Gateway busy");else route(x);
        }catch(Exception e){
            System.err.println(id+" "+e.getClass().getSimpleName());
            if(x.getResponseCode()<0)error(x,e instanceof HttpTimeoutException?504:503,"Upstream unavailable");
        }finally{if(acquired)slots.release();record(current.get(),x.getResponseCode());current.remove();x.close();}
    }
    public static void main(String[] args)throws IOException{
        if(KEY==null||KEY.length()<32)throw new IllegalStateException("Use run.sh");
        var ops=HttpServer.create(new InetSocketAddress("0.0.0.0",8095),16);
        ops.createContext("/",Gateway::observe);
        ops.setExecutor(Executors.newVirtualThreadPerTaskExecutor());ops.start();
        System.out.println("Operations at http://127.0.0.1:18095");
        var s=HttpServer.create(new InetSocketAddress("0.0.0.0",8090),32);
        s.createContext("/",Gateway::handle);s.setExecutor(Executors.newVirtualThreadPerTaskExecutor());s.start();
        System.out.println("Gateway ready at http://127.0.0.1:18090");
    }
}
