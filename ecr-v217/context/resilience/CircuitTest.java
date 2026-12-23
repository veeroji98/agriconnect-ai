package com.agriconnect;

import com.sun.net.httpserver.HttpServer;
import io.github.resilience4j.circuitbreaker.CallNotPermittedException;
import java.io.IOException;
import java.net.*;
import java.net.http.*;
import java.time.Duration;
import java.util.concurrent.atomic.*;

public class CircuitTest {
    static void check(boolean b){if(!b)throw new AssertionError("Circuit invariant failed");}
    public static void main(String[] args)throws Exception {
        var status=new AtomicInteger(200);
        var calls=new AtomicInteger();
        var body=new AtomicReference<>("DECLINED");
        var server=HttpServer.create(new InetSocketAddress("127.0.0.1",0),0);
        server.createContext("/payment",x->{
            try(x){
                calls.incrementAndGet();
                byte[] bytes=body.get().getBytes(java.nio.charset.StandardCharsets.UTF_8);
                x.sendResponseHeaders(status.get(),bytes.length);
                x.getResponseBody().write(bytes);
            }
        });
        server.start();
        try{
            var http=HttpClient.newBuilder().proxy(HttpClient.Builder.NO_PROXY).build();
            var req=HttpRequest.newBuilder(URI.create("http://127.0.0.1:"+server.getAddress().getPort()+"/payment"))
                .timeout(Duration.ofSeconds(2)).POST(HttpRequest.BodyPublishers.noBody()).build();
            var cb=new PaymentCircuit(3,100,Duration.ofMillis(800));
            check(cb.send(http,req,"pay").equals("DECLINED")&&cb.failed.get()==0);
            for(int cycle=0;cycle<2;cycle++){
                status.set(503);
                int count=cycle==0?3:1;
                for(int i=0;i<count;i++){
                    try{cb.send(http,req,"pay");throw new AssertionError();}
                    catch(IOException expected){}
                }
                check(cb.breaker.getState().name().equals("OPEN"));
                int before=calls.get();
                try{cb.send(http,req,"pay");throw new AssertionError();}
                catch(CallNotPermittedException expected){}
                check(before==calls.get());
                Thread.sleep(1000);
            }
            status.set(200);body.set("HELD");
            check(cb.send(http,req,"pay").equals("HELD"));
            check(cb.breaker.getState().name().equals("CLOSED"));
            try{cb.send(http,req,"receive");throw new AssertionError();}catch(IOException expected){}
            body.set("SETTLED");check(cb.send(http,req,"receive").equals("SETTLED"));
            body.set("REFUNDED");check(cb.send(http,req,"cancel").equals("REFUNDED"));
            check(cb.failed.get()==5&&cb.success.get()==4&&cb.blocked.get()==2&&calls.get()==9);
            System.out.println("PASS decline, 503s, fail-fast, failed and successful probes, invalid reply, settlement and refund");
        }finally{server.stop(0);}
    }
}
