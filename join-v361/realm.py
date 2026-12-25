import urllib.parse as parse,urllib.request as net,urllib.error as err,json,secrets
name='agri-members'
origin='https://auth.agriconnectai.com'
app='https://app.agriconnectai.com'
issuer=origin+'/realms/'+name
cb=app+'/join/callback'
oidc='/protocol/openid-connect/'
client='agri-member'
def clients(secret):
    common=dict(enabled=True,protocol='openid-connect',implicitFlowEnabled=False,directAccessGrantsEnabled=False)
    browser=dict(**common,clientId=client,publicClient=True,standardFlowEnabled=True,serviceAccountsEnabled=False,fullScopeAllowed=False,
        redirectUris=[cb],webOrigins=[app],attributes={'pkce.code.challenge.method':'S256'})
    return browser,dict(**common,clientId='member-provision',clientAuthenticatorType='client-secret',secret=secret,publicClient=False,
                serviceAccountsEnabled=True,standardFlowEnabled=False,fullScopeAllowed=False)
def realm(secret):
    browser,worker=clients(secret)
    return dict(realm=name,displayName='AgriConnect members',enabled=True,attributes={'frontendUrl':origin},sslRequired='external',
        registrationAllowed=False,resetPasswordAllowed=False,loginWithEmailAllowed=False,editUsernameAllowed=False,
        bruteForceProtected=True,failureFactor=5,rememberMe=False,passwordPolicy='length(15)',accessTokenLifespan=300,
        ssoSessionIdleTimeout=900,ssoSessionMaxLifespan=1800,clients=[browser])
class Fixed(net.HTTPRedirectHandler):
    def redirect_request(self,*a):return None
op=net.build_opener(net.ProxyHandler({}),Fixed())
def check(ok,msg):
    if not ok:raise RuntimeError(msg)
def provision(base,admin,password,secret,create,first=False):
    def req(path,data=None,token=None,method=None):
        headers={'Host':'127.0.0.1:18180'}
        if token:headers['Authorization']='Bearer '+token
        if isinstance(data,(dict,list)):
            data=json.dumps(data).encode()
            headers['Content-Type']='application/json'
        try:
            with op.open(net.Request(base+path,data=data,headers=headers,method=method),timeout=15) as r:
                return json.loads(r.read() or b'null')
        except err.HTTPError as e:
            if e.code==404 and method is None and data is None:return None
            raise RuntimeError('Keycloak operation '+str(e.code)+' '+path.split('?')[0][:42]) from None
    access=req('/realms/master'+oidc+'token',parse.urlencode(dict(client_id='admin-cli',grant_type='password',username=admin,password=password)).encode())['access_token']
    def api(path,body=None):return req('/admin/realms/'+name+path,body,access)
    current=api('')
    check(not first or current is None,'Member realm already exists without local key')
    if current is None:
        check(create,'Member realm missing')
        req('/admin/realms',realm(secret),access)
        current=api('')
    check(current['attributes'].get('frontendUrl','').rstrip('/')==origin and current['bruteForceProtected'] and not current['registrationAllowed'] and current['enabled'],'Realm drift')
    browser,=api('/clients?clientId='+client)
    check(browser['redirectUris']==[cb] and browser['publicClient'] and browser['standardFlowEnabled'] and not browser['directAccessGrantsEnabled'] and not browser['implicitFlowEnabled'] and browser['attributes'].get('pkce.code.challenge.method')=='S256','Client drift')
    if not api('/clients?clientId=member-provision') and create:
        api('/clients',clients(secret)[1])
    provisioner,=api('/clients?clientId=member-provision')
    p='/clients/'+provisioner['id']
    check(not provisioner['publicClient'] and not provisioner['standardFlowEnabled'] and not provisioner['directAccessGrantsEnabled'] and provisioner['serviceAccountsEnabled'] and api(p+'/client-secret')['value']==secret,'Provisioner drift')
    scope,=[v for v in api('/client-scopes') if v['name']=='kc-admin-api']
    if not any(v['id']==scope['id'] for v in api(p+'/default-client-scopes')):
        check(create,'Missing admin API scope')
        req('/admin/realms/'+name+p+'/default-client-scopes/'+scope['id'],None,access,'PUT')
    user=api(p+'/service-account-user')
    mgmt,=api('/clients?clientId=realm-management')
    roles='/users/'+user['id']+'/role-mappings/clients/'+mgmt['id']
    if not api(roles) and create:
        api(roles,[api('/clients/'+mgmt['id']+'/roles/manage-users')])
    check([v['name'] for v in api(roles)]==['manage-users'],'Check member provisioning role')
    scopes=p+'/scope-mappings/clients/'+mgmt['id']
    if not api(scopes) and create:api(scopes,api(roles))
    check(not provisioner['fullScopeAllowed'] and [v['name'] for v in api(scopes)]==['manage-users'],'Provisioner scope drift')
    doc=req('/realms/'+name+'/.well-known/openid-configuration')
    check(doc['issuer']==issuer and doc['authorization_endpoint']==issuer+oidc+'auth','Unexpected member issuer')
    print('PASS isolated member realm, scoped client, issuer and S256')
