import secrets,json,uuid
from pathlib import Path
ISS='http://127.0.0.1:18180/realms/agri-v13'
ROLES={'farmer':'inventory','consumer':'purchases','business':'procurement'}
def mapper(name,provider,config):
    return dict(name=name,protocol='openid-connect',protocolMapper=provider,config=config)
def generate(root):
    clients=[];users=[];keys={}
    for role in (*ROLES,'observer','other'):
        cid='agri-'+role
        keys[role]=secrets.token_hex(32)
        audience='different-api' if role=='other' else 'agri-read'
        maps=[mapper('read-audience','oidc-audience-mapper',{'included.custom.audience':audience,'access.token.claim':'true','id.token.claim':'false'}),
              mapper('agri-roles','oidc-usermodel-realm-role-mapper',{'claim.name':'agri_roles','jsonType.label':'String','multivalued':'true','access.token.claim':'true','id.token.claim':'false','userinfo.token.claim':'false'})]
        clients.append(dict(clientId=cid,secret=keys[role],clientAuthenticatorType='client-secret',enabled=True,protocol='openid-connect',
            publicClient=False,standardFlowEnabled=False,directAccessGrantsEnabled=False,implicitFlowEnabled=False,
            serviceAccountsEnabled=True,fullScopeAllowed=False,defaultClientScopes=[],optionalClientScopes=[],protocolMappers=maps))
        users.append(dict(username='service-account-'+cid,enabled=True,serviceAccountClientId=cid,
            realmRoles=['agri-'+role] if role in ROLES else []))
    scopes=[dict(client='agri-'+r,roles=['agri-'+r]) for r in ROLES]
    scopes.append(dict(client='agri-browser',roles=['agri-'+r for r in ROLES]))
    clients.append(dict(clientId='agri-browser',enabled=True,protocol='openid-connect',publicClient=True,
        standardFlowEnabled=True,directAccessGrantsEnabled=False,implicitFlowEnabled=False,
        serviceAccountsEnabled=False,fullScopeAllowed=False,defaultClientScopes=[],optionalClientScopes=[],
        redirectUris=['http://127.0.0.1:18130/auth/callback'],
        attributes={'pkce.code.challenge.method':'S256'},
        protocolMappers=clients[0]['protocolMappers']+[mapper('browser-subject','oidc-sub-mapper',{'access.token.claim':'true','introspection.token.claim':'true'})]))
    accounts={};bindings={}
    for r in ROLES:
        pwd=secrets.token_urlsafe(16)
        accounts[r]=pwd
        bindings[r]=str(uuid.uuid4())
        users.append(dict(id=bindings[r],username=r,enabled=True,firstName='Demo',lastName=r.title(),email=r+'@example.invalid',
            emailVerified=True,realmRoles=['agri-'+r],credentials=[dict(type='password',value=pwd,temporary=False)]))
    (root/'accounts.json').write_text(json.dumps(accounts))
    (root/"bindings.json").write_text(json.dumps(bindings))
    data=dict(scopeMappings=scopes,realm='agri-v13',enabled=True,sslRequired='external',registrationAllowed=False,passwordPolicy="length(12)",bruteForceProtected=True,accessTokenLifespan=180,
              roles={'realm':[dict(name='agri-'+r) for r in ROLES]},clients=clients,users=users)
    path=root/'data/import/agri-v13-realm.json'
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(data))
    (root/'clients.json').write_text(json.dumps(keys))
