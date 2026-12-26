"""Use actual OpenSSH over loopback to exercise both forwarding types."""
import os
from pathlib import Path
import socket
import subprocess
import sys
import tempfile
import time

sys.path.insert(0, "/opt")
import adapter

os.umask(0o077)
with tempfile.TemporaryDirectory(dir="/run") as work:
    root = Path(work)
    key = root / "id_ed25519"
    subprocess.run(["ssh-keygen","-q","-t","ed25519","-N","","-f",key],check=True)
    (root / "authorized").write_bytes(key.with_suffix(".pub").read_bytes())
    (root / "known_hosts").write_bytes(b"127.0.0.1 " + Path("/etc/ssh/ssh_host_ed25519_key.pub").read_bytes())
    import pwd
    user = pwd.getpwnam("zeusapp")
    uid = user.pw_uid
    for item in [root, *root.iterdir()]:
        os.chown(item, uid, -1)
    with subprocess.Popen(["/usr/sbin/sshd","-D","-f","/dev/null","-oListenAddress=127.0.0.1",
                           "-oPasswordAuthentication=no","-oUsePAM=yes","-oAuthorizedKeysFile="+str(root/"authorized"),
                           "-oHostKey=/etc/ssh/ssh_host_ed25519_key"]) as daemon:
        try:
            time.sleep(.5)
            for backend in ("cln", "lnd"):
                unix = backend == "cln"
                target = str(root/"test.rpc") if unix else ("127.0.0.1",18080)
                local = "/tmp/lightning-rpc" if unix else ("127.0.0.1",8080)
                cmd = adapter.tunnel(root,dict(target="zeusapp@127.0.0.1",backend=backend,rpc=target))
                # Both SSH endpoints share one namespace only in this offline fixture.
                if not unix:
                    cmd[-2] = cmd[-2].removesuffix(":8080")+":18080"
                family = socket.AF_UNIX if unix else socket.AF_INET
                with socket.socket(family) as listener, socket.socket(family) as client:
                    listener.bind(target)
                    if unix:
                        os.chown(target, uid, -1)
                    listener.listen()
                    listener.settimeout(5)
                    client.settimeout(5)
                    with subprocess.Popen(cmd, user=uid, group=user.pw_gid, extra_groups=[]) as ssh:
                        try:
                            for _ in range(60):
                                if ssh.poll() is not None:
                                    raise RuntimeError("forwarder exited")
                                try:
                                    client.connect(local)
                                    break
                                except (ConnectionError,FileNotFoundError):
                                    client.close()
                                    client = socket.socket(family)
                                    client.settimeout(5)
                                    time.sleep(.1)
                            client.sendall(b"hello")
                            with listener.accept()[0] as remote:
                                remote.settimeout(5)
                                assert remote.recv(5) == b"hello"
                                remote.sendall(b"response")
                                assert client.recv(8) == b"response"
                            print(backend, "SSH transport passed")
                        finally:
                            client.close()
                            ssh.terminate()
        finally:
            daemon.terminate()
