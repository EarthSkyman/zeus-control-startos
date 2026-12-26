"""LND publishes channel policies asynchronously. Never repeat the write."""
from pathlib import Path
path = Path("tests/vm/lnd-regtest")
source = path.read_text()
check = '        assert manager.snapshot().channels[keys[a]]["ppm"]==23'
assert source.count(check) == 1
path.write_text(source.replace(check, '''        for _ in range(20):
            if manager.snapshot().channels[keys[a]]["ppm"]==23:
                break
            time.sleep(.5)
''' + check))

# Exercise the packaged opaque REST forwarder against the live regtest daemon.
source = path.read_text()
assert source.count('--restlisten=127.0.0.1:8080') == 1
source = source.replace('--restlisten=127.0.0.1:8080','--restlisten=127.0.0.2:8080')
source = source.replace('client=lnd.Client(node)', '''sys.path.insert(0,"/opt")
import adapter,atexit
relay=adapter.transport("lnd","127.0.0.2")
relay.__enter__()
atexit.register(relay.__exit__,None,None,None)
client=lnd.Client(node)''')
path.write_text(source)
path = Path('tests/lab.py')
source = path.read_text()
marker = '    endpoint = base / "0/regtest/lightning-rpc"'
assert source.count(marker) == 1
path.write_text(source.replace(marker,marker+'''
    sys.path.insert(0,"/opt")
    import adapter
    with adapter.transport("cln",None):
        scope=adapter.bridge.credentials(endpoint)
        assert adapter.bridge.bounded_request(endpoint,scope,"getinfo",{})["network"]=="regtest"
        print("CLN direct socket OK")
'''))
