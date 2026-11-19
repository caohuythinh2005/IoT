"""Reproducible clean build/test/staging pipeline; all outputs stay under build/."""
import argparse
import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def environment():
    env = os.environ.copy()
    cache = ROOT / ".tools" if (ROOT / ".tools").is_dir() else ROOT.parent / ".tools"
    for sub in ("pio-venv/bin", "pio-venv/Scripts"):
        local = cache / sub
        if local.is_dir():
            env["PATH"] = str(local) + os.pathsep + env.get("PATH", "")
            break
    if (cache / "platformio").is_dir():
        env["PLATFORMIO_CORE_DIR"] = str(cache / "platformio")
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    return env


def command(name, env):
    found = shutil.which(name, path=env["PATH"])
    if not found:
        raise RuntimeError(f"Required build tool is not installed: {name}")
    return found


def fresh(directory):
    target = directory.resolve()
    build = (ROOT / "build").resolve()
    if target == build or not target.is_relative_to(build) or directory.is_symlink():
        raise RuntimeError(f"Refusing unsafe build cleanup: {directory}")
    if target.exists():
        shutil.rmtree(target)


def run_step(name, argv, env, output, report):
    print(f"[START] {name}", flush=True)
    started = time.monotonic()
    log = output / (name + ".log")
    with log.open("w", encoding="utf-8") as stream:
        result = subprocess.run(list(map(str, argv)), cwd=ROOT, env=env,
                                stdout=stream, stderr=subprocess.STDOUT)
    entry = {"step": name, "passed": result.returncode == 0,
             "seconds": round(time.monotonic() - started, 2), "log": str(log.relative_to(ROOT))}
    report["steps"].append(entry)
    if result.returncode:
        print(log.read_text(encoding="utf-8", errors="replace")[-12000:], flush=True)
        raise RuntimeError(f"{name} failed; see {log}")
    print(f"[PASS] {name} ({entry['seconds']}s)", flush=True)


def firmware(env, clean=False):
    idf = shutil.which("idf.py", path=env["PATH"])
    if idf:
        if clean:
            fresh(ROOT / "build/esp32")
        launcher = [sys.executable, idf] if idf.endswith(".py") else [idf]
        yield "firmware", [*launcher, "-B", "build/esp32", "build"]
        yield "stage", [sys.executable, "-B", "tools/stage_wokwi.py", "--native"]
    else:
        if clean:
            fresh(ROOT / "build/platformio/firmware/esp32dev")
        (ROOT / "build/config").mkdir(parents=True, exist_ok=True)
        pio = command("platformio", env)
        yield "firmware", [pio, "run", "--project-dir", ROOT,
                            "--project-conf", ROOT / "config/esp32/platformio.ini"]
        yield "stage", [sys.executable, "-B", "tools/stage_wokwi.py"]
    yield "verify", [sys.executable, "-B", "tools/stage_wokwi.py", "--verify"]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--skip-firmware", action="store_true")
    parser.add_argument("--firmware-only", action="store_true")
    parser.add_argument("--incremental", action="store_true")
    args = parser.parse_args()
    if args.skip_firmware and args.firmware_only:
        parser.error("Choose at most one pipeline restriction")
    env = environment()
    output = ROOT / "build/validation"
    output.mkdir(parents=True, exist_ok=True)
    report = {"passed": False, "firmware_skipped": args.skip_firmware, "steps": []}
    try:
        if not args.firmware_only:
            host = output / "host"
            if not args.incremental:
                fresh(host)
            cmake = command("cmake", env)
            ninja = command("ninja", env)
            run_step("configure-host", [cmake, "-S", ROOT, "-B", host, "-G", "Ninja",
                     "-DLOCKER_BUILD_HOST=ON", "-DCMAKE_BUILD_TYPE=Debug",
                     f"-DCMAKE_MAKE_PROGRAM={ninja}", f"-DPython3_EXECUTABLE={sys.executable}"], env, output, report)
            run_step("build-host", [cmake, "--build", host], env, output, report)
            run_step("test-host", [command("ctest", env), "--test-dir", host,
                     "--output-on-failure", "--output-junit", host / "ctest.xml"], env, output, report)
        if not args.skip_firmware:
            for name, argv in firmware(env, clean=not args.incremental):
                run_step(name, argv, env, output, report)
        report["passed"] = True
    except (RuntimeError, OSError) as error:
        report["error"] = str(error)
        print(f"[FAIL] {error}", file=sys.stderr, flush=True)
    finally:
        (output / "report.json").write_text(json.dumps(report, indent=2)+"\n", encoding="utf-8")
    print(f"Pipeline report: {output / 'report.json'}", flush=True)
    raise SystemExit(0 if report["passed"] else 1)


if __name__ == "__main__":
    main()
