import com.nimbusds.jose.*;
import com.nimbusds.jose.jwk.source.*;
import com.nimbusds.jose.proc.*;
import com.nimbusds.jwt.*;
import com.nimbusds.jwt.proc.*;
import com.nimbusds.jose.util.JSONObjectUtils;
import com.sun.net.httpserver.*;
import java.util.*;
import java.util.concurrent.*;
import java.net.*;
import java.net.http.*;
import java.nio.file.*;
import java.time.Duration;
import java.io.*;
import java.nio.charset.StandardCharsets;

public class ReadApi {
    static final String ISS="http://127.0.0.1:18180/realms/agri-v13";
    static final Map<String,String> roles=Map.of("/v13/inventory","Farmer","/v13/purchases","Consumer","/v13/procurement","Business");
    final Properties keys=new Properties();
    final DefaultJWTProcessor<SecurityContext> jwt=new DefaultJWTProcessor<>();
    final HttpClient http=HttpClient.newBuilder().proxy(HttpClient.Builder.NO_PROXY).connectTimeout(Duration.ofSeconds(2)).build();
    ReadApi()throws Exception{
        try(var stream=Files.newInputStream(Path.of(".local/kube-v111/secrets.env"))){keys.load(stream);}
        for(String role:roles.values())Objects.requireNonNull(keys.getProperty("V11_"+role.toUpperCase(Locale.ROOT)+"_KEY"));
        var source=JWKSourceBuilder.<SecurityContext>create(URI.create(ISS+"/protocol/openid-connect/certs").toURL()).build();
        jwt.setJWSKeySelector(new JWSVerificationKeySelector<>(JWSAlgorithm.RS256,source));
        var policy=new DefaultJWTClaimsVerifier<SecurityContext>("agri-read",new JWTClaimsSet.Builder().issuer(ISS).build(),Set.of("sub","exp","iat","azp"));
        policy.setMaxClockSkew(5);
        jwt.setJWTClaimsSetVerifier(policy);
    }
    static void reply(HttpExchange x,int code,String text)throws IOException{
        var b=text.getBytes(StandardCharsets.UTF_8);
        x.getResponseHeaders().set("Content-Type","application/json");
        x.getResponseHeaders().set("Cache-Control","no-store");
        if(code==401)x.getResponseHeaders().set("WWW-Authenticate","Bearer");
        x.sendResponseHeaders(code,b.length);
        x.getResponseBody().write(b);
    }
    void handle(HttpExchange x)throws IOException{
        try(x){
            if(!x.getRequestMethod().equals("GET")){reply(x,405,"{}");return;}
            String path=x.getRequestURI().getRawPath();
            String role=roles.get(path);
            if(role==null){reply(x,404,"{}");return;}
            String auth=x.getRequestHeaders().getFirst("Authorization");
            JWTClaimsSet claims;
            try{
                if(auth==null||!auth.startsWith("Bearer ")||auth.length()>16384)throw new IllegalArgumentException();
                claims=jwt.process(auth.substring(7),null);
            }catch(Exception e){reply(x,401,"{}");return;}
            String required="agri-"+role.toLowerCase(Locale.ROOT);
            if(!required.equals(claims.getClaim("azp"))||!(claims.getClaim("agri_roles") instanceof List<?> granted)||!granted.contains(required)){
                reply(x,403,"{}");return;
            }
            try{reply(x,200,summary(role));}
            catch(Exception e){if(e instanceof InterruptedException)Thread.currentThread().interrupt();reply(x,502,"{}");}
        }
    }
    String summary(String role)throws Exception{
                var req=HttpRequest.newBuilder(URI.create("http://" + System.getenv("AGRI_GATEWAY") + "/api/market")).timeout(Duration.ofSeconds(8))
                    .header("Authorization","Bearer "+keys.getProperty("V11_"+role.toUpperCase(Locale.ROOT)+"_KEY")).GET().build();
                var resp=http.send(req,HttpResponse.BodyHandlers.ofString());
                if(resp.statusCode()!=200)throw new IOException();
                var json=JSONObjectUtils.parse(resp.body());
                if(!role.equals(json.get("role")))throw new IOException();
                String field=switch(role){case "Farmer"->"lots";case "Consumer"->"orders";default->"needs";};
                var rows=(List<?>)json.get(field);
                long count=role.equals("Business")?rows.stream().filter(o->Boolean.TRUE.equals(((Map<?,?>)o).get("mine"))).count():rows.size();
                return JSONObjectUtils.toJSONString(Map.of("role",role,"resource",field,"count",count));
    }
    public static void main(String[] args)throws Exception{
        var app=new ReadApi();
        var server=HttpServer.create(new InetSocketAddress("127.0.0.1",18130),16);
        server.createContext("/",app::handle);
        server.createContext("/auth/",new Portal(app,Path.of(args[0])));
        server.setExecutor(Executors.newFixedThreadPool(4));
        server.start();
        System.out.println("V13 read API ready on 127.0.0.1:18130");
    }
}
