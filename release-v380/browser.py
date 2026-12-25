"""Explicitly requested live smoke test. One throwaway member. Never log credentials."""
import secrets,sys
from playwright.sync_api import sync_playwright
app='https://app.agriconnectai.com'
issuer='https://auth.agriconnectai.com/realms/agri-members'

def smoke():
    with sync_playwright() as pw:
        browser=pw.chromium.launch()
        name='qa363'+secrets.token_hex(6)
        password=secrets.token_urlsafe(28)
        created=False
        stage='open member portal'
        try:
            p=browser.new_page(viewport={'width':375,'height':820})
            p.set_default_timeout(20000)
            p.goto(app+'/join/',wait_until='domcontentloaded')
            if p.url!=app+'/join/':raise RuntimeError()
            stage='register disposable member'
            p.fill('[name=user]',name);p.fill('[name=pass]',password);p.check('[name=consent]')
            p.click('#entry button:not([type])')
            p.get_by_text('Account ready.',exact=False).wait_for()
            created=True
            for i in range(2):
                stage='sign in through Keycloak'
                p.click('#sso')
                p.locator('#kc-form-login').wait_for()
                if not p.url.startswith(issuer+'/protocol/openid-connect/auth?'):raise RuntimeError()
                if not p.locator('#kc-form-login').get_attribute('action').startswith(issuer+'/login-actions/authenticate?'):raise RuntimeError()
                if p.locator('#username').is_visible() and p.locator('#username').is_editable():p.fill('#username',name)
                p.fill('#password',password);p.click('#kc-login')
                stage='onboarding and saved preferences'
                if i==0:
                    p.select_option('[name=language]','Telugu');p.click('#prefs button')
                p.get_by_text('Farmer · Vegetables · Telugu').wait_for()
                if p.url!=app+'/join/':raise RuntimeError()
                if i==0:
                    stage='private harvest'
                    p.click('#add')
                    for field,value in dict(item='Tomato',kg='12.5',rate='20',date='2028-01-17').items():
                        p.fill('[name='+field+']',value)
                    p.click('#plan button:not([type])')
                    p.get_by_text('Tomato',exact=True).wait_for()
                    p.click('#out');p.get_by_text('Signed out.').wait_for()
            stage='saved harvest after second login'
            p.get_by_text('Tomato',exact=True).wait_for()
            if p.locator('.money').inner_text()!='₹250.00':raise RuntimeError()
            stage='private listing controls'
            p.locator('#list .publish').wait_for()
            p.click('#openMarket')
            p.get_by_text('My farm listings',exact=True).wait_for()
            if p.locator('#lots .row,#orders .row').count():raise RuntimeError()
            for role in ('Consumer','Business'):
                stage=role+' empty cart and personal orders'
                p.click('#edit')
                p.select_option('[name=interest]',role)
                p.click('#prefs button')
                p.get_by_text(role+' · Vegetables · Telugu',exact=True).wait_for()
                p.click('#openMarket')
                p.locator('#cartHeading').wait_for()
                if p.locator('#cartItems .row,#orders .row').count() or p.locator('#reviewBtn').is_visible():raise RuntimeError()
                stage=role+' transaction privacy'
                p.get_by_text('Transaction history',exact=True).wait_for()
                if p.locator('#history365 .row').count():raise RuntimeError()
                p.select_option('#paymentFilter','Refunded')
                p.get_by_text('No matching transactions.',exact=True).wait_for()
            stage='delete disposable member'
            p.once('dialog',lambda d:d.accept('DELETE') if d.type=='prompt' else d.dismiss())
            p.click('#remove');p.get_by_text('Account deleted.').wait_for()
            created=False
            print('PASS live mobile registration, two Keycloak sign-ins, harvest continuity, farmer listings and empty buyer carts, private transaction history and account deletion')
        except Exception:
            print('STOP live test at',stage)
            if created or stage=='register disposable member':print('CHECK disposable member may remain',name)
            sys.exit(1)
        finally:browser.close()
if __name__=='__main__':smoke()
