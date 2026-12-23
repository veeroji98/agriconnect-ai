"""Local lab bridge. All SQL is fixed at build time. No HTTP parameters select the account."""
import json
from pathlib import Path
import sys
from uuid import UUID

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'kube-v1111'))
import lab,order

# The account IDs are the explicit demo IDs from the V3 migration.
# A personal profile's interest or a role name from the browser is never a binding.
SOURCES={
 'Farmer': ('lots','seller',"select id,seller,crop,kg,case when kg=0 then 'Sold out' when active then 'Active' else 'Hidden' end as state from lot"),
 'Consumer': ('orders','buyer',"select t.id,t.buyer,l.crop,t.kg,t.status as state from trade t join lot l on l.id=t.lot"),
 'Business': ('needs','requester',"select id,requester,crop,kg,concat('Due ',deadline::text) as state from demand")
}
HOME=Path('.local/accounts-v132/keycloak-26.8.4')

def require(test,msg):
    if not test:raise RuntimeError(msg)

def bindings():
    values=json.loads((HOME/'bindings.json').read_text())
    result={role:values[role.lower()] for role in SOURCES}
    require(len(set(result.values()))==3 and all(str(UUID(v))==v for v in result.values()),'Invalid V13.2 account bindings')
    return result

def resolve(ids,subject,role):
    require(role in SOURCES and ids[role]==subject,'No verified marketplace binding')
    return role

FIXTURE="""account(id,role,email) as (values ('Farmer','Farmer',null::text),('Consumer','Consumer',null),('Business','Business',null),
('a','Farmer','a'),('b','Consumer','b'),('c','Business','c')),
crop(id,name) as (values (2,'Millet')),
lot(id,seller,crop,kg,active) as (values (1,'Farmer',2,10,true),(2,'a',2,20,true)),
trade(id,buyer,lot,kg,status) as (values (1,'Consumer',1,10,'Delivered'),(2,'b',1,7,'Reserved')),
demand(id,requester,crop,kg,deadline) as (values (1,'Business',2,10,current_date),(2,'c',2,20,current_date)), """

def query(key,fixture=False):
    _,column,source=SOURCES[key]
    # key can only be a hardcoded SOURCES key. Neither UUID nor request fields enter SQL.
    metric={"Farmer":"state='Active'","Consumer":"state='Delivered'","Business":"true"}[key]
    return f"""with {FIXTURE if fixture else ''}
    principal as (select id from account where id='{key}' and role='{key}' and email is null),
    records as ({source}),
    mine as (select r.id,c.name as crop,r.kg,r.state from records r
      join principal p on p.id=r.{column} join crop c on c.id=r.crop),
    sample as (select * from mine order by id desc limit 20)
    select json_build_object('linked',exists(select 1 from principal),
      'count',(select count(*) from mine),
      'weight',(select coalesce(sum(kg),0) from mine where {metric}),
      'crops',(select count(distinct crop) from mine),
      'rows',coalesce((select json_agg(sample order by id desc) from sample),'[]'::json))"""

def selftest(sql):
    ids=bindings()
    for role in SOURCES:
        for other in (*ids.values(),'unmapped'):
            if other==ids[role]:continue
            try:resolve(ids,other,role)
            except RuntimeError:continue
            raise RuntimeError('Unexpected ownership grant')
        data=sql(query(role,True))
        require(data['linked'] and data['count']==1 and [r['id'] for r in data['rows']]==[1],
                'Same-role isolation failed')
    print('PASS PostgreSQL same-role isolation for lots, orders and needs. Unbound and cross-role identities denied.')

def baseline():
    selftest(order.sql)
    ids=bindings()
    counts={}
    for role,(field,_,_) in SOURCES.items():
        result=order.sql(query(resolve(ids,ids[role],role)))
        data=order.api(role)
        require(data['role']==role and result['linked'],'Missing demo account')
        numbers=sorted((r['id'] for r in data[field] if field!='needs' or r.get('mine')),reverse=True)
        require(result['count']==len(numbers) and [r['id'] for r in result['rows']]==numbers[:20],
                'PostgreSQL and gateway differ for '+role)
        counts[role.lower()]=len(numbers)
        print('PASS PostgreSQL and gateway',role,len(numbers),field,'· latest IDs matched')
    return counts

if __name__=='__main__':
    request=json.load(sys.stdin)
    key=resolve(bindings(),request['subject'],request['role'])
    lab.guard()
    result=order.sql(query(key))
    require(result['linked'],'Account unavailable')
    print(json.dumps(result))
