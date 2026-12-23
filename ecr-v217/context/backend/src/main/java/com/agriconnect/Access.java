package com.agriconnect;

import java.io.IOException;
import java.time.Instant;
import java.util.*;

import javax.crypto.KeyGenerator;
import jakarta.servlet.*;
import jakarta.servlet.http.*;
import com.nimbusds.jose.jwk.source.ImmutableSecret;
import org.springframework.context.annotation.*;
import org.springframework.http.HttpMethod;
import org.springframework.security.authentication.UsernamePasswordAuthenticationToken;
import org.springframework.security.config.annotation.web.builders.HttpSecurity;
import org.springframework.security.config.annotation.web.configuration.EnableWebSecurity;
import org.springframework.security.config.http.SessionCreationPolicy;
import org.springframework.security.core.authority.SimpleGrantedAuthority;
import org.springframework.security.core.context.SecurityContextHolder;
import org.springframework.security.oauth2.jose.jws.MacAlgorithm;
import org.springframework.security.oauth2.jwt.*;
import org.springframework.security.web.SecurityFilterChain;
import org.springframework.security.web.authentication.AnonymousAuthenticationFilter;
import org.springframework.web.filter.OncePerRequestFilter;

@Configuration
@EnableWebSecurity
class Access {
    private final Map<String,Identity> keys=new HashMap<>();
    private final Sessions sessions;
    private final JwtEncoder encoder;
    private final JwtDecoder decoder;
    private static final String ISSUER="agriconnect-local";

    Access(Sessions sessions) throws Exception {
        this.sessions=sessions;
        for(String role:List.of("Consumer","Business","Farmer","Worker")){
            String secret=System.getenv(role.toUpperCase(Locale.ROOT)+"_KEY");
            var user=new Identity(role,role,role.equals("Farmer")?"My Farm":"Demo "+role);
            if(secret==null || secret.length()<24 || keys.put("Bearer "+secret,user)!=null)
                throw new IllegalStateException("Distinct demo keys required");
        }
        var generator=KeyGenerator.getInstance("HmacSHA256");
        generator.init(256);
        var signingKey=generator.generateKey();
        encoder=new NimbusJwtEncoder(new ImmutableSecret<>(signingKey));
        var verifier=NimbusJwtDecoder.withSecretKey(signingKey).macAlgorithm(MacAlgorithm.HS256).build();
        verifier.setJwtValidator(JwtValidators.createDefaultWithIssuer(ISSUER));
        decoder=verifier;
    }
    Identity demo(String auth){return keys.get(auth);}
    String issue(Sessions.Grant grant){
        Identity user=grant.user();
        Instant now=Instant.now(), expiry=now.plusSeconds(900);

        String id=grant.id();
        var claims=JwtClaimsSet.builder().issuer(ISSUER).subject(user.id()).audience(List.of("market"))
            .issuedAt(now).expiresAt(expiry).id(id).claim("role",user.role()).claim("display",user.displayName()).build();
        String token=encoder.encode(JwtEncoderParameters.from(JwsHeader.with(MacAlgorithm.HS256).build(),claims)).getTokenValue();

        return token;
    }
    void revoke(String header){
        if(!keys.containsKey(header)) sessions.revoke(decoder.decode(header.substring(7)).getId());
    }
    private Identity resolve(String auth){
        if(auth==null || !auth.startsWith("Bearer "))return null;
        if(keys.containsKey(auth))return keys.get(auth);
        try {
            Jwt jwt=decoder.decode(auth.substring(7));
            if(!jwt.getAudience().contains("market") || !sessions.valid(jwt.getId(),jwt.getSubject()))return null;
            return new Identity(jwt.getSubject(),jwt.getClaimAsString("role"),jwt.getClaimAsString("display"));
        } catch(JwtException | IllegalArgumentException ex){return null;}
    }
    @Bean SecurityFilterChain chain(HttpSecurity http) throws Exception {
        var filter=new OncePerRequestFilter(){
            @Override protected void doFilterInternal(HttpServletRequest req,HttpServletResponse res,FilterChain next)
                    throws ServletException,IOException{
                var user=resolve(req.getHeader("Authorization"));
                if(user!=null)SecurityContextHolder.getContext().setAuthentication(
                    new UsernamePasswordAuthenticationToken(user,null,List.of(new SimpleGrantedAuthority("ROLE_"+user.role()))));
                next.doFilter(req,res);
            }
        };
        // API credentials are explicit Authorization headers. No cookie or HTTP Basic authentication.
        return http.csrf(c->c.ignoringRequestMatchers("/api/**"))
            .sessionManagement(s->s.sessionCreationPolicy(SessionCreationPolicy.STATELESS))
            .addFilterBefore(filter,AnonymousAuthenticationFilter.class)
            .exceptionHandling(e->e.authenticationEntryPoint((q,r,x)->r.setStatus(401))
               .accessDeniedHandler((q,r,x)->r.setStatus(401)))
            .authorizeHttpRequests(a->a
                .requestMatchers(HttpMethod.POST,"/api/accounts","/api/login","/api/session","/api/refresh","/api/end-session","/api/forgot","/api/reset","/api/google","/api/google-config").permitAll()
                .requestMatchers("/api/events","/api/events/**").hasRole("Worker")
                .requestMatchers("/api/**").hasAnyRole("Farmer","Consumer","Business")
                .anyRequest().permitAll()).build();
    }
}
