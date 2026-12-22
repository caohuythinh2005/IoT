import importlib.util
import json
import struct
import tempfile
import tomllib
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("stage_wokwi", ROOT / "tools/stage_wokwi.py")
stage = importlib.util.module_from_spec(spec)
spec.loader.exec_module(stage)


class WokwiProjectTests(unittest.TestCase):
    def test_hardware_single_source(self):
        wokwi = tomllib.loads((ROOT / "wokwi/wokwi.toml").read_text())
        base = ROOT / "wokwi"
        self.assertEqual((base / wokwi["wokwi"]["firmware"]).resolve(), ROOT / "build/wokwi/flasher_args.json")
        diagram = json.loads((base / "diagram.json").read_text())
        ids = [p["id"] for p in diagram["parts"]]
        self.assertEqual(len(ids), len(set(ids)))
        for source, target, *_ in diagram["connections"]:
            for endpoint in (source, target):
                self.assertIn(endpoint.split(":")[0], ids + ["$serialMonitor"])


class StagingTests(unittest.TestCase):
    def setUp(self):
        scratch = ROOT / "build/test-tools"
        scratch.mkdir(parents=True, exist_ok=True)
        self.temp = tempfile.TemporaryDirectory(dir=scratch)
        self.base = Path(self.temp.name)
        self.source, self.target = self.base / "source", self.base / "target"
        self.source.mkdir()
        (self.source / "bootloader.bin").write_bytes(b"\xe9\0\x02\x20" + b"\0" * 32)
        (self.source / "firmware.bin").write_bytes(b"\xe9\0\x02\x20" + b"\0" * 60)
        (self.source / "firmware.elf").write_bytes(b"\x7fELF" + b"\0" * 32)
        (self.source / "partitions.bin").write_bytes(struct.pack("<HBBII16sI", 0x50aa, 0, 0, 0x30000, 4096, b"factory", 0))

    def tearDown(self):
        self.temp.cleanup()

    def test_offset_read_from_partition_table(self):
        stage.stage(self.source, self.target)
        args = json.loads((self.target / "flasher_args.json").read_text())
        self.assertIn("0x30000", args["flash_files"])
        stage.verify(self.target)

    def test_modified_artifact_rejected(self):
        stage.stage(self.source, self.target)
        (self.target / "smart_locker.bin").write_bytes(b"corrupt")
        with self.assertRaises(ValueError):
            stage.verify(self.target)

    def test_oversize_application_rejected_before_publish(self):
        (self.source / "firmware.bin").write_bytes(b"\xe9\0\x02\x20" + b"\0" * 5000)
        with self.assertRaises(ValueError):
            stage.stage(self.source, self.target)
        self.assertFalse(self.target.exists())

    def test_path_traversal_rejected(self):
        with self.assertRaises(ValueError):
            stage.contained(self.source, "../escape.bin")


if __name__ == "__main__":
    unittest.main()
