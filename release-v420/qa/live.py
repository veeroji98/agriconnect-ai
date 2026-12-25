import sys
from pathlib import Path
here=Path(__file__).resolve().parent
sys.path[:0]=[str(here),str(here.parent.parent/'portal-v2110c')]
try:
    import mac,invite,browser
    if mac.aws('sts','get-caller-identity')['Arn']!='arn:aws:iam::965952693857:user/agri-deployer':raise RuntimeError()
    iid=mac.target()
    if iid!='i-0bd3d7e64af4bfc5d':raise RuntimeError()
    browser.run(password=lambda role:invite.password(iid,role))
except Exception as e:
    sys.exit('STOP demo browser '+type(e).__name__+' | see last CHECK. Keep credentials and sign-in URLs private.')
