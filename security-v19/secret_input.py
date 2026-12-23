import os,stat,re,warnings,getpass,sys
from pathlib import Path

def validate(value):
    if not re.fullmatch(r'sk-[a-zA-Z0-9_-]{12,509}',value):
        raise RuntimeError('Invalid API key format')
    return value

def prompt():
    if not sys.stdin.isatty():raise RuntimeError('Use a terminal for hidden input')
    with warnings.catch_warnings():
        warnings.simplefilter('error',getpass.GetPassWarning)
        try:return validate(getpass.getpass('API key for this portal session (hidden): ').strip())
        except (getpass.GetPassWarning,EOFError):raise RuntimeError('Hidden input unavailable') from None

def mounted(path,project):
    try:
        p=Path(path)
        if not p.is_absolute() or p.is_symlink() or p.resolve().is_relative_to(project.resolve()):
            raise ValueError()
        with os.fdopen(os.open(p,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK),'rb') as f:
            info=os.fstat(f.fileno())
            if (not stat.S_ISREG(info.st_mode) or info.st_uid!=os.getuid()
                or stat.S_IMODE(info.st_mode) not in (0o400,0o600) or info.st_nlink!=1):
                raise ValueError()
            raw=f.read(515)
            if len(raw)>514:raise ValueError()
            return validate(raw.decode('ascii').removesuffix('\n').removesuffix('\r'))
    except (OSError,ValueError):
        raise RuntimeError('Use a private, owner-only regular key file outside the project (0400 or 0600)') from None
