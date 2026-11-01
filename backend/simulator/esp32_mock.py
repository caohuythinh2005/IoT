"""Launch the real C firmware simulator through the schema-v4 MQTT bridge."""
from pathlib import Path
import runpy
import sys
root = Path(__file__).resolve().parents[2]
if '--sim' not in sys.argv:
    sys.argv.extend(['--sim', str(root/'firmware/build/host/simulation/host/locker_sim.exe')])
runpy.run_path(str(root/'firmware/simulation/server/bridge.py'), run_name='__main__')
