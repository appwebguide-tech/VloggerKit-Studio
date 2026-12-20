"""Portable Windows entry point. Only bundled programs can be dispatched."""
import os
import runpy
import sys
from pathlib import Path

home = Path(__file__).resolve().parent
program = 'studio.py'
if len(sys.argv) > 1:
    requested = Path(sys.argv[1])
    if requested not in [home / name for name in ('editor.py', 'manager.py', 'support.py')]:
        raise SystemExit('Unsupported helper')
    program = requested.name
    del sys.argv[1]
sys.argv[0] = str(home / program)
os.chdir(home)
runpy.run_path(sys.argv[0], run_name='__main__')
