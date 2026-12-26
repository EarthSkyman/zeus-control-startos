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
