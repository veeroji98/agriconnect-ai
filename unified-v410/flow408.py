from playwright.sync_api import expect,sync_playwright
import secrets,sys
from datetime import date,timedelta
from urllib.parse import urlsplit
auth='https://auth.agriconnectai.com/realms/agri-members/'
app='https://app.agriconnectai.com/join/'
def guard(p):
    def limit(route):
        u=urlsplit(route.request.url)
        if u.scheme=='https' and u.netloc in ('auth.agriconnectai.com','app.agriconnectai.com'):route.continue_()
        else:route.abort()
    p.context.route('**/*',limit)
def login(p,user,password):
    form=p.locator('#kc-form-login')
    form.wait_for()
    if not p.url.startswith(auth+'protocol/openid-connect/auth?') or not form.get_attribute('action').startswith(auth+'login-actions/authenticate?'):
        raise RuntimeError('Wrong origin')
    p.fill('#username',user);p.fill('#password',password);p.click('#kc-login')
def exercise(b):
    tag=secrets.token_hex(5);lot='QA TEST '+tag
    print('Test listing',lot,'| test users qa'+tag+'0 through qa'+tag+'3',flush=True)
    logs=[]
    for i,role in enumerate(['Farmer','Farmer','Consumer','Business']):
        p=b.new_page(viewport={'width':[1440,375,320,1024][i],'height':850})
        p.set_viewport_size({'width':[1440,375,320,1024][i],'height':850})
        p.set_default_timeout(12000)
        guard(p)
        user='qa'+tag+str(i);password=secrets.token_urlsafe()
        p.goto('https://app.agriconnectai.com/join/')
        p.fill('[name=user]',user);p.fill('[name=pass]',password);p.check('[name=consent]');p.click('#entry button:not([type])')
        p.get_by_text('Account ready.',exact=False).wait_for()
        p.click('#sso')
        login(p,user,password)
        p.select_option('[name=interest]',role);p.select_option('[name=language]','Telugu');p.click('#prefs button')
        p.get_by_text(role+' · Vegetables · Telugu').wait_for()
        assert p.locator('#orders .row').count()==0
        p.click('#ins40');p.locator('#row40').wait_for(timeout=20000)
        p.click('#ask409');p.locator('#dock409 .form240 input').wait_for()
        p.fill('.form240 input','How is irrigation estimated?');p.click('.send240');p.locator('.answer240').wait_for()
        p.keyboard.press('Escape');p.click('#ask40');p.locator('#pan40 .answer240').wait_for();p.click('#desk40')
        print('PASS authenticated reports and assistant',role)
        p.click('#add')
        crop=[lot,'Onion','Beans','Basmati rice'][i]
        for field,v in dict(item=crop,kg='12.5',rate='20',date=(date.today()+timedelta(days=7)).isoformat(),detail='A1').items():p.fill('[name='+field+']',v)
        p.click('#plan button:not([type])')
        p.locator('#list').get_by_text(crop,exact=True).wait_for()
        p.reload();p.locator('#list').get_by_text(crop,exact=True).wait_for()
        assert p.locator('#list .money').inner_text()=='₹250.00'
        assert p.evaluate('document.documentElement.scrollWidth<=innerWidth')
        p.click('.advance');expect(p.locator('#list .tag')).to_have_text(['Ready','Ready','Bought','Sourcing'][i])
        p.click('#list .actions .link:not(.erase)');p.fill('[name=kg]','20');p.click('#plan button:not([type])')
        expect(p.locator("#list .money")).to_have_text("₹400.00")
        logs.append(p)
        print('PASS',i,role,'save reload advance edit totals')
    def click(p,selector):
        p.once('dialog',lambda d:d.accept())
        p.click(selector)
    p=logs[0];p.click('#openMarket');expect(p.locator('#gatewayLabel')).to_contain_text('Simulation only');p.reload();p.locator('.publish').wait_for();click(p,'.publish');p.locator('#lots .close').wait_for()
    p=logs[1];p.click('#openMarket');p.locator('#market').wait_for()
    assert lot not in p.inner_text('#lots')
    ids=[]
    for i in [2,3]:
        p=logs[i];p.click('#openMarket');p.locator('#lots .addCart').first.wait_for()
        expect(p.locator('#gatewayLabel')).to_contain_text('Simulation only')
        row=p.locator('#lots .row').filter(has=p.get_by_text(lot,exact=True));expect(row).to_have_count(1);row.locator('input').fill('2');row.locator('.addCart').click();p.locator('#cart .update').wait_for()
        p.fill('#cart input','3');p.click('#cart .update');expect(p.locator('#subtotal')).to_have_text('₹60.00')
        p.reload();p.click('#openMarket');p.locator('#reviewBtn').wait_for()
        assert p.evaluate('document.documentElement.scrollWidth<=innerWidth')
        p.click('#reviewBtn');p.click('#place');p.locator('#orders .cancel').wait_for()
        expect(p.locator('#cart .row')).to_have_count(0)
        assert p.locator('#orders .row').count()==1
        expect(p.locator('#orders .row h4')).to_have_text(lot)
        ids.append(p.locator('#orders .row small').first.inner_text().split('Order ')[1].split(' ')[0])
        assert p.evaluate('document.documentElement.scrollWidth<=innerWidth')
    p=logs[0];p.click('#refreshMarket');expect(p.locator('.accept')).to_have_count(2)
    def seller(order):
        return p.locator('#orders .row').filter(has_text='Order '+order+' ·').filter(has=p.get_by_text(lot,exact=True))
    for order,count in zip(ids,[1,0]):
        p.once('dialog',lambda d:d.accept());seller(order).locator('.accept').click()
        expect(p.locator('.accept')).to_have_count(count)
    for i in [2,3]:
        p=logs[i];p.click('#refreshMarket');p.locator('.pay').wait_for()
        if i==2:
            click(p,'.decline');p.locator('#history365 .Declined').wait_for()
        click(p,'.pay');p.locator('#history365 .Paid').wait_for()
        assert p.evaluate('document.documentElement.scrollWidth<=innerWidth')
        with p.expect_download() as download:p.click('.receipt')
        text=download.value.path().read_text()
        assert 'SIMULATION ONLY' in text and 'INR 60.00' in text and lot in text
        if i==2:
            click(p,'#orders .cancel');p.locator('#history365 .Refunded').wait_for()
        else:
            p=logs[0];p.click('#refreshMarket');expect(p.locator('.dispatch')).to_have_count(1)
            p.once('dialog',lambda d:d.accept('Carrier 123'));seller(ids[1]).locator('.dispatch').click()
            p.locator('.route').wait_for()
            p.once('dialog',lambda d:d.accept('Due today'));seller(ids[1]).locator('.route').click()
            expect(p.locator('.route')).to_have_count(0)
            p=logs[3];p.click('#refreshMarket')
            click(p,'.receive');expect(p.locator('#orders .tag')).to_have_text('Received')
            ans=iter(['5','Fresh tomatoes'])
            def review(d):d.accept(next(ans))
            p.on('dialog',review);p.click('.rate');expect(p.locator('.rate')).to_have_count(0);p.remove_listener('dialog',review)
            p.once('dialog',lambda d:d.accept('Box damage'));p.click('.dispute');expect(p.locator('.dispute')).to_have_count(0)
            p.click('#newsTitle');p.click('#markRead');expect(p.locator('#newsTitle')).to_contain_text('0 unread')
            p.click('#personal summary');p.fill('[name=display]','Test buyer');p.fill('[name=home]','Andhra Pradesh')
            p.click('#address button');expect(p.locator('#welcome')).to_contain_text('Test buyer')
            print('PASS dispatch, delivery, review, dispute, activity and profile')
    p=logs[0];p.click('#refreshMarket');p.locator('.refund').wait_for()
    expect(p.locator('#lots')).to_contain_text('17 kg')
    p.once('dialog',lambda d:d.accept());seller(ids[1]).locator('.refund').click();expect(p.locator('#history365 .Refunded')).to_have_count(2)
    p=logs[3];p.click('#refreshMarket');p.locator('#history365 .Refunded').wait_for()
    p.select_option('#paymentFilter','Refunded')
    with p.expect_download() as download:p.click('.receipt')
    assert 'Simulated refund receipt' in download.value.path().read_text()
    p=logs[1];p.click('#refreshMarket');p.wait_for_timeout(400)
    assert p.locator('#history365 .row').count()==0
    print('PASS simulated decline, retry, two payments, cancellation, seller refund, private history, payment and refund downloads')
    p=logs[0]
    click(p,'#lots .close');expect(p.locator('#lots .tag')).to_have_text('Closed')
    print('PASS market 4 accounts, cart save, update, reload, checkout, cancel, accept, receipt and close')
    for p in logs:
        p.once('dialog',lambda d:d.accept('DELETE'));p.click('#remove');p.get_by_text('Account deleted.').wait_for()
    print('PASS 4 deletions')
if __name__=='__main__':
    if not __debug__ or sys.argv[1:]!=['controlled-window']:sys.exit('Use the controlled rehearsal command.')
    try:
        with sync_playwright() as pw:
            with pw.chromium.launch() as b:exercise(b)
    except Exception as e:
        import traceback
        print('STOP rehearsal',type(e).__name__,'lines',[x.lineno for x in traceback.extract_tb(e.__traceback__) if x.filename==__file__])
        sys.exit('Review the QA listing and temporary users before retrying.')
