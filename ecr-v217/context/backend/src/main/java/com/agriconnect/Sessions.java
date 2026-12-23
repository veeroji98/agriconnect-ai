package com.agriconnect;

import java.util.*;
import java.security.*;
import java.nio.charset.StandardCharsets;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;
import org.springframework.http.HttpStatus;
import org.springframework.web.server.ResponseStatusException;

@Service
class Sessions {
    record Grant(String id, String refresh, Identity user) {}
    private final JdbcTemplate db;
    Sessions(JdbcTemplate db){this.db=db;}
    static String secret(){
        byte[] raw=new byte[32];
        new SecureRandom().nextBytes(raw);
        return Base64.getUrlEncoder().withoutPadding().encodeToString(raw);
    }
    static String digest(String input){
        try{return HexFormat.of().formatHex(MessageDigest.getInstance("SHA-256")
            .digest(input.getBytes(StandardCharsets.UTF_8)));}
        catch(NoSuchAlgorithmException e){throw new IllegalStateException(e);}
    }
    void limit(String key,int max){
        int attempts=db.queryForObject("""
          INSERT INTO auth_rate VALUES(?,1,now()+interval '1 minute')
          ON CONFLICT(bucket) DO UPDATE SET
            attempts=CASE WHEN auth_rate.until_at<=now() THEN 1 ELSE auth_rate.attempts+1 END,
            until_at=CASE WHEN auth_rate.until_at<=now() THEN now()+interval '1 minute' ELSE auth_rate.until_at END
          RETURNING attempts
          """,Integer.class,digest(key));
        if(attempts>max)throw new ResponseStatusException(HttpStatus.TOO_MANY_REQUESTS);
    }
    @Transactional
    public Grant afterPassword(Identity user,String matchedHash){
        // Serialize issuance with password resets. A reset may finish during bcrypt.
        if(db.queryForList("SELECT id FROM account WHERE id=? AND password_hash=? FOR UPDATE",
                user.id(),matchedHash).isEmpty())throw new ResponseStatusException(HttpStatus.UNAUTHORIZED);
        return create(user);
    }
    Grant create(Identity user){
        String id=UUID.randomUUID().toString(), refresh=secret();
        db.update("DELETE FROM login_session WHERE deadline<=now()");
        db.update("DELETE FROM auth_rate WHERE until_at<now()-interval '1 day'");
        db.update("INSERT INTO login_session(id,owner_id,refresh_digest) VALUES(?,?,?)",id,user.id(),digest(refresh));
        return new Grant(id,refresh,user);
    }
    @Transactional
    public Grant rotate(String old){
        String next=secret(),id=UUID.randomUUID().toString();
        var rows=db.queryForList("""
            UPDATE login_session s SET id=?,refresh_digest=? FROM account a
            WHERE s.owner_id=a.id AND s.refresh_digest=? AND s.deadline>now()
            RETURNING a.id,a.role,a.display_name
            """,id,digest(next),digest(Objects.toString(old,"")));
        if(rows.isEmpty())throw new ResponseStatusException(HttpStatus.UNAUTHORIZED);
        var row=rows.getFirst();
        return new Grant(id,next,new Identity((String)row.get("id"),(String)row.get("role"),(String)row.get("display_name")));
    }
    boolean valid(String id,String subject){
        return Boolean.TRUE.equals(db.queryForObject("SELECT EXISTS(SELECT 1 FROM login_session WHERE id=? AND owner_id=? AND deadline>now())",Boolean.class,id,subject));
    }
    void revoke(String id){db.update("DELETE FROM login_session WHERE id=?",id);}
    void revokeRefresh(String token){db.update("DELETE FROM login_session WHERE refresh_digest=?",digest(token));}
}
