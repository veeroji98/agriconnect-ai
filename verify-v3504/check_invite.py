"""Offline invitation regression test. No AWS calls or real credentials."""
import json,secrets,subprocess,tempfile
from pathlib import Path
from unittest.mock import patch
import release,invite
def run():
    with tempfile.TemporaryDirectory() as folder:
        fixture=Path(folder)/'accounts.json'
        roles={r:secrets.token_urlsafe(30) for r in ['farmer','consumer','business']}
        fixture.write_text(json.dumps(roles))
        def mock(service,action,*args):
            assert service=='ssm'
            if action=='send-command':
                script=json.loads(args[args.index('--parameters')+1])['commands'][0]
                old='/run/agri224/private/accounts.json'
                assert script.count(old)==1
                mock.payload=subprocess.run(['sh'],input=script.replace(old,str(fixture)),text=True,capture_output=True,check=True).stdout
                return {'Command':{'CommandId':'offline'}}
            assert action=='get-command-invocation'
            return {'Status':'Success','StandardOutputContent':mock.payload}
        with patch.object(invite.mac,'aws',mock),patch('time.sleep',lambda t:None):
            for role,value in roles.items():
                if invite.password('local',role)!=value:raise RuntimeError('Offline invitation mismatch')
                print('PASS offline invitation round trip',role)
if __name__=='__main__':run()
