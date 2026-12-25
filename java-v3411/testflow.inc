        assert 'id=exchange341' in view and "'X-Agri-CSRF':'dummy','X-Agri-Exchange':'341'" in view
        import secrets
        def call(actor,op='view',status=200,csrf='dummy',origin='https://app.agriconnectai.com',**fields):
            c=http.client.HTTPConnection('127.0.0.1',port,timeout=18)
            c.request('POST','/auth/allocate',json.dumps(dict(op=op,token=secrets.token_hex(16),**fields)),{'Host':'app.agriconnectai.com','Cookie':'__Host-agri_sid='+actor*43,'Origin':origin,'Content-Type':'application/json','X-Agri-CSRF':csrf,'X-Agri-Exchange':'341'})
            r=c.getresponse();data=r.read();c.close()
            assert r.status==status,(op,r.status,data[:90])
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
        print('PASS Java portal, all three demo roles, blocked impersonation, SQLite, settlement and reports')
