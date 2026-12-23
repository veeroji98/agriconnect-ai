package com.agriconnect;
public final class RetryTest {
    public static void main(String[] args){
        var p=new RetryPolicy(2000,60000);
        int[] limits={2000,4000,8000,16000,32000,60000,60000};
        for(int n=0;n<limits.length;n++){
            if(p.ceiling(n)!=limits[n])throw new AssertionError();
            for(int j=0;j<1000;j++){
                int d=p.delay(n);
                if(d<limits[n]/2||d>limits[n])throw new AssertionError();
            }
        }
        if(p.ceiling(Integer.MAX_VALUE)!=60000)throw new AssertionError();
        try{new RetryPolicy(5000,1000);throw new AssertionError();}catch(IllegalArgumentException expected){}
        try{p.delay(-1);throw new AssertionError();}catch(IllegalArgumentException expected){}
        System.out.println("PASS retry bounds, 7000 jitter samples, cap, overflow and invalid input");
    }
}
