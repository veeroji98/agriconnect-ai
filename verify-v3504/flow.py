import secrets
def require(ok,label):
    if not ok:raise RuntimeError(label)
def run(call):
    f,c,b='farmer','consumer','business'
    label='QA3411-'+secrets.token_hex(5)
    print('PASS test label',label,flush=True)
    def only(rows,**filters):
        found=[x for x in rows if all(x[k]==v for k,v in filters.items())]
        require(len(found)==1,'Expected one test record')
        return found[0]
    def stock():
        return only(call(f)['lots'],crop=label,owner=1)
    for i,role in enumerate((f,c,b),1):
        state=call(role)
        require(state['me']['role'].lower()==role and state['me']['id']==i,'Role mapping')
        require(not state['reportUnavailable'] and state['markets'],'Market report unavailable')
        call(role,status=403,invalid=True)
        print('PASS',role,'exchange, market series',len(state['markets']),'and CSRF denial',flush=True)
    call(f,'lot',crop=label,kg=5,price=1000)
    lot=stock()['id']
    call(c,'bid',crop=label,kg=2,price=1100)
    call(b,'bid',crop=label,kg=3,price=1000)
    def bid(role,n):return only(call(role)['bids'],owner=n,crop=label)['id']
    ci,bi=bid(c,2),bid(b,3)
    token=secrets.token_hex(16)
    for _ in range(2):call(c,'reserve',lot=lot,bid=ci,kg=2,token=token)
    require(stock()['kg']==3,'Duplicate reservation')
    cd=only(call(c)['deals'],lot=lot,bid=ci)['id']
    call(c,'move',deal=cd,stage='Held')
    call(c,'move',deal=cd,stage='Refunded')
    refunded=only(call(c)['deals'],id=cd)
    require(stock()['kg']==5 and refunded['state']=='Refunded' and [v['amount'] for v in refunded['entries']]==[2000,-2000],'Refund reconciliation')
    call(c,'close',bid=ci)
    print('PASS consumer duplicate reservation, simulated refund and restored stock',flush=True)
    call(b,'reserve',lot=lot,bid=bi,kg=3)
    bd=only(call(b)['deals'],lot=lot,bid=bi)['id']
    for who,stage in [(b,'Held'),(f,'Dispatched'),(b,'Delivered'),(f,'Settled')]:
        call(who,'move',deal=bd,stage=stage,tracking=label)
    settled=only(call(b)['deals'],id=bd)
    require(settled['tracking']==label and [x['state'] for x in settled['timeline']]==['Reserved','Held','Dispatched','Delivered','Settled'],'Delivery history')
    require([x['amount'] for x in settled['entries']]==[3000,-3000],'Settlement balance')
    require(not any(x['id']==bd for x in call(c)['deals']) and not any(x['id']==cd for x in call(b)['deals']),'Buyer history isolation')
    for who,d in ((f,bd),(c,cd),(b,bd)):
        require(any(('Order #'+str(d)+' ·') in x['body'] for x in call(who)['inbox']),'Inbox update')
    call(b,'close',bid=bi)
    row=stock()
    require(row['kg']==2,'Stock mismatch')
    call(f,'stock',lot=lot,kg=0,revision=row['revision'])
    require(stock()['kg']==0,'Retire test lot')
    print('PASS business order, farmer dispatch, delivery, settlement, role isolation, inbox and retired lot',flush=True)
