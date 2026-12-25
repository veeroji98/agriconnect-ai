import json,sys,subprocess,unittest,datetime
from pathlib import Path
from unittest.mock import patch,Mock
sys.path.insert(0,str(Path(__file__).resolve().parent))
import agent as a,observer as o,make,manage
class Test(unittest.TestCase):
    def setUp(self):
        self.now=10000
        self.inst={'State':{'Name':'running'},'LaunchTime':self.date(7000)}
        self.hb={'LastModifiedDate':self.date(9900),'Value':json.dumps(dict(uptime=2800,failed=[]))}
        p=patch.object(o,'routes',return_value=[])
        self.routes=p.start()
        self.addCleanup(p.stop)
    def date(self,t):return datetime.datetime.fromtimestamp(t,datetime.timezone.utc)
    def check(self):return o.evaluate(self.inst,self.hb,self.now)
    def test_stopped(self):
        for st in ['stopping','stopped','pending','shutting-down']:
            self.inst['State']['Name']=st
            self.assertEqual(self.check(),('off',[]))
        self.routes.assert_not_called()
    def test_warmup(self):
        self.inst['LaunchTime']=self.date(9500)
        self.assertEqual(self.check(),('warming',[]))
        self.routes.assert_not_called()
    def test_reboot(self):
        self.hb['Value']='{"uptime":90,"failed":["startup"]}'
        self.assertEqual(self.check(),('warming',[]))
    def test_missing(self):
        self.hb=None
        self.assertEqual(self.check(),('fault',['heartbeat']))
    def test_stale(self):
        self.hb['LastModifiedDate']=self.date(9300)
        self.assertEqual(self.check(),('fault',['heartbeat']))
    def test_healthy(self):self.assertEqual(self.check(),('healthy',[]))
    def test_public_failure(self):
        self.routes.return_value=['login']
        self.assertEqual(self.check(),('fault',['login']))
    def test_injection(self):
        self.hb['Value']='{"uptime":1800,"failed":["fake message"]}'
        self.assertEqual(self.check(),('fault',['invalid-sample']))
    def test_alerts(self):
        old={}
        for i,(mode,title) in enumerate([('fault',''),('fault','ALERT'),('fault',''),('healthy','RECOVERED'),('healthy','')]):
            old,result=o.advance(old,mode,['redis'] if mode=='fault' else [],self.now+i*300)
            self.assertEqual(result,title)
    def test_off_no_recovery(self):
        s,t=o.advance({'active':True},'off',[],self.now)
        self.assertFalse(s['active'])
        self.assertEqual(t,'')
    def test_host(self):
        with patch.object(a,'containers',return_value={n:True for n in a.names+a.extra}),patch.object(a,'run',side_effect=['1','PONG','broker:9092','active','active']),patch.object(a,'load',return_value={'cpu':90,'memory':55,'disk':9}),patch.object(a,'signing',return_value=True),patch.object(a,'backups',return_value=False):
            self.assertEqual(a.sample()['failed'],['backup','cpu'])
        self.assertEqual(len(a.names),12)
        self.assertTrue(set(a.names+a.extra)<=o.allowed)
    def test_bad_backup(self):
        with patch.object(a,'active',return_value=True),patch.object(a,'run',return_value='Result=exit-code'):
            self.assertFalse(a.backups())
    def test_new_backup(self):
        with patch.object(a,'active',return_value=True),patch.object(a,'run',return_value='Result=success\nExecMainStartTimestampMonotonic=0\nActiveState=inactive'),patch.object(a.time,'time',return_value=self.now),patch.object(a,'aws',return_value={'Contents':[{'Size':232,'LastModified':self.date(9800).isoformat()}]}):
            self.assertTrue(a.backups())
    def test_setup(self):
        for action in ['install','preflight','status','verify','probe','disable']:
            lines=manage.commands(action)
            self.assertLess(len(json.dumps(lines)),28500)
            subprocess.run(['sh','-n'],input='\n'.join(lines),text=True,check=True)
    def test_template(self):
        t=json.loads(Path('AgriMonitor228.json').read_text())
        self.assertEqual(t,make.build())
        self.assertNotIn('StopInstances',str(t))
        self.assertNotIn('StartInstances',str(t))
        self.assertNotIn('SendCommand',str(t))
        self.assertEqual(t['Resources']['Clock']['Properties']['ScheduleExpression'],'rate(5 minutes)')
        compile(t['Resources']['Observer']['Properties']['Code']['ZipFile'],'index.py','exec')
    def test_handler(self):
        import types,os
        fake=Mock()
        fake.describe_instances.return_value={'Reservations':[{'Instances':[self.inst]}]}
        state={'mode':'pending'}
        def params(**kw):
            return {'Parameters':[dict(self.hb,Name=o.beat),dict(Name=o.state,Value=json.dumps(state))]}
        fake.get_parameters.side_effect=params
        self.routes.return_value=['portal']
        with patch.dict(sys.modules,{'boto3':types.SimpleNamespace(client=lambda *x,**kw:fake),'botocore':Mock(),'botocore.config':Mock()}),patch.dict(os.environ,TOPIC='test'),patch.object(o.time,'time',side_effect=[10000,10300,10600]):
            state=o.handler({},None)
            fake.publish.assert_not_called()
            state=o.handler({},None)
            self.assertTrue(state['active'])
            self.routes.return_value=[]
            self.hb['LastModifiedDate']=self.date(10590)
            state=o.handler({},None)
            self.assertEqual(state['mode'],'healthy')
            self.assertEqual(fake.publish.call_count,2)
            o.handler({'test':True},None)
            self.assertEqual(fake.publish.call_count,3)
if __name__=='__main__':
    unittest.main()
