"""Portable Windows entry point. Only bundled programs can be dispatched."""
import os
import runpy
import sys
from pathlib import Path

home = Path(__file__).resolve().parent
program = 'desktop.py'
if sys.argv[1:] == ['--advanced']:
    program = 'studio.py'
    sys.argv.pop()
elif len(sys.argv) > 1 and sys.argv[1:] not in (['--check'],['--check60'],['--devices']):
    requested = Path(sys.argv[1])
    if requested not in [home / name for name in ('studio.py', 'editor.py', 'manager.py', 'support.py')]:
        raise SystemExit('Unsupported helper')
    program = requested.name
    del sys.argv[1]
sys.argv[0] = str(home / program)
os.chdir(home)
runpy.run_path(sys.argv[0], run_name='__main__')
