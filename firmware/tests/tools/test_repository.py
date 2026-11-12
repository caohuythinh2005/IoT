import ast
import importlib.util
import json
import re
import struct
import tempfile
import tomllib
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location("stage_wokwi", ROOT / "tools/stage_wokwi.py")
stage = importlib.util.module_from_spec(spec)
spec.loader.exec_module(stage)


class RepositoryTests(unittest.TestCase):
    def test_module_boundaries(self):
        public = ROOT / "include"
        self.assertEqual({p.name for p in public.iterdir() if p.is_dir()},
                         {"app", "locker", "panel", "edge", "protocol", "ports", "config"})
        # Portable modules cannot silently acquire ESP-IDF or platform includes.
        for folder in ("include", "src/locker", "src/panel", "src/edge", "src/protocol", "src/config"):
            for path in (ROOT / folder).rglob("*"):
                if path.suffix not in (".c", ".h"):
                    continue
                includes = re.findall(r'^#include\s+["<]([^">]+)', path.read_text(), re.M)
                for header in includes:
                    self.assertFalse(header.startswith(("esp_", "driver/", "freertos/", "platform/")),
                                     f"{path}: platform dependency {header}")
        for path in (ROOT / "src/protocol").glob("*.c"):
            source = path.read_text()
            self.assertNotIn("internal.h", source)
            self.assertNotIn("locker_app_t", source)
        for path in public.rglob("*.h"):
            self.assertNotIn("internal.h", path.read_text())

    def test_root_allowlist(self):
        allowed = {".clang-format", ".gitignore", "CMakeLists.txt", "CMakePresets.json", "README.md", "build.bat", "build.sh"}
        self.assertEqual({p.name for p in ROOT.iterdir() if p.is_file()}, allowed)

    def test_no_cpp_or_root_binaries(self):
        for folder in ("src", "include", "simulation/host", "tests/unit"):
            self.assertFalse(list((ROOT / folder).rglob("*.cpp")))
            self.assertFalse(list((ROOT / folder).rglob("*.exe")))

    def test_python_tools_are_valid(self):
        for folder in ("tools", "simulation", "tests"):
            for path in (ROOT / folder).rglob("*.py"):
                ast.parse(path.read_text(encoding="utf-8-sig"), filename=str(path))

    def test_hardware_single_source(self):
        wokwi = tomllib.loads((ROOT / "simulation/hardware/wokwi.toml").read_text())
        base = ROOT / "simulation/hardware"
        self.assertEqual((base / wokwi["wokwi"]["firmware"]).resolve(), ROOT / "build/esp32/flasher_args.json")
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
