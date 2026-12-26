"""One-way import from read-only dependency mounts. Drop privileges before Zeus."""
import json
import os
from pathlib import Path
import pwd
import stat
import sys
import tempfile


def read_private(path):
    with open(path, 'rb', opener=lambda p, f: os.open(p, f | os.O_NOFOLLOW | os.O_NONBLOCK)) as src:
        meta = os.fstat(src.fileno())
        if not stat.S_ISREG(meta.st_mode) or not 1 <= meta.st_size <= 65536:
            raise ValueError("Invalid service credential")
        return src.read(65536)


def replace(path, data):
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as out:
        out.write(data)
    os.replace(out.name, path)


def boot():
    os.umask(0o077)
    source = Path('/data/binding.json')
    spec = json.loads(read_private(source))
    password = spec.pop('password', None)
    if spec['backend'] == 'lnd':
        cert = read_private('/mnt/tls/tls.cert')
        mac = read_private('/mnt/auth/admin.macaroon')
    elif spec['backend'] != 'cln':
        raise ValueError('Unknown backend')
    account = pwd.getpwnam('zeusapp')
    runtime = Path('/run/zeus')
    runtime.mkdir(exist_ok=True)
    os.chown(runtime, account.pw_uid, account.pw_gid)
    if password:
        replace(source, json.dumps(spec).encode())
    os.setgroups([])
    os.setgid(account.pw_gid)
    os.setuid(account.pw_uid)
    sys.path.insert(0, '/opt')
    import adapter
    home = adapter.control.HOME
    home.mkdir(mode=0o700,parents=True,exist_ok=True)
    if password:
        (home/'remembered-devices.json').unlink(missing_ok=True)
        replace(home/'password',adapter.access.record(password,password))
        if spec.get("manage") is True:
            replace(home/"enabled", b"")
        else:
            (home/"enabled").unlink(missing_ok=True)
    if spec['backend'] == 'lnd':
        target = runtime/adapter.lnd.MAC
        target.parent.mkdir(parents=True,exist_ok=True)
        replace(runtime/'tls.cert',cert)
        replace(target,mac)
    adapter.main(spec)


if __name__ == '__main__':
    try:
        boot()
    except Exception:
        sys.exit('Check Connect XBT node, dependency version, credentials, wallet unlock and sync.')
