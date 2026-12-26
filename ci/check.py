"""Offline gate tests. No real node or private state."""
import http.client
import json
from pathlib import Path
import secrets
import sys
import tempfile
import threading
from types import SimpleNamespace

sys.path.insert(0, "/opt")
import adapter
import access
import control

assert control.VERSION == "1.2.0"
host = "zeus.example"
with tempfile.TemporaryDirectory() as work:
    root = Path(work)
    password = secrets.token_urlsafe(27)
    path = root / "password"
    path.write_bytes(access.record(password, password))
    local = SimpleNamespace(sessions=access.Sessions(path, "lab"), invoke=lambda raw: b"{}")
    with adapter.external(local, host, 0) as server:
        thread = threading.Thread(target=server.serve_forever)
        thread.start()
        def request(url, data=None, token="", origin="https://" + host, name=host):
            conn = http.client.HTTPConnection("127.0.0.1", server.server_port, timeout=5)
            conn.request("GET" if data is None else "POST", url, None if data is None else json.dumps(data),
                         {"Host":name, "Origin":origin, "Authorization":"Bearer "+token,
                          "Content-Type":"application/json"})
            res = conn.getresponse()
            body = res.read()
            conn.close()
            return res.status, body
        try:
            assert request("/")[0] == 200
            assert request("/", name="elsewhere")[0] == 403
            assert request("/api/v1/openapi.json")[0] == 403
            assert request("/api", {"action":"view"})[0] == 403
            for origin in ("http://"+host, "https://another.example"):
                assert request("/login", {"password":password}, origin=origin)[0] == 403
            token = json.loads(request("/login", {"password":password})[1])["token"]
            assert request("/api", {"action":"view"}, token)[0] == 200
            assert request("/api", {"action":"api_keys"}, token)[0] == 403
            assert request("/api", {"action":"system"}, token)[0] == 400
            assert request("/login", {"logout":token})[0] == 200
            assert request("/api", {"action":"view"}, token)[0] == 403
        finally:
            server.shutdown()
            thread.join()
    for backend in ("cln", "lnd"):
        command = adapter.tunnel(root, dict(target="test@node", backend=backend, rpc="/run/test.rpc"))
        assert "-oStrictHostKeyChecking=yes" in command
        assert command[-2] == ("/tmp/lightning-rpc:/run/test.rpc" if backend == "cln"
                               else "127.0.0.1:8080:127.0.0.1:8080")
print("Signed runtime, remote dashboard authentication, API isolation and forwarding checks passed")
