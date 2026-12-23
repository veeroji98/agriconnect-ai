import hashlib,json,os,sys,re
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'state-v215'))
from check_plan import check

def token(plan,commit):
    check(plan)
    if not re.fullmatch('[a-f0-9]{40}',commit) or plan.get('errored') or plan.get('complete') is False or plan.get('resource_drift') or plan.get('deferred_changes'):
        raise ValueError('Invalid or incomplete deployment plan')
    rows=[]
    for r in plan['resource_changes']:
        after=r['change']['after']
        if r['type']=='aws_vpc' and after.get('cidr_block')!='10.42.0.0/16':raise ValueError('Incorrect VPC')
        if r['type']=='aws_subnet':
            i=['edge-a','edge-b','private-a','private-b'].index(r['index'])
            if after.get('cidr_block')!=f'10.42.{i}.0/24' or after.get('availability_zone')!=['ap-south-1a','ap-south-1b'][i%2]:raise ValueError('Incorrect subnet')
        if r['type']!='aws_route_table_association':
            tags=after.get('tags',{})
            if any(tags.get(k)!=v for k,v in dict(Project="AgriConnect",Environment="demo",ManagedBy="Terraform").items()):raise ValueError('Incorrect resource tags')
        rows.append([r['address'],r['change']])
    payload=json.dumps([commit,sorted(rows),plan['variables']],sort_keys=True,separators=(',',':'))
    return 'CREATE-'+commit+'-'+hashlib.sha256(payload.encode()).hexdigest()
if __name__=='__main__':
    print(token(json.load(sys.stdin),os.environ['GITHUB_SHA']))
