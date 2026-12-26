"""Offline initial password setup for a mounted StartOS test volume."""
import getpass
import os
import sys
import warnings

sys.path.insert(0, "/usr/lib/zeus-control")
import access
import control

if os.getuid() != 1100 or not sys.stdin.isatty():
    sys.exit("Run interactively as zeusapp with the service stopped.")
os.umask(0o077)
warnings.simplefilter("error", getpass.GetPassWarning)
home = control.HOME
home.mkdir(mode=0o700, parents=True, exist_ok=True)
value = access.record(getpass.getpass("Initial dashboard password: "), getpass.getpass("Confirm: "))
with (home / "password").open("xb") as f:
    f.write(value)
print("Initial password configured.")
