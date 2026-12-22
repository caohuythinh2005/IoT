"""Validate/stage ESP32 images for Wokwi. No generated files are written to repository root."""
import argparse
import hashlib
import json
import shutil
import struct
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def read_partitions(path):
    rows = []
    data = path.read_bytes()
    for start in range(0, len(data), 32):
        row = data[start:start + 32]
        if len(row) < 32 or row[:2] != b"\xaa\x50":
            break
        _, kind, subtype, offset, size, label, _flags = struct.unpack("<HBBII16sI", row)
        rows.append((kind, subtype, offset, size, label.rstrip(b"\0").decode()))
    return rows


def contained(base, name):
    path = (base / name).resolve()
    if not path.is_relative_to(base.resolve()):
        raise ValueError(f"Artifact escapes build directory: {name}")
    return path


def validate_images(directory, flasher):
    flash_files = flasher.get("flash_files", {})
    if len(flash_files) < 3:
        raise ValueError("Missing bootloader/partition/application flash entries")
    intervals = []
    for address, name in flash_files.items():
        path = contained(directory, name)
        size = path.stat().st_size
        start = int(address, 0)
        if not size or start < 0:
            raise ValueError("Empty image or negative flash address")
        intervals.append((start, start + size, name))
    intervals.sort()
    for previous, current in zip(intervals, intervals[1:]):
        if previous[1] > current[0]:
            raise ValueError("Flash images overlap")
    table_entry = next((x for x in intervals if x[0] == 0x8000), None)
    if not table_entry:
        raise ValueError("ESP32 partition table entry is missing")
    partitions = read_partitions(contained(directory, table_entry[2]))
    factory = [p for p in partitions if p[0] == 0 and p[1] == 0]
    if len(factory) != 1:
        raise ValueError("Exactly one factory application partition is required")
    _, _, offset, capacity, _ = factory[0]
    app = next((x for x in intervals if x[0] == offset), None)
    if not app or app[1] - app[0] > capacity:
        raise ValueError("Application exceeds its partition or uses the wrong offset")
    for entry in (intervals[0], app):
        if contained(directory, entry[2]).read_bytes()[:1] != b"\xe9":
            raise ValueError("Invalid ESP32 executable image")
    return [name for _, _, name in intervals]


def manifest(directory, flasher, elf="smart_locker.elf"):
    names = validate_images(directory, flasher) + [elf, "flasher_args.json"]
    if contained(directory, elf).read_bytes()[:4] != b"\x7fELF":
        raise ValueError("Invalid ELF file")
    values = {}
    for name in names:
        path = contained(directory, name)
        values[name] = {"size": path.stat().st_size, "sha256": hashlib.sha256(path.read_bytes()).hexdigest()}
    (directory / "manifest.json").write_text(json.dumps({"schema_version": 1, "files": values}, indent=2)+"\n")


def stage(source, destination):
    mapping = {"bootloader.bin": "bootloader.bin", "partitions.bin": "partitions.bin",
               "firmware.bin": "smart_locker.bin", "firmware.elf": "smart_locker.elf"}
    for name in mapping:
        if not (source / name).is_file():
            raise ValueError(f"Missing compiled output: {source / name}")
    destination.parent.mkdir(parents=True, exist_ok=True)
    # All validation precedes publishing any new output files.
    with tempfile.TemporaryDirectory(prefix="wokwi-stage-", dir=destination.parent) as temporary:
        work = Path(temporary)
        for name, target in mapping.items():
            shutil.copy2(source / name, work / target)
        factory = [p for p in read_partitions(work / "partitions.bin") if p[0] == 0 and p[1] == 0]
        if len(factory) != 1:
            raise ValueError("Invalid factory partition table")
        header = (work / "bootloader.bin").read_bytes()
        modes = {0: "qio", 1: "qout", 2: "dio", 3: "dout"}
        frequencies = {0: "40m", 1: "26m", 2: "20m", 15: "80m"}
        if len(header) < 4 or header[0] != 0xe9:
            raise ValueError("Invalid bootloader image header")
        mode = modes[header[2]]
        frequency = frequencies[header[3] & 15]
        flash_size = str(1 << (header[3] >> 4)) + "MB"
        flasher = {"write_flash_args": ["--flash_mode", mode, "--flash_size", flash_size, "--flash_freq", frequency],
                   "flash_settings": {"flash_mode": mode, "flash_size": flash_size, "flash_freq": frequency},
                   "flash_files": {"0x1000": "bootloader.bin", "0x8000": "partitions.bin", hex(factory[0][2]): "smart_locker.bin"},
                   "extra_esptool_args": {"chip": "esp32", "before": "default_reset", "after": "hard_reset"}}
        (work / "flasher_args.json").write_text(json.dumps(flasher, indent=2)+"\n")
        manifest(work, flasher)
        destination.mkdir(parents=True, exist_ok=True)
        for name in [*mapping.values(), "flasher_args.json", "manifest.json"]:
            shutil.copy2(work / name, destination / name)
    verify(destination)


def verify(directory):
    document = json.loads((directory / "manifest.json").read_text())
    for name, expected in document["files"].items():
        path = contained(directory, name)
        if path.stat().st_size != expected["size"] or hashlib.sha256(path.read_bytes()).hexdigest() != expected["sha256"]:
            raise ValueError(f"Artifact integrity mismatch: {name}")
    validate_images(directory, json.loads((directory / "flasher_args.json").read_text()))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--source", type=Path,
                        default=ROOT.parent / "firmware/build/platformio/firmware/wokwi")
    parser.add_argument("--destination", type=Path, default=ROOT / "build/wokwi")
    parser.add_argument("--verify", action="store_true")
    parser.add_argument("--native", action="store_true")
    args = parser.parse_args()
    if args.verify:
        verify(args.destination)
    elif args.native:
        manifest(args.destination, json.loads((args.destination / "flasher_args.json").read_text()))
        verify(args.destination)
    else:
        stage(args.source, args.destination)
    print(f"PASS: Wokwi flash images, partition limits and SHA256 manifest: {args.destination}")


if __name__ == "__main__":
    main()
