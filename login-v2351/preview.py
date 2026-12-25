from pathlib import Path
def sample(page):
    kc=Path(__file__).with_name('agri235.css').read_text()
    header=page[page.index('<div class=brand>'):page.index('<h1>@ROLE@')]
    content=page[page.index('<div class=welcome'):page.index('<div class=grid>@EXTRA@')]
    content=content.replace('<form method=post action=/auth/login><button>Continue with Keycloak →</button></form>','<a href="#example">Preview Keycloak →</a>')
    return """<!doctype html><html class=login-pf lang=en><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1">
    <meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; form-action 'none'"><title>Sign in · Offline preview</title>"""+page[page.index('<style>'):page.index('</style>')]+kc+"""
    html.login-pf body.login{background:#f6f6ef}
    #example{display:none}#example:target{display:block;min-height:100vh;background:linear-gradient(#123f34 220px,#f6f6ef 220px)}
    #example:target~*{display:none}.entry235 a{display:block;text-align:center;background:#124b39;color:white;border-radius:12px;padding:16px;margin:28px 0 20px}
    </style><body class="login market"><div id=example><div class=login-pf-page><div id=kc-header><div id=kc-header-wrapper>AgriConnect AI</div></div>
    <div class=card-pf><div id=kc-page-title>Sign in to your account</div>
    <div class=form-group><label for=username>Username</label><input id=username disabled></div>
    <div class=form-group><label for=password>Password</label><input id=password disabled></div>
    <button id=kc-login disabled>Sign in</button><p>Offline illustration only. The live form is provided by Keycloak.</p><a href="#">Back to welcome</a></div></div></div>
    <header><nav>"""+header+"""</nav></header><main>"""+content+"""</main><footer>AgriConnect AI · Offline preview · No credentials accepted</footer></body></html>"""
