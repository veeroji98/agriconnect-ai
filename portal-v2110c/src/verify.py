from realm import ROLES,ISS
import json,urllib.request as u,urllib.error,urllib.parse
class NoRedirect(u.HTTPRedirectHandler):
    def redirect_request(self,*args):return None
client=u.build_opener(u.ProxyHandler({}),NoRedirect())
def token(role,key):
    form=urllib.parse.urlencode(dict(grant_type='client_credentials',client_id='agri-'+role,client_secret=key)).encode()
    with client.open(ISS+'/protocol/openid-connect/token',form,timeout=15) as r:
        return json.load(r)['access_token']
def verify(root,expected=None):
    keys=json.loads((root/'clients.json').read_text())
    tokens={role:token(role,keys[role]) for role in (*ROLES,'observer','other')}
    total=0
    for role,path in ROLES.items():
        url='http://127.0.0.1:18130/v13/'+path
        for who in ('missing',*tokens,'write'):
            headers={} if who=='missing' else {'Authorization':'Bearer '+tokens[role if who=='write' else who]}
            request=u.Request(url,headers=headers,method='POST' if who=='write' else 'GET')
            wanted=200 if who==role else 401 if who in ('missing','other') else 405 if who=='write' else 403
            try:
                with client.open(request,timeout=15) as r:
                    code=r.status;result=json.load(r)
            except urllib.error.HTTPError as e:code=e.code
            if code!=wanted:raise RuntimeError(f'{path} / {who} expected {wanted}, received {code}')
            if code==200:
                if result.get('role')!=role.title() or type(result.get('count'))!=int:raise RuntimeError('Response mismatch')
                if expected is not None and result['count']!=expected[role]:raise RuntimeError('Gateway count mismatch')
                print('PASS',path,role,result['count'],result['resource'])
            total+=1
    print('PASS',total,'checks • three allowed reads, cross-role denials, missing credentials, wrong audience, no-role and write denials')
    browser_checks(root,expected)

def browser_checks(root,expected):
    from http.cookiejar import CookieJar,DefaultCookiePolicy
    class LabPolicy(DefaultCookiePolicy):
        def return_ok_secure(self,cookie,request):
            # Keycloak marks its loopback cookies Secure. Mirror browser loopback handling
            # only in this ephemeral verifier and only at the pinned Keycloak origin.
            if request.full_url.startswith(ISS+'/') and cookie.domain=='127.0.0.1':
                return True
            return super().return_ok_secure(cookie,request)
    from html.parser import HTMLParser
    class Form(HTMLParser):
        action=None
        def handle_starttag(self,tag,attrs):
            params=dict(attrs)
            if tag=='form' and params.get('id')=='kc-form-login':self.action=params.get('action')
    base='http://127.0.0.1:18130'
    for name,password in json.loads((root/'accounts.json').read_text()).items():
        cookies=CookieJar(policy=LabPolicy())
        browser=u.build_opener(u.ProxyHandler({}),NoRedirect(),u.HTTPCookieProcessor(cookies))
        def request(url,fields=None):
            if not (url.startswith(ISS+'/') or url.startswith(base+'/auth/')):raise RuntimeError('Unexpected login origin')
            req=u.Request(url,None if fields is None else urllib.parse.urlencode(fields).encode())
            if fields is not None:req.add_header('Origin',base if url.startswith(base+'/') else 'http://127.0.0.1:18180')
            try:
                with browser.open(req,timeout=20) as r:return r.status,r.read().decode()
            except urllib.error.HTTPError as e:return e.code,e.headers.get('Location','')
        code,auth=request(base+'/auth/login',{})
        q=urllib.parse.parse_qs(urllib.parse.urlparse(auth).query)
        if code!=303 or q.get('code_challenge_method')!=['S256'] or not all(k in q for k in ('state','nonce','code_challenge')):raise RuntimeError('PKCE start failed')
        status,page=request(auth)
        form=Form();form.feed(page)
        if status!=200 or not form.action or not form.action.startswith(ISS+'/login-actions/authenticate?'):raise RuntimeError('Unexpected Keycloak login form')
        status,callback=request(form.action,dict(username=name,password=password,credentialId=''))
        if status not in (302,303) or not callback.startswith(base+'/auth/callback?'):raise RuntimeError('Keycloak login failed for '+name)
        if request(callback)!=(303,'/auth/'):raise RuntimeError('OIDC callback failed')
        if request(callback)[0]!=400:raise RuntimeError('One-use flow validation failed')
        status,page=request(base+'/auth/')
        if status!=200 or '<h1>'+name.title()+'</h1>' not in page:raise RuntimeError('Role mismatch')
        if expected is not None and '<strong>'+str(expected[name])+'</strong>' not in page:raise RuntimeError('Portal count mismatch')
        if 'data-view=owned' not in page or (expected is not None and page.count('<div class=entry>')!=min(20,expected[name])):
            raise RuntimeError("Missing or incomplete account records")
        if 'id=drafts' not in page or 'class=metrics' not in page or '@NONCE@' in page or (expected and expected[name] and 'id=find' not in page):
            raise RuntimeError("Dashboard components missing")
        if not all(x in page for x in ['id=rail18','id=crop18','id=records','id=unit18','/auth/intelligence#research','market workspace']):raise RuntimeError('Workspace unavailable')
        print('PASS V19 dashboard and account records',name)
        action={'farmer':'Publish listing','consumer':'Reserve order','business':'Submit request'}[name]
        if 'V21.10c · Private AWS demo' not in page or 'id=join' in page:raise RuntimeError("Unexpected portal build or demo onboarding")
        if 'id=market' not in page or '<h2>'+action+'</h2>' not in page or 'Listings unavailable' in page:raise RuntimeError("Marketplace panel unavailable")
        print("PASS V19 marketplace panel",name)
        if 'id=orders' not in page or 'Local payment simulator' not in page:raise RuntimeError("Missing order timeline")
        status,insight=request(base+'/auth/intelligence')
        if status!=200 or "/auth/intelligence" not in page:raise RuntimeError("V19 access failed")
        if 'id=rail18' not in insight or 'function selectTab18' not in insight:raise RuntimeError('Missing intelligence navigation')
        status,content=request(base+"/auth/history")
        if status!=200:raise RuntimeError('History endpoint unavailable')
        history=json.loads(content)
        if history.get('role')!=name.title() or 'id=historyCrop' not in insight:raise RuntimeError('Incorrect history account')
        for row in history['rows']:
            if row['gross']!=row['fulfilled']+row['open']+row['cancelled']:raise RuntimeError('Unbalanced history')
        if name=='consumer' and expected is not None and sum(r['orders'] for r in history['rows'])!=expected[name]:
            raise RuntimeError('Consumer order count mismatch')
        print('PASS V19',name,'history •',sum(r['fulfilled'] for r in history['rows']),'kg delivered')
        if request(base+'/auth/research',{})[0]!=403:raise RuntimeError('Research CSRF check failed')
        import re
        token_match=re.search(r"'X-Agri-CSRF':'([a-zA-Z0-9_-]{43})'",insight)
        if not token_match or 'id=ragForm' not in insight:raise RuntimeError('Research controls missing')
        with browser.open(base+'/auth/intelligence',timeout=12) as page19:
            for k,v in [('X-Frame-Options','DENY'),('Cross-Origin-Resource-Policy','same-origin'),('Cache-Control','no-store'),('Permissions-Policy','camera=(), microphone=(), payment=()')]:
                if page19.headers.get(k)!=v:raise RuntimeError('Missing portal protection '+k)
        invalid=u.Request(base+'/auth/research',b'{}',headers={'Origin':base,'X-Agri-CSRF':token_match.group(1),'Content-Type':'application/json'})
        try:
            with browser.open(invalid,timeout=10):raise RuntimeError('Unexpected research media type accepted')
        except urllib.error.HTTPError as e:
            if e.code!=415:raise RuntimeError('Unexpected response for invalid media type')
        print('PASS V19 portal headers and research media type',name)
        research=u.Request(base+'/auth/research',b'How do buyer limits affect split shipments?',headers={'Origin':base,'X-Agri-CSRF':token_match.group(1),'Content-Type':'text/plain'})
        with browser.open(research,timeout=12) as response:
            evidence=json.load(response)
        if evidence['mode']!='local' or not evidence['sources'][0]['title'].startswith('Split shipment'):raise RuntimeError('Missing sources')
        print('PASS V19 authenticated retrieval and CSRF rejection',name)
        if name=="farmer":
            verify_allocation(browser,base,insight)
            for endpoint in ("outlook","quotes"):
                status,content=request(base+"/auth/"+endpoint)
                if status!=200 or not json.loads(content).get("rows"):raise RuntimeError("Missing "+endpoint)
        if 'shipmentCsv' not in insight or 'splitPlan' not in insight or 'rankOffers' not in insight or 'addOffer' not in insight or 'profitGoal' not in insight or 'goalBid' not in insight or 'minimumBid' not in insight or 'freightCost' not in insight or 'routeReturns' not in insight or 'compareMandi' not in insight or 'lookupMandi' not in insight or 'askAdvisor' not in insight or 'exportPlan' not in insight or 'pinPlan' not in insight or 'financePanel' not in insight or 'id=compareWater' not in insight or 'id=loadWeather' not in insight or 'id=applyWater' not in insight:raise RuntimeError("Weather workspace missing")
        print("PASS V19 crop intelligence and weather workspace",name)
        print('PASS order panel',name)
        kind={"farmer":"listing","consumer":"purchase","business":"procurement"}[name]
        if "Private "+kind+" drafts" not in page:raise RuntimeError("V19 draft view missing")
        print("PASS private draft view",name)
        sessions=[cookie for cookie in cookies if cookie.name=='agri_sid']
        if len(sessions)!=1 or not sessions[0].has_nonstandard_attr('HttpOnly'):raise RuntimeError('Portal cookie check failed')
        if request(base+'/auth/logout',{})!=(303,'/auth/') or '<h1>Sign in</h1>' not in request(base+'/auth/')[1]:raise RuntimeError('Portal sign-out failed')
        cookies.set_cookie(sessions[0])
        if '<h1>Sign in</h1>' not in request(base+'/auth/')[1]:raise RuntimeError('Portal session was not invalidated')
        print('PASS browser flow',name,'· S256, role summary, portal sign-out')


def verify_allocation(browser,base,insight):
    import re
    from pathlib import Path
    csrf=re.search(r"'X-Agri-CSRF':'([a-zA-Z0-9_-]{43})'",insight)
    if not csrf:raise RuntimeError('Missing planner session')
    demo=Path(__file__).with_name('demo.json').read_bytes()
    req=u.Request(base+'/auth/allocate',demo,headers={'Origin':base,'Content-Type':'application/json','X-Agri-CSRF':csrf.group(1)})
    with browser.open(req,timeout=18) as r:
        result=json.load(r)
    if result.get('unused')!=4 or result.get('water')!=3000 or [c['acres'] for c in result['rows']]!=[10,14,2]:
        raise RuntimeError('Unexpected example allocation')
    print('PASS V19 authenticated planning example • 26 allocated acres, 4 unused')

if __name__=='__main__':
    import sys
    from pathlib import Path
    try:
        verify(Path('/opt/agri219/identity/state'))
        print('PASS V21.10c all three private portal roles')
    except Exception as e:
        print('STOP',str(e)[:140] if type(e) is RuntimeError else type(e).__name__)
        sys.exit(1)
