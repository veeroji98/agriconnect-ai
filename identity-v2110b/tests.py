import unittest,tempfile,json,base64,threading,http.server
from pathlib import Path
from urllib.parse import parse_qs,urlsplit,urlencode
from unittest.mock import patch
import identity as a
class Test(unittest.TestCase):
    def test_roles(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)
            a.credentials(p)
            conf=json.loads((p/'data/import/agri-v13-realm.json').read_text())
            self.assertFalse(conf['registrationAllowed'])
            self.assertEqual(len(set(json.loads((p/'bindings.json').read_text()).values())),3)
            browser=next(x for x in conf['clients'] if x['clientId']=='agri-browser')
            self.assertEqual(browser['redirectUris'],[a.cb])
            self.assertEqual(browser['attributes']['pkce.code.challenge.method'],'S256')
    def exercise(self,role='farmer',reuse=False):
        ctx={}
        def request(url,data=None):
            if url.startswith(a.oidc+'auth?'):
                ctx.update(parse_qs(urlsplit(url).query))
                return 200,'','<form id="kc-form-login" action="'+a.ISS+'/login-actions/authenticate?a=1"></form>'
            if 'login-actions' in url:return 302,a.cb+'?'+urlencode({'code':'test','state':ctx['state'][0]}),''
            if 'seen' in ctx and not reuse:return 400,'',''
            ctx['seen']=1
            self.assertEqual(base64.urlsafe_b64encode(a.hashlib.sha256(data['code_verifier'].encode()).digest()).decode().rstrip('='),ctx['code_challenge'][0])
            claims=dict(iss=a.ISS,sub='id',azp='agri-browser',nonce=ctx['nonce'][0],aud='agri-read',agri_roles=['agri-'+role])
            tok='x.'+base64.urlsafe_b64encode(json.dumps(claims).encode()).decode()+'.x'
            return 200,'',json.dumps(dict(access_token=tok,id_token=tok))
        a.flow(request,'farmer','sample','id')
    def test_flow(self):self.exercise()
    def test_other(self):
        with self.assertRaisesRegex(RuntimeError,'Role mismatch'):self.exercise('business')
    def test_reuse(self):
        with self.assertRaisesRegex(RuntimeError,'Reused'):self.exercise(reuse=True)
    def test_isolation(self):
        with patch.object(a,'inspect',return_value={'Internal':False}):
            with self.assertRaises(RuntimeError):a.network()
    def test_origin(self):
        with self.assertRaises(RuntimeError):a.client('127.0.0.1')('http://example.invalid')
    def test_connection(self):
        class Mock(http.server.BaseHTTPRequestHandler):
            def log_message(self,*a):pass
            def do_GET(self):
                self.send_response(200)
                self.send_header('Set-Cookie','a=b; Path=/; Secure')
                self.end_headers()
                self.wfile.write(str((self.headers.get('Cookie'),self.headers.get('Host'))).encode())
        with http.server.HTTPServer(('127.0.0.1',0),Mock) as server:
            t=threading.Thread(target=server.serve_forever,daemon=True)
            t.start()
            try:
                c=a.client('127.0.0.1',server.server_port)
                c(a.ISS+'/test')
                self.assertEqual(c(a.ISS+'/check')[2],str(('a=b','127.0.0.1:18180')))
            finally:server.shutdown()
if __name__=='__main__':unittest.main()
