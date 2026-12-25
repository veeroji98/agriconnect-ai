import http.client,shutil,sys,os,subprocess,base64,json,tempfile,time
from urllib.parse import urlsplit
from pathlib import Path
from playwright.sync_api import sync_playwright
app='https://app.agriconnectai.com'
auth='https://auth.agriconnectai.com'
def check(ok,msg):
    if not ok:raise RuntimeError(msg)
def stage(role,label):
    print('CHECK',role,label,flush=True)
def login(page,role,secret):
    stage(role,'portal welcome')
    res=page.goto(app+'/auth/',wait_until='domcontentloaded')
    check(res and res.status==200 and page.url==app+'/auth/','Welcome page unavailable')
    stage(role,'continue to Keycloak')
    button=page.locator('#welcome235 form[method="post"][action="/auth/login"] button:visible').filter(has_text='Continue with Keycloak')
    button.wait_for(state='visible')
    check(button.count()==1 and button.is_enabled(),'Expected one enabled welcome button')
    stage(role,'click visible welcome button')
    button.click()
    stage(role,'await Keycloak redirect')
    page.wait_for_url(auth+'/realms/agri-demo/**',wait_until='domcontentloaded')
    stage(role,'Keycloak form')
    form=page.locator('form:has(input[name="password"])')
    form.wait_for(state='visible')
    def validate():
        check(page.url.startswith(auth+'/realms/agri-demo/'),'Unexpected identity provider')
        action=form.get_attribute('action')
        check(action and action.startswith(auth+'/realms/agri-demo/login-actions/authenticate?') and (form.get_attribute('method') or '').lower()=='post','Unexpected sign-in target')
    validate()
    stage(role,'username and password fields')
    form.locator('input[name=username]').fill(role)
    field=form.locator('input[name=password]')
    field.wait_for()
    stage(role,'retrieve current demo invitation')
    value=secret()
    validate()
    field.fill(value)
    del value
    stage(role,'submit sign-in once')
    submit=form.locator('#kc-login')
    if not submit.count():submit=form.locator('[type=submit]:visible')
    validate()
    submit.click()
    stage(role,'return to dashboard')
    if page.url.startswith(auth+'/') and page.locator('#input-error:visible,.alert-error:visible').count():
        raise RuntimeError('Keycloak rejected login. No retry.')
    page.wait_for_url(app+'/auth/',wait_until='domcontentloaded')
    page.locator('h1').filter(has_text=role.title()).first.wait_for(state='attached')
    print('PASS browser dashboard',role,flush=True)
def observe(resp):
    u=urlsplit(resp.url)
    routes={'/auth/':'portal','/auth/login':'login','/auth/callback':'callback','/auth/intelligence':'intelligence','/auth/allocate':'exchange','/realms/agri-demo/protocol/openid-connect/auth':'Keycloak form','/realms/agri-demo/login-actions/authenticate':'Keycloak submit'}
    if u.path in routes and resp.request.resource_type in ('document','fetch'):
        print('HTTP',routes[u.path],resp.status,flush=True)
def run(port=None,password=None):
    with sync_playwright() as pw:
        binary=shutil.which('chromium') or shutil.which('google-chrome')
        if not binary and Path('/Applications/Google Chrome.app/Contents/MacOS/Google Chrome').is_file():
            binary='/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'
        if binary and binary.endswith("/usr/bin/chromium") and not Path("/usr/lib/chromium/chromium").exists():binary=None
        browser=pw.chromium.launch(executable_path=binary,headless=True)
        try:
            for role,sid in [('farmer','s'),('consumer','c'),('business','b')]:
                ctx=browser.new_context(service_workers='block')
                try:
                    errors=[]
                    def route(rt):
                        req=rt.request
                        if not req.url.startswith((app+'/',auth+'/')):return rt.abort()
                        if not port:return rt.continue_()
                        u=urlsplit(req.url)
                        if u.path in ('/auth/history','/auth/outlook','/auth/quotes'):
                            sample=json.loads((Path(__file__).resolve().parents[1]/'intelligence-v234/sample.json').read_text())[u.path.split('/')[-1]]
                            if u.path=='/auth/history':sample['role']=role.title()
                            return rt.fulfill(status=200,json=sample)
                        if not u.path.startswith('/auth/'):return rt.fulfill(status=404,body='')
                        c=http.client.HTTPConnection('127.0.0.1',port,timeout=15)
                        try:
                            headers={k:v for k,v in req.headers.items() if k in ['accept','content-type','x-agri-csrf','x-agri-exchange','origin']}
                            headers.update({'Host':u.hostname,'Cookie':'__Host-agri_sid='+sid*43})
                            c.request(req.method,u.path,req.post_data_buffer,headers)
                            res=c.getresponse()
                            rt.fulfill(status=res.status,headers={k:v for k,v in res.getheaders() if k.lower() not in ['transfer-encoding','content-length']},body=res.read())
                        finally:c.close()
                    ctx.route('**/*',route)
                    for width,height in [(1440,900),(390,844),(320,700)]:
                        print('CHECK Chromium',role,width,flush=True)
                        p=ctx.new_page()
                        p.set_default_timeout(30000)
                        p.set_default_navigation_timeout(45000)
                        if not port:p.on('response',observe)
                        p.on('pageerror',lambda exc:errors.append(type(exc).__name__))
                        if not port and width==1440:login(p,role,lambda:password(role))
                        p.set_viewport_size(dict(width=width,height=height))
                        stage(role,'open field exchange')
                        p.goto(app+'/auth/intelligence#exchange341',wait_until='domcontentloaded')
                        stage(role,'exchange tab and role')
                        if not p.locator('#exchange341').is_visible():p.locator('[data-tab=exchange341]').click()
                        root=p.locator('#exchange341')
                        root.locator('#role').filter(has_text=role.title()).wait_for()
                        check('V35' in root.locator('.intro small').inner_text(),'Wrong browser release')
                        for i,title in enumerate(['Your farm stand' if role=='farmer' else 'Your buying desk','Orders & delivery','Mandi price monitor','Recent activity','Demo profile']):
                            stage(role,title)
                            button=root.locator('[data-page="%d"]'%i)
                            if button.get_attribute('aria-current')!='page':button.click()
                            root.locator('[data-page="%d"][aria-current="page"]'%i).wait_for()
                            root.locator('h2').filter(has_text=title).first.wait_for()
                            check(root.evaluate('(el)=>el.shadowRoot.querySelector("main").scrollWidth<=el.clientWidth+2 && document.documentElement.scrollWidth<=innerWidth+2'),f'Overflow {role} {width} {title}')
                            if i==2:check(root.locator('#series option').count()>0,'No series')
                        check(not errors,'Uncaught page error')
                        p.close()
                        print('PASS Chromium',role,width,'five exchange views',flush=True)
                    if not port:
                        stage(role,'logout and expired session')
                        check(ctx.request.post(app+'/auth/logout',headers={'Origin':app},form={},max_redirects=0).status==303,'Logout')
                        check(ctx.request.get(app+'/auth/history').status==401,'Session retained')
                finally:ctx.close()
        finally:browser.close()
