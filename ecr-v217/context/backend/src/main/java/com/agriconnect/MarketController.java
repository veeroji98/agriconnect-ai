package com.agriconnect;

import java.util.*;
import org.springframework.http.*;
import org.springframework.jdbc.core.JdbcTemplate;

import org.springframework.web.bind.annotation.*;


@RestController
@RequestMapping("/api")
class MarketController {
    private final CommandRouter service;
    private final JdbcTemplate db;
    private final MarketQuery query;
    private final MarketRedis redis;
    MarketController(CommandRouter service, JdbcTemplate db, MarketQuery query, MarketRedis redis) {
        this.redis=redis;
        this.service=service; this.db=db; this.query=query;
    }
    @PostMapping("/market")
    public Map<String,Object> mutate(@org.springframework.security.core.annotation.AuthenticationPrincipal Identity user,@RequestBody Command command, jakarta.servlet.http.HttpServletResponse response, jakarta.servlet.http.HttpServletRequest inbound) {
        try(var chain=new Chain(inbound.getHeader("traceparent"),response::setHeader)){

        if (!redis.allow(user.id())) throw new WriteLimit();
        response.setHeader("X-Command-Service",service.execute(user,command));

        return Chain.timed("snapshot",()->query.snapshot(user));
        }
    }
    @ExceptionHandler(CommandRouter.Unavailable.class)
    ResponseEntity<Map<String,String>> unavailable(CommandRouter.Unavailable e) {
        return ResponseEntity.status(503).body(Map.of("error",e.getMessage()));
    }
    @GetMapping("/market")
    public ResponseEntity<Map<String,Object>> read(@org.springframework.security.core.annotation.AuthenticationPrincipal Identity user,
            @RequestParam(value="since",required=false) Long since, jakarta.servlet.http.HttpServletRequest inbound, jakarta.servlet.http.HttpServletResponse response) {
        try(var chain=new Chain(inbound.getHeader("traceparent"),response::setHeader)){

        // Read before querying so a racing commit will also trigger the next poll.
        long current=Chain.timed("revision",()->db.queryForObject("SELECT revision FROM market_revision WHERE singleton",Long.class));
        if(since!=null && since==current)
            return ResponseEntity.noContent().cacheControl(CacheControl.noStore()).build();
        return ResponseEntity.ok().cacheControl(CacheControl.noStore())
                .header("X-Command-Mode","split").header("X-Market-Revision",Long.toString(current)).body(Chain.timed("snapshot",()->query.snapshot(user)));
        }
    }
    private static class WriteLimit extends RuntimeException {}
    @ExceptionHandler(WriteLimit.class)
    ResponseEntity<Map<String,String>> limited() {
        return ResponseEntity.status(429).header("Retry-After","10")
            .body(Map.of("error","Too many marketplace changes. Retry in 10 seconds."));
    }
    @GetMapping("/events")
    public List<Map<String,Object>> pending(@org.springframework.security.core.annotation.AuthenticationPrincipal Identity user) {

        return db.queryForList("""
            SELECT e.id,e.event,e.trade_id,to_char(e.created_at AT TIME ZONE 'UTC','YYYY-MM-DD"T"HH24:MI:SS')||'+00:00' AS occurred,l.crop,t.kg,t.price
            FROM outbox e JOIN trade t ON t.id=e.trade_id JOIN lot l ON l.id=t.lot
            WHERE e.processed_at IS NULL ORDER BY e.id LIMIT 100
            """);
    }
    @PostMapping("/events/{id}/ack")
    public Map<String,Integer> ack(@org.springframework.security.core.annotation.AuthenticationPrincipal Identity user,@PathVariable("id") long id) {

        return Map.of("changed",db.update("UPDATE outbox SET processed_at=now() WHERE id=? AND processed_at IS NULL",id));
    }
    @ExceptionHandler(Conflict.class)
    @ResponseStatus(HttpStatus.CONFLICT)
    Map<String,String> conflict(Conflict e) { return Map.of("error",e.getMessage()); }
}
