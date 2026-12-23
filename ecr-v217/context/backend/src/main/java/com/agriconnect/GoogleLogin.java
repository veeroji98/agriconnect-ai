package com.agriconnect;

import java.util.*;
import org.springframework.http.HttpStatus;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.security.oauth2.jwt.*;
import org.springframework.web.bind.annotation.*;
import org.springframework.web.server.ResponseStatusException;

@RestController
class GoogleLogin {
    record Request(String credential,String role){}
    static final String CLIENT=System.getenv().getOrDefault("GOOGLE_CLIENT_ID","").strip();
    static final JwtDecoder DECODER=CLIENT.isEmpty()?null:NimbusJwtDecoder
        .withJwkSetUri("https://www.googleapis.com/oauth2/v3/certs").build();

    @PostMapping("/api/google-config")
    public Map<String,String> config(){return Map.of("clientId",CLIENT);}
    static Identity authenticate(Request r,JdbcTemplate db){
        if(DECODER==null)throw new ResponseStatusException(HttpStatus.SERVICE_UNAVAILABLE);
        if(r.credential()==null||r.role()==null||!Set.of("Consumer","Business","Farmer").contains(r.role()))
            throw new ResponseStatusException(HttpStatus.BAD_REQUEST);
        Jwt t;
        try{t=DECODER.decode(r.credential());}
        catch(JwtException ex){throw new ResponseStatusException(HttpStatus.UNAUTHORIZED);}
        if(!"https://accounts.google.com".equals(t.getClaimAsString("iss")) ||
            t.getAudience()==null||!t.getAudience().contains(CLIENT)||t.getExpiresAt()==null||
            t.getSubject()==null||t.getSubject().isBlank()||!Boolean.TRUE.equals(t.getClaim("email_verified"))||
            t.getClaimAsString("email")==null)throw new ResponseStatusException(HttpStatus.UNAUTHORIZED);
        String email=t.getClaimAsString("email").toLowerCase(Locale.ROOT);
        String name=Objects.toString(t.getClaimAsString("name"),"Grower");
        db.update("""
            INSERT INTO account(id,email,display_name,role,password_hash,verified,google_subject)
            VALUES(?,?,?,?,'disabled',true,?) ON CONFLICT DO NOTHING
            """,UUID.randomUUID().toString(),email,name,r.role(),t.getSubject());
        var rows=db.queryForList("SELECT * FROM account WHERE google_subject=?",t.getSubject());
        if(rows.isEmpty())throw new ResponseStatusException(HttpStatus.CONFLICT);
        var row=rows.getFirst();
        return new Identity((String)row.get("id"),(String)row.get("role"),(String)row.get("display_name"));
    }
}
