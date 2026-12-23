package com.agriconnect;

import com.sun.net.httpserver.HttpServer;
import java.net.*;
import java.net.http.*;
import java.time.Duration;
import java.util.concurrent.*;
import java.util.concurrent.atomic.*;

public final class LaneTest {
    static void check(boolean b,String why){if(!b)throw new AssertionError(why);}
    public static void main(String[] args)throws Exception{
        try{new PaymentLane(0,100,200);throw new AssertionError();}catch(IllegalArgumentException expected){}
        var lane=new PaymentLane(2,200,4000);
        var cb=new PaymentCircuit(3,100,Duration.ofSeconds(10));
        var server=HttpServer.create(new InetSocketAddress("127.0.0.1",0),0);
        var entered=new CountDownLatch(2);
        var resume=new CountDownLatch(1);
        var stalled=new CountDownLatch(1);
        var headers=new AtomicBoolean();
        var hits=new AtomicInteger();
        try(var pool=Executors.newVirtualThreadPerTaskExecutor()){
            server.setExecutor(pool);
            server.createContext("/",x->{
                hits.incrementAndGet();
                try(x){
                    String path=x.getRequestURI().getPath();
                    if(path.equals("/hold")){entered.countDown();resume.await(8,TimeUnit.SECONDS);}
                    x.sendResponseHeaders(200,4);
                    if(path.equals("/slow")){
                        x.getResponseBody().write('H');x.getResponseBody().flush();
                        headers.set(true);
                        stalled.await(6,TimeUnit.SECONDS);
                        x.getResponseBody().write("ELD".getBytes());
                    }else x.getResponseBody().write("HELD".getBytes());
                }catch(InterruptedException stop){Thread.currentThread().interrupt();}
            });
            server.start();
            String url="http://127.0.0.1:"+server.getAddress().getPort();
            try(var client=HttpClient.newBuilder().proxy(HttpClient.Builder.NO_PROXY).connectTimeout(lane.connect).build()){
                var hold=HttpRequest.newBuilder(URI.create(url+"/hold")).timeout(lane.deadline).POST(HttpRequest.BodyPublishers.noBody()).build();
                Callable<String> pay=()->lane.send(cb,client,hold,"pay");
                var a=pool.submit(pay);
                var b=pool.submit(pay);
                try{
                    check(entered.await(3,TimeUnit.SECONDS),"Server did not receive two calls");
                    try{pay.call();throw new AssertionError("Overload admitted");}catch(PaymentLane.Busy expected){}
                    check(hits.get()==2&&cb.failed.get()==0&&lane.rejected.get()==1,"Incorrect overload accounting");
                }finally{resume.countDown();}
                check(a.get().equals("HELD")&&b.get().equals("HELD"),"Admitted calls failed");
                var slow=HttpRequest.newBuilder(URI.create(url+"/slow")).timeout(Duration.ofMillis(750)).build();
                long t=System.nanoTime();
                try{lane.send(cb,client,slow,"pay");throw new AssertionError("Missing timeout");}
                catch(HttpTimeoutException expected){
                    long ms=(System.nanoTime()-t)/1000000;
                    check(headers.get()&&ms<3500,"Stalled response body was not bounded");
                    System.out.println("Body timeout observed after "+ms+" ms");
                }finally{stalled.countDown();}
                check(lane.send(cb,client,hold,"pay").equals("HELD"),"No recovery");
                check(lane.slots.availablePermits()==2&&lane.peak.get()==2&&lane.timedOut.get()==1&&
                      cb.failed.get()==1&&cb.success.get()==3&&hits.get()==4,"Incorrect final counters");
                System.out.println("PASS 2 concurrent calls, 1 local deferral, 1 stalled body timeout, all permits restored");
            }finally{server.stop(0);}
        }
    }
}
