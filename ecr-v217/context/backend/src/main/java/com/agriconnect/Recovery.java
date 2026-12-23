package com.agriconnect;

import java.nio.file.*;
import java.nio.file.attribute.PosixFilePermissions;
import java.nio.charset.StandardCharsets;
import java.util.*;
import java.io.IOException;
import org.springframework.http.HttpStatus;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.security.core.annotation.AuthenticationPrincipal;
import org.springframework.security.crypto.bcrypt.BCryptPasswordEncoder;
import org.springframework.transaction.annotation.Transactional;
import org.springframework.web.bind.annotation.*;
import org.springframework.web.server.ResponseStatusException;

@RestController
@RequestMapping("/api")
class Recovery {
    record Form(String email,String code,String password){}
    final JdbcTemplate db;
    final Sessions sessions;
    Recovery(JdbcTemplate db,Sessions sessions){this.db=db;this.sessions=sessions;}

    // A private on-disk mailbox for the local interview lab only.
    private void deliver(String id,String address,String purpose){
        String code=Sessions.secret();
        db.update("""
            INSERT INTO account_action(owner_id,purpose,digest) VALUES(?,?,?)
            ON CONFLICT(owner_id,purpose) DO UPDATE SET digest=excluded.digest,expires=excluded.expires
            """,id,purpose,Sessions.digest(code));
        try {
            var dir=Path.of(System.getenv().getOrDefault("AGRI_MAILBOX",".local/mailbox"));
            Files.createDirectories(dir,PosixFilePermissions.asFileAttribute(PosixFilePermissions.fromString("rwx------")));
            var file=Files.createTempFile(dir,purpose+"-",".txt",PosixFilePermissions.asFileAttribute(PosixFilePermissions.fromString("rw-------")));
            Files.writeString(file,"Local demo only · "+purpose+" · "+address+"\nExpires in 15 minutes. Use the newest code.\n"+code+"\n");
        }catch(IOException ex){throw new ResponseStatusException(HttpStatus.SERVICE_UNAVAILABLE);}
    }
    @PostMapping("/forgot")
    @ResponseStatus(HttpStatus.ACCEPTED)
    public void forgot(@RequestBody Form form){
        String email=Objects.toString(form.email(),"").strip().toLowerCase(Locale.ROOT);
        sessions.limit("forgot",30);sessions.limit("forgot:"+email,3);
        var rows=db.queryForList("SELECT id FROM account WHERE email=? AND google_subject IS NULL",email);
        if(!rows.isEmpty())deliver((String)rows.getFirst().get("id"),email,"reset");
    }
    @PostMapping("/verification")
    @ResponseStatus(HttpStatus.ACCEPTED)
    public void send(@AuthenticationPrincipal Identity user){
        sessions.limit("verify:"+user.id(),3);
        var rows=db.queryForList("SELECT email FROM account WHERE id=? AND email IS NOT NULL AND NOT verified",user.id());
        if(rows.isEmpty())throw new ResponseStatusException(HttpStatus.CONFLICT);
        deliver(user.id(),(String)rows.getFirst().get("email"),"verify");
    }
    @PostMapping("/verify")
    @Transactional
    @ResponseStatus(HttpStatus.NO_CONTENT)
    public void verify(@AuthenticationPrincipal Identity user,@RequestBody Form form){
        if(db.update("DELETE FROM account_action WHERE owner_id=? AND purpose='verify' AND digest=? AND expires>now()",
            user.id(),Sessions.digest(Objects.toString(form.code(),"").strip()))!=1)throw new ResponseStatusException(HttpStatus.BAD_REQUEST);
        db.update("UPDATE account SET verified=true WHERE id=?",user.id());
    }
    @PostMapping("/reset")
    @Transactional
    @ResponseStatus(HttpStatus.NO_CONTENT)
    public void reset(@RequestBody Form form){
        if(form.password()==null||form.password().isBlank()||form.password().length()<12||form.password().getBytes(StandardCharsets.UTF_8).length>72)
            throw new ResponseStatusException(HttpStatus.BAD_REQUEST);
        var rows=db.queryForList("DELETE FROM account_action WHERE purpose='reset' AND digest=? AND expires>now() RETURNING owner_id",
            Sessions.digest(Objects.toString(form.code(),"").strip()));
        if(rows.isEmpty())throw new ResponseStatusException(HttpStatus.BAD_REQUEST);
        String id=(String)rows.getFirst().get("owner_id");
        db.update("UPDATE account SET password_hash=? WHERE id=?",new BCryptPasswordEncoder(12).encode(form.password()),id);
        db.update("DELETE FROM login_session WHERE owner_id=?",id);
    }
}
