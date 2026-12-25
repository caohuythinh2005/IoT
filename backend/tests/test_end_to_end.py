"""Run isolated HTTP + MQTT + C firmware integration with disposable databases."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


class EndToEndTests(unittest.TestCase):
    def test_api_broker_and_c_firmware(self):
        root = Path(__file__).resolve().parents[1]
        scratch = root/"build/tests"
        scratch.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=scratch) as temporary:
            env = dict(os.environ, SHARED_ENV_FILE="", DATABASE_URL="sqlite:///"+(Path(temporary)/"api.db").as_posix(),
                       DEVICE_DB=str(Path(temporary)/"device.sqlite3"),
                       DEVICE_KEY_FILE=str(Path(temporary)/"device.key"),
                       DEFAULT_DEVICE_ID="smart-locker-01", MQTT_BROKER_HOST="127.0.0.1",
                       MQTT_TLS="false", MQTT_USERNAME="", MQTT_PASSWORD="", DEVICE_DEMO_DEPOSIT="false",
                       DEMO_EMAIL="true", PYTHONDONTWRITEBYTECODE="1")
            result = subprocess.run([sys.executable, "tests/run_e2e.py"], cwd=root, env=env,
                                    capture_output=True, text=True, timeout=75)
            self.assertEqual(result.returncode, 0, result.stdout+result.stderr)


if __name__ == "__main__":
    unittest.main()
