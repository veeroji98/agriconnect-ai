package com.agriconnect;

import io.github.resilience4j.circuitbreaker.CircuitBreaker;
import io.github.resilience4j.circuitbreaker.CircuitBreakerConfig;
import java.net.http.*;
import java.io.IOException;
import java.time.Duration;
import java.util.concurrent.atomic.AtomicLong;

final class PaymentCircuit {
    final CircuitBreaker breaker;
    final AtomicLong success=new AtomicLong(), failed=new AtomicLong(), blocked=new AtomicLong();
    PaymentCircuit(){
        this(Integer.parseInt(System.getenv().getOrDefault("AGRI_CB_MIN","3")),
             Integer.parseInt(System.getenv().getOrDefault("AGRI_CB_PERCENT","100")),
             Duration.ofSeconds(Integer.parseInt(System.getenv().getOrDefault("AGRI_CB_WAIT_SECONDS","10"))));
    }
    PaymentCircuit(int calls,int percent,Duration wait){
        if(calls<1||calls>1000||percent<1||percent>100||wait.isNegative()||wait.isZero())
            throw new IllegalArgumentException("Invalid payment circuit policy");
        breaker=CircuitBreaker.of("payment",CircuitBreakerConfig.custom()
            .slidingWindowType(CircuitBreakerConfig.SlidingWindowType.COUNT_BASED)
            .slidingWindowSize(calls).minimumNumberOfCalls(calls).failureRateThreshold(percent)
            .waitDurationInOpenState(wait).permittedNumberOfCallsInHalfOpenState(1)
            .ignoreExceptions(InterruptedException.class).build());
        breaker.getEventPublisher()
            .onStateTransition(e->System.out.println("AGRI_CB "+e.getStateTransition()))
            .onSuccess(e->success.incrementAndGet())
            .onError(e->failed.incrementAndGet())
            .onCallNotPermitted(e->blocked.incrementAndGet());
        metrics();
    }
    void metrics(){
        System.out.printf("AGRI_CB state=%s success=%d failures=%d blocked=%d%n",
            breaker.getState(),success.get(),failed.get(),blocked.get());
    }
    String send(HttpClient client,HttpRequest request,String action) throws Exception {
        try {
            return breaker.executeCallable(()->{
                long sent=System.nanoTime();
                HttpResponse<String> resp;
                try{resp=PaymentLane.exchange(client,request);}
                finally{Chain.payment(sent);}
                String result=resp.body();
                boolean valid=switch(action){
                    case "pay" -> result.equals("HELD")||result.equals("DECLINED");
                    case "receive" -> result.equals("SETTLED");
                    case "cancel" -> result.equals("REFUNDED");
                    default -> false;
                };
                if(resp.statusCode()!=200||!valid)throw new IOException("Payment not confirmed");
                return result;
            });
        } finally {metrics();}
    }
}
