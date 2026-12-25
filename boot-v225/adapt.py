"""Make a separate HTTPS build. Never edit the private source tree."""
import json
from pathlib import Path
app='https://app.agriconnectai.com'
auth='https://auth.agriconnectai.com'
issuer=auth+'/realms/agri-demo'
back='http://127.0.0.1:18481/realms/agri-demo/protocol/openid-connect/'
def replace(data,old,new):
    if old not in data:raise RuntimeError('V21.10c source mismatch')
    return data.replace(old,new)
def patch(path,s):
    if path.endswith('.java'):
        s=s.replace('"agri_sid"','"__Host-agri_sid"').replace('"agri_flow"','"__Host-agri_flow"')
    if path=='ReadApi.java':
        s=replace(s,'http://127.0.0.1:18180/realms/agri-v13',issuer)
        s=replace(s,'ISS+"/protocol/openid-connect/certs"','"'+back+'certs"')
        s=replace(s,'18130','18430')
        s=replace(s,'HttpClient.newBuilder()', 'HttpClient.newBuilder().version(HttpClient.Version.HTTP_1_1)')
        s=replace(s,'server.createContext("/",app::handle);','')
    if path=='security-v19/Portal.java':
        for a,b in [
            ('http://127.0.0.1:18130',app),('127.0.0.1:18130',app[8:]),('http://127.0.0.1:18180',auth),
            ('Path=/auth/; HttpOnly','Path=/; Secure; HttpOnly'),
            ('OIDC+"certs"','"'+back+'certs"'),('OIDC+"token"','"'+back+'token"'),
            ('}else if(!roles.isEmpty()){ReadApi.reply(x,403','}else{ReadApi.reply(x,403'),
            ('case "POST /auth/join" -> membership.join(x);','case "POST /auth/join" -> ReadApi.reply(x,403,"{}");'),
            ('final Map<String,Object> demoIds;', '''final Map<String,Object> demoIds;
    final ConcurrentMap<String,String> refresh=new ConcurrentHashMap<>();
    void endLogin(String sid){
        var rt=refresh.remove(sid);
        if(rt==null)return;
        try{
            var req=HttpRequest.newBuilder(URI.create("'''+back+'''logout")).timeout(Duration.ofSeconds(5))
                .header("Content-Type","application/x-www-form-urlencoded")
                .POST(HttpRequest.BodyPublishers.ofString(form(Map.of("client_id",CLIENT,"refresh_token",rt)))).build();
            api.http.send(req,HttpResponse.BodyHandlers.discarding());
        }catch(Exception e){if(e instanceof InterruptedException)Thread.currentThread().interrupt();}
    }'''),
            ('membership.close(sessions.remove(cookie(x,"__Host-agri_sid")));','membership.close(sessions.remove(cookie(x,"__Host-agri_sid")));endLogin(cookie(x,"__Host-agri_sid"));'),
            ('sessions.put(sid,new Session(selected,end,subject,random()));','sessions.put(sid,new Session(selected,end,subject,random())); if(tokens.get("refresh_token") instanceof String rt)refresh.put(sid,rt);'),
            ('sessions.values().removeIf(s->s.expires()<=now());','sessions.values().removeIf(s->s.expires()<=now());refresh.keySet().removeIf(k->!sessions.containsKey(k));')
        ]:s=replace(s,a,b)
    if path.endswith('.html'):
        s=s.replace('V21.10c · Private AWS demo','V22.4 · Invite-only demo').replace('Local demo','Invite-only demo')
    return s
def homepage(s):
    s=replace(s,'PRIVATE PREVIEW','INVITE-ONLY DEMO')
    s=replace(s,'We’re preparing the marketplace for farmers, consumers and businesses.','Explore the marketplace with a farmer, consumer or business demo account.')
    s=replace(s,'<svg viewBox','<a style="display:inline-block;position:relative;z-index:1;border-radius:10px;background:#d9ed95;color:#103e32;padding:14px 22px;font-weight:700;text-decoration:none;margin:12px 0 20px" href="'+app+'/auth/">Sign in to AgriConnect →</a><svg viewBox')
    return replace(s,'Public sign-in is coming soon.','Demo accounts only. Orders and payments are simulated.')
def narrow(data):
    c=next(c for c in data['clients'] if c['clientId']=='agri-browser')
    c.update(redirectUris=[app+'/auth/callback'],webOrigins=[app])
    data.update(realm='agri-demo',displayName='AgriConnect AI',clients=[c],registrationAllowed=False,resetPasswordAllowed=False,
        rememberMe=False,bruteForceProtected=True,sslRequired='all',ssoSessionIdleTimeout=300,ssoSessionMaxLifespan=600,
        scopeMappings=[x for x in data['scopeMappings'] if x['client']=='agri-browser'],
        users=[u for u in data['users'] if u['username'] in ('farmer','consumer','business')])
    if len(data['users'])!=3 or c['attributes']['pkce.code.challenge.method']!='S256' or c['directAccessGrantsEnabled']:raise RuntimeError('Realm mismatch')
    return data
