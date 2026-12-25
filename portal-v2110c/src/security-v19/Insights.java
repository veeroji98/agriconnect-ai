import com.sun.net.httpserver.HttpExchange;
import java.net.URI;
import java.net.http.*;
import java.nio.file.*;
import java.time.Duration;
import static java.nio.charset.StandardCharsets.UTF_8;

final class Insights {
    private final Portal portal;
    private final Research research=new Research();
    private final String template;
    Insights(Portal p)throws java.io.IOException{
        portal=p;
        template=Files.readString(Path.of("security-v19/insights.html"));
    }
    void serve(HttpExchange x)throws Exception{
        var session=portal.sessions.get(Portal.cookie(x,"agri_sid"));
        if(session==null||session.expires()<=Portal.now()){ReadApi.reply(x,401,"{}");return;}
        if(!portal.market.authorized(session)){ReadApi.reply(x,403,"{}");return;}
        var headers=x.getResponseHeaders();
        String path=x.getRequestURI().getRawPath();
        if(path.equals("/auth/research")){
            var h=x.getRequestHeaders();
            if(!Portal.BASE.equals(h.getFirst("Origin"))||!session.csrf().equals(h.getFirst("X-Agri-CSRF"))){
                ReadApi.reply(x,403,"{}");return;
            }
            boolean generate="1".equals(h.getFirst("X-Agri-Generate"));
            byte[] input=x.getRequestBody().readNBytes(2049);
            if(input.length>2048){ReadApi.reply(x,413,"{}");return;}
            String type=h.getFirst("Content-Type");
            if(type==null||!type.split(";",2)[0].trim().equalsIgnoreCase("text/plain")){
                ReadApi.reply(x,415,"{}");return;
            }
            var response=research.run(new String(input,UTF_8),generate,"1".equals(h.getFirst("X-Agri-Hybrid")),session.subject());
            if(response.status()==429)x.getResponseHeaders().set("Retry-After","60");
            if(session.expires()<=Portal.now()||!portal.sessions.containsValue(session)){ReadApi.reply(x,401,"{}");return;}
            ReadApi.reply(x,response.status(),response.body());return;
        }
        if(path.equals("/auth/intelligence")){
            String nonce=Portal.random();
            headers.set("Content-Security-Policy","default-src 'none'; connect-src 'self' https://api.open-meteo.com https://archive-api.open-meteo.com; style-src 'unsafe-inline'; script-src 'nonce-"+nonce+"'; frame-ancestors 'none'; base-uri 'none'; form-action 'none'");
            byte[] html=template.replace("@AI_ON@",Boolean.toString(research.enabled())).replace("@NONCE@",nonce).replace("@CSRF@",session.csrf()).getBytes(UTF_8);
            headers.set("Content-Type","text/html; charset=utf-8");
            x.sendResponseHeaders(200,html.length);x.getResponseBody().write(html);return;
        }
        if(path.equals("/auth/history")){
            var data=Demand.report(portal.market.snapshot(session),java.time.Instant.now());
            if(session.expires()<=Portal.now()||!portal.sessions.containsValue(session)){ReadApi.reply(x,401,"{}");return;}
            ReadApi.reply(x,200,com.nimbusds.jose.util.JSONObjectUtils.toJSONString(data));return;
        }
        String route=switch(path){
            case "/auth/outlook"->"forecast";
            case "/auth/quotes"->"mandi";
            case "/auth/allocate"->"plan";
            default->throw new IllegalArgumentException();
        };
        var request=HttpRequest.newBuilder(URI.create("http://" + System.getenv("AGRI_GATEWAY") + "/api/"+route))
          .timeout(Duration.ofSeconds(14)).header("Authorization","Bearer "+portal.membership.key(session));
        if(route.equals("plan")){
            var h=x.getRequestHeaders();
            if(!Portal.BASE.equals(h.getFirst("Origin"))||!session.csrf().equals(h.getFirst("X-Agri-CSRF"))){
                ReadApi.reply(x,403,"{}");return;
            }
            byte[] data=x.getRequestBody().readNBytes(8193);
            if(data.length>8192){ReadApi.reply(x,413,"{}");return;}
            request.header("Content-Type","application/json").POST(HttpRequest.BodyPublishers.ofByteArray(data));
        }
        var reply=portal.api.http.send(request.build(),HttpResponse.BodyHandlers.ofString(UTF_8));
        if(session.expires()<=Portal.now()||!portal.sessions.containsValue(session)){ReadApi.reply(x,401,"{}");return;}
        ReadApi.reply(x,reply.statusCode(),reply.statusCode()==200?reply.body():"{}");
    }
}
