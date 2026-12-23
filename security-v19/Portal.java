import com.nimbusds.jose.JWSAlgorithm;
import com.nimbusds.jose.jwk.source.JWKSourceBuilder;
import com.nimbusds.jose.proc.*;
import com.nimbusds.jwt.JWTClaimsSet;
import com.nimbusds.jwt.proc.*;
import com.nimbusds.jose.util.JSONObjectUtils;
import com.sun.net.httpserver.*;
import java.net.*;
import java.net.http.*;
import java.nio.file.*;
import java.io.*;
import java.util.*;
import java.time.Duration;
import java.security.*;
import java.util.concurrent.*;
import static java.nio.charset.StandardCharsets.UTF_8;

final class Portal implements HttpHandler {
    static final String BASE="http://127.0.0.1:18130", CB=BASE+"/auth/callback", CLIENT="agri-browser";
    static final String OIDC=ReadApi.ISS+"/protocol/openid-connect/";
    static final SecureRandom RANDOM=new SecureRandom();
    record Flow(String state,String nonce,String verifier,long expires){}
    record Session(String role,long expires,String subject,String csrf){}
    final Map<String,Object> demoIds;
    final Path profiles;
    static final List<String> interests=List.of("Growing","Household buying","Business sourcing");
    static final List<String> crops=List.of("Foxtail millet","Pearl millet","Rice","Maize","Tomato","Onion","Banana","Mango","Groundnut","Pulses");
    static String options(List<String> values,String selected){
        StringBuilder out=new StringBuilder();
        for(String value:values)out.append("<option").append(value.equals(selected)?" selected":"").append(">").append(value).append("</option>");
        return out.toString();
    }
    Path file(Session s){return profiles.resolve(UUID.fromString(s.subject()).toString()+".json");}
    void save(HttpExchange x)throws Exception{
        Session s=sessions.get(cookie(x,"agri_sid"));
        if(s==null || s.expires()<=now() || !s.role().equals("Personal") ||
           !BASE.equals(x.getRequestHeaders().getFirst("Origin"))){
            ReadApi.reply(x,403,"{}");return;
        }
        byte[] input=x.getRequestBody().readNBytes(1025);
        if(input.length>1024){ReadApi.reply(x,413,"{}");return;}
        var fields=new HashMap<String,String>();
        for(String kv:new String(input,UTF_8).split("&")){
            String[] parts=kv.split("=",2);
            if(parts.length!=2||fields.put(parts[0],URLDecoder.decode(parts[1],UTF_8))!=null){ReadApi.reply(x,400,"{}");return;}
        }
        if(!s.csrf().equals(fields.remove("csrf"))){ReadApi.reply(x,403,"{}");return;}
        if(!fields.keySet().equals(Set.of("interest","crop"))||!interests.contains(fields.get("interest"))||!crops.contains(fields.get("crop"))){
            ReadApi.reply(x,400,"{}");return;
        }
        Path tmp=Files.createTempFile(profiles,"write-",".tmp");
        try{
            Files.writeString(tmp,JSONObjectUtils.toJSONString(fields));
            Files.move(tmp,file(s),StandardCopyOption.REPLACE_EXISTING,StandardCopyOption.ATOMIC_MOVE);
        }finally{Files.deleteIfExists(tmp);}
        redirect(x,"/auth/");
    }
    String preferences(Session s)throws Exception{
        Path p=file(s);
        boolean exists=Files.isRegularFile(p);
        Map<String,Object> data=exists?JSONObjectUtils.parse(Files.readString(p)):Map.of();
        return """
            <form method="post" action="/auth/profile">
            <input type="hidden" name="csrf" value="%s">
            <label>Primary interest<select name="interest">%s</select></label>
            <label>Preferred crop<select name="crop">%s</select></label>
            <button>Save preferences</button></form>
            """.formatted(s.csrf(),options(interests,(String)data.get("interest")),options(crops,(String)data.get("crop")));
    }
    final ConcurrentMap<String,Flow> flows=new ConcurrentHashMap<>();
    final ConcurrentMap<String,Session> sessions=new ConcurrentHashMap<>();
    final DefaultJWTProcessor<SecurityContext> ids=new DefaultJWTProcessor<>();
    final ReadApi api;
    final Insights insights=new Insights(this);
    final String template=Files.readString(Path.of("security-v19/portal.html"));
    Portal(ReadApi api,Path home)throws Exception{
        demoIds=JSONObjectUtils.parse(Files.readString(home.resolve("bindings.json")));
        profiles=Files.createDirectories(home.resolve("profiles"));
        this.api=api;
        var jwks=JWKSourceBuilder.<SecurityContext>create(URI.create(OIDC+"certs").toURL()).build();
        ids.setJWSKeySelector(new JWSVerificationKeySelector<>(JWSAlgorithm.RS256,jwks));
        var policy=new DefaultJWTClaimsVerifier<SecurityContext>(CLIENT,new JWTClaimsSet.Builder().issuer(ReadApi.ISS).build(),Set.of("sub","exp","iat","nonce"));
        policy.setMaxClockSkew(5);ids.setJWTClaimsSetVerifier(policy);
    }
    static long now(){return System.currentTimeMillis()/1000;}
    static String enc(byte[] b){return Base64.getUrlEncoder().withoutPadding().encodeToString(b);}
    static String random(){byte[] b=new byte[32];RANDOM.nextBytes(b);return enc(b);}
    static String form(Map<String,String> p){
        var s=new StringJoiner("&");
        p.forEach((k,v)->s.add(k+"="+URLEncoder.encode(v,UTF_8)));
        return s.toString();
    }
    static String cookie(HttpExchange x,String name){
        for(String line:x.getRequestHeaders().getOrDefault("Cookie",List.of()))
            for(String part:line.split(";")){
                var p=part.strip().split("=",2);
                if(p.length==2&&p[0].equals(name)&&p[1].matches("[a-zA-Z0-9_-]{43}"))return p[1];
            }
        return "";
    }
    static void set(HttpExchange x,String name,String value,long ttl){
        x.getResponseHeaders().add("Set-Cookie",name+"="+value+"; Path=/auth/; HttpOnly; SameSite=Lax; Max-Age="+ttl);
    }
    static void redirect(HttpExchange x,String url)throws IOException{
        x.getResponseHeaders().set("Location",url);x.sendResponseHeaders(303,-1);
    }
    void login(HttpExchange x)throws Exception{
        if(flows.size()>=128||sessions.size()>=256){ReadApi.reply(x,429,"{}");return;}
        flows.remove(cookie(x,"agri_flow"));
        String id=random();
        var f=new Flow(random(),random(),random(),now()+300);
        flows.put(id,f);
        set(x,"agri_flow",id,300);
        String challenge=enc(MessageDigest.getInstance("SHA-256").digest(f.verifier().getBytes(UTF_8)));
        redirect(x,OIDC+"auth?"+form(Map.of("client_id",CLIENT,"response_type","code","redirect_uri",CB,"scope","openid",
            "prompt","login","state",f.state(),"nonce",f.nonce(),"code_challenge",challenge,"code_challenge_method","S256")));
    }
    void callback(HttpExchange x)throws Exception{
        var params=new HashMap<String,String>();
        for(String pair:Objects.requireNonNullElse(x.getRequestURI().getRawQuery(),"").split("&")){
            var kv=pair.split("=",2);
            if(kv.length!=2||params.put(URLDecoder.decode(kv[0],UTF_8),URLDecoder.decode(kv[1],UTF_8))!=null)throw new IllegalArgumentException();
        }
        String flowId=cookie(x,"agri_flow");
        var f=flows.get(flowId);
        if(f==null||now()>=f.expires()||!f.state().equals(params.get("state"))||!params.containsKey("code")
           ||!ReadApi.ISS.equals(params.getOrDefault("iss",ReadApi.ISS))||!flows.remove(flowId,f))throw new IllegalArgumentException();
        set(x,"agri_flow","",0);
        String body=form(Map.of("grant_type","authorization_code","client_id",CLIENT,"redirect_uri",CB,"code",params.get("code"),"code_verifier",f.verifier()));
        var req=HttpRequest.newBuilder(URI.create(OIDC+"token")).timeout(Duration.ofSeconds(12))
            .header("Content-Type","application/x-www-form-urlencoded").POST(HttpRequest.BodyPublishers.ofString(body)).build();
        var resp=api.http.send(req,HttpResponse.BodyHandlers.ofString());
        if(resp.statusCode()!=200)throw new IllegalArgumentException();
        var tokens=JSONObjectUtils.parse(resp.body());
        var identity=ids.process((String)tokens.get("id_token"),null);
        var access=api.jwt.process((String)tokens.get("access_token"),null);
        if(!f.nonce().equals(identity.getClaim("nonce"))||!CLIENT.equals(identity.getClaim("azp"))||
           !CLIENT.equals(access.getClaim("azp"))||!identity.getSubject().equals(access.getSubject()))throw new IllegalArgumentException();
        var claims=access.getStringListClaim("agri_roles");
        var roles=ReadApi.roles.values().stream().filter(r->claims!=null&&claims.contains("agri-"+r.toLowerCase(Locale.ROOT))).toList();
        String subject=identity.getSubject();
        UUID.fromString(subject);
        String selected="Personal";
        if(demoIds.containsValue(subject)){
            if(roles.size()!=1 || !subject.equals(demoIds.get(roles.getFirst().toLowerCase(Locale.ROOT)))){
                ReadApi.reply(x,403,"{}");return;
            }
            selected=roles.getFirst();
        }else if(!roles.isEmpty()){ReadApi.reply(x,403,"{}");return;}
        long end=Math.min(now()+180,Math.min(identity.getExpirationTime().getTime(),access.getExpirationTime().getTime())/1000);
        if(end<=now())throw new IllegalArgumentException();
        membership.close(sessions.remove(cookie(x,"agri_sid")));
        String sid=random();
        sessions.put(sid,new Session(selected,end,subject,random()));
        set(x,"agri_sid",sid,end-now());
        redirect(x,"/auth/");
    }
    final Membership membership=new Membership(this);
    final Market market=new Market(this);
    final Drafts drafts=new Drafts(Path.of(".local/ownership-v134/drafts"));
    void changeDraft(HttpExchange x,boolean remove)throws Exception{
        Session s=sessions.get(cookie(x,"agri_sid"));
        if(s==null||s.expires()<=now()||!BASE.equals(x.getRequestHeaders().getFirst("Origin"))){
            ReadApi.reply(x,403,"{}");return;
        }
        byte[] bytes=x.getRequestBody().readNBytes(1025);
        if(bytes.length>1024){ReadApi.reply(x,413,"{}");return;}
        try{
            Map<String,String> fields=new HashMap<>();
            for(String pair:new String(bytes,UTF_8).split("&",-1)){
                String[] parts=pair.split("=",2);
                if(parts.length!=2||fields.put(parts[0],URLDecoder.decode(parts[1],UTF_8))!=null)
                    throw new IllegalArgumentException();
            }
            if(!s.csrf().equals(fields.remove("csrf"))){ReadApi.reply(x,403,"{}");return;}
            if(remove){
                if(!fields.keySet().equals(Set.of("id")))throw new IllegalArgumentException();
                if(!drafts.remove(s,fields.get("id"))){ReadApi.reply(x,404,"{}");return;}
            }else{
                if(!fields.keySet().equals(Set.of("crop","kg")))throw new IllegalArgumentException();
                if(!drafts.add(s,fields.get("crop"),fields.get("kg"))){ReadApi.reply(x,409,"{}");return;}
            }
            redirect(x,"/auth/");
        }catch(IllegalArgumentException e){ReadApi.reply(x,400,"{}");}
    }
    void page(HttpExchange x)throws Exception{
        Session session=sessions.get(cookie(x,"agri_sid"));
        String role="Sign in",label="New here? Choose Register on the Keycloak sign-in page to create a personal profile.",number="—",action="Sign in with Keycloak";
        String extra="",metrics="",heading="Farm to plate",intro="Manage your produce, purchases and sourcing in one place.";
        String nonce=random();
        x.getResponseHeaders().set("Content-Security-Policy",
            x.getResponseHeaders().getFirst("Content-Security-Policy")+"; script-src 'nonce-"+nonce+"'");

        if(session!=null&&session.expires()>now()&&session.role().equals("Personal")){
            role="My profile";action="Sign out of portal";number="";
            label=Files.exists(file(session))?"Your saved preferences":"Choose your interests. These preferences do not grant marketplace access.";
            heading="Your workspace";intro="Set up your marketplace account or manage private crop plans.";
            String q=x.getRequestURI().getRawQuery();
            String notice="join=invalid".equals(q)?"Check the role, name and location. Use 2 to 60 characters.":"join=retry".equals(q)?"The marketplace did not respond as expected. Retry opening this dashboard after checking the gateway.":"";
            extra="<div>"+(notice.isEmpty()?"":"<p role=alert>"+notice+"</p>")+Membership.chooser(session,Membership.load(session.subject()))+"<div class=owned><h2>Preferences</h2><p>"+label+"</p>"+preferences(session)+"</div></div>";
        }else if(session!=null&&session.expires()>now()){
            role=session.role();
            boolean linked=membership.linked(session);
            var snapshot=market.snapshot(session);
            var view=linked?Membership.view(role,snapshot):Records.load(session,demoIds);
            number=Long.toString(view.total());
            extra=(linked?membership.banner(session):"")+"<div class=left><section class=overviewCard><div class=bar><h2>Recent crop mix</h2><select id=unit18 aria-label='Chart measure'><option value=kg>Quantity (kg)</option><option value=count>Record count</option></select></div><p id=notice18 role=status></p><div id=crop18></div><p id=scope18>Top five crops from the latest 20 records, including any hidden listings or cancelled orders. Select a bar to filter the records below.</p><button id=reset18 type=button hidden>Clear filters</button></section>"+Orders.render(session,snapshot,market.reviewing(session))+view.html()+"</div><aside>"+market.render(session);
            heading=switch(role){case "Farmer"->"Farm overview";case "Consumer"->"My purchases";default->"Procurement overview";};
            intro=switch(role){case "Farmer"->"Track available stock and prepare your next listing.";case "Consumer"->"Check your orders and plan your next purchase.";default->"Review sourcing requests and plan upcoming demand.";};
            String weight=switch(role){case "Farmer"->"Active stock";case "Consumer"->"Delivered";default->"Requested";};
            metrics="<div><strong>"+view.weight()+"</strong> kg<span>"+weight+"</span></div><div><strong>"+view.crops()+"</strong><span>Distinct crops</span></div>";
            label=switch(role){case "Farmer"->"Farm listings";case "Consumer"->"Purchase orders";default->"Procurement requests";};
            action="Sign out of portal";
        }
        if(session!=null&&session.expires()>now())extra+=drafts.render(session);
        if(extra.contains("<aside>"))extra+="</aside>";
        byte[] bytes=template.replace("@WORKSPACE@",role.equals("Sign in")||role.equals("My profile")?"":"workspace").replace("@TYPE@",role.equals("My profile")?"personal":"market").replace("@NONCE@",nonce).replace("@METRICS@",metrics).replace("@HEADING@",heading).replace("@INTRO@",intro).replace("@EXTRA@",extra).replace("@ROLE@",role).replace("@LABEL@",label).replace("@NUMBER@",number)
            .replace("@ACTION@",action).replace("@PATH@",role.equals("Sign in")?"login":"logout").getBytes(UTF_8);
        x.getResponseHeaders().set("Content-Type","text/html; charset=utf-8");x.sendResponseHeaders(200,bytes.length);x.getResponseBody().write(bytes);
    }
    public void handle(HttpExchange x)throws IOException{
        try(x){
            var h=x.getResponseHeaders();
            h.set("Cache-Control","no-store");h.set("Referrer-Policy","same-origin");
            h.set("Content-Security-Policy","default-src 'none'; style-src 'unsafe-inline'; frame-ancestors 'none'; base-uri 'none'; form-action 'self' http://127.0.0.1:18180");
            h.set("X-Content-Type-Options","nosniff");
            h.set("X-Frame-Options","DENY");
            h.set("Permissions-Policy","camera=(), microphone=(), payment=()");
            h.set("Cross-Origin-Resource-Policy","same-origin");
            if(!"127.0.0.1:18130".equals(x.getRequestHeaders().getFirst("Host"))){ReadApi.reply(x,400,"{}");return;}
            membership.cleanup();market.cleanup();
            flows.values().removeIf(f->f.expires()<=now());sessions.values().removeIf(s->s.expires()<=now());
            String route=x.getRequestMethod()+" "+x.getRequestURI().getRawPath();
            try{
                switch(route){
                    case "GET /auth/" -> page(x);
                    case "GET /auth/intelligence","GET /auth/history","GET /auth/outlook","GET /auth/quotes","POST /auth/allocate","POST /auth/research" -> insights.serve(x);
                    case "POST /auth/join" -> membership.join(x);
                    case "POST /auth/market" -> market.submit(x);
                    case "POST /auth/draft" -> changeDraft(x,false);
                    case "POST /auth/remove" -> changeDraft(x,true);
                    case "POST /auth/profile" -> save(x);
                    case "GET /auth/callback" -> callback(x);
                    case "POST /auth/login","POST /auth/logout" -> {
                        if(!BASE.equals(x.getRequestHeaders().getFirst("Origin"))){ReadApi.reply(x,403,"{}");return;}
                        if(route.endsWith("login"))login(x);
                        else{
                            membership.close(sessions.remove(cookie(x,"agri_sid")));flows.remove(cookie(x,"agri_flow"));
                            set(x,"agri_sid","",0);set(x,"agri_flow","",0);redirect(x,"/auth/");
                        }
                    }
                    default -> ReadApi.reply(x,404,"{}");
                }
            }catch(Exception e){
                if(e instanceof InterruptedException)Thread.currentThread().interrupt();
                if(x.getResponseCode()<0)ReadApi.reply(x,route.endsWith("callback")?400:502,"{\"error\":\"Request failed. Return to /auth/ and try again.\"}");
            }
        }
    }
}
