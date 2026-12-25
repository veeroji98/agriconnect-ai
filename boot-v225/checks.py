import time,socket,json,http.client,urllib.request as u,urllib.error,urllib.parse
from html.parser import HTMLParser
from http.cookiejar import CookieJar
from adapt import app,auth,issuer

def check(ok,msg):
    if not ok:raise RuntimeError(msg)
def timed(client,jar,role,label,url,fields=None,origin=None):
    # Never log a submitted URL, form body, cookie, redirect value, or exception text.
    check(url.startswith((app+'/auth/',issuer+'/')),'Unexpected login target')
    dest=urllib.parse.urlsplit(url)
    check(not dest.fragment and dest.netloc in (app[8:],auth[8:]),'Unexpected origin')
    body=None if fields is None else urllib.parse.urlencode(fields).encode()
    req=u.Request(url,body)
    if fields is not None:
        req.add_header('Origin',origin or (app if dest.netloc==app[8:] else auth))
        req.add_header('Content-Type','application/x-www-form-urlencoded')
    jar.add_cookie_header(req)
    start=time.monotonic()
    phase='connect'
    conn=client(dest.hostname,timeout=6)
    try:
        conn.connect()
        conn.sock.settimeout(45 if label in ('form','credentials','dashboard','callback') else 20)
        phase='send'
        conn.request(req.get_method(),req.selector,body,dict(req.header_items(),Connection='close'))
        phase='headers'
        with conn.getresponse() as r:
            phase='body'
            jar.extract_cookies(r,req)
            status=r.status
            content=r.read(2000001)
            check(len(content)<=2000000,'Oversize response '+label)
            value=r.getheader('Location','') if status>=300 else content.decode()
        print('PASS HTTP response',role,label,status,round(time.monotonic()-start,2),'s',flush=True)
        return status,value
    except Exception as e:
        raise RuntimeError('%s %s %s %s after %.1fs'%(role,label,phase,type(e).__name__,time.monotonic()-start)) from None
    finally:conn.close()

def keys():
    conn=http.client.HTTPConnection('127.0.0.1',18481,timeout=6)
    try:
        conn.request('GET','/realms/agri-demo/protocol/openid-connect/certs')
        with conn.getresponse() as r:
            check(r.status==200 and json.loads(r.read(100000)).get('keys'),'Private JWKS not ready')
    finally:conn.close()
class Form(HTMLParser):
    action=None
    def handle_starttag(self,tag,attrs):
        attrs=dict(attrs)
        if tag=='form' and attrs.get('id')=='kc-form-login':self.action=attrs.get('action')
def outside():
    for host,path,code,content in [
        ('agriconnectai.com','/',200,app+'/auth/'),
        (app[8:],'/auth/',200,'V22.4'),
        (app[8:],'/v13/inventory',404,''),
        (app[8:],'/auth/history',401,''),
        (auth[8:],'/admin/',404,''),
        (auth[8:],'/realms/master/',404,''),
        (auth[8:],'/realms/agri-demo/protocol/openid-connect/token',404,'')]:
        c=http.client.HTTPSConnection(host,timeout=12)
        try:
            c.request('GET',path)
            r=c.getresponse()
            check(r.status==code and content.encode() in r.read(),host+path+' returned '+str(r.status)+' or missing marker')
            print('PASS TLS',host,path,code)
        finally:c.close()
def verify_roles(folder):
    outside()
    accounts=json.loads((folder/'accounts.json').read_text())
    check(set(accounts)=={'farmer','consumer','business'},'Check role inventory')
    for role,password in accounts.items():
        jar=CookieJar()
        def request(label,url,fields=None,origin=None):
            return timed(http.client.HTTPSConnection,jar,role,label,url,fields,origin)
        check(request('origin-denial',app+'/auth/login',{},'https://invalid.example')[0]==403,'Foreign origin accepted')
        status,location=request('login',app+'/auth/login',{})
        q=urllib.parse.parse_qs(urllib.parse.urlsplit(location).query)
        check(status==303 and location.startswith(issuer+'/protocol/openid-connect/auth?') and q.get('redirect_uri')==[app+'/auth/callback'] and q.get('code_challenge_method')==['S256'] and all(q.get(k) for k in ('code_challenge','nonce','state')),'PKCE redirect')
        status,body=request('form',location)
        form=Form();form.feed(body)
        check(status==200 and form.action and form.action.startswith(issuer+'/login-actions/authenticate?'),'Check Keycloak form '+str(status))
        status,cb=request('credentials',form.action,dict(username=role,password=password,credentialId=''))
        check(status in (302,303) and cb.startswith(app+'/auth/callback?'),'Check Keycloak sign-in '+str(status))
        check(request('callback',cb)==(303,'/auth/'),'Callback failed')
        check(request('replay',cb)[0]==400,'Callback replay accepted')
        status,page=request('dashboard',app+'/auth/')
        check(status==200 and '<h1>'+role.title()+'</h1>' in page and 'data-view=owned' in page and 'Listings unavailable' not in page,'Dashboard '+role)
        check(request('csrf',app+'/auth/research',{})[0]==403,'CSRF rejection')
        check(request('intelligence',app+'/auth/intelligence')[0]==200,'Intelligence page')
        status,body=request('history',app+'/auth/history')
        check(status==200 and json.loads(body)['role']==role.title(),'History role mismatch')
        sid=next((c for c in jar if c.name=='__Host-agri_sid'),None)
        check(sid is not None,'Missing session cookie '+role)
        check(sid.secure and not sid.domain_specified and sid.path=='/' and sid.has_nonstandard_attr('HttpOnly') and sid.get_nonstandard_attr('SameSite')=='Lax','Session cookie')
        check(request('logout',app+'/auth/logout',{})==(303,'/auth/'),'Logout failed')
        jar.set_cookie(sid)
        check(request('expired-cookie',app+'/auth/history')[0]==401,'Logged out cookie still valid')
        print('PASS',role,'S256, callback, dashboard, history, CSRF and portal logout',flush=True)
    print('PASS V22.4 all three invite-only roles',flush=True)
