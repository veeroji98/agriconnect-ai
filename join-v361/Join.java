import com.nimbusds.jose.util.JSONObjectUtils;
import com.nimbusds.jose.JWSAlgorithm;
import com.nimbusds.jose.jwk.source.JWKSourceBuilder;
import com.nimbusds.jose.proc.*;
import com.nimbusds.jwt.JWTClaimsSet;
import com.nimbusds.jwt.proc.*;
import java.time.Duration;
import java.net.http.*;
import com.sun.net.httpserver.*;
import java.net.*;
import java.nio.file.*;
import java.nio.channels.FileChannel;
import java.nio.ByteBuffer;
import java.util.*;
import java.util.concurrent.*;
import java.security.*;
import javax.crypto.*;
import javax.crypto.spec.*;
import static java.nio.charset.StandardCharsets.UTF_8;

class Join {
    static final String client="agri-member",issuer="https://auth.agriconnectai.com/realms/agri-members",cb="https://app.agriconnectai.com/join/callback";
    static final String base=System.getProperty("join.kc"),oidc="/protocol/openid-connect/",realm="/realms/agri-members",users="/admin/realms/agri-members/users";
    static final HttpClient http=HttpClient.newBuilder().version(HttpClient.Version.HTTP_1_1).connectTimeout(Duration.ofSeconds(4)).followRedirects(HttpClient.Redirect.NEVER).build();
    static final DefaultJWTProcessor<SecurityContext> ids=new DefaultJWTProcessor<>();
    record Flow(String state,String nonce,String verifier,long until){}
    static final Map<String,Flow> flows=new HashMap<>();
    static void init()throws Exception{
        var keys=JWKSourceBuilder.<SecurityContext>create(URI.create(base+realm+oidc+"certs").toURL()).build();
        ids.setJWSKeySelector(new JWSVerificationKeySelector<>(JWSAlgorithm.RS256,keys));
        var policy=new DefaultJWTClaimsVerifier<SecurityContext>(client,new JWTClaimsSet.Builder().issuer(issuer).build(),Set.of("sub","exp","iat","nonce","azp"));
        policy.setMaxClockSkew(5);ids.setJWTClaimsSetVerifier(policy);
    }
    static void require(boolean ok){if(!ok)throw new IllegalArgumentException();}
    static String form(Map<String,String> data){
        var result=new StringJoiner("&");
        data.forEach((k,v)->result.add(k+"="+URLEncoder.encode(v,UTF_8)));return result.toString();
    }
    static HttpRequest.Builder req(String path){
        return HttpRequest.newBuilder(URI.create(base+path)).header("Host","127.0.0.1:18180").timeout(Duration.ofSeconds(12));
    }
    static Map<String,Object> tokens(Map<String,String> data)throws Exception{
        var r=http.send(req(realm+oidc+"token").header("Content-Type","application/x-www-form-urlencoded")
            .POST(HttpRequest.BodyPublishers.ofString(form(data))).build(),HttpResponse.BodyHandlers.ofString());
        if(r.statusCode()!=200)throw new java.io.IOException("token "+r.statusCode());
        return JSONObjectUtils.parse(r.body());
    }
    static String service()throws Exception{
        return "Bearer "+tokens(Map.of("client_id","member-provision","client_secret",Files.readString(Path.of(System.getenv("CREDENTIALS_DIRECTORY"),"key")).trim(),"grant_type","client_credentials")).get("access_token");
    }
    static String enroll(String user,String pass)throws Exception{
        var body=JSONObjectUtils.toJSONString(Map.of("username",user,"enabled",true,"firstName","Member","lastName","Pilot","email",user+"@example.invalid","emailVerified",false,
              "credentials",List.of(Map.of("type","password","value",pass,"temporary",false))));
        var r=http.send(req(users).header("Authorization",service()).header("Content-Type","application/json").POST(HttpRequest.BodyPublishers.ofString(body)).build(),HttpResponse.BodyHandlers.discarding());
        if(r.statusCode()!=201)throw new java.io.IOException("create "+r.statusCode());
        String url=r.headers().firstValue("location").orElseThrow();
        return UUID.fromString(url.substring(url.lastIndexOf('/')+1)).toString();
    }
    static void remove(String sub)throws Exception{
        var r=http.send(req(users+"/"+UUID.fromString(sub)).header("Authorization",service()).DELETE().build(),HttpResponse.BodyHandlers.discarding());
        if(r.statusCode()!=204&&r.statusCode()!=404)throw new java.io.IOException();
    }
    static void set(HttpExchange x,String k,String v,int ttl){
        x.getResponseHeaders().add("Set-Cookie",k+"="+v+"; Path=/; HttpOnly; Secure; SameSite=Lax; Max-Age="+ttl);
    }
    static void redirect(HttpExchange x,String url)throws Exception{
        var h=x.getResponseHeaders();h.set("Cache-Control","no-store");h.set("Referrer-Policy","no-referrer");
        h.set("Location",url);x.sendResponseHeaders(303,-1);
    }
    static void callback(HttpExchange x)throws Exception{
        Map<String,String> params=new HashMap<>();
        for(String part:x.getRequestURI().getRawQuery().split("&")){
            var pair=part.split("=",2);
            require(pair.length==2&&params.put(URLDecoder.decode(pair[0],UTF_8),URLDecoder.decode(pair[1],UTF_8))==null);
        }
        String id="";
        for(String line:x.getRequestHeaders().getOrDefault("Cookie",List.of()))
            for(String part:line.split(";"))if(part.trim().startsWith("__Host-agri361_flow="))id=part.trim().split("=",2)[1];
        Flow f;
        synchronized(sessions){
            f=flows.get(id);
            require(f!=null&&f.until>now()&&f.state.equals(params.get("state"))&&issuer.equals(params.get("iss"))&&params.containsKey("code"));
            flows.remove(id);
        }
        var result=tokens(Map.of("grant_type","authorization_code","code",params.get("code"),"code_verifier",f.verifier,"redirect_uri",cb,"client_id",client));
        var identity=ids.process((String)result.get("id_token"),null);
        require(f.nonce.equals(identity.getClaim("nonce"))&&client.equals(identity.getClaim("azp")));
        var sub=UUID.fromString(identity.getSubject()).toString();
        synchronized(sessions){
            String user=null;
            try(var list=Files.newDirectoryStream(dir,"*.acct")){
                for(Path file:list){
                    var rec=Files.readAllLines(file);
                    if(rec.get(0).equals("kc361")&&sub.equals(rec.get(1))){
                        require(user==null);user=file.getFileName().toString().replaceFirst("[.]acct$","");
                    }
                }
            }
            require(user!=null&&user.matches("[a-z][a-z0-9_]{3,29}"));
            String selected=user;
            sessions.values().removeIf(t->t.user.equals(selected)||t.until<=now());
            String sid=token();
            sessions.put(sid,new Session(selected,token(),now()+900,Objects.requireNonNull((String)result.get("refresh_token"))));
            set(x,cookie,sid,900);set(x,"__Host-agri361_flow","",0);
        }
        redirect(x,"/join/");
    }

    static final SecureRandom rng=new SecureRandom();
    static final Path dir=Path.of("members");
    static final String origin="https://app.agriconnectai.com";
    static final String cookie="__Host-agri361";
    static final List<String> roles=List.of("Farmer","Consumer","Business");
    static final List<String> topics=List.of("Vegetables","Fruit","Grains","Millets","Pulses","Other");
    static final List<String> languages=List.of("English","Telugu","Hindi","Tamil");
    static final Map<String,Session> sessions=new HashMap<>();
    static final Map<String,Integer> attempts=new HashMap<>();
    static long window;
    record Session(String user,String csrf,long until,String refresh){}
    static void logoutKC(Session s)throws Exception{
        var r=http.send(req(realm+oidc+"logout").header("Content-Type","application/x-www-form-urlencoded")
            .POST(HttpRequest.BodyPublishers.ofString(form(Map.of("client_id",client,"refresh_token",s.refresh)))).build(),HttpResponse.BodyHandlers.discarding());
        if(r.statusCode()!=204)throw new java.io.IOException();
    }
    static String token(){
        byte[] b=new byte[32]; rng.nextBytes(b);return HexFormat.of().formatHex(b);
    }
    static byte[] derive(String password,String salt)throws Exception{
        var spec=new PBEKeySpec(password.toCharArray(),HexFormat.of().parseHex(salt),600000,256);
        try{return SecretKeyFactory.getInstance("PBKDF2WithHmacSHA256").generateSecret(spec).getEncoded();}
        finally{spec.clearPassword();}
    }
    static void send(HttpExchange x,int code,String body)throws Exception{
        var h=x.getResponseHeaders();
        h.set("Content-Type","text/plain; charset=utf-8");
        h.set("Cache-Control","no-store");h.set("X-Content-Type-Options","nosniff");
        h.set("Referrer-Policy","no-referrer");h.set("X-Frame-Options","DENY");
        h.set("Content-Security-Policy","default-src 'none'; style-src 'self'; script-src 'self'; connect-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'none'");
        if(code==200 && body.startsWith("<!doctype"))h.set("Content-Type","text/html; charset=utf-8");
        if(code==200 && body.startsWith("/*js*/"))h.set("Content-Type","text/javascript; charset=utf-8");
        if(code==200 && body.startsWith("/*css*/"))h.set("Content-Type","text/css; charset=utf-8");
        byte[] bytes=body.getBytes(UTF_8);x.sendResponseHeaders(code,bytes.length);x.getResponseBody().write(bytes);
    }
    static void save(Path file,List<String> fields)throws Exception{
        Path tmp=Files.createTempFile(dir,".new","tmp");
        try{
            try(var c=FileChannel.open(tmp,StandardOpenOption.WRITE)){
                var b=ByteBuffer.wrap(String.join("\n",fields).getBytes(UTF_8));
                while(b.hasRemaining())c.write(b);c.force(true);
            }
            Files.move(tmp,file,StandardCopyOption.ATOMIC_MOVE,StandardCopyOption.REPLACE_EXISTING);
        }finally{Files.deleteIfExists(tmp);}
    }
    static long now(){return System.currentTimeMillis()/1000;}
    static boolean limited(String key,int limit){return attempts.merge(key,1,Integer::sum)>limit;}
    static void handle(HttpExchange x)throws Exception{
        String p=x.getRequestURI().getRawPath(),m=x.getRequestMethod();
        var h=x.getRequestHeaders();
        if(m.equals("GET")&&p.equals("/join/callback")){
            try{callback(x);}catch(Exception e){redirect(x,"/join/?failed=1");}
            return;
        }
        if(m.equals("GET") && Set.of("/join/","/join/ui.js","/join/ui.css").contains(p)){
            send(x,200,Files.readString(Path.of(System.getProperty("join.web","web"),p.equals("/join/")?"index.html":p.substring(6))));return;
        }
        if(!p.equals("/join/api")||!m.equals("POST")){send(x,404,"Unavailable");return;}
        if(!origin.equals(h.getFirst("Origin"))||!"1".equals(h.getFirst("X-Join"))||
           !"application/x-www-form-urlencoded".equals(h.getFirst("Content-Type"))){
            send(x,403,"Open the registration page again.");return;
        }
        var bytes=x.getRequestBody().readNBytes(2049);
        if(bytes.length>2048){send(x,413,"Request too large");return;}
        Map<String,String> f=new HashMap<>();
        for(String kv:new String(bytes,UTF_8).split("&",-1)){
            String[] a=kv.split("=",2);
            if(a.length!=2||f.put(a[0],URLDecoder.decode(a[1],UTF_8))!=null)throw new IllegalArgumentException();
        }
        String action=f.getOrDefault("action","");
        String sid="";
        for(String part:h.getOrDefault("Cookie",List.of()))
            for(String v:part.split(";"))if(v.trim().startsWith(cookie+"="))sid=v.trim().substring(cookie.length()+1);
        synchronized(sessions){
            sessions.values().removeIf(s->s.until<=now());
            Session s=sessions.get(sid);
            if(action.equals("begin")){
                flows.values().removeIf(v->v.until<=now());
                if(flows.size()>=128){send(x,429,"Too many sign-ins. Please retry shortly.");return;}
                var flow=new Flow(token(),token(),token(),now()+300);
                String id=token();flows.put(id,flow);set(x,"__Host-agri361_flow",id,300);
                String challenge=Base64.getUrlEncoder().withoutPadding().encodeToString(MessageDigest.getInstance("SHA-256").digest(flow.verifier.getBytes(UTF_8)));
                send(x,200,issuer+oidc+"auth?"+form(Map.of("response_type","code","scope","openid","client_id",client,"redirect_uri",cb,"nonce",flow.nonce,"state",flow.state,"code_challenge_method","S256","code_challenge",challenge,"prompt","login")));return;
            }
            String flags="; Path=/; HttpOnly; Secure; SameSite=Strict";
            if(Set.of("register","login").contains(action)){
                boolean create=action.equals("register");
                if(!f.keySet().equals(Set.of("action","user","pass","consent"))||
                  (!"yes".equals(f.get("consent"))))throw new IllegalArgumentException();
                String user=f.get("user").toLowerCase(Locale.ROOT),pass=f.get("pass");
                if(!user.matches("[a-z][a-z0-9_]{3,29}")||pass.length()<15||pass.length()>128||pass.isBlank()){
                    send(x,400,"Check username and passphrase requirements.");return;
                }
                if(now()/300!=window){attempts.clear();window=now()/300;}
                String ip=Objects.toString(h.getFirst("X-Join-IP"),"local");
                if(limited("all",100)||limited("ip:"+ip,20)||limited("u:"+user,10)||(create&&limited("signup:"+ip,5))){
                    send(x,429,"Please wait five minutes before trying again.");return;
                }
                Path file=dir.resolve(user+".acct");
                boolean exists=Files.exists(file);
                List<String> rec=exists?Files.readAllLines(file):List.of(token(),token());
                if(create&&exists){send(x,409,"Choose another username or use Keycloak.");return;}
                if(!create && (!exists || rec.get(0).equals("kc361") ||
                  !MessageDigest.isEqual(derive(pass,rec.get(0)),HexFormat.of().parseHex(rec.get(1))))){
                    send(x,401,"Check your original details or sign in with Keycloak.");return;
                }
                if(create)try(var files=Files.list(dir)){
                    if(files.filter(t->t.toString().endsWith(".acct")).count()>=100){send(x,503,"Pilot registration is full.");return;}
                }
                var fields=new ArrayList<>(List.of("kc361","pending",create?"pilot361-"+now():rec.get(2)));
                if(!create)fields.addAll(rec.subList(3,rec.size()));
                String sub=enroll(user,pass);
                fields.set(1,sub);
                try{save(file,fields);}catch(Exception failure){remove(sub);throw failure;}
                sessions.values().removeIf(t->t.user.equals(user));
                send(x,200,"enrolled");return;
            }else{
                if(s==null){send(x,401,"Sign in again to continue.");return;}
                if(!action.equals("me")&&!s.csrf.equals(f.get("csrf"))){send(x,403,"Refresh and retry.");return;}
                if(action.equals("logout")||action.equals("delete")){
                    if(action.equals("delete")){
                        if(!"DELETE".equals(f.get("confirm")))throw new IllegalArgumentException();
                        Path account=dir.resolve(s.user+".acct");
                        var record=Files.readAllLines(account);
                        if(!record.get(0).equals("kc361"))throw new IllegalArgumentException();
                        remove(record.get(1));Files.delete(account);
                    }
                    sessions.remove(sid);
                    x.getResponseHeaders().set("Set-Cookie",cookie+"=; Max-Age=0"+flags);
                    if(action.equals("logout")){
                        try{logoutKC(s);}catch(Exception e){send(x,200,"local-only");return;}
                    }
                    send(x,200,"signed-out");return;
                }
                if(action.equals("save")){
                    if(!f.keySet().equals(Set.of("action","csrf","interest","topic","language"))||
                       !roles.contains(f.get("interest"))||!topics.contains(f.get("topic"))||!languages.contains(f.get("language")))throw new IllegalArgumentException();
                    Path file=dir.resolve(s.user+".acct");
                    var fields=new ArrayList<>(Files.readAllLines(file).subList(0,3));
                    fields.addAll(List.of(f.get("interest"),f.get("topic"),f.get("language")));save(file,fields);
                }else if(!action.equals("me")||f.size()!=1)throw new IllegalArgumentException();
            }
            var data=Files.readAllLines(dir.resolve(s.user+".acct"));
            send(x,200,s.user+"\n"+s.csrf+"\n"+String.join("\n",data.subList(3,data.size())));
        }
    }
    public static void main(String[] args)throws Exception{
        Files.createDirectories(dir);init();
        var server=HttpServer.create(new InetSocketAddress("127.0.0.1",18360),24);
        server.createContext("/",x->{
            try{handle(x);}
            catch(Exception e){try{send(x,e instanceof IllegalArgumentException?400:500,"Unable to complete request.");}catch(Exception ignored){}}
            finally{x.close();}
        });
        server.setExecutor(new ThreadPoolExecutor(4,4,0,TimeUnit.SECONDS,new ArrayBlockingQueue<>(24),new ThreadPoolExecutor.AbortPolicy()));
        server.start();
    }
}
