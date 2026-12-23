import json,sys
def check(plan):
    expected={'aws_vpc.demo','aws_internet_gateway.edge','aws_route_table.edge','aws_route_table.private'}
    for zone in ['edge-a','edge-b','private-a','private-b']:
        for kind in ['aws_subnet','aws_route_table_association']:
            expected.add(f'{kind}.segment["{zone}"]')
    seen=set()
    for row in plan['resource_changes']:
        address=row['address']
        if address not in expected or address in seen or row['change']['actions']!=['create']:
            raise ValueError('Unexpected resource, drift or non-create action. Review the plan.')
        if row['type']=='aws_subnet' and row['change']['after'].get('map_public_ip_on_launch') is not False:
            raise ValueError('Automatic public IP enabled or unknown')
        seen.add(address)
    if seen!=expected:raise ValueError('Expected exactly twelve planned resources')
if __name__=='__main__':
    check(json.load(sys.stdin))
    print('PASS V21.5 S3-backed plan: 12 to add, 0 to change, 0 to destroy. Network not applied.')
