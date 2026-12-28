#!/usr/bin/env python3
"""Compare public Blood declarations and bundle one Linux release."""
import argparse
import difflib
import gzip
import hashlib
import io
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tarfile
import zipfile

ROOT = Path(__file__).resolve().parents[1]
BASELINE = ROOT / "docs/api-1.0.txt"
VERSION = (ROOT / "VERSION").read_text().strip()


def blood(*args):
    cli = os.environ.get("BLOOD", "blood")
    output = subprocess.check_output([cli, *args, "--json"], cwd=ROOT, text=True, timeout=90)
    return json.loads(output)


def normalize(text):
    return " ".join(re.sub(r"//[^\n]*", "", text).split())


def checksum_files(files):
    sums = "".join(f"{hashlib.sha256(data).hexdigest()}  {name}\n"
                   for name, (data, _) in sorted(files.items()))
    return dict(files, SHA256SUMS=(sums.encode(), 0o644))


def write_source(target, prefix, files):
    with zipfile.ZipFile(target, "w") as out:
        for name, (data, mode) in checksum_files(files).items():
            info = zipfile.ZipInfo(prefix + "/" + name)
            info.create_system = 3
            info.external_attr = (0o100000 | mode) << 16
            out.writestr(info, data, compress_type=zipfile.ZIP_DEFLATED, compresslevel=9)


def write_kit(target, prefix, files):
    with target.open("wb") as f, gzip.GzipFile(filename="", mode="wb", fileobj=f, mtime=0) as gz:
        with tarfile.open(fileobj=gz, mode="w") as out:
            for name, (data, mode) in checksum_files(files).items():
                info = tarfile.TarInfo(prefix + "/" + name)
                info.mode = mode
                info.size = len(data)
                out.addfile(info, io.BytesIO(data))


def declarations():
    cli = os.environ.get("BLOOD", "blood")
    pin = re.search(r'toolchain:\s*"([^"]+)"', (ROOT / "workspace.blood").read_text())[1]
    os.environ.update(BLOOD_TOOLCHAIN=pin, BLOOD_OFFLINE="1")
    if subprocess.check_output([cli, "--version"], text=True).split()[:2] != ["blood", pin]:
        raise SystemExit("Expected Blood " + pin)
    path, = (ROOT / "packages").glob("*/package.blood")
    text = normalize(path.read_text())
    name = re.search(r'name:\s*"(blood_[a-z]+)"', text)[1]
    if re.search(r'version:\s*"([^"]+)"', text)[1] != VERSION:
        raise SystemExit("VERSION differs from package.blood")
    manifest = re.sub(r'version:\s*"[^"]+"', 'version: "*"', text)
    expected = {path.parent.relative_to(ROOT).as_posix()}
    sigs = blood("map", "--sig", "--in", "packages", "--limit", "5000")["sigs"]
    if len(sigs) >= 5000 or {s["module"] for s in sigs} != expected:
        sys.exit("Incomplete Blood API index")
    # map exposes function effects, ownership, generics and derived impls.
    # Use show for enum variants, fields, constants and service bindings.
    declarations = [s["name"] for s in sigs if s["kind"] not in ("fn", "impl")]
    items = blood("show", *declarations)["items"]
    bodies = {s["name"]: s["text"].partition("\n")[2] for s in items}
    if set(bodies) != set(declarations) or not all(bodies.values()):
        sys.exit("Incomplete Blood declaration lookup")
    lines = [s["name"] + " | " + normalize(bodies.get(s["name"], s["sig"])) for s in sigs]
    return name, [manifest, *sorted(lines)]


def sources():
    files = {}
    names = [".gitignore", "VERSION", "workspace.blood", "Makefile"]
    for glob in ("*.md", "*LICENSE*", "packages/**/*", "examples/**/*", "tests/**/*",
                 "docs/**/*", "tools/**/*", "fixtures/**/*", "adapters/**/*"):
        names.extend(p.relative_to(ROOT).as_posix() for p in ROOT.glob(glob) if p.is_file())
    for name in sorted(set(names)):
        p = ROOT / name
        if any(s in (".work", ".blood", "__pycache__", ".git") for s in Path(name).parts):
            continue
        if p.is_symlink() or p.suffix in (".pyc", ".o", ".so", ".map"):
            raise SystemExit("Unexpected release input " + name)
        files[name] = (p.read_bytes(), 0o755 if p.stat().st_mode & 0o111 else 0o644)
    return files


def package(name, runtime):
    demo = name.removeprefix("blood_") + "_demo"
    exe = ROOT / ".work" / "static" / demo
    elf = subprocess.check_output(["readelf", "-lWd", exe], text=True)
    if "NEEDED" in elf or "INTERP" in elf:
        sys.exit("Unexpected dynamic dependency")
    files = sources()
    prefix = name.replace("_", "-") + "-" + VERSION
    dist = ROOT / ".work/dist"
    dist.mkdir(parents=True, exist_ok=True)
    source = dist / (prefix + "-source.zip")
    kit = dist / (prefix + "-linux-x86_64.tar.gz")
    write_source(source, prefix, files)
    files["prebuilt/" + demo] = exe.read_bytes(), 0o755
    for license_name in ("LICENSE", "UNICODE-LICENSE.txt", "THIRD-PARTY-NOTICES.md"):
        files["notices/blood/" + license_name] = (runtime / "notices/blood" / license_name).read_bytes(), 0o644
    write_kit(kit, prefix, files)
    sums = "".join(f"{hashlib.sha256(p.read_bytes()).hexdigest()}  {p.name}\n" for p in (source, kit))
    (dist / (prefix + "-SHA256SUMS")).write_text(sums)
    print(sums, end="")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--record", action="store_true", help="Record a proposed API snapshot for review")
    mode.add_argument("--bundle", type=Path, help="Path to blood-runtime after make verify and make static")
    args = parser.parse_args()
    library, api = declarations()
    if args.record:
        BASELINE.parent.mkdir(parents=True, exist_ok=True)
        BASELINE.write_text("\n".join(api) + "\n")
    previous = BASELINE.read_text().splitlines()
    if previous != api:
        print("\n".join(difflib.unified_diff(previous, api, "reviewed", "current", lineterm="")))
        sys.exit("Review changed API and capabilities before publication")
    print(f"{library} {VERSION} with {len(api)-1} declarations")
    if args.bundle:
        package(library, args.bundle.resolve())
