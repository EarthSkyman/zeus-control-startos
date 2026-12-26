"""Networkless bootstrap checks in a disposable, root-owned test container."""
import json
import os
from pathlib import Path
import secrets
import subprocess
import sys

assert os.getuid() == 0 and os.listdir('/sys/class/net') == ['lo']
assert not Path('/data/operator').exists()
sys.path.insert(0, '/usr/lib/zeus-control')
import access
import lnd

binding = Path('/data/binding.json')
binding.parent.mkdir(exist_ok=True)
home = Path('/data/operator/.local/share/zeus-control')
auth = Path('/mnt/auth/admin.macaroon')
tls = Path('/mnt/tls/tls.cert')
for credential in (auth, tls):
    credential.parent.mkdir(parents=True)
    credential.write_bytes(secrets.token_bytes(32))
    credential.chmod(0o600)


def denied():
    result = subprocess.run(['/usr/local/bin/start-zeus'], timeout=10, capture_output=True,
                            env=dict(os.environ, LND_IP='127.0.0.2'))
    assert result.returncode == 1 and result.stderr.startswith(b'Check Connect XBT node')


def stage(backend, manage):
    password = secrets.token_urlsafe(27)
    binding.write_text(json.dumps(dict(node='02'+'b'*64, host='host.local', backend=backend,
                                       password=password, manage=manage)))
    denied()  # No real RPC socket or valid server certificate.
    assert 'password' not in json.loads(binding.read_text())
    record = (home/'password').read_bytes()
    assert record[16:] == access.derive(password, record[:16])
    assert (home/'enabled').exists() == manage
    assert not (home/'config.json').exists()
    assert (home/'password').stat().st_uid == 1100
    denied()
    assert (home/'password').read_bytes() == record


stage('cln', True)
(home/'remembered-devices.json').write_text('[]')
stage('lnd', False)
assert not (home/'remembered-devices.json').exists()
for path, original in ((Path('/run/zeus')/lnd.MAC,auth),(Path('/run/zeus/tls.cert'),tls)):
    assert path.read_bytes() == original.read_bytes()
    assert path.stat().st_uid == 1100 and not path.stat().st_mode & 0o077
auth.unlink()
auth.symlink_to(tls)
denied()
print('Credential staging, password reset, management gate and failed enrollment passed')
