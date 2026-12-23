package com.agriconnect;

import java.net.*;
import java.net.http.*;
import java.time.Duration;
import java.util.*;
import org.springframework.stereotype.Service;
import tools.jackson.databind.ObjectMapper;

@Service
class CommandRouter {
    enum Target {
        INVENTORY(8092), ORDERS(8093);
        final int port;
        Target(int port){this.port=port;}
        static Target of(Command c){
            if(c==null || c.type()==null)throw new Conflict("Command required");
            return switch(c.type()){
                case "list","toggle","need" -> INVENTORY;
                case "buy","pay","ship","receive","rate","cancel" -> ORDERS;
                default -> throw new Conflict("Unknown command");
            };
        }
    }
    record Request(String actor,Command command) {}
    private final HttpClient http=HttpClient.newBuilder().connectTimeout(Duration.ofMillis(500)).build();
    private final ObjectMapper json;
    CommandRouter(ObjectMapper json){this.json=json;}

    String execute(Identity user, Command c){
        var target=Target.of(c);
        String id=UUID.randomUUID().toString();
        var req=HttpRequest.newBuilder(URI.create("http://"+target.name().toLowerCase(java.util.Locale.ROOT)+":"+target.port+"/command"))
            .header("traceparent",Chain.outgoing(target.name())).header("X-Service-Key",Objects.requireNonNull(System.getenv("V61_"+target)))
            .header("Content-Type","application/json").header("X-Command-Id",id)
            .timeout(Duration.ofSeconds(6))
            .POST(HttpRequest.BodyPublishers.ofByteArray(json.writeValueAsBytes(new Request(user.id(),c)))).build();
        long started=System.nanoTime();
        try{
            var res=http.send(req,HttpResponse.BodyHandlers.ofByteArray());
            Chain.received(res.statusCode(),res.headers());
            if(res.statusCode()==409)throw new Conflict(json.readTree(res.body()).get("error").asString());
            if(res.statusCode()==204)return target.name();
        }catch(java.io.IOException e){
            System.err.println(target+" "+id+" "+e.getClass().getSimpleName());
        }catch(InterruptedException e){Thread.currentThread().interrupt();}finally{Chain.finish(started);}
        throw new Unavailable(target+" unavailable. Refresh and check your order before retrying.");
    }
    static class Unavailable extends RuntimeException {Unavailable(String detail){super(detail);}}
}
