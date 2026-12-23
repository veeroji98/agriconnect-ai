package com.agriconnect;

import java.util.*;
import java.nio.charset.StandardCharsets;
import org.springframework.http.*;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.security.crypto.bcrypt.BCryptPasswordEncoder;
import org.springframework.web.bind.annotation.*;
import org.springframework.web.server.ResponseStatusException;

@RestController
@RequestMapping("/api")
class Accounts {
    record Credentials(String email,String password,String name,String role){}
    private final JdbcTemplate db;
    private final Access access;
    private final Sessions sessions;
    private final BCryptPasswordEncoder hashes=new BCryptPasswordEncoder(12);
    private final String dummy=hashes.encode(UUID.randomUUID().toString());
    Accounts(JdbcTemplate db,Access access,Sessions sessions){this.db=db;this.access=access;this.sessions=sessions;}

    private String email(Credentials c){
        String email=Objects.toString(c.email(),"").strip().toLowerCase(Locale.ROOT);
        if(email.length()>254 || !email.matches("[^@\\s]+@[^@\\s]+\\.[^@\\s]+") ||
            c.password()==null || c.password().isBlank() || c.password().length()<12 ||
            c.password().getBytes(StandardCharsets.UTF_8).length>72)
            throw new ResponseStatusException(HttpStatus.BAD_REQUEST);
        return email;
    }
    private ResponseEntity<Map<String,String>> session(Identity user){
        return grant(sessions.create(user));
    }
    private ResponseEntity<Map<String,String>> grant(Sessions.Grant g){
        return ResponseEntity.ok().cacheControl(CacheControl.noStore()).body(Map.of("token",access.issue(g),"refresh",g.refresh()));
    }
    record Refresh(String refresh){}
    @PostMapping("/refresh")
    public ResponseEntity<Map<String,String>> renew(@RequestBody Refresh r){return grant(sessions.rotate(r.refresh()));}
    @PostMapping("/end-session")
    @ResponseStatus(HttpStatus.NO_CONTENT)
    public void end(@RequestBody Refresh r){if(r.refresh()!=null)sessions.revokeRefresh(r.refresh());}
    @PostMapping("/google")
    public ResponseEntity<Map<String,String>> google(@RequestBody GoogleLogin.Request request){
        sessions.limit("google",20);
        return session(GoogleLogin.authenticate(request,db));
    }
    @PostMapping("/accounts")
    public ResponseEntity<Map<String,String>> register(@RequestBody Credentials c){
        String address=email(c);
        sessions.limit("register",30);
        String name=Objects.toString(c.name(),"").strip();
        if(name.length()<2||name.length()>60||c.role()==null||!Set.of("Farmer","Consumer","Business").contains(c.role()))
            throw new ResponseStatusException(HttpStatus.BAD_REQUEST);
        String id=UUID.randomUUID().toString();
        int count=db.update("INSERT INTO account(id,email,display_name,role,password_hash) VALUES(?,?,?,?,?) ON CONFLICT(email) DO NOTHING",
            id,address,name,c.role(),hashes.encode(c.password()));
        if(count==0)throw new ResponseStatusException(HttpStatus.CONFLICT);
        return session(new Identity(id,c.role(),name));
    }
    @PostMapping("/login")
    public ResponseEntity<Map<String,String>> login(@RequestBody Credentials c){
        String address=email(c);
        sessions.limit("all-logins",60);
        sessions.limit("login:"+address,5);
        var rows=db.queryForList("SELECT * FROM account WHERE email=? AND google_subject IS NULL",address);
        String hash=rows.isEmpty()?dummy:(String)rows.getFirst().get("password_hash");
        if(!hashes.matches(c.password(),hash)||rows.isEmpty())throw new ResponseStatusException(HttpStatus.UNAUTHORIZED);
        var row=rows.getFirst();
        return grant(sessions.afterPassword(new Identity((String)row.get("id"),(String)row.get("role"),(String)row.get("display_name")),hash));
    }
    @PostMapping("/session")
    public ResponseEntity<Map<String,String>> demo(@RequestHeader("Authorization") String auth){
        sessions.limit("demo",30);
        var user=access.demo(auth);
        if(user==null||user.role().equals("Worker"))throw new ResponseStatusException(HttpStatus.UNAUTHORIZED);
        return session(user);
    }
    @DeleteMapping("/session")
    @ResponseStatus(HttpStatus.NO_CONTENT)
    public void logout(@RequestHeader("Authorization") String auth){access.revoke(auth);}
}
