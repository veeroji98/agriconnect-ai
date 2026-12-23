package com.agriconnect;

import java.util.concurrent.ThreadLocalRandom;

/** Equal jitter. Delay is bounded, number of durable retries is not. */
final class RetryPolicy {
    private final int base, cap;
    RetryPolicy(){
        this(Integer.parseInt(System.getenv().getOrDefault("AGRI_RETRY_BASE_MS","2000")),
             Integer.parseInt(System.getenv().getOrDefault("AGRI_RETRY_CAP_MS","60000")));
    }
    RetryPolicy(int base,int cap){
        if(base<1000||cap<base||cap>3600000)throw new IllegalArgumentException("Invalid retry bounds");
        this.base=base;
        this.cap=cap;
    }
    int ceiling(int priorFailures){
        if(priorFailures<0)throw new IllegalArgumentException("Negative failures");
        return (int)Math.min((long)cap,(long)base<<Math.min(22,priorFailures));
    }
    int delay(int priorFailures){
        int high=ceiling(priorFailures);
        return ThreadLocalRandom.current().nextInt((high+1)/2,high+1);
    }
}
