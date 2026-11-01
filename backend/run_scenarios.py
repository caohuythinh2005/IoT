"""Run the isolated backend/MQTT/firmware integration scenario."""
from pathlib import Path
import subprocess
import sys
raise SystemExit(subprocess.call([sys.executable, '-B', '-m', 'unittest', 'discover', '-s', 'tests', '-p', 'test_end_to_end.py', '-v'], cwd=Path(__file__).resolve().parent))
