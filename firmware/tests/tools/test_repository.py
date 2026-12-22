import ast
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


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
        for folder in ("src", "include", "tests/unit"):
            self.assertFalse(list((ROOT / folder).rglob("*.cpp")))
            self.assertFalse(list((ROOT / folder).rglob("*.exe")))

    def test_python_tools_are_valid(self):
        for folder in ("tools", "tests"):
            for path in (ROOT / folder).rglob("*.py"):
                ast.parse(path.read_text(encoding="utf-8-sig"), filename=str(path))


if __name__ == "__main__":
    unittest.main()
