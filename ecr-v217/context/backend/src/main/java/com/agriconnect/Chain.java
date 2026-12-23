package com.agriconnect;
import java.util.UUID;
import java.util.function.BiConsumer;
import java.util.function.Supplier;
import java.net.http.HttpHeaders;
import java.util.regex.Pattern;

/** One synchronous server span per request. No actor, command or transaction data. */
final class Chain implements AutoCloseable {
    static final ThreadLocal<Chain> active=new ThreadLocal<>();
    static final Pattern VALID=Pattern.compile("00-([0-9a-f]{32})-([0-9a-f]{16})-01");
    static String id(){return UUID.randomUUID().toString().substring(0,18).replace("-","");}
    final long started=System.nanoTime();
    final String trace,parent,span=id(),client=id();
    final BiConsumer<String,String> header;
    String cache="none",node="none",remote="none";
    long revision,view,elapsed,processing,payment;
    int code;
    Chain(String incoming,BiConsumer<String,String> header){
        this.header=header;
        var m=VALID.matcher(incoming==null?"":incoming);
        boolean enabled=m.matches();
        trace=enabled?m.group(1):null;
        parent=enabled?m.group(2):null;
        active.set(this);
    }
    static long us(long t){return Math.max(0,(System.nanoTime()-t)/1000);}
    static void cache(String result){var x=active.get();if(x!=null)x.cache=result;}
    static <T>T timed(String name,Supplier<T> task){
        long t=System.nanoTime();
        try{return task.get();}finally{
            var x=active.get();
            if(x!=null){if(name.equals("revision"))x.revision=us(t);else x.view=us(t);}
        }
    }
    static void payment(long start){var x=active.get();if(x!=null)x.payment=us(start);}
    static String outgoing(String target){
        var x=active.get();
        if(x==null||x.trace==null)return "untracked";
        x.node=target;
        return "00-"+x.trace+"-"+x.client+"-01";
    }
    static void received(int status,HttpHeaders h){
        var x=active.get();
        if(x==null||x.trace==null)return;
        x.code=status;
        if(!h.firstValue("X-Agri-Parent").orElse("").equals(x.client)||
           !h.firstValue("X-Agri-Trace").orElse("").equals(x.trace))return;
        x.remote=h.firstValue("X-Agri-Span").filter(s->s.matches("[0-9a-f]{16}")).orElse("none");
        x.processing=number(h,"X-Agri-Us");
        x.payment=number(h,"X-Agri-Pay");
    }
    static long number(HttpHeaders h,String k){
        return h.firstValue(k).filter(s->s.matches("[0-9]{1,12}")).map(Long::parseLong).orElse(0L);
    }
    static void finish(long start){var x=active.get();if(x!=null)x.elapsed=us(start);}
    void write(){
        if(trace==null)return;
        header.accept("X-Agri-Trace",trace);
        header.accept("X-Agri-Parent",parent);
        header.accept("X-Agri-Span",span);
        header.accept("X-Agri-Us",""+us(started));
        header.accept("X-Agri-Pay",""+payment);
        header.accept("X-Agri-Details",String.join(",",cache,""+revision,""+view,node,client,remote,""+elapsed,""+processing,""+payment,""+code));
    }
    static void reply(){var x=active.get();if(x!=null)x.write();}
    public void close(){try{write();}finally{active.remove();}}
}
