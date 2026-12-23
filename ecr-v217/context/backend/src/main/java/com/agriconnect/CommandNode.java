package com.agriconnect;

import com.sun.net.httpserver.*;
import com.zaxxer.hikari.*;
import java.net.*;
import java.io.*;
import java.security.MessageDigest;
import java.nio.charset.StandardCharsets;
import java.util.*;
import java.util.concurrent.*;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.jdbc.datasource.DataSourceTransactionManager;
import org.springframework.transaction.support.TransactionTemplate;
import tools.jackson.databind.json.JsonMapper;

/** Internal Java 21 process. Loads only JDBC, transaction and command dependencies. */
public final class CommandNode {
    private final CommandRouter.Target target;
    private final byte[] key;
    private final JdbcTemplate db;
    private final TradeService commands;
    private final TransactionTemplate tx;
    private final PaymentSaga saga;
    private final JsonMapper json=JsonMapper.builder().build();
    private final Semaphore slots=new Semaphore(32);
    private final java.util.concurrent.atomic.AtomicLong successes=new java.util.concurrent.atomic.AtomicLong();

    CommandNode(CommandRouter.Target target,HikariDataSource pool){
        this.target=target;
        key=Objects.requireNonNull(System.getenv("V61_"+target)).getBytes(StandardCharsets.UTF_8);
        if(key.length<32)throw new IllegalArgumentException("Missing service credential");
        db=new JdbcTemplate(pool);
        commands=new TradeService(db,json);
        tx=new TransactionTemplate(new DataSourceTransactionManager(pool));
        tx.setTimeout(4);
        saga=target==CommandRouter.Target.ORDERS?new PaymentSaga(db,tx,commands):null;
    }
    private void reply(HttpExchange x,int code,Map<String,?> payload)throws IOException{
        byte[] bytes=json.writeValueAsBytes(payload);
        x.getResponseHeaders().set("Content-Type","application/json");
        x.getResponseHeaders().set("Cache-Control","no-store");
        Chain.reply();
        x.sendResponseHeaders(code,code==204?-1:bytes.length);
        if(code!=204)x.getResponseBody().write(bytes);
    }
    private void handle(HttpExchange x)throws IOException{
        boolean admitted=slots.tryAcquire();
        try{
            if(!admitted){reply(x,503,Map.of());return;}
            String path=x.getRequestURI().getRawPath();
            if("/health".equals(path)&&"GET".equals(x.getRequestMethod())){
                db.queryForObject("SELECT 1",Integer.class);
                reply(x,200,Map.of("service",target,"accepted",successes.get()));return;
            }
            String auth=x.getRequestHeaders().getFirst("X-Service-Key");
            if(auth==null||!MessageDigest.isEqual(key,auth.getBytes(StandardCharsets.UTF_8))){
                reply(x,401,Map.of());return;
            }
            if(!"/command".equals(path)||!"POST".equals(x.getRequestMethod())){reply(x,404,Map.of());return;}
            new Chain(x.getRequestHeaders().getFirst("traceparent"),x.getResponseHeaders()::set);
            byte[] body=x.getRequestBody().readNBytes(131073);
            if(body.length>131072){reply(x,413,Map.of());return;}
            var request=json.readValue(body,CommandRouter.Request.class);
            if(target!=CommandRouter.Target.of(request.command()))throw new Conflict("Wrong command service");
            var user=tx.execute(status->{
                db.execute("SET LOCAL lock_timeout = '2s'");
                db.execute("SET LOCAL statement_timeout = '3s'");
                var accounts=db.query("SELECT id,role,display_name FROM account WHERE id=?",
                    (rs,n)->new Identity(rs.getString(1),rs.getString(2),rs.getString(3)),request.actor());
                if(accounts.size()!=1)throw new Conflict("Unknown account");
                if(saga==null)commands.execute(accounts.getFirst(),request.command());
                return accounts.getFirst();
            });
            if(saga!=null)saga.handle(user,request.command());
            successes.incrementAndGet();
            reply(x,204,Map.of());
        }catch(Conflict e){reply(x,409,Map.of("error",e.getMessage()));}
        catch(RuntimeException e){
            System.err.println(target+" "+e.getClass().getSimpleName());
            reply(x,503,Map.of());
        }finally{Chain.active.remove();if(admitted)slots.release();x.close();}
    }
    public static void main(String[] args)throws Exception{
        var target=CommandRouter.Target.valueOf(args[0]);
        var env=System.getenv();
        var conf=new HikariConfig();
        conf.setJdbcUrl(env.getOrDefault("DB_URL","jdbc:postgresql://127.0.0.1:55442/agriconnect_v2"));
        conf.setUsername(env.getOrDefault("DB_USER","agri"));
        conf.setPassword(env.get("DB_PASSWORD"));
        conf.setMaximumPoolSize(3);conf.setMinimumIdle(1);conf.setConnectionTimeout(1200);
        var ds=new HikariDataSource(conf);
        var node=new CommandNode(target,ds);
        var server=HttpServer.create(new InetSocketAddress("0.0.0.0",target.port),32);
        server.createContext("/",node::handle);
        server.setExecutor(Executors.newVirtualThreadPerTaskExecutor());
        Runtime.getRuntime().addShutdownHook(new Thread(()->{server.stop(1);ds.close();}));
        server.start();
        System.out.println(target+" ready on "+target.port);
    }
}
