"""The MQTT network thread stays free while messages are processed."""
import threading
import time
import unittest
from types import SimpleNamespace
from unittest import mock

from app.device.mqtt import MQTTManager


class InboxTests(unittest.TestCase):
    def test_slow_processing_does_not_block_the_network_thread(self):
        manager, release, handled = MQTTManager(), threading.Event(), []

        def receive(topic, payload, retained, now):
            release.wait(5)
            if topic == "bad":
                raise ValueError("rejected")
            handled.append((topic, now))

        manager.gateway = SimpleNamespace(receive=receive)
        worker = threading.Thread(target=manager._process_messages, daemon=True)
        worker.start()
        arrived = int(time.time())
        with mock.patch("app.device.mqtt.time.time", return_value=arrived), self.assertLogs("app.device.mqtt", "ERROR"):
            for topic in ("one", "bad", "two"):
                manager._on_message(None, None, SimpleNamespace(topic=topic, payload=b"", retain=False))
            self.assertEqual(handled, [])  # returned although nothing is processed yet
            release.set()
            manager._inbox.put(None)
            worker.join(5)
        self.assertEqual(handled, [("one", arrived), ("two", arrived)])


if __name__ == "__main__":
    unittest.main()
