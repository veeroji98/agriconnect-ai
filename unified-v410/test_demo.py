import demo,manage,tempfile,os,json
from pathlib import Path
from playwright.sync_api import sync_playwright,expect
from urllib.parse import urlsplit
files={k:Path(k).read_text() for k in manage.files}
origin='https://app.agriconnectai.com'
dashboard='''<!doctype html><meta name=viewport content="width=device-width"><style>body{margin:0}</style><body><div id=rail18>@ROLE@</div><input type=hidden name=csrf value="TOKEN"><script nonce="@NONCE@">void 0;</script></body>'''
def intelligence():
    # Mimic the existing full page host while keeping this test independent of old releases.
    part=files['web/ui.js'].split('function createAssistant240()',1)[1].split('let chat40,pack40',1)[0]
    return '''<!doctype html><style></style><body><button data-tab=assistant240>Full</button><div id=exchange341></div><section id=assistant240 hidden></section>
    <script nonce="@NONCE@">const token='@CSRF@', prefs={elements:{language:{value:"English"}}};
    function createAssistant240()'''+part+'''
    const chat=newChat40(new AbortController().signal);
    document.querySelector('button').onclick=()=>document.querySelector('#assistant240').hidden=false;
    </script></body>'''
def lifecycle():
 with tempfile.TemporaryDirectory() as tmp:
    # macOS may expose the temporary root through /var -> /private/var.
    # Resolve the test directory only. Keep demo.switch strict on all files.
    base=Path(tmp).resolve(strict=True)
    paths=[base/n for n in ['portal.html','insights.html']]
    original=[dashboard,intelligence()]
    for path,s in zip(paths,original):path.write_text(s)
    demo.restart=lambda:None
    demo.verify=lambda on:None
    alias=base/'alias'
    alias.symlink_to(base,target_is_directory=True)
    try:
        demo.switch([alias/p.name for p in paths],files,'diagnose')
    except RuntimeError as e:
        assert str(e)=='Unsafe demo path'
    else:raise AssertionError('Symlinked deployment paths must be rejected')
    finally:alias.unlink()
    print('PASS canonical temporary directory and deployment path refusal')
    demo.switch(paths,files,'diagnose')
    assert demo.switch(paths,files,'deploy')
    assert not demo.switch(paths,files,'deploy')
    demo.switch(paths,files,'verify')
    changed=paths[0].read_text()
    paths[0].write_text(changed.replace('Ask AgriConnect AI','broken'))
    try:demo.switch(paths,files,'deploy')
    except RuntimeError:pass
    else:raise AssertionError()
    paths[0].write_text(changed)
    demo.switch(paths,files,'rollback')
    for i,src in enumerate(original):
        old=demo.base409(src,files,bool(i),True)
        assert demo.apply(demo.apply(old,files,bool(i),True),files,bool(i),False)==old
    def fail(on):raise RuntimeError('test')
    demo.verify=fail
    try:demo.switch(paths,files,'deploy')
    except RuntimeError:pass
    else:raise AssertionError()
    assert [p.read_text() for p in paths]==original
    print('PASS demo drift refusal, repeat and failed check restore')
def test(browser,role,width):
 p=browser.new_page(viewport={'width':width,'height':780})
 errs=[];p.on('pageerror',lambda e:errs.append(str(e)));p.set_default_timeout(4500)
 token='a'*32
 def mock(route):
    path=urlsplit(route.request.url).path
    if path in ('/auth/quotes','/auth/outlook'):
        rows=json.loads(Path('fixture.json').read_text())['markets'] if path.endswith('quotes') else json.loads(files['national.json'])
        return route.fulfill(json={'rows':rows})
    if path not in ('/auth/','/auth/intelligence'):return route.abort()
    intel=path.endswith('intelligence')
    html=demo.apply(intelligence() if intel else dashboard,files,intel,True)
    html=html.replace('@ROLE@',role).replace('TOKEN',token).replace('@CSRF@',token).replace('@NONCE@','test1234')
    route.fulfill(body=html,content_type='text/html; charset=utf-8',headers={'Content-Security-Policy':"default-src 'none'; style-src 'unsafe-inline'; connect-src 'self'; script-src 'nonce-test1234'"})
 p.context.route('**/*',mock)
 try:
    p.goto(origin+'/auth/')
    p.click('#ask409');p.wait_for_selector('#dock409 .form240 input')
    expect(p.locator('#context409')).to_contain_text(role)
    expect(p.locator('#dock409 .switch242 button[lang=te]')).to_be_visible()
    assert p.locator('#area409').evaluate('n=>n.scrollWidth<=n.clientWidth')
    p.fill('.form240 input','Tomato price in Andhra Pradesh');p.click('.send240')
    expect(p.locator('.answer240')).to_contain_text('Madanapalli')
    p.wait_for_function("sessionStorage.getItem('agri-demo-409')!==null")
    assert 'Tomato' not in p.evaluate("sessionStorage.getItem('agri-demo-409')")
    p.keyboard.press('Escape');p.click('#ask409');expect(p.locator('.answer240')).to_be_visible()
    p.click('#bar409 button:first-of-type');p.wait_for_url('**/auth/intelligence#assistant240')
    p.click('#ask409');expect(p.locator('.answer240')).to_contain_text('Madanapalli')
    p.click('#bar409 button:first-of-type');expect(p.locator('#assistant240')).to_be_visible()
    token='b'*32
    p.goto(origin+'/auth/');p.click('#ask409');p.wait_for_selector('.form240 input')
    expect(p.locator('.turn240')).to_have_count(0)
    role='Sign in';p.goto(origin+'/auth/');expect(p.locator('#ask409')).to_have_count(0)
    assert not errs,errs
    print('PASS demo',width,'dashboard, dated price, full screen, session isolation, anonymous exclusion')
 except Exception:
    print(errs[:3],p.locator('#status409').all_text_contents());raise
 finally:p.close()
if __name__=='__main__':
 lifecycle()
 with sync_playwright() as pw,pw.chromium.launch(executable_path=os.getenv('LOCAL_TEST_CHROMIUM')) as browser:
    for role,width in [('Farmer',1440),('Consumer',375),('Business',320)]:test(browser,role,width)
