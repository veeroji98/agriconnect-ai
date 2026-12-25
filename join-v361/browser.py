"""Explicitly requested live smoke test. One throwaway member. Never log credentials."""
import secrets,sys
from playwright.sync_api import sync_playwright
from realm import issuer,app

def smoke():
    with sync_playwright() as pw:
        browser=pw.chromium.launch()
        name='qa361'+secrets.token_hex(6)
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
                    p.click('#out');p.get_by_text('Signed out.').wait_for()
            stage='delete disposable member'
            p.once('dialog',lambda d:d.accept('DELETE') if d.type=='prompt' else d.dismiss())
            p.click('#remove');p.get_by_text('Account deleted.').wait_for()
            created=False
            print('PASS live mobile registration, two Keycloak sign-ins, profile continuity and account deletion')
        except Exception:
            print('STOP live test at',stage)
            if created or stage=='register disposable member':print('CHECK disposable member may remain',name)
            sys.exit(1)
        finally:browser.close()
if __name__=='__main__':smoke()
