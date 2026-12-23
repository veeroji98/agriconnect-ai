package com.agriconnect;

import java.util.*;
import org.springframework.stereotype.Service;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.transaction.annotation.*;
import tools.jackson.databind.ObjectMapper;

@Service
class MarketQuery {
    private final JdbcTemplate db;
    private final ObjectMapper json;
    private final MarketRedis redis;
    MarketQuery(JdbcTemplate db,ObjectMapper json,MarketRedis redis){ this.redis=redis; this.db=db; this.json=json; }
    @Transactional(readOnly=true,isolation=Isolation.REPEATABLE_READ)
    public Map<String,Object> snapshot(Identity user) {
        String role=user.role();
        boolean farmer=role.equals("Farmer");
        var orders=db.queryForList("""
            SELECT t.id,t.lot,t.need,t.role,t.kg,t.price,t.status,
                CASE WHEN EXISTS(SELECT 1 FROM v7_intent i WHERE i.trade_id=t.id AND i.state='PENDING')
                     THEN 'Processing • automatic retry'
                     WHEN EXISTS(SELECT 1 FROM v7_intent i WHERE i.trade_id=t.id AND i.state='DECLINED')
                     THEN 'Declined • stock restored' ELSE t.payment END AS payment,t.rating,l.crop,t.kg*t.price AS total,
              (SELECT json_agg(json_build_array(event,created_at) ORDER BY id)::text
               FROM outbox WHERE trade_id=t.id) AS events
            FROM trade t JOIN lot l ON l.id=t.lot WHERE l.seller=? OR t.buyer=? ORDER BY t.id DESC
            """,user.id(),user.id());
        for(var row:orders) row.put("events",json.readTree((String)row.get("events")));
        String fields="SELECT id,crop,place,farm,price,kg,grade,active,harvest::text AS date FROM lot ";
        List<Map<String,Object>> lots;
        if (farmer) {
            lots=db.queryForList(fields+"WHERE seller=?",user.id());
        } else {
            // Version and data share the same repeatable-read snapshot.
            String version=db.queryForObject("SELECT namespace::text || ':' || revision FROM market_revision WHERE singleton",String.class);
            lots=new ArrayList<>(redis.active(version,()->db.queryForList(fields+"WHERE active")));
            lots.addAll(db.queryForList(fields+"""
                WHERE NOT active AND (seller=? OR EXISTS(SELECT 1 FROM trade own WHERE own.lot=lot.id AND own.buyer=?))
                """,user.id(),user.id()));
        }
        lots.sort(Comparator.comparingLong(row->{
            long id=((Number)row.get("id")).longValue();
            return id>=100 ? -id : id;
        }));
        return Map.of("verification",db.queryForObject("SELECT CASE WHEN email IS NULL THEN 'demo' WHEN verified THEN 'verified' ELSE 'pending' END FROM account WHERE id=?",String.class,user.id()),"name",user.displayName(),"role",role,"lots",lots,"orders",orders,
            "needs",db.queryForList("SELECT id,crop,kg,deadline::text AS date,(requester=?) AS mine FROM demand ORDER BY id DESC",user.id()));
    }

}
