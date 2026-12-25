"""Cloud read-only bridge. All SQL is fixed at build time. No HTTP parameters select the account."""
import json
from pathlib import Path
import sys
from uuid import UUID

import subprocess
def sql(text):
    proc=subprocess.run(["/usr/bin/psql","-X","-qAt","-v","ON_ERROR_STOP=1"],input=text+";\n",text=True,capture_output=True,timeout=8,check=True)
    return json.loads(proc.stdout)

# The account IDs are the explicit demo IDs from the V3 migration.
# A personal profile's interest or a role name from the browser is never a binding.
SOURCES={
 'Farmer': ('lots','seller',"select id,seller,crop,kg,case when kg=0 then 'Sold out' when active then 'Active' else 'Hidden' end as state from lot"),
 'Consumer': ('orders','buyer',"select t.id,t.buyer,l.crop,t.kg,t.status as state from trade t join lot l on l.id=t.lot"),
 'Business': ('needs','requester',"select id,requester,crop,kg,concat('Due ',deadline::text) as state from demand")
}
HOME=Path('account')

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

def query(key):
    _,column,source=SOURCES[key]
    # key can only be a hardcoded SOURCES key. Neither UUID nor request fields enter SQL.
    metric={"Farmer":"state='Active'","Consumer":"state='Delivered'","Business":"true"}[key]
    return f"""with 
    principal as (select id from agri210c.principal where id='{key}' and role='{key}'),
    records as ({source}),
    mine as (select r.id,c.name as crop,r.kg,r.state from records r
      join principal p on p.id=r.{column} join crop c on c.id=r.crop),
    sample as (select * from mine order by id desc limit 20)
    select json_build_object('linked',exists(select 1 from principal),
      'count',(select count(*) from mine),
      'weight',(select coalesce(sum(kg),0) from mine where {metric}),
      'crops',(select count(distinct crop) from mine),
      'rows',coalesce((select json_agg(sample order by id desc) from sample),'[]'::json))"""

if __name__=='__main__':
    request=json.load(sys.stdin)
    key=resolve(bindings(),request['subject'],request['role'])
    result=sql(query(key))
    require(result['linked'],'Account unavailable')
    print(json.dumps(result))
