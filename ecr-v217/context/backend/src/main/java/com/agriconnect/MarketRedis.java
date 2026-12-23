package com.agriconnect;

import java.util.*;
import java.util.concurrent.TimeUnit;
import java.util.function.Supplier;
import org.slf4j.LoggerFactory;
import org.springframework.stereotype.Component;
import redis.clients.jedis.Jedis;
import redis.clients.jedis.params.SetParams;
import tools.jackson.core.type.TypeReference;
import tools.jackson.databind.ObjectMapper;

/** Optional, loopback-only accelerator. Never grants access or decides whether stock exists. */
@Component
final class MarketRedis {
    private static final String LIMIT = """
        local n = redis.call('INCR', KEYS[1])
        if n == 1 then redis.call('PEXPIRE', KEYS[1], 10000) end
        return n
        """;
    private static final String RELEASE = """
        if redis.call('GET',KEYS[1]) == ARGV[1] then
          return redis.call('DEL',KEYS[1])
        end
        return 0
        """;
    private static final TypeReference<List<Map<String,Object>>> ROWS = new TypeReference<>() {};
    private static final org.slf4j.Logger log=LoggerFactory.getLogger(MarketRedis.class);
    private final ObjectMapper json;
    private final String password=System.getenv("AGRI_REDIS_PASSWORD");
    private final int port=Integer.parseInt(System.getenv().getOrDefault("AGRI_REDIS_PORT","16379"));
    private final int limit=Integer.parseInt(System.getenv().getOrDefault("AGRI_WRITE_LIMIT","60"));
    private volatile long resumeAfter;

    MarketRedis(ObjectMapper json) { this.json=json; }

    private boolean enabled() {
        return password!=null && !password.isBlank() && System.currentTimeMillis()>=resumeAfter;
    }
    private Jedis connect() {
        Jedis client=new Jedis("redis",port,150,200);
        try { client.auth(password); return client; }
        catch (RuntimeException e) { client.close(); throw e; }
    }
    private void bypass(RuntimeException e) {
        resumeAfter=System.currentTimeMillis()+3000;
        log.warn("Redis bypass for 3s. Using PostgreSQL and skipping write throttle ({})",e.getClass().getSimpleName());
    }

    boolean allow(String account) {
        if (!enabled()) return true;
        try (var client=connect()) {
            return (Long)client.eval(LIMIT,List.of("agri:v5:writes:"+account),List.of()) <= limit;
        } catch (RuntimeException e) { bypass(e); return true; }
    }

    List<Map<String,Object>> active(String version,Supplier<List<Map<String,Object>>> query) {
        if (!enabled()){Chain.cache("bypass");return query.get();}
        Chain.cache("miss");
        String key="agri:v5:lots:"+version;
        String lock=key+":lock", owner=UUID.randomUUID().toString();
        boolean acquired=false;
        try (var client=connect()) {
            String hit=client.get(key);
            if (hit!=null){var cached=json.readValue(hit,ROWS);Chain.cache("hit");return Objects.requireNonNull(cached);}
            acquired="OK".equals(client.set(lock,owner,SetParams.setParams().nx().px(2000)));
            // Recheck after acquiring. Waiters have a bounded wait inside the DB snapshot.
            for (int i=0;i<(acquired?1:3);i++) {
                if (!acquired) TimeUnit.MILLISECONDS.sleep(15);
                hit=client.get(key);
                if (hit!=null) { Chain.cache("hit");
                    if (acquired) client.eval(RELEASE,List.of(lock),List.of(owner));
                    return Objects.requireNonNull(json.readValue(hit,ROWS));
                }
            }
        } catch (InterruptedException e) {
            Thread.currentThread().interrupt();
            return query.get();
        } catch (RuntimeException e) {
            bypass(e);Chain.cache("fallback");
            return query.get();
        }
        if (!acquired) return query.get();
        try {
            var rows=query.get();
            try (var client=connect()) {
                String value=json.writeValueAsString(rows);
                if (value.length()<=512000) client.setex(key,30,value);
            } catch (RuntimeException e) { bypass(e); }
            return rows;
        } finally {
            if (enabled()) {
                try (var client=connect()) { client.eval(RELEASE,List.of(lock),List.of(owner)); }
                catch (RuntimeException e) { bypass(e); }
            }
        }
    }
}
