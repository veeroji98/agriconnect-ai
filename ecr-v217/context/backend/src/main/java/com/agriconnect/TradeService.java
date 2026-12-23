package com.agriconnect;

import java.time.LocalDate;
import java.time.ZoneId;
import java.util.Map;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;
import tools.jackson.databind.ObjectMapper;

@Service
class TradeService {
    private final JdbcTemplate db;
    private final ObjectMapper json;
    TradeService(JdbcTemplate db, ObjectMapper json) { this.db=db; this.json=json; }

    private void require(boolean ok, String why) { if (!ok) throw new Conflict(why); }

    @Transactional
    public void execute(Identity user, Command c) {
        String actor=user.role();
        require(actor.equals(c.role()) && !"Worker".equals(actor), "Role mismatch");
        require(c.key()!=null && c.key().matches("[a-zA-Z0-9_-]{8,80}") && c.type()!=null, "Invalid command");
        String payload=json.writeValueAsString(c);
        int inserted=db.update("INSERT INTO request_log VALUES (?,?,?) ON CONFLICT DO NOTHING",user.id(),c.key(),payload);
        if (inserted==0) {
            String original=db.queryForObject("SELECT payload FROM request_log WHERE actor=? AND token=?",String.class,user.id(),c.key());
            require(payload.equals(original),"Request key reused with different details");
            return;
        }
        boolean farmer=actor.equals("Farmer");
        LocalDate today=LocalDate.now(ZoneId.of("Asia/Kolkata"));
        switch(c.type()) {
            case "list" -> {
                require(farmer && c.validQuantity() && c.validCrop() && c.price()!=null && c.price()>0 && c.price()<=100000
                    && c.place()!=null && c.place().matches("[A-Za-z .-]{2,40}") && ("A".equals(c.grade())||"B".equals(c.grade()))
                    && (c.date()==null || !c.date().isBefore(today)), "Invalid harvest listing");
                db.update("INSERT INTO lot(crop,kg,price,grade,place,harvest,farm,seller) VALUES(?,?,?,?,?,?,?,?)",
                    c.crop(),c.kg(),c.price(),c.grade(),c.place(),c.date(),user.displayName(),user.id());
            }
            case "toggle" -> require(farmer && db.update("UPDATE lot SET active=NOT active WHERE id=? AND seller=?",c.id(),user.id())==1,"Cannot change lot");
            case "need" -> {
                require(actor.equals("Business") && c.validQuantity() && c.validCrop() && c.date()!=null && !c.date().isBefore(today),"Invalid requirement");
                db.update("INSERT INTO demand(crop,kg,deadline,requester) VALUES(?,?,?,?)",c.crop(),c.kg(),c.date(),user.id());
            }
            case "buy" -> {
                require(!farmer && c.validQuantity(),"Invalid reservation");
                reserve(c,today,user.id());
            }
            default -> advance(c,farmer,user.id());
        }
        // Last statement before commit. Replays and rolled-back requests cannot advance the version.
        if (db.update("UPDATE market_revision SET revision=revision+1 WHERE singleton") != 1)
            throw new IllegalStateException("Missing market revision");
    }

    private void reserve(Command c,LocalDate today,String buyer) {
        // Lock order is lot then demand. A failed second update rolls the first one back.
        require(db.update("UPDATE lot SET kg=kg-? WHERE id=? AND active AND kg>=?",c.kg(),c.id(),c.kg())==1,
            "Insufficient stock or hidden lot");
        if(c.need()!=null) {
            require("Business".equals(c.role()) && db.update("""
                UPDATE demand d SET kg=d.kg-? FROM lot l
                WHERE d.id=? AND l.id=? AND d.crop=l.crop AND d.kg>=?
                AND d.deadline>=? AND d.requester=? AND (l.harvest IS NULL OR l.harvest<=d.deadline)
                """,c.kg(),c.need(),c.id(),c.kg(),today,buyer)==1,"Request and harvest do not match");
        }
        Long id=db.queryForObject("""
            INSERT INTO trade(lot,need,role,kg,price,status,payment,buyer)
            SELECT id,?,?,?,price,'Reserved','Pending',? FROM lot WHERE id=? RETURNING id
            """,Long.class,c.need(),c.role(),c.kg(),buyer,c.id());
        emit(id,"Reserved");
    }

    private void advance(Command c,boolean farmer,String account) {
        var rows=db.queryForList("SELECT t.* FROM trade t JOIN lot l ON t.lot=l.id WHERE t.id=? AND (t.buyer=? OR l.seller=?) FOR UPDATE OF t",c.id(),account,account);
        require(!rows.isEmpty(),"Unknown order");
        Map<String,Object> t=rows.getFirst();
        require(farmer || c.role().equals(t.get("role")),"Order belongs to another buyer");
        OrderState current=OrderState.valueOf((String)t.get("status"));
        if ("rate".equals(c.type())) {
            require(!farmer && current==OrderState.Delivered && t.get("rating")==null
                && c.rating()!=null && c.rating()>=1 && c.rating()<=5,"Cannot rate order");
            db.update("UPDATE trade SET rating=? WHERE id=?",c.rating(),c.id());
            return;
        }
        var transition=current.apply(c.type(),farmer);
        if (transition.next()==OrderState.Cancelled) {
            db.update("UPDATE lot SET kg=kg+? WHERE id=?",t.get("kg"),t.get("lot"));
            if(t.get("need")!=null) db.update("UPDATE demand SET kg=kg+? WHERE id=?",t.get("kg"),t.get("need"));
        }
        db.update("UPDATE trade SET status=?, payment=? WHERE id=?",transition.next().name(),transition.payment(),c.id());
        emit(c.id(),transition.next().name());
    }

    private void emit(long id,String event) {
        db.update("INSERT INTO outbox(trade_id,event) VALUES(?,?)",id,event);
    }
}
