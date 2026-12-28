#!/usr/bin/env python3
"""Compile the optional runtime adapter in a temporary consumer workspace."""
import os
from pathlib import Path
import shutil
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]
RUNTIME = Path(os.environ.get("RUNTIME", ROOT.parent / "blood-runtime")).resolve()
LIB = "storage"
MEMBERS = [f"blood-{LIB}-ext/packages/{LIB}_ext", f"blood-{LIB}-ext/adapters/runtime"]
with tempfile.TemporaryDirectory() as directory:
    checkout = Path(directory)
    for member in MEMBERS:
        shutil.copytree(ROOT / member.split("/", 1)[1], checkout / member)
    for runtime_package in ["asyncio", "blocking"]:
        dest = "blood-runtime/packages/" + runtime_package
        shutil.copytree(RUNTIME / "packages" / runtime_package, checkout / dest)
        MEMBERS.append(dest)
    members = ", ".join(f'"{m}"' for m in MEMBERS)
    (checkout / "workspace.blood").write_text('Workspace { members: [' + members + '], toolchain: "0.0.25" }\n')
    cli = os.environ.get("BLOOD", "blood")
    subprocess.run([cli, "check"], cwd=checkout, check=True, timeout=90)
    subprocess.run([cli, "test", "--engine", "native", "--release", "--guard=underflow"],
                   cwd=checkout, check=True, timeout=180)
print("PASS optional " + LIB + " adapter with Blood-runtime")
