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
            for(String line:x.getRequestHeaders().getOrDefault("Cookie",List.of()))
                for(String part:line.split(";"))if(part.trim().startsWith(cookie+"="))sessions.remove(part.trim().split("=",2)[1]);
            sessions.values().removeIf(t->t.user.equals(selected)||t.until<=now());
            String sid=token();
            sessions.put(sid,new Session(selected,sub,token(),now()+900,Objects.requireNonNull((String)result.get("refresh_token"))));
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
    record Session(String user,String subject,String csrf,long until,String refresh){}
    // Read the binding again under the same lock as every update.
    static List<String> bound(Session s)throws Exception{
        var rows=Files.readAllLines(dir.resolve(s.user+".acct"));
        require((rows.size()==3||rows.size()==6)&&"kc361".equals(rows.get(0))&&s.subject.equals(rows.get(1)));
        return rows;
    }
    static Path boardFile(Session s,String role){
        require(roles.contains(role));
        return dir.resolve(UUID.fromString(s.subject)+"-"+role+".plan");
    }
    static String title(String value){
        String v=value.strip();
        require(v.matches("[\\p{L}\\p{M}\\p{N} .,'()&/+-]{1,48}"));
        return v;
    }
    static String decimal(String v,int scale){
        require(v.matches("[0-9]{1,6}([.][0-9]{1,"+scale+"})?"));
        var n=new java.math.BigDecimal(v);
        require(n.signum()>0);
        return n.stripTrailingZeros().toPlainString();
    }
    static void dashboard(HttpExchange x,Session s,List<String> profile,Map<String,String> f)throws Exception{
        require(profile.size()==6);
        String role=profile.get(3),act=f.get("action");
        Path path=boardFile(s,role);
        List<String> rows=Files.exists(path)?Files.readAllLines(path):new ArrayList<>(List.of("0"));
        if(!act.equals("board")){
            String id=f.get("id");
            require(id!=null&&(id.isEmpty()||UUID.fromString(id).toString().equals(id)));
            if(!role.equals(f.get("view"))||!rows.get(0).equals(f.get("version"))){
                send(x,409,"Your dashboard changed. Refresh before saving.");return;
            }
            int pos=-1;
            for(int i=1;i<rows.size();i++)if(rows.get(i).startsWith(id+"\t"))pos=i;
            if(!id.isEmpty()&&pos<0){send(x,404,"Item unavailable.");return;}
            if(act.equals("put")){
                require(f.keySet().equals(Set.of("action","csrf","view","version","id","item","detail","kg","rate","date")));
                if(pos<0 && rows.size()>60){send(x,409,"Remove an item before adding another. Limit 60 per dashboard.");return;}
                String day=f.get("date");
                require(day.matches("20[0-9]{2}-[0-9]{2}-[0-9]{2}"));
                try{java.time.LocalDate.parse(day);}catch(java.time.DateTimeException e){throw new IllegalArgumentException();}
                String line=String.join("\t",pos<0?UUID.randomUUID().toString():id,pos<0?"0":rows.get(pos).split("\t")[1],
                    title(f.get("item")),f.get("detail").isBlank()?"":title(f.get("detail")),decimal(f.get("kg"),3),decimal(f.get("rate"),2),day);
                if(pos<0)rows.add(line);else rows.set(pos,line);
            }else{
                require(pos>0&&f.keySet().equals(Set.of("action","csrf","view","version","id")));
                if(act.equals("erase"))rows.remove(pos);
                else{
                    require(act.equals("step"));
                    var row=rows.get(pos).split("\t");
                    row[1]=Integer.toString((Integer.parseInt(row[1])+1)%(role.equals("Consumer")?2:3));
                    rows.set(pos,String.join("\t",row));
                }
            }
            rows.set(0,token());
            save(path,rows);
        }else require(f.keySet().equals(Set.of("action","csrf")));
        send(x,200,role+"\n"+String.join("\n",rows));
    }
    // All market operations run under the same member lock as profile and planner writes.
    static class Market {
        final Path file=dir.resolve("market363.tsv");
        final Map<String,String[]> lots=new LinkedHashMap<>(), orders=new LinkedHashMap<>();
        final Map<String,Long> stock=new HashMap<>();
        // Simulated events only. No payment credentials or external provider.
        final Path ledger=dir.resolve("simulation365.tsv");
        final Map<String,String[]> events=new LinkedHashMap<>();
        final Map<String,String> states=new HashMap<>();
        String state(String order){return states.getOrDefault(order,"Unpaid");}
        long amount(String[] order){return cents(order[4],lots.get(order[1])[5]);}
        void event(String[] e){
            require(e.length==5&&orders.containsKey(e[1])&&!events.containsKey(e[0]));
            require(UUID.fromString(e[0]).toString().equals(e[0]));
            java.time.Instant.parse(e[3]);
            require(Long.parseLong(e[4])==amount(orders.get(e[1]))&&Long.parseLong(e[4])>0);
            String prior=state(e[1]);
            require(switch(e[2]){
                case "Declined" -> prior.equals("Unpaid");
                case "Paid" -> prior.equals("Unpaid")||prior.equals("Declined");
                case "Refunded" -> prior.equals("Paid");
                default -> false;
            });
            events.put(e[0],e);states.put(e[1],e[2]);
        }
        void record(String[] o,String outcome){
            event(new String[]{id(),o[0],outcome,java.time.Instant.now().toString(),Long.toString(amount(o))});
        }
        void persistEvents()throws Exception{
            var list=new ArrayList<String>();
            for(var e:events.values())list.add(String.join("\t",e));
            save(ledger,list);
        }
        // Recover if the service stopped after the marketplace commit, before the refund was recorded.
        void reconcile()throws Exception{
            boolean dirty=false;
            for(var o:orders.values())if(o[5].equals("Cancelled")&&state(o[0]).equals("Paid")){
                record(o,"Refunded");dirty=true;
            }
            if(dirty)persistEvents();
        }
        void simulation(HttpExchange x,String sub,String role,String act,String key,String rev)throws Exception{
            String[] e=act.equals("receipt")?events.get(key):null;
            var o=orders.get(act.equals("receipt")?(e==null?"":e[1]):key);
            if(o==null||!(o[2].equals(sub)||lots.get(o[1])[1].equals(sub))){send(x,404,"Record unavailable.");return;}
            var l=lots.get(o[1]);
            boolean seller=l[1].equals(sub);
            if(e!=null){
                if(e[2].equals("Declined")){send(x,409,"No receipt for a decline.");return;}
                send(x,200,String.join("\n","AgriConnect AI  |  SIMULATION ONLY",
                    e[2].equals("Paid")?"Simulated payment receipt":"Simulated refund receipt",
                    "No money moved. Not a tax invoice or proof of payment.","",
                    "Transaction  "+e[0],"Order  "+o[0],"Lot  "+l[0],"Time (UTC)  "+e[3],
                    "Produce  "+l[3],"Quantity  "+o[4]+" kg","Rate  INR "+l[5]+" per kg",
                    "Amount  INR "+java.math.BigDecimal.valueOf(Long.parseLong(e[4]),2).toPlainString(),
                    "Simulated result  "+e[2],"Current simulated status  "+state(o[0]),""));return;
            }
            if(!rev.equals(o[5]+"-"+state(key))||amount(o)<1){send(x,409,"Order changed or amount unavailable. Refresh the market.");return;}
            if(act.equals("refund")){
                if(!seller||!o[5].equals("Received")||!state(key).equals("Paid")){
                    send(x,409,"Refund unavailable.");return;
                }
                record(o,"Refunded");
            }else{
                if(seller||!o[5].equals("Accepted")||!(state(key).equals("Unpaid")||
                    (state(key).equals("Declined")&&act.equals("pay")))){
                    send(x,409,"Simulation unavailable. Refresh the market.");return;
                }
                record(o,act.equals("pay")?"Paid":"Declined");
            }
            persistEvents();syncLog();send(x,200,snapshot(sub,role));
        }
        // Member activity is keyed by immutable order IDs, never by a client-selected account.
        static final Set<String> extendedOps=Set.of("dispatch","route","rate","dispute","resolve","readAll","profile","suspend","resume","gateway","recheck");
        final Path tracking=dir.resolve("activity380.tsv");
        final Map<String,List<String[]>> log=new LinkedHashMap<>();
        final List<String[]> stream=new ArrayList<>();
        void remember(String[] row){
            require(row.length==5&&orders.containsKey(row[0]));
            stream.add(row);log.computeIfAbsent(row[0],k->new ArrayList<>()).add(row);
        }
        String value(String key,String type){
            for(var row:log.getOrDefault(key,List.of()))if(row[1].equals(type))return row[2];
            return "";
        }
        boolean has(String key,String type){return !value(key,type).isEmpty();}
        void add(String key,String type,String detail){
            require(!has(key,type));remember(new String[]{key,type,detail,java.time.Instant.now().toString(),id()});
        }
        void writeLog()throws Exception{
            var rows=new ArrayList<String>();for(var r:stream)rows.add(String.join("\t",r));save(tracking,rows);
        }
        void syncLog()throws Exception{
            int n=stream.size();
            for(var o:orders.values())if(!has(o[0],o[5]))add(o[0],o[5],log.containsKey(o[0])?"Order update":"First observed");
            for(var e:events.values())if(!has(e[1],e[2]))add(e[1],e[2],"Simulation");
            if(n!=stream.size())writeLog();
        }
        boolean party(String[] o,String sub){return o!=null&&(o[2].equals(sub)||lots.get(o[1])[1].equals(sub));}
        boolean external(String key){return has(key,"GatewayStarted")&&!has(key,"Expired");}
        static String clean(String input,int max){
            require(input!=null&&input.length()<=max&&input.matches("[\\p{L}\\p{M}\\p{N} .,/#()'+&:!?_-]*"));return input.strip();
        }
        static Path accountPath(String sub,String suffix){return dir.resolve(UUID.fromString(sub)+suffix);}
        static boolean admin(String sub){return sub.equals(System.getenv("AGRI380_ADMIN"));}
        static boolean blocked(String sub){return !sub.equals("-")&&Files.exists(accountPath(sub,".blocked"));}
        static List<String> details(String sub)throws Exception{
            var p=accountPath(sub,".profile");return Files.exists(p)?Arrays.asList(Files.readString(p).split("\\t",-1)):List.of("","","");
        }
        void extras(StringJoiner out,String sub,String role)throws Exception{
            var p=details(sub);
            var read=accountPath(sub,".seen");
            out.add(String.join("\t","member",sub,p.get(0),p.get(1),p.get(2),Files.exists(read)?Files.readString(read):"",admin(sub)?"admin":"member",gatewayMode()));
            if(admin(sub)){
                try(var list=Files.newDirectoryStream(dir,"*.acct")){
                    for(var f:list){
                        var a=Files.readAllLines(f);if(!a.get(0).equals("kc361"))continue;
                        out.add(String.join("\t","user",a.get(1),f.getFileName().toString().replace(".acct",""),blocked(a.get(1))?"Suspended":"Active"));
                    }
                }
            }
            Map<String,int[]> reputation=new HashMap<>();
            for(var r:stream){
                var o=orders.get(r[0]);var l=lots.get(o[1]);
                if(r[1].equals("Review")){
                    var rep=reputation.computeIfAbsent(l[1],v->new int[2]);rep[0]+=Integer.parseInt(r[2].substring(0,1));rep[1]++;
                    out.add(String.join("\t","review",l[0],l[3],r[2]));
                }
                if(party(o,sub)){
                    if(!r[1].equals("Link"))out.add(String.join("\t","activity",r[0],r[1],r[2],r[3],r[4],l[3]));
                    else if(o[2].equals(sub)&&!has(o[0],"Collected")&&!has(o[0],"Expired"))out.add("link\t"+r[0]+"\t"+r[2].split(" ")[1]);
                }
                if(admin(sub)&&r[1].equals("Dispute"))out.add(String.join("\t","case",o[0],l[3],o[5],r[2],value(o[0],"Resolved")));
            }
            for(var l:lots.values())if(!l[1].equals("-")&&reputation.containsKey(l[1])&&(l[1].equals(sub)||l[7].equals("Open"))){
                int[] a=reputation.get(l[1]);out.add("score\t"+l[0]+"\t"+a[0]+"\t"+a[1]);
            }
        }
        void extended(HttpExchange x,Session s,Map<String,String> f,String role)throws Exception{
            String sub=s.subject,key=f.get("id"),a=f.get("action"),note=f.get("rev");
            var o=orders.get(key);
            if(a.equals("profile")){
                var rows=note.split("\\n",-1);require(rows.length==3);
                save(accountPath(sub,".profile"),List.of(String.join("\t",clean(rows[0],48),clean(rows[1],160),clean(rows[2],160))));
            }else if(a.equals("readAll")){
                long n=stream.stream().filter(r->party(orders.get(r[0]),sub)&&!r[1].equals("Link")).count();
                save(accountPath(sub,".seen"),List.of(Long.toString(n)));
            }else if(a.equals("suspend")||a.equals("resume")){
                require(admin(sub)&&!key.equals(sub)&&UUID.fromString(key).toString().equals(key));
                boolean found=false;
                try(var files=Files.newDirectoryStream(dir,"*.acct")){
                    for(var p:files){var v=Files.readAllLines(p);if(v.get(0).equals("kc361")&&v.get(1).equals(key))found=true;}
                }
                require(found);
                var path=accountPath(key,".blocked");
                if(a.equals("suspend")){save(path,List.of(sub,java.time.Instant.now().toString()));sessions.values().removeIf(t->t.subject.equals(key));}
                else Files.deleteIfExists(path);
            }else{
                if(o==null||!(party(o,sub)||(a.equals("resolve")&&admin(sub)))){send(x,404,"Order unavailable.");return;}
                boolean buyer=o[2].equals(sub);
                String step=switch(a){
                    case "dispatch" -> "Dispatched";case "route" -> "Out for delivery";case "rate" -> "Review";
                    case "dispute" -> "Dispute";case "resolve" -> "Resolved"; default -> "";
                };
                if(a.equals("gateway")||a.equals("recheck")){
                    if(!buyer||!o[5].equals("Accepted")||!state(key).equals("Unpaid")||!gatewayMode().equals(note)||has(key,"Dispatched")){
                        send(x,409,"Gateway unavailable.");return;}
                    gateway(o,a,note);
                }else{
                    boolean ok=switch(a){
                        case "dispatch" -> !buyer&&o[5].equals("Accepted")&&(!external(key)||has(key,"Collected"));
                        case "route" -> !buyer&&o[5].equals("Accepted")&&has(key,"Dispatched");
                        case "rate" -> buyer&&o[5].equals("Received")&&note.matches("[1-5] .+");
                        case "dispute" -> !o[5].equals("Requested");
                        case "resolve" -> admin(sub)&&!party(o,sub)&&has(key,"Dispute");
                        default -> false;
                    };
                    if(!ok||has(key,step)){send(x,409,"Action unavailable. Refresh the market.");return;}
                    String v=clean(note,160);require(!v.isEmpty()&&(!a.equals("rate")||v.length()>2));
                    add(key,step,v);writeLog();
                }
            }
            send(x,200,snapshot(sub,role));
        }
        static String gatewayMode(){
            String mode=System.getenv("AGRI380_GATEWAY");
            return "test".equals(mode)||"live".equals(mode)?mode:"off";
        }
        static Map<String,Object> provider(String mode,String suffix,String payload)throws Exception{
            require(!mode.equals("off")&&mode.equals(gatewayMode()));
            String keys=Files.readString(Path.of(System.getenv("CREDENTIALS_DIRECTORY"),"razorpay")).strip();
            require(keys.matches("rzp_"+mode+"_[A-Za-z0-9]+:[^\\s:]+"));
            var request=HttpRequest.newBuilder(URI.create("https://api.razorpay.com/v1/payment_links"+suffix))
                .header("Authorization","Basic "+Base64.getEncoder().encodeToString(keys.getBytes(UTF_8)))
                .timeout(Duration.ofSeconds(6));
            if(payload!=null)request.header("Content-Type","application/json").POST(HttpRequest.BodyPublishers.ofString(payload));
            var result=http.send(request.build(),HttpResponse.BodyHandlers.ofString());
            require(result.statusCode()==200||result.statusCode()==201);
            return JSONObjectUtils.parse(result.body());
        }
        void gateway(String[] o,String act,String mode)throws Exception{
            String key=o[0];long paise=amount(o);
            require(mode.equals(gatewayMode())&&!mode.equals("off")&&paise>=100&&!has(key,"Collected")&&!has(key,"Expired"));
            String ref=key.replace("-","");
            boolean create=act.equals("gateway");
            boolean recover=!create&&!has(key,"Link");String link="";
            if(create){
                require(!has(key,"GatewayStarted"));
                add(key,"GatewayStarted",mode);writeLog();
            }else{
                require(mode.equals(value(key,"GatewayStarted")));
                if(!recover)link=value(key,"Link").split(" ")[0];
            }
            var response=provider(mode,create?"":recover?"/?reference_id="+ref:"/"+link,create?JSONObjectUtils.toJSONString(Map.of("amount",paise,"currency","INR","reference_id",ref,
                "accept_partial",false,"description","AgriConnect order "+ref)):null);
            if(recover){
                Object found=response.get("payment_links");
                require(found instanceof List<?> list && list.size()==1);
                Object row=((List<?>)found).get(0);
                require(row instanceof Map<?,?>);
                var copy=new HashMap<String,Object>();
                ((Map<?,?>)row).forEach((k,v)->copy.put((String)k,v));
                response=copy;
            }
            String pid=(String)response.get("id");
            require(pid.matches("plink_[A-Za-z0-9]+")&&ref.equals(response.get("reference_id"))&&"INR".equals(response.get("currency"))&&
                Long.toString(paise).equals(String.valueOf(response.get("amount"))));
            if(create||recover){
                String url=(String)response.get("short_url");
                require(url.matches("https://(rzp[.]io|rzp[.]me|razorpay[.]me)/[A-Za-z0-9_/-]+"));
                add(key,"Link",pid+" "+url);
            }
            if(!create){
                require(recover||link.equals(pid));
                if("paid".equals(response.get("status"))){
                    require(Long.toString(paise).equals(String.valueOf(response.get("amount_paid"))));
                    add(key,"Collected",mode+" "+pid);
                }else if(Set.of("cancelled","expired").contains(response.get("status"))&&"0".equals(String.valueOf(response.get("amount_paid"))))add(key,"Expired",mode);
            }
            writeLog();
        }
        Market()throws Exception{
            if(Files.exists(file))for(String line:Files.readAllLines(file)){
                var r=line.split("\t",-1);
                if(r.length==9){
                    lots.put(r[0],r);stock.put(r[0],grams(r[4]));
                }else{
                    require(r.length==6&&lots.containsKey(r[1]));
                    orders.put(r[0],r);
                    if(!r[5].equals("Cancelled"))stock.merge(r[1],-grams(r[4]),Long::sum);
                }
            }
            if(Files.exists(ledger))for(String row:Files.readAllLines(ledger))event(row.split("\t",-1));
            if(Files.exists(tracking))for(String row:Files.readAllLines(tracking))remember(row.split("\t",-1));
            reconcile();syncLog();
        }
        static long grams(String q){return new java.math.BigDecimal(decimal(q,3)).movePointRight(3).longValueExact();}
        static String kg(long g){return java.math.BigDecimal.valueOf(g,3).stripTrailingZeros().toPlainString();}
        static String id(){return UUID.randomUUID().toString();}
        void commit()throws Exception{
            var lines=new ArrayList<String>();
            for(var r:lots.values())lines.add(String.join("\t",r));
            for(var r:orders.values())lines.add(String.join("\t",r));
            save(file,lines);reconcile();syncLog();
        }
        static boolean pending(String[] o){return Set.of("Requested","Accepted").contains(o[5]);}
        void forget(String sub)throws Exception{
            for(var ord:orders.values())if(party(ord,sub)&&pending(ord)&&(external(ord[0])||has(ord[0],"Dispatched")))throw new IllegalArgumentException();
            for(String suffix:List.of(".recovery",".seen",".profile"))Files.deleteIfExists(accountPath(sub,suffix));
            boolean changed=false;
            for(var o:orders.values()){
                boolean buyer=o[2].equals(sub);
                if(buyer||lots.get(o[1])[1].equals(sub)){
                    if(pending(o)){o[5]="Cancelled";lots.get(o[1])[8]=id();}
                    if(buyer)o[2]="-";
                    changed=true;
                }
            }
            for(var l:lots.values())if(l[1].equals(sub)){
                l[1]="-";l[2]="-";l[7]="Closed";l[8]=id();changed=true;
            }
            if(changed)commit();
            for(String role:List.of("Consumer","Business"))Files.deleteIfExists(cartFile(sub,role));
        }
        static Path cartFile(String sub,String role){
            require(role.equals("Consumer")||role.equals("Business"));
            return dir.resolve(UUID.fromString(sub)+"-"+role+".cart");
        }
        static long cents(String qty,String rate){
            return new java.math.BigDecimal(qty).multiply(new java.math.BigDecimal(rate)).movePointRight(2)
                .setScale(0,java.math.RoundingMode.HALF_UP).longValueExact();
        }
        class Basket {
            final Path path;
            final String owner,role;
            final Map<String,String[]> lines=new LinkedHashMap<>();
            String version="0";
            Basket(String sub,String view)throws Exception{
                path=cartFile(sub,view);owner=sub;role=view;
                if(!Files.exists(path))return;
                List<String> rows=Files.readAllLines(path);
                version=rows.get(0);
                for(int i=1;i<rows.size();i++){
                    String[] v=rows.get(i).split("\t");
                    require(v.length==3&&lots.containsKey(v[0]));
                    // A committed order consumes the entire cart, even after an interrupted cleanup.
                    if(orders.containsKey(v[2])){lines.clear();version="0";return;}
                    lines.put(v[0],v);
                }
            }
            String issue(String key,String qty){
                var l=lots.get(key);
                if(l==null||!l[7].equals("Open")||l[1].equals(owner)||blocked(l[1]))return "Listing unavailable";
                if(grams(qty)>stock.get(key))return "Insufficient stock";
                if(cents(qty,l[5])<1)return "Below one paise";
                if(orders.values().stream().anyMatch(o->o[1].equals(key)&&o[2].equals(owner)&&pending(o)))return "Order already open";
                return "Ready";
            }
            void append(StringJoiner out){
                long total=0;
                for(var v:lines.values()){
                    var l=lots.get(v[0]);long amount=cents(v[1],l[5]);
                    total+=amount;
                    out.add(String.join("\t","cart",v[0],"private",l[3],v[1],l[5],l[6],issue(v[0],v[1]),kg(stock.get(v[0])),Long.toString(amount)));
                }
                if(!lines.isEmpty())out.add("summary\t"+version+"\t"+total);
            }
            void edit(HttpExchange x,String act,String key,String rev,String qty)throws Exception{
                if(!version.equals(rev)){send(x,409,"Cart changed. Refresh the market and review your order.");return;}
                if(act.equals("checkout")){
                    require(!lines.isEmpty()&&key.isEmpty());
                    if(orders.size()+lines.size()>3000){send(x,409,"Order limit reached.");return;}
                    for(var v:lines.values())if(!issue(v[0],v[1]).equals("Ready")){
                        send(x,409,"No orders placed. Refresh the market and check each item.");return;
                    }
                    for(var v:lines.values()){
                        orders.put(v[2],new String[]{v[2],v[0],owner,role,v[1],"Requested"});
                        stock.merge(v[0],-grams(v[1]),Long::sum);lots.get(v[0])[8]=id();
                    }
                    commit();
                    try{Files.deleteIfExists(path);}catch(java.io.IOException ignored){}
                }else{
                    if(act.equals("drop")){
                        if(lines.remove(key)==null){send(x,404,"Item unavailable.");return;}
                    }else{
                        require(act.equals("cartSet"));
                        if(!lines.containsKey(key)&&lines.size()>=20){send(x,409,"Your cart holds up to 20 items.");return;}
                        String value=kg(grams(qty)),err=issue(key,value);
                        if(!err.equals("Ready")){send(x,409,err+". Refresh the market.");return;}
                        lines.put(key,new String[]{key,value,id()});
                    }
                    if(lines.isEmpty())Files.deleteIfExists(path);
                    else{
                        var rows=new ArrayList<String>();rows.add(id());
                        for(var v:lines.values())rows.add(String.join("\t",v));
                        save(path,rows);
                    }
                }
                send(x,200,snapshot(owner,role));
            }
        }
        String snapshot(String sub,String role)throws Exception{
            var out=new StringJoiner("\n").add(role);
            for(var l:lots.values()){
                boolean mine=l[1].equals(sub);
                if(!mine&&(role.equals("Farmer")||!l[7].equals("Open")||stock.get(l[0])<=0))continue;
                out.add(String.join("\t","lot",l[0],mine?"mine":"offer",l[3],kg(stock.get(l[0])),l[5],l[6],l[7],l[8]));
            }
            for(var o:orders.values()){
                var l=lots.get(o[1]);
                boolean seller=l[1].equals(sub);
                if(seller||o[2].equals(sub))
                    out.add(String.join("\t","order",o[0],seller?"sale":"purchase",l[3],o[4],l[5],l[6],o[5],o[3],l[0],state(o[0])));
            }
            for(var e:events.values()){
                var o=orders.get(e[1]);var l=lots.get(o[1]);boolean sale=l[1].equals(sub);
                if(sale||o[2].equals(sub))out.add(String.join("\t","event",e[0],sale?"Sale":"Purchase",l[3],o[4],e[4],e[3],e[2],e[1]));
            }
            extras(out,sub,role);
            if(!role.equals("Farmer"))new Basket(sub,role).append(out);
            return out.toString();
        }
        void handleMarket(HttpExchange x,Session s,List<String> profile,Map<String,String> f)throws Exception{
            require(profile.size()==6);
            String sub=s.subject,role=profile.get(3),act=f.get("action"),key=f.get("id"),rev=f.get("rev");
            require(f.keySet().equals((act.equals("reserve")||act.equals("cartSet"))?Set.of("action","csrf","view","id","rev","kg"):Set.of("action","csrf","view","id","rev")));
            if(!role.equals(f.get("view"))){send(x,409,"Preferences changed. Reload the page.");return;}
            boolean farmer=role.equals("Farmer");
            if(extendedOps.contains(act)){extended(x,s,f,role);return;}
            if(Set.of("pay","decline","refund","cancel","receive").contains(act)&&party(orders.get(key),sub)){
                if(external(key)&&(!act.equals("receive")||!has(key,"Collected"))){send(x,409,"Gateway order locked.");return;}
                if(act.equals("cancel")&&has(key,"Dispatched")){send(x,409,"Already dispatched. Open a dispute.");return;}
                if(act.equals("receive")&&!has(key,"Dispatched")){send(x,409,"Wait for dispatch.");return;}
            }
            if(Set.of("pay","decline","refund","receipt").contains(act)){
                simulation(x,sub,role,act,key,rev);return;
            }
            if(Set.of("cartSet","drop","checkout").contains(act)){
                if(farmer){send(x,403,"Buyer profile required.");return;}
                new Basket(sub,role).edit(x,act,key,rev,f.get("kg"));return;
            }
            if(act.equals("publish")){
                require(UUID.fromString(key).toString().equals(key));
                if(!farmer){send(x,403,"Farmer profile required.");return;}
                var path=boardFile(s,role);
                var rows=Files.exists(path)?Files.readAllLines(path):List.of("0");
                var row=rows.stream().skip(1).filter(v->v.startsWith(key+"\t")).findFirst();
                if(!rows.get(0).equals(rev)||row.isEmpty()||lots.values().stream().anyMatch(l->l[2].equals(key))){
                    send(x,409,"Harvest changed or already published. Refresh your planner.");return;
                }
                var a=row.get().split("\t");
                if(lots.size()>=1000||lots.values().stream().filter(l->l[1].equals(sub)&&l[7].equals("Open")).count()>=30){
                    send(x,409,"Pilot listing limit reached.");return;
                }
                var n=id();
                lots.put(n,new String[]{n,sub,key,a[2],a[4],a[5],a[6],"Open",id()});
                stock.put(n,grams(a[4]));
            }else if(act.equals("close")||act.equals("reserve")){
                var l=lots.get(key);
                if(l==null||!l[7].equals("Open")||!l[8].equals(rev)){
                    send(x,409,"Listing changed. Refresh the market.");return;
                }
                if(act.equals("close")){
                    if(!sub.equals(l[1])){send(x,403,"Owner required.");return;}
                    l[7]="Closed";
                }else{
                    if(farmer||sub.equals(l[1])||blocked(l[1])){send(x,403,"Buyer required.");return;}
                    long want=grams(f.get("kg"));
                    if(want>stock.get(key)){send(x,409,"Insufficient stock. Refresh the market.");return;}
                    if(orders.size()>=3000||orders.values().stream().anyMatch(o->o[1].equals(key)&&o[2].equals(sub)&&pending(o))){
                        send(x,409,"Open request already exists or pilot limit reached.");return;
                    }
                    var n=id();
                    orders.put(n,new String[]{n,key,sub,role,kg(want),"Requested"});
                    stock.merge(key,-want,Long::sum);
                }
                l[8]=id();
            }else if(!act.equals("market")){
                var o=orders.get(key);
                if(o==null||!(o[2].equals(sub)||lots.get(o[1])[1].equals(sub))){send(x,404,"Order unavailable.");return;}
                var l=lots.get(o[1]);
                boolean seller=l[1].equals(sub);
                if(!o[5].equals(rev)||!pending(o)){send(x,409,"Request changed. Refresh the market.");return;}
                if(act.equals("cancel")){
                    o[5]="Cancelled";stock.merge(o[1],grams(o[4]),Long::sum);l[8]=id();
                }else if(act.equals("accept")&&seller&&rev.equals("Requested"))o[5]="Accepted";
                else if(act.equals("receive")&&!seller&&rev.equals("Accepted"))o[5]="Received";
                else{send(x,403,"Action unavailable.");return;}
            }
            if(!act.equals("market"))commit();
            send(x,200,snapshot(sub,role));
        }
    }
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
        h.set("Permissions-Policy",body.startsWith("<!doctype")?"camera=(), microphone=(self), geolocation=(), payment=()":"camera=(), microphone=(), geolocation=(), payment=()");
        h.set("Referrer-Policy","no-referrer");h.set("X-Frame-Options","DENY");
        h.set("Cross-Origin-Resource-Policy","same-origin");h.set("X-Robots-Tag","noindex, nofollow");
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
    static String digest(String code)throws Exception{
        return HexFormat.of().formatHex(MessageDigest.getInstance("SHA-256").digest(code.getBytes(UTF_8)));
    }
    static void recover(HttpExchange x,Map<String,String> f)throws Exception{
        String name=f.getOrDefault("username","").toLowerCase(Locale.ROOT),code=f.getOrDefault("code",""),pw=f.getOrDefault("password","");
        String ip=Objects.toString(x.getRequestHeaders().getFirst("X-Join-IP"),"local");
        if(now()/600!=recoveryWindow){resets.clear();recoveryWindow=now()/600;}
        if(resets.size()>500||resets.merge(ip,1,Integer::sum)>8){send(x,429,"Try later.");return;}
        require(name.matches("[a-z][a-z0-9_]{3,29}")&&pw.length()>=15&&pw.length()<=128&&!pw.isBlank()&&code.matches("[a-f0-9]{64}"));
        Path acct=dir.resolve(name+".acct");
        var lines=Files.exists(acct)?Files.readAllLines(acct):List.of("missing");
        if(!lines.get(0).equals("kc361")){send(x,400,"Recovery unavailable.");return;}
        String sub=lines.get(1);
        Path file=Market.accountPath(sub,".recovery");
        if(!Files.exists(file)||Market.blocked(sub)||!MessageDigest.isEqual(digest(code).getBytes(UTF_8),Files.readString(file).getBytes(UTF_8))){
            send(x,400,"Recovery unavailable.");return;
        }
        String bearer=service();
        Files.delete(file);
        sessions.values().removeIf(t->t.subject.equals(sub));
        var logout=http.send(req(users+"/"+sub+"/logout").header("Authorization",bearer).POST(HttpRequest.BodyPublishers.noBody()).build(),HttpResponse.BodyHandlers.discarding());
        require(logout.statusCode()==204);
        String body=JSONObjectUtils.toJSONString(Map.of("type","password","temporary",false,"value",pw));
        var change=http.send(req(users+"/"+sub+"/reset-password").header("Authorization",bearer).header("Content-Type","application/json")
            .PUT(HttpRequest.BodyPublishers.ofString(body)).build(),HttpResponse.BodyHandlers.discarding());
        if(change.statusCode()!=204){send(x,503,"Reset failed. Code consumed. Contact the operator.");return;}
        send(x,200,"recovered");
    }
    static final Map<String,Integer> resets=new HashMap<>();
    static long recoveryWindow;
    static final Map<String,String> assets420=new java.util.concurrent.ConcurrentHashMap<>();
    static void handle(HttpExchange x)throws Exception{
        String p=x.getRequestURI().getRawPath(),m=x.getRequestMethod();
        var h=x.getRequestHeaders();
        if(m.equals("GET")&&p.equals("/join/callback")){
            try{callback(x);}catch(Exception e){redirect(x,"/join/?failed=1");}
            return;
        }
        if(m.equals("GET") && Set.of("/join/","/join/ui.js","/join/ui.css").contains(p)){
            String asset=assets420.get(p);
            if(asset==null){asset=Files.readString(Path.of(System.getProperty("join.web","web"),p.equals("/join/")?"index.html":p.substring(6)));assets420.put(p,asset);}
            send(x,200,asset);return;
        }
        if(!p.equals("/join/api")||!m.equals("POST")){send(x,404,"Unavailable");return;}
        if((h.containsKey("Sec-Fetch-Site")&&!"same-origin".equals(h.getFirst("Sec-Fetch-Site")))||!origin.equals(h.getFirst("Origin"))||!"1".equals(h.getFirst("X-Join"))||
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
            if(action.equals("recover")){recover(x,f);return;}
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
                var profile=bound(s);
                if(!action.equals("logout")&&Market.blocked(s.subject)){sessions.remove(sid);send(x,401,"Account suspended.");return;}
                if(action.equals("insights408")||action.equals("stamp420")){
                    if(!f.keySet().equals(Set.of("action","csrf"))){send(x,400,"Unexpected fields");return;}
                    Path data=Path.of(System.getProperty("join.web","web"),"current.json");
                    if(!Files.exists(data,LinkOption.NOFOLLOW_LINKS))data=data.resolveSibling("reports.json");
                    if(!Files.isRegularFile(data,LinkOption.NOFOLLOW_LINKS)||Files.size(data)>6000000){send(x,503,"Reports unavailable");return;}
                    send(x,200,action.equals("stamp420")?Files.getLastModifiedTime(data).toMillis()+":"+Files.size(data):Files.readString(data));return;
                }
                if(action.equals("newCode")){
                    if(s.until-now()<600){send(x,409,"Sign in again before issuing a code.");return;}
                    String code=token();save(Market.accountPath(s.subject,".recovery"),List.of(digest(code)));send(x,200,code);return;
                }
                if(Market.extendedOps.contains(action)||Set.of("pay","decline","refund","receipt","cartSet","drop","checkout","market","publish","close","reserve","accept","receive","cancel").contains(action)){
                    new Market().handleMarket(x,s,profile,f);return;
                }
                if(Set.of("board","put","erase","step").contains(action)){
                    dashboard(x,s,profile,f);return;
                }
                if(action.equals("logout")||action.equals("delete")){
                    if(action.equals("delete")){
                        if(!"DELETE".equals(f.get("confirm")))throw new IllegalArgumentException();
                        Path account=dir.resolve(s.user+".acct");
                        var record=Files.readAllLines(account);
                        if(!record.get(0).equals("kc361"))throw new IllegalArgumentException();
                        new Market().forget(s.subject);remove(record.get(1));Files.delete(account);for(String role:roles)Files.deleteIfExists(boardFile(s,role));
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
            x.getResponseHeaders().set("X-Session-Seconds",Long.toString(Math.max(0,s.until-now())));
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
        server.setExecutor(new ThreadPoolExecutor(4,4,0,TimeUnit.SECONDS,new ArrayBlockingQueue<>(24),new ThreadPoolExecutor.CallerRunsPolicy()));
        server.start();
    }
}
