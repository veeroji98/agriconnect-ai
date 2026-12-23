package com.agriconnect;

import java.net.URI;
import java.net.http.*;
import java.util.*;
import java.util.concurrent.*;
import io.github.resilience4j.circuitbreaker.CallNotPermittedException;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.transaction.support.TransactionTemplate;
import tools.jackson.databind.json.JsonMapper;

// Order-side durable workflow. HTTP calls always happen outside PostgreSQL transactions.
final class PaymentSaga {
    private final JdbcTemplate db;
    private final TransactionTemplate tx;
    private final TradeService service;
    private final JsonMapper json=JsonMapper.builder().build();
    private final PaymentLane lane=new PaymentLane();
    private final HttpClient http=HttpClient.newBuilder().connectTimeout(lane.connect).build();
    private final String key=Objects.requireNonNull(System.getenv("V7_KEY"));
    private final PaymentCircuit circuit=new PaymentCircuit();
    private final RetryPolicy retry=new RetryPolicy();
    record Intent(String id,long trade,String actor,String action,long amount,String ref) {}

    PaymentSaga(JdbcTemplate db,TransactionTemplate tx,TradeService service){
        this.db=db;this.tx=tx;this.service=service;
        db.execute("""
            CREATE TABLE IF NOT EXISTS v7_intent(
              id text PRIMARY KEY, trade_id bigint NOT NULL REFERENCES trade, actor text NOT NULL REFERENCES account,
              action text NOT NULL, amount bigint NOT NULL CHECK(amount>0), ref text NOT NULL,
              state text NOT NULL DEFAULT 'PENDING', attempts int NOT NULL DEFAULT 0,
              due timestamptz NOT NULL DEFAULT now()+interval '8 seconds', created timestamptz NOT NULL DEFAULT now(),
              UNIQUE(trade_id,action))
            """);
        db.execute("CREATE UNIQUE INDEX IF NOT EXISTS v7_one_pending ON v7_intent(trade_id) WHERE state='PENDING'");
        db.execute("""
            CREATE TABLE IF NOT EXISTS v7_audit(
              seq bigserial PRIMARY KEY,intent text NOT NULL REFERENCES v7_intent,
              event text NOT NULL, recorded timestamptz DEFAULT clock_timestamp())
            """);
        Executors.newSingleThreadScheduledExecutor(Thread.ofPlatform().daemon().factory())
            .scheduleWithFixedDelay(this::recover,1,1,TimeUnit.SECONDS);
    }
    void audit(String id,String event){
        db.update("INSERT INTO v7_audit(intent,event) VALUES (?,?)",id,event);
    }
    void handle(Identity u,Command c){
        Intent i=tx.execute(s->prepare(u,c));
        if(i!=null)run(i);
    }
    private Intent prepare(Identity u,Command c){
        db.execute("SET LOCAL lock_timeout='2s'");
        if("buy".equals(c.type())){service.execute(u,c);return null;}
        if(!u.role().equals(c.role())||c.key()==null||!c.key().matches("[a-zA-Z0-9_-]{8,80}"))
            throw new Conflict("Invalid request");
        boolean farmer=u.role().equals("Farmer");
        var rows=db.queryForList("""
            SELECT t.status,t.price*t.kg AS amount FROM trade t JOIN lot l ON l.id=t.lot
            WHERE t.id=? AND (t.buyer=? OR l.seller=?) FOR UPDATE OF t
            """,c.id(),u.id(),u.id());
        if(rows.isEmpty())throw new Conflict("Unknown order");
        if(!db.queryForList("SELECT 1 FROM request_log WHERE actor=? AND token=?",u.id(),c.key()).isEmpty()){
            service.execute(u,c);return null; // existing exact-payload replay validation
        }
        if(!db.queryForList("SELECT 1 FROM v7_intent WHERE trade_id=? AND state='PENDING'",c.id()).isEmpty())
            throw new Conflict("Payment processing. Wait for the order to refresh.");
        var status=OrderState.valueOf((String)rows.getFirst().get("status"));
        boolean authorize="pay".equals(c.type());
        boolean finish="receive".equals(c.type())||("cancel".equals(c.type())&&status==OrderState.Paid);
        if(!authorize&&!finish){service.execute(u,c);return null;}
        status.apply(c.type(),farmer);
        String id=UUID.randomUUID().toString(),ref=id;
        if(finish){
            var refs=db.queryForList("SELECT id FROM v7_intent WHERE trade_id=? AND action='pay' AND state='HELD'",String.class,c.id());
            if(refs.isEmpty()){service.execute(u,c);return null;} // pre-V7 held payment
            ref=refs.getFirst();
        }
        if(db.update("INSERT INTO request_log VALUES(?,?,?) ON CONFLICT DO NOTHING",u.id(),c.key(),json.writeValueAsString(c))==0)
            throw new Conflict("Request key already used");
        var intent=new Intent(id,c.id(),u.id(),c.type(),((Number)rows.getFirst().get("amount")).longValue(),ref);
        db.update("INSERT INTO v7_intent(id,trade_id,actor,action,amount,ref) VALUES(?,?,?,?,?,?)",
            id,c.id(),u.id(),c.type(),intent.amount(),ref);
        audit(id,"REQUESTED");
        db.update("UPDATE market_revision SET revision=revision+1 WHERE singleton");
        return intent;
    }
    private void recover(){
        try{
            var pending=db.query("""
                SELECT id,trade_id,actor,action,amount,ref FROM v7_intent
                WHERE state='PENDING' AND due<=now() ORDER BY due LIMIT 8
                """,(rs,n)->new Intent(rs.getString(1),rs.getLong(2),rs.getString(3),rs.getString(4),rs.getLong(5),rs.getString(6)));
            for(var i:pending){
                if(db.update("UPDATE v7_intent SET due=now()+interval '8 seconds' WHERE id=? AND state='PENDING' AND due<=now()",i.id())==1)run(i);
            }
        }catch(Exception e){System.err.println("Saga recovery: "+e.getClass().getSimpleName());}
    }
    private void run(Intent i){
        try{
            var request=HttpRequest.newBuilder(URI.create("http://payment:8094/payment"))
                .header("X-Service-Key",key).timeout(lane.deadline)
                .POST(HttpRequest.BodyPublishers.ofByteArray(json.writeValueAsBytes(Map.of(
                    "id",i.id(),"trade",i.trade(),"action",i.action(),"amount",i.amount(),"ref",i.ref())))).build();
            String result=lane.send(circuit,http,request,i.action());
            // Database failures must not count against the remote service.
            tx.executeWithoutResult(s->finish(i,result));
        }catch(CallNotPermittedException | PaymentLane.Busy deferred){
            // The durable intent already has a due time. No call, no attempt increment.
            return;
        }catch(Exception e){
            if(e instanceof InterruptedException)Thread.currentThread().interrupt();
            Integer delay=tx.execute(s->{
                var previous=db.queryForList("SELECT attempts FROM v7_intent WHERE id=? AND state='PENDING' FOR UPDATE",Integer.class,i.id());
                if(previous.isEmpty())return null;
                int ms=retry.delay(previous.getFirst());
                db.update("UPDATE v7_intent SET attempts=attempts+1,due=clock_timestamp()+? * interval '1 millisecond' WHERE id=?",ms,i.id());
                audit(i.id(),"RETRY_"+e.getClass().getSimpleName());
                audit(i.id(),"BACKOFF_MS_"+ms);
                return ms;
            });
            if(delay!=null)System.out.println("AGRI_RETRY scheduled_ms="+delay+" cause="+e.getClass().getSimpleName());
        }
    }
    private void finish(Intent i,String result){
        db.queryForObject("SELECT id FROM trade WHERE id=? FOR UPDATE",Long.class,i.trade());
        if(db.update("UPDATE v7_intent SET state=? WHERE id=? AND state='PENDING'",result,i.id())!=1)return;
        var user=db.queryForObject("SELECT id,role,display_name FROM account WHERE id=?",
            (r,n)->new Identity(r.getString(1),r.getString(2),r.getString(3)),i.actor());
        boolean decline=result.equals("DECLINED");
        service.execute(user,new Command(decline?"cancel":i.action(),user.role(),UUID.randomUUID().toString(),
            i.trade(),null,null,null,null,null,null,null,null));
        audit(i.id(),result);
        if(decline)audit(i.id(),"RESERVATION_RELEASED");
    }
}
