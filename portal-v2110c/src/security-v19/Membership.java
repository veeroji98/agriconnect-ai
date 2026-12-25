import com.nimbusds.jose.util.JSONObjectUtils;
import com.sun.net.httpserver.HttpExchange;
import java.io.*;
import java.net.*;
import java.net.http.*;
import java.nio.file.*;
import java.nio.file.attribute.PosixFilePermissions;
import java.time.Duration;
import java.util.*;
import java.util.concurrent.ConcurrentHashMap;
import static java.nio.charset.StandardCharsets.UTF_8;

/** One stable Keycloak subject maps to one independently authenticated lab account. */
final class Membership {
    static final String BASE="http://" + System.getenv("AGRI_GATEWAY") + "/api/";
    static final Map<String,String> LABELS=Map.of("Farmer","Farm name","Consumer","Display name","Business","Business name");
    static final Path ROOT=Path.of(".local/onboarding-v142/links");
    record Grant(String token,String refresh,String role,String name,String place){}
    private final Map<Portal.Session,Grant> live=new ConcurrentHashMap<>();
    private final Portal p;
    Membership(Portal p){this.p=p;}
    static Path file(String sub){
        UUID id=UUID.fromString(sub);
        if(!id.toString().equals(sub))throw new IllegalArgumentException();
        return ROOT.resolve(id+".json");
    }
    static void save(Path path,Map<String,Object> link)throws IOException{
        Files.createDirectories(ROOT,PosixFilePermissions.asFileAttribute(PosixFilePermissions.fromString("rwx------")));
        Path tmp=Files.createTempFile(ROOT,"link-",".tmp",PosixFilePermissions.asFileAttribute(PosixFilePermissions.fromString("rw-------")));
        try{
            Files.writeString(tmp,JSONObjectUtils.toJSONString(link));
            Files.move(tmp,path,StandardCopyOption.ATOMIC_MOVE,StandardCopyOption.REPLACE_EXISTING);
        }finally{Files.deleteIfExists(tmp);}
    }
    static Map<String,Object> load(String sub)throws Exception{
        Path path=file(sub);
        if(Files.notExists(path))return null;
        if(!Files.isRegularFile(path,LinkOption.NOFOLLOW_LINKS))throw new IOException();
        var link=JSONObjectUtils.parse(Files.readString(path));
        if(!ReadApi.ISS.equals(link.get("issuer"))||!sub.equals(link.get("subject"))||!LABELS.containsKey(link.get("role")))throw new IOException();
        return link;
    }
    boolean linked(Portal.Session s){
        var g=live.get(s);
        return g!=null && s.role().equals(g.role()) && !p.demoIds.containsValue(s.subject());
    }
    String key(Portal.Session s){
        if(linked(s))return live.get(s).token();
        if(!s.subject().equals(p.demoIds.get(s.role().toLowerCase(Locale.ROOT))))throw new SecurityException();
        return p.api.keys.getProperty("V11_"+s.role().toUpperCase(Locale.ROOT)+"_KEY");
    }
    HttpResponse<String> post(String path,Map<String,Object> data)throws Exception{
        var req=HttpRequest.newBuilder(URI.create(BASE+path)).timeout(Duration.ofSeconds(10))
            .header("Content-Type","application/json").POST(HttpRequest.BodyPublishers.ofString(JSONObjectUtils.toJSONString(data))).build();
        return p.api.http.send(req,HttpResponse.BodyHandlers.ofString());
    }
    void close(Portal.Session s){
        if(s==null)return;
        Grant g=live.remove(s);
        if(g!=null)Thread.startVirtualThread(()->{
            try{post("end-session",Map.of("refresh",g.refresh()));}catch(Exception ignored){}
        });
    }
    void cleanup(){for(var s:live.keySet())if(s.expires()<=Portal.now())close(s);}
    static String field(String csrf){return Market.input("csrf",csrf);}
    static String chooser(Portal.Session s,Map<String,Object> link){
        var h=new StringBuilder("<div class=join id=join><small>AgriConnect AI · V19</small>");
        if(link!=null){
            String role=(String)link.get("role");
            h.append("<h2>Your "+role.toLowerCase(Locale.ROOT)+" account</h2><p>"+Records.escape(link.get("name"))+" · "+Records.escape(link.get("place"))+"</p><form method=post action=/auth/join>"+field(s.csrf())+"<button name=step value=open>Open "+role+" dashboard →</button></form>");
        }else{
            h.append("<h2>Choose your marketplace role</h2><p>Choose one role for this login. Your new account starts with its own history. You can keep using your private plans without joining.</p>");
            for(String role:List.of("Farmer","Consumer","Business")){
                String label=switch(role){case "Farmer"->"Farm district";case "Consumer"->"Delivery city";default->"Sourcing city";};
                h.append("<details><summary>"+role+" · "+Market.ACTION.get(role)+"</summary><form method=post action=/auth/join>"+field(s.csrf())+Market.input("role",role)
                +"<label>"+LABELS.get(role)+"<input required minlength=2 maxlength=60 name=name></label><label>"+label+"<input required minlength=2 maxlength=60 name=place></label>"
                +"<label class=accept><input type=checkbox required name=consent value=yes> I understand my role is fixed for this account.</label>"
                +"<button name=step value=create>Create "+role+" account</button></form></details>");
            }
        }
        return h.append("</div>").toString();
    }
    static Map<String,Object> newLink(String sub,Map<String,String> fields){
        Market.require(fields.keySet().equals(Set.of("step","role","name","place","consent"))
            &&"create".equals(fields.get("step"))&&"yes".equals(fields.get("consent"))&&LABELS.containsKey(fields.get("role")));
        String name=fields.get("name").strip(),place=fields.get("place").strip();
        for(String v:List.of(name,place))Market.require(v.matches("[\\p{L}\\p{M}\\p{N} .,'&()-]{2,60}")&&v.matches(".*[\\p{L}\\p{N}].*"));
        return new HashMap<>(Map.of("issuer",ReadApi.ISS,"subject",sub,"role",fields.get("role"),"name",name,"place",place,
            "email","portal-"+UUID.randomUUID()+"@agri.invalid","password",Portal.random(),"active",false));
    }
    Grant authenticate(Map<String,Object> link)throws Exception{
        String role=(String)link.get("role"),name=(String)link.get("name");
        var creds=Map.of("email",link.get("email"),"password",link.get("password"));
        HttpResponse<String> result;
        if(!Boolean.TRUE.equals(link.get("active"))){
            var form=new HashMap<>(creds);form.put("role",role);form.put("name",name);
            result=post("accounts",form);
            if(result.statusCode()==409)result=post("login",creds);
        }else result=post("login",creds);
        if(result.statusCode()!=200)throw new IOException();
        var data=JSONObjectUtils.parse(result.body());
        if(!(data.get("token") instanceof String token)||!(data.get("refresh") instanceof String refresh))throw new IOException();
        var request=HttpRequest.newBuilder(Market.TARGET).timeout(Duration.ofSeconds(10)).header("Authorization","Bearer "+token).GET().build();
        var r=p.api.http.send(request,HttpResponse.BodyHandlers.ofString());
        if(r.statusCode()!=200)throw new IOException();
        var snapshot=JSONObjectUtils.parse(r.body());
        if(!role.equals(snapshot.get("role"))||!name.equals(snapshot.get("name"))||"demo".equals(snapshot.get("verification")))throw new IOException();
        return new Grant(token,refresh,role,name,(String)link.get("place"));
    }
    synchronized void join(HttpExchange x)throws Exception{
        String sid=Portal.cookie(x,"agri_sid");
        var s=p.sessions.get(sid);
        if(s==null||s.expires()<=Portal.now()||p.demoIds.containsValue(s.subject())||
            !Portal.BASE.equals(x.getRequestHeaders().getFirst("Origin"))){ReadApi.reply(x,403,"{}");return;}
        byte[] raw=x.getRequestBody().readNBytes(2049);
        if(raw.length>2048){ReadApi.reply(x,413,"{}");return;}
        try{
            var f=new HashMap<String,String>();
            for(String pair:new String(raw,UTF_8).split("&",-1)){
                String[] kv=pair.split("=",2);
                Market.require(kv.length==2&&f.put(kv[0],URLDecoder.decode(kv[1],UTF_8))==null);
            }
            if(!s.csrf().equals(f.remove("csrf"))){ReadApi.reply(x,403,"{}");return;}
            Grant grant=null;
            if(s.role().equals("Personal")){
                var link=load(s.subject());
                if(link==null){
                    link=newLink(s.subject(),f);
                    save(file(s.subject()),link);
                }else Market.require(f.equals(Map.of("step","open")));
                grant=authenticate(link);
                if(!Boolean.TRUE.equals(link.get("active"))){
                    link.put("active",true);save(file(s.subject()),link);
                }
            }else Market.require(linked(s)&&f.equals(Map.of("step","profile")));
            long ttl=s.expires()-Portal.now();
            if(ttl<=0||!p.sessions.remove(sid,s)){ReadApi.reply(x,403,"{}");return;}
            close(s);
            var next=new Portal.Session(grant==null?"Personal":grant.role(),s.expires(),s.subject(),Portal.random());
            if(grant!=null)live.put(next,grant);
            String id=Portal.random();p.sessions.put(id,next);Portal.set(x,"agri_sid",id,ttl);
            Portal.redirect(x,"/auth/");
        }catch(IllegalArgumentException e){Portal.redirect(x,"/auth/?join=invalid");}
        catch(IOException|java.text.ParseException e){Portal.redirect(x,"/auth/?join=retry");}
    }
    String banner(Portal.Session s){
        Grant g=live.get(s);
        return "<div class=member><b>"+Records.escape(g.name())+" · "+Records.escape(g.place())+"</b><form method=post action=/auth/join>"+field(s.csrf())+"<button name=step value=profile>Profile &amp; plans</button></form></div>";
    }
    static Records.View view(String role,Map<String,Object> snapshot)throws IOException{
        if(!role.equals(snapshot.get("role"))||"demo".equals(snapshot.get("verification")))throw new IOException();
        String field=switch(role){case "Farmer"->"lots";case "Consumer"->"orders";case "Business"->"needs";default->throw new IOException();};
        List<Map<String,Object>> rows=new ArrayList<>();
        Set<String> names=new HashSet<>();long weight=0;
        for(Object v:(List<?>)snapshot.get(field)){
            Map<?,?> item=(Map<?,?>)v;
            if(role.equals("Business")&&!Boolean.TRUE.equals(item.get("mine")))continue;
            long kg=((Number)item.get("kg")).longValue();
            String crop=Market.CROPS.get(((Number)item.get("crop")).intValue());
            String state=switch(role){
                case "Farmer"->kg==0?"Sold out":Boolean.TRUE.equals(item.get("active"))?"Active":"Hidden";
                case "Consumer"->(String)item.get("status");
                default->"Due "+item.get("date");
            };
            if(role.equals("Business")||state.equals("Active")||state.equals("Delivered"))weight+=kg;
            names.add(crop);
            rows.add(Map.of("id",item.get("id"),"kg",kg,"crop",crop,"state",state));
        }
        rows.sort(Comparator.comparingLong((Map<String,Object> row)->((Number)row.get("id")).longValue()).reversed());
        return Records.render(Map.of("linked",true,"count",rows.size(),"weight",weight,"crops",names.size(),
            "rows",rows.subList(0,Math.min(20,rows.size()))),role);
    }
}
