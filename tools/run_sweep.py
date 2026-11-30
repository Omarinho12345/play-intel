"""Run the Google Play charts sweep via node as a python child.
Python parent = reliable background session + completion notifications.
Usage: python tools/run_sweep.py [extra node args...]
"""
import glob, os, subprocess, sys

ROOT = os.path.expanduser('~/play-intel')
hits = glob.glob(os.path.expanduser('~/AppData/Local/hermes/tools/node-*/node.exe'))
node = hits[0] if hits else 'node'

cmd = [node, 'collectors/collect_charts.mjs'] + sys.argv[1:]
print(f"run_sweep: {' '.join(cmd)}")
r = subprocess.call(cmd, cwd=ROOT)
print(f"run_sweep: node exited with {r}")
raise SystemExit(r)
