"""CloudFormation inline Lambda. No credentials, response bodies or addresses in alerts."""
import os,time,json,http.client,secrets,urllib.parse
from datetime import datetime
instance='i-0bd3d7e64af4bfc5d'
beat='/agriconnect/monitor228/heartbeat'
state='/agriconnect/monitor228/state'
domain='agriconnectai.com'
allowed=set('cpu memory disk resources container-inventory postgres redis kafka keycloak startup shutdown-timer backup agri-db agri210b-keycloak agri224-db agri224-keycloak'.split())|{'agri219-'+s for s in 'api inventory payment orders gateway relay consumer analytics broker redis'.split()}
def routes():
    query=urllib.parse.urlencode(dict(client_id='agri-browser',response_type='code',scope='openid',redirect_uri='https://app.agriconnectai.com/auth/callback',prompt='login',nonce=secrets.token_urlsafe(24),state=secrets.token_urlsafe(24),code_challenge=secrets.token_urlsafe(32),code_challenge_method='S256'))
    errors=[]
    for label,host,path,status,marker in [
        ('homepage',domain,'/',200,b'https://app.agriconnectai.com/auth/'),
        ('portal','app.'+domain,'/auth/',200,b'V22.4'),
        ('access','app.'+domain,'/auth/history',401,b''),
        ('admin','auth.'+domain,'/admin/',404,b''),
        ('login','auth.'+domain,'/realms/agri-demo/protocol/openid-connect/auth?'+query,200,b'kc-form-login')]:
        c=http.client.HTTPSConnection(host,timeout=5)
        try:
            c.request('GET',path)
            r=c.getresponse()
            if r.status!=status or marker not in r.read(500000):errors.append(label)
        except Exception:errors.append(label)
        finally:c.close()
    return errors
def evaluate(inst,heartbeat,now):
    if inst['State']['Name']!='running':return 'off',[]
    launched=inst['LaunchTime'].timestamp()
    if now-launched<900:return 'warming',[]
    errors=[]
    try:
        stamp=heartbeat['LastModifiedDate'].timestamp()
        data=json.loads(heartbeat['Value'])
        if stamp<launched or not 0<=now-stamp<=600:errors.append('heartbeat')
        elif data['uptime']<900 and now-stamp+data['uptime']<900:return 'warming',[]
        elif not isinstance(data['failed'],list) or not set(data['failed'])<=allowed:errors.append('invalid-sample')
        else:errors.extend(data['failed'])
    except Exception:errors.append('heartbeat')
    errors+=routes()
    return ('fault' if errors else 'healthy'),sorted(set(errors))
def advance(old,mode,bad,now):
    active=old.get('active',False)
    notice=''
    if mode in ('off','warming'):active=False
    elif mode=='healthy':
        if active:notice='RECOVERED'
        active=False
    elif old.get('mode')=='fault' and 180<=now-old.get('at',0)<=720:
        if not active:notice='ALERT'
        active=True
    return dict(at=now,mode=mode,bad=bad,active=active),notice
def handler(event,context):
    import boto3
    from botocore.config import Config
    cfg=Config(connect_timeout=3,read_timeout=6,retries={'total_max_attempts':2})
    def client(n):return boto3.client(n,config=cfg)
    def notify(title,body):
        client('sns').publish(TopicArn=os.environ['TOPIC'],Subject='AgriConnect V22.8 '+title,Message=body)
    if event.get('test') is True:
        notify('TEST','Manual delivery check from the Mumbai demo monitor. No service changes.')
        return 'Test accepted by SNS. Confirm receipt in your inbox.'
    ssm=client('ssm')
    inst=client('ec2').describe_instances(InstanceIds=[instance])['Reservations'][0]['Instances'][0]
    result=ssm.get_parameters(Names=[beat,state])
    params={p['Name']:p for p in result['Parameters']}
    old=json.loads(params[state]['Value'])
    now=int(time.time())
    mode,bad=evaluate(inst,params.get(beat),now)
    launch=int(inst['LaunchTime'].timestamp())
    if mode=='off' and old.get('mode')=='off':return 'off'
    if old.get('launch')!=launch:old={}
    if mode=='fault' and now-old.get('at',0)<180 and old.get('mode')=='fault':return old
    update,title=advance(old,mode,bad,now)
    update['launch']=launch
    if title:
        notify(title,'Mumbai demo checks: '+(', '.join(bad) or 'healthy')+'. Run bash monitor-v228/run.sh verify on your Mac. No automatic restart.')
    ssm.put_parameter(Name=state,Type='String',Tier='Standard',Overwrite=True,Value=json.dumps(update))
    return update
