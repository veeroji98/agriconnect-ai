package com.agriconnect;

import java.net.http.*;
import java.time.Duration;
import java.util.concurrent.*;
import java.util.concurrent.atomic.*;

final class PaymentLane {
    static final class Busy extends Exception {
        private static final long serialVersionUID=1L;
    }
    final int limit;
    final Duration connect, deadline;
    final Semaphore slots;
    final AtomicInteger peak=new AtomicInteger();
    final AtomicLong admitted=new AtomicLong(), rejected=new AtomicLong(), timedOut=new AtomicLong();
    PaymentLane(){
        this(Integer.parseInt(System.getenv().getOrDefault("AGRI_PAY_LIMIT","4")),
             Integer.parseInt(System.getenv().getOrDefault("AGRI_PAY_CONNECT_MS","450")),
             Integer.parseInt(System.getenv().getOrDefault("AGRI_PAY_TIMEOUT_MS","2000")));
    }
    PaymentLane(int capacity,int connectMs,int timeoutMs){
        if(capacity<1||capacity>16||connectMs<1||connectMs>=timeoutMs||timeoutMs>4000)
            throw new IllegalArgumentException("Invalid payment lane settings");
        limit=capacity;
        connect=Duration.ofMillis(connectMs);
        deadline=Duration.ofMillis(timeoutMs);
        slots=new Semaphore(capacity);
        metrics();
    }
    void metrics(){
        System.out.printf("AGRI_BULKHEAD limit=%d active=%d peak=%d admitted=%d deferred=%d timeouts=%d deadline_ms=%d%n",
            limit,limit-slots.availablePermits(),peak.get(),admitted.get(),rejected.get(),timedOut.get(),deadline.toMillis());
    }
    String send(PaymentCircuit cb,HttpClient client,HttpRequest request,String action)throws Exception{
        if(!slots.tryAcquire()){
            rejected.incrementAndGet();
            metrics();
            throw new Busy();
        }
        admitted.incrementAndGet();
        peak.accumulateAndGet(limit-slots.availablePermits(),Math::max);
        try{return cb.send(client,request,action);}
        catch(HttpTimeoutException timeout){timedOut.incrementAndGet();throw timeout;}
        finally{slots.release();metrics();}
    }
    // Bound waiting through the response body. Remote completion can still be ambiguous.
    static HttpResponse<String> exchange(HttpClient client,HttpRequest request)throws Exception{
        long budget=request.timeout().orElseThrow().toNanos();
        long start=System.nanoTime();
        var call=client.sendAsync(request,HttpResponse.BodyHandlers.ofString());
        try{return call.get(Math.max(0,budget-(System.nanoTime()-start)),TimeUnit.NANOSECONDS);}
        catch(TimeoutException timeout){
            call.cancel(true);
            throw new HttpTimeoutException("Payment response deadline exceeded");
        }catch(InterruptedException stop){
            call.cancel(true);
            throw stop;
        }catch(ExecutionException failure){
            Throwable cause=failure.getCause();
            if(cause instanceof Exception e)throw e;
            if(cause instanceof Error e)throw e;
            throw failure;
        }
    }
}
