"""StartOS-specific process wrapper around the unmodified Zeus 1.2.0 modules."""
import fcntl
import http.server
import json
import os
from pathlib import Path
import re
import secrets
import signal
import subprocess
import sys
import time

sys.path.insert(0, "/usr/lib/zeus-control")
import access
import bridge
import control
import lnd
import web


class Dashboard(web.UI):
    def do_POST(self):
        # StartOS terminates HTTPS. Validate the original external origin before
        # adapting it for Zeus's HTTP-only remote handler. Never trust X-Forwarded-*.
        if self.headers.get_all("Origin") != ["https://" + self.server.host]:
            return self.send(code=403)
        self.headers.replace_header("Origin", "http://" + self.server.host)
        super().do_POST()


class External(http.server.ThreadingHTTPServer):
    remote = True
    daemon_threads = False

    def authorized(self, ip):
        # No Tailscale identity at this boundary. Zeus checks the password
        # session on every operator request. Static assets are public.
        return True

    def handle_error(self, *args):
        pass


def external(local, host, port=8790):
    if not re.fullmatch(r"[a-z0-9][a-z0-9.-]*(?::[0-9]{1,5})?", host):
        raise ValueError("Invalid host")
    def invoke(raw):
        req = json.loads(raw)
        if isinstance(req, dict) and req == {"action":"system", "operation":"status"}:
            return local.invoke(raw)
        if not isinstance(req, dict) or req.get("action") in ("system", "api_keys") or "_v1" in req:
            raise ValueError("Host managed")
        return local.invoke(raw)

    def unmanaged(req):
        raise ValueError("Host managed")

    server = External(("0.0.0.0", port), Dashboard)
    server.host = host
    server.sessions = local.sessions
    server.invoke = invoke
    server.enable_settings = unmanaged
    server.timeout = .25
    return server


def tunnel(root, spec):
    target = spec["target"]
    if not re.fullmatch(r"[a-z_][a-z0-9_-]*@[a-zA-Z0-9][a-zA-Z0-9.-]*", target):
        raise ValueError("Invalid SSH target")
    if spec["backend"] == "cln":
        remote = spec["rpc"]
        if not re.fullmatch(r"/[a-zA-Z0-9/_.-]+", remote):
            raise ValueError("Invalid socket")
        forward = "/tmp/lightning-rpc:" + remote
    elif spec["backend"] == "lnd":
        forward = "127.0.0.1:8080:127.0.0.1:8080"
    else:
        raise ValueError("Invalid backend")
    return ["ssh", "-F", "/dev/null", "-NT", "-oBatchMode=yes", "-oIdentitiesOnly=yes",
            "-oStrictHostKeyChecking=yes", "-oUserKnownHostsFile=" + str(root / "known_hosts"),
            "-oExitOnForwardFailure=yes", "-oStreamLocalBindUnlink=yes", "-oServerAliveInterval=15",
            "-oServerAliveCountMax=2", "-oConnectTimeout=10", "-i", str(root / "id_ed25519"),
            "-L", forward, target]


def enroll(spec, home):
    pin = spec["node"]
    if not re.fullmatch(r"0[23][a-f0-9]{64}", pin):
        raise ValueError("Node pin required")
    config = home / "config.json"
    if config.exists():
        cfg = json.loads(config.read_text())
        if cfg["node"] != pin or cfg.get("backend", "cln") != spec["backend"]:
            raise ValueError("Wrong binding")
    else:
        if spec["backend"] == "lnd":
            cfg = lnd.enroll(Path.home() / "connection/lnd", pin, True)
        else:
            cfg = bridge.enroll(Path("/tmp/lightning-rpc"), pin, spec["address"])
            if not cfg["address"]:
                raise ValueError("Existing address required")
            cfg.update(manage_options=False, service=None)
        control.atomic("config.json", json.dumps(cfg))
    control.verify(cfg)
    if not (home / "token").exists():
        control.atomic("token", secrets.token_urlsafe(32))
    return cfg


def main():
    os.umask(0o077)
    root = Path.home() / "connection"
    home = control.HOME
    home.mkdir(parents=True, mode=0o700, exist_ok=True)
    if (home / "password").stat().st_size != 80:
        raise ValueError("Initial password required")
    with (home / "instance.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        spec = json.loads((root / "node.json").read_text())
        with subprocess.Popen(tunnel(root, spec), stderr=subprocess.DEVNULL) as ssh:
            try:
                for _ in range(40):
                    if ssh.poll() is not None:
                        raise RuntimeError("Tunnel unavailable")
                    ready = (Path("/tmp/lightning-rpc").is_socket() if spec["backend"] == "cln"
                             else listening())
                    if ready:
                        break
                    time.sleep(.5)
                else:
                    raise RuntimeError("Tunnel timeout")
                cfg = enroll(spec, home)
                with web.setup(home, cfg, 0) as local, external(local, spec["host"]) as public:
                    while ssh.poll() is None:
                        public.handle_request()
                        local.service_actions()
                    raise RuntimeError("Tunnel ended")
            finally:
                ssh.terminate()


def listening():
    import socket
    try:
        with socket.create_connection(("127.0.0.1", 8080), timeout=1):
            return True
    except OSError:
        return False


if __name__ == "__main__":
    signal.signal(signal.SIGTERM, lambda *_: sys.exit(0))
    try:
        main()
    except Exception:
        sys.exit("Check private provisioning, SSH, XBT node identity, credentials and sync.")
