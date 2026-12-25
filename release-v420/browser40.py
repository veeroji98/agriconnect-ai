"""Offline Chromium tests for V41.0 using synthetic sessions and archived sample rows."""
from pathlib import Path
from playwright.sync_api import sync_playwright,expect
from urllib.parse import urlsplit,parse_qs
import os,json,re
web=Path('web')
fixture=json.loads(Path('fixture.json').read_text())
fixture.update(imported='sample',national=json.loads(Path('national.json').read_text()))
def check(browser,role,width):
 p=browser.new_page(viewport={'width':width,'height':880})
 p.set_default_timeout(5000)
 errs=[]
 p.on('pageerror',lambda e:errs.append(str(e)))
 def mock(route):
    path=urlsplit(route.request.url).path
    if path=='/join/api':
        args=parse_qs(route.request.post_data);op=args['action'][0]
        if op=='insights408':assert args['csrf']==['a'*64]
        market=role+'\nmember\ttest\t\t\t\t0\tmember\toff'
        for crop in ['Tomato','Mango','Foxtail millet']:
            market+='\nlot\t'+crop+'12345\t'+('mine' if role=='Farmer' else 'other')+'\t'+crop+'\t20\t32\t2026-12-22\tOpen\t1\t\t'
        data={'market':market,'me':'tester\n'+'a'*64+'\n'+role+'\nVegetables\nTelugu','board':role+'\nrev\nid\t0\tTomato\tprivate\t100\t20\t2027-02-02','stamp420':'101:120','insights408':json.dumps(fixture),'logout':'signed-out'}[op]
        return route.fulfill(body=data,content_type='text/plain')
    if path=='/join/':
        return route.fulfill(body=(web/'index.html').read_text(),content_type='text/html',headers={'Content-Security-Policy':"default-src 'none'; style-src 'self'; script-src 'self'; connect-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'none'"})
    if path in ('/join/ui.js','/join/ui.css'):return route.fulfill(path=web/path.split('/')[-1])
    return route.abort()
 p.context.route('**/*',mock)
 def fit():
    assert p.evaluate('document.documentElement.scrollWidth<=innerWidth'),p.evaluate('Array.from(document.querySelectorAll("*")).filter(e=>e.getBoundingClientRect().right>innerWidth).map(e=>e.tagName+":"+e.id).slice(0,8)')
 try:
    p.goto('https://app.agriconnectai.com/join/')
    p.locator('#lots .row').first.wait_for();fit()
    expect(p.locator('#role41')).to_have_text(role)
    expect(p.locator('#hero41 h2')).to_have_text({'Farmer':'Farm overview','Business':'Procurement','Consumer':'My marketplace'}[role])
    def nav(key):
        if width<=960:p.click('#menu41')
        p.click('#rail41 [data-route='+key+']')
    assert p.evaluate('estimate42(Array.from({length:7},()=>[0,2500]))').get('rate')==25
    assert p.evaluate('estimate42([])') is None
    assert p.evaluate('Array.from(document.querySelectorAll("#holder41 [id]")).every(x=>document.querySelectorAll("#"+x.id).length===1)')
    p.click('#refresh42');expect(p.locator('#picks42')).to_contain_text('Wholesale total');fit()
    p.click('#refresh42');expect(p.locator('#status42')).to_contain_text('Latest quote')
    nav('market');p.click('#group41 button:has-text("Fruit")')
    expect(p.locator('#lots .row')).to_have_count(1)
    p.click('#group41 button:has-text("All")');p.select_option('#sort41','price')
    p.click('#bar41 [data-route=profile]');expect(p.locator('#address')).to_be_visible()
    p.click('#personal summary');nav('payments');nav('home');fit()
    
    p.click('#list h4');p.click('#ask409');p.locator('#dock409 .form240 input').wait_for();expect(p.locator('#context409')).to_contain_text('Tomato price');p.keyboard.press('Escape');p.click('#ins40');p.locator('#crop40').wait_for()
    expect(p.locator('#rail41 [aria-current]')).to_have_attribute('data-route','intel')
    p.select_option('#crop40',label='Tomato');p.select_option('#from40','1')
    p.fill('#cost40','500');p.fill('#loss40','10')
    expect(p.locator('#margin40')).to_contain_text({'Farmer':'1,300.00','Consumer':'1,500.00','Business':'2,500.00'}[role])
    fit()
    if role=='Farmer':
        p.fill('#budget40','15000');p.fill('#water40','100')
        for crop,values in [('Tomato',['1000','30','10000','60']),('Onion',['1000','40','13000','130'])]:
            p.select_option('#crop40',label=crop);p.click('#candidate40')
            for i,v in enumerate(values):p.locator('.candidate40').last.locator('input').nth(i).fill(v)
        expect(p.locator('#winner40 h4')).to_contain_text('Tomato')
        p.fill('#water40','200');expect(p.locator('#winner40 h4')).to_contain_text('Onion')
    assert p.evaluate("""()=>{const r={last:'2026-03-01',weeks:[1,8,15,22,29,36].map((d,i)=>[new Date(Date.UTC(2026,0,d+20)).toISOString().slice(0,10),1000+i*100,3])};const t=trend40(r);return t.forecast===13.5 && t.mae===2.5 && !trend40({...r,weeks:r.weeks.slice(2)}).forecast}""")
    p.click('#ask409');p.locator('#dock409 .form240 input').wait_for()
    assert p.locator('#dock409').evaluate('n=>n.scrollWidth<=n.clientWidth && n.querySelector("#area409").scrollWidth<=n.querySelector("#area409").clientWidth')
    expect(p.locator('#context409')).to_contain_text(role)
    expect(p.locator('#dock409 .switch242 button[lang=te]')).to_be_visible()
    p.click('#context409 button')
    assert p.input_value('.form240 input').endswith(' price')
    p.fill('.form240 input','ఆంధ్రప్రదేశ్‌లో టమాటా ధర ఎంత?');p.click('.send240')
    expect(p.locator('.answer240')).to_contain_text('Madanapalli')
    p.keyboard.press('Escape');expect(p.locator('#crop40')).to_be_visible()
    p.click('#desk40');p.click('#ask409');expect(p.locator('.answer240')).to_contain_text('Madanapalli')
    p.click('#bar409 button:first-of-type');expect(p.locator('#pan40 .answer240')).to_be_visible()
    p.click('#ask40');p.locator('.form240 input').wait_for();fit()
    assert p.locator('#assistant240').get_attribute('lang')=='te'
    for lang,q in zip(['en','te','hi','ta'],['Tomato price in Andhra Pradesh','ఆంధ్రప్రదేశ్‌లో టమాటా ధర ఎంత?','आंध्र प्रदेश में टमाटर का भाव क्या है?','ஆந்திரப் பிரதேசத்தில் தக்காளி விலை என்ன?']):
        p.click('.switch242 button[lang='+lang+']');p.fill('.form240 input',q);p.click('.send240')
        expect(p.locator('.answer240').last).to_contain_text('Madanapalli');fit()
    p.click('.switch242 button[lang=en]');p.fill('.form240 input','Compare tomato prices');p.click('.send240');fit()
    assert p.locator('.voice243').count()==1
    p.click('#out');p.locator('#sso').wait_for()
    assert not p.locator('#picks42').text_content()
    assert not p.locator('#ask409').is_visible()
    assert not p.locator('#assistant240').text_content() and not p.locator('#analytics40').text_content()
    assert not errs,errs
    print('PASS',role,width,'planner, scenario, four languages, voice controls, comparison, logout')
 except Exception:
    print('Errors',errs[:3],p.locator('#loading40').text_content(),p.locator('.answer240').all_text_contents()[-1:]);raise
 finally:p.close()
if __name__=='__main__':
 with sync_playwright() as pw,pw.chromium.launch(executable_path=os.getenv('LOCAL_TEST_CHROMIUM')) as b:
    for role,width in [('Farmer',1440),('Consumer',375),('Business',320),('Consumer',1440),('Business',1440),('Farmer',320)]:check(b,role,width)
