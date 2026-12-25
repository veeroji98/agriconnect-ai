import admin
from urllib.parse import urlsplit,parse_qs
from pathlib import Path
import uuid,os
web=Path('../release-v380/web')
subject=str(uuid.uuid4())
def fixture(page):
    phase=[0]
    def mock(route):
        if route.request.url=='https://auth.agriconnectai.com/fixture':
            return route.fulfill(body='<meta http-equiv="refresh" content="1;url=https://app.agriconnectai.com/join/">',content_type='text/html')
        path=urlsplit(route.request.url).path
        if path=='/join/api':
            op=parse_qs(route.request.post_data)['action'][0]
            data={'me':'tester\n'+'a'*64+'\nFarmer\nVegetables\nTelugu','board':'Farmer\nrev','market':'Farmer\nmember\t'+subject+'\t\t\t\t0\tadmin\toff'}[op]
            return route.fulfill(body=data,content_type='text/plain')
        if path=='/join/' and phase[0]==0:
            phase[0]=1
            return route.fulfill(body='<meta http-equiv="refresh" content="1;url=https://auth.agriconnectai.com/fixture">',content_type='text/html')
        if path=='/join/':
            return route.fulfill(body=(web/'index.html').read_text(),content_type='text/html',headers={'Content-Security-Policy':"default-src 'none'; style-src 'self'; script-src 'self'; connect-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'none'"})
        if path in ('/join/ui.js','/join/ui.css'):return route.fulfill(path=web/path.split('/')[-1])
        return route.abort()
    page.context.route('**/*',mock)
with admin.sync_playwright() as pw,pw.chromium.launch(executable_path=os.getenv('LOCAL_TEST_CHROMIUM')) as b:
    for flag in (False,True):
        if admin.identify(b,flag,fixture)!=subject:raise RuntimeError()
print('PASS offline V38 DOM, member identity and operator panel. No AWS changes.')
