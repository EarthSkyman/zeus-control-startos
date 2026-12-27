"""StartOS-specific process wrapper around the unmodified Zeus 1.3.0 modules."""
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
import ipaddress
from contextlib import contextmanager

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


@contextmanager
def transport(backend, ip):
    if backend == "cln":
        yield
        return
    if backend != "lnd":
        raise ValueError("Unknown backend")
    address = ipaddress.ip_address(ip)
    # Forward opaque TLS bytes. The node certificate covers 127.0.0.1.
    target = f"TCP4:{address}:8080" if address.version == 4 else f"TCP6:[{address}]:8080"
    with subprocess.Popen(["socat", "TCP4-LISTEN:8080,bind=127.0.0.1,reuseaddr,fork", target],
                          stderr=subprocess.DEVNULL) as relay:
        try:
            for _ in range(50):
                time.sleep(.05)
                if relay.poll() is not None:
                    raise RuntimeError("Local REST port occupied")
                if listening():
                    yield
                    return
            raise RuntimeError("REST relay unavailable")
        finally:
            relay.terminate()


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
            cfg = lnd.enroll(Path("/run/zeus"), pin, True)
        else:
            cfg = bridge.enroll(Path("/mnt/rpc/lightning-rpc"), pin, create=True)
            if not cfg["address"]:
                raise ValueError("Existing address required")
            cfg.update(manage_options=False, service=None)
        control.atomic("config.json", json.dumps(cfg))
    control.verify(cfg)
    if not (home / "token").exists():
        control.atomic("token", secrets.token_urlsafe(32))
    return cfg


def main(spec):
    signal.signal(signal.SIGTERM, lambda *_: sys.exit(0))
    home = control.HOME
    if (home / "password").stat().st_size != 80:
        raise ValueError("Initial password required")
    with (home / "instance.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        with transport(spec["backend"], os.getenv("LND_IP")):
            cfg = enroll(spec, home)
            with web.setup(home, cfg, 0) as local, external(local, spec["host"]) as public:
                while True:
                    public.handle_request()
                    local.service_actions()


def listening():
    import socket
    try:
        with socket.create_connection(("127.0.0.1", 8080), timeout=1):
            return True
    except OSError:
        return False
