import manage,host,tempfile,shutil,subprocess,http.client,re
from pathlib import Path
before,after,config=manage.build()
print('Transfer',list(map(len,manage.scripts('deploy',config))))
jdk=['java','-m','jdk.compiler/com.sun.tools.javac.Main']
with tempfile.TemporaryDirectory() as tmp:
    w=Path(tmp)
    src=manage.root/'portal-v2110c/src'
    shutil.copytree(src/'security-v19',w/'security-v19')
    import sys,os
    checksum='ffd6a3d4652ef4bc0bc3b688d63124e97a5e67f9ddd24a64f236e3c98f64d7c4'
    for loc in ('ci-v20','accounts-v132','security-v19','identity-v13'):
        cached=manage.root/'.local'/loc/'jwt.jar'
        if cached.is_file() and host.digest(cached.read_bytes())==checksum:
            jar=cached.read_bytes()
            break
    else:
        jar=subprocess.check_output(['curl','-q','-fsS','--proto','=https','--max-time','60','https://repo.maven.apache.org/maven2/com/nimbusds/nimbus-jose-jwt/10.11.1/nimbus-jose-jwt-10.11.1.jar'])
    assert host.digest(jar)=='ffd6a3d4652ef4bc0bc3b688d63124e97a5e67f9ddd24a64f236e3c98f64d7c4'
    (w/'jwt.jar').write_bytes(jar)
    if sys.platform=='darwin':
        import json
        after[2]=after[2].replace('"/usr/bin/python3"',json.dumps(sys.executable))
    (w/'account').mkdir()
    (w/'account/bindings.json').write_text('{"farmer":"00000000-0000-0000-0000-000000000001"}')
    import json
    (w/'account/bindings.json').write_text(json.dumps({r:'00000000-0000-0000-0000-00000000000'+str(i+1) for i,r in enumerate(['farmer','consumer','business'])}))
    (w/'.local/ownership-v134/drafts').mkdir(parents=True)
    (w/'.local/mandi-v81').mkdir(parents=True)
    (w/'.local/mandi-v81/report.json').write_text(json.dumps(json.loads((manage.root/'intelligence-v234/sample.json').read_text())['quotes']))
    shutil.copyfile(manage.here/'Smoke2401.java.txt',w/'Smoke2401.java')
    files=[Path('ReadApi.java')]+[p.relative_to(w) for p in (w/'security-v19').glob('*.java')]
    for p in files:(w/p).write_text(manage.adapt.patch(str(p),(src/p).read_text()))
    session=manage.previous('session-v2401')
    for n,t in zip(['Portal.java','Insights.java'],session[2:]):(w/'security-v19'/n).write_text(t)
    (w/'security-v19/insights.html').write_text(after[3])
    subprocess.run(jdk+['-cp','jwt.jar','-d','classes',*files,w/'Smoke2401.java'],check=True,cwd=w)
    for name,buf in zip(['Insights'],host.compile_live(w,[s.encode() for s in after[2:]],jdk)):
        (w/'classes'/(name+'.class')).write_bytes(buf)
    proc=subprocess.Popen(['java','-cp','classes:jwt.jar','Smoke2401'],cwd=w,stdin=subprocess.PIPE,stdout=subprocess.PIPE)
    try:
        port=int(proc.stdout.readline())
        def get(path,accept='text/html',mode='navigate',sid='missing'):
            c=http.client.HTTPConnection('127.0.0.1',port,timeout=5)
            c.request('GET','/auth/'+path,headers={'Host':'app.agriconnectai.com','Accept':accept,'Sec-Fetch-Mode':mode,'Cookie':'__Host-agri_sid='+sid})
            r=c.getresponse();data=r.read().decode();c.close()
            assert r.getheader('Cache-Control')=='no-store'
            if 'id="expired2401"' in data:
                nonce=re.search('nonce="([^"]+)"',data)[1]
                assert len(nonce)>30 and 'nonce-'+nonce in r.getheader('Content-Security-Policy')
            policy='(self)' if sid=='s'*43 and path=='intelligence' else '()'
            assert r.getheader('Permissions-Policy')=='camera=(), microphone='+policy+', payment=()'
            return r.status,data
        for path,status in [('intelligence',401),('session-expired',200)]:
            code,body=get(path+'?next=https://invalid.example')
            assert code==status and 'expired2401' in body and 'invalid.example' not in body
        for path in ['history','quotes','outlook']:assert get(path)==(401,'{}')
        for accept in ['application/json','text/html;q=0','*/*']:assert get('intelligence',accept)==(401,'{}')
        assert get('intelligence',mode='cors')==(401,'{}')
        code,login=get('')
        assert code==200 and '/* session2401 */' not in login and '/auth/login' in login
        code,view=get('intelligence',sid='s'*43)
        assert code==200 and 'const farm260=' in view and 'const voice243=' in view and '/* session2401 */' in view and '@TTL2401@' not in view, (code,view[:40])
        print('PASS Java 21 live compilation and loopback HTTP checks')
        assert 'id=exchange341' in view and "'X-Agri-CSRF':'dummy','X-Agri-Exchange':'341'" in view
        import secrets
        def call(actor,op='view',status=200,csrf='dummy',origin='https://app.agriconnectai.com',**fields):
            c=http.client.HTTPConnection('127.0.0.1',port,timeout=18)
            c.request('POST','/auth/allocate',json.dumps({'op':op,'token':secrets.token_hex(16),**fields}),{'Host':'app.agriconnectai.com','Cookie':'__Host-agri_sid='+actor*43,'Origin':origin,'Content-Type':'application/json','X-Agri-CSRF':csrf,'X-Agri-Exchange':'341'})
            r=c.getresponse();data=r.read();c.close()
            assert r.status in (status if isinstance(status,tuple) else [status]),(op,r.status,data[:90])
            return json.loads(data)
        call('z',status=401)
        call('x',status=403)
        call('s',status=403,csrf='bad')
        call('s',status=403,origin='https://invalid.example')
        call('c',status=400,user=1)
        call('s','join',400)
        for who,id in [('s',1),('c',2),('b',3)]:
            info=call(who)
            assert info['me']['id']==id and len(info['markets'])==80 and not info['reportUnavailable']
        call('s','lot',crop='Rice',kg=60,price=5000)
        call('c','bid',crop='Rice',kg=50,price=5000)
        call('b','reserve',400,lot=2,bid=2,kg=30)
        call('c','reserve',lot=2,bid=2,kg=30)
        call('c','move',stage='Held',deal=1)
        call('b','move',400,stage='Dispatched',tracking='NO',deal=1)
        call('s','move',stage='Dispatched',tracking='TEST',deal=1)
        call('c','move',stage='Delivered',deal=1)
        call('s','move',stage='Settled',deal=1)
        assert call('b')['deals']==[]
        assert call('c')['deals'][0]['state']=='Settled'
        import flow
        import sys
        if '--core' not in sys.argv:import browser
        flow.run(lambda role,op='view',invalid=False,**kw:call({'farmer':'s','consumer':'c','business':'b'}[role],op,csrf='bad' if invalid else 'dummy',**kw))
        import quality,sys
        quality.run(call,port,w)
        saved=call('s')['deals']
        proc.kill()
        proc.wait(timeout=8)
        proc.stdin.close()
        proc=subprocess.Popen(['java','-cp','classes:jwt.jar','Smoke2401'],cwd=w,stdin=subprocess.PIPE,stdout=subprocess.PIPE)
        port=int(proc.stdout.readline())
        assert call('s')['deals']==saved
        print('PASS isolated Java crash and relaunch preserved exchange order history')
        if '--core' not in sys.argv:browser.run(port)
        print('PASS Java portal, all three demo roles, blocked impersonation, SQLite, settlement and reports')
    finally:
        proc.stdin.close();proc.wait(timeout=6)
