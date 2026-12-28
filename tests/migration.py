#!/usr/bin/env python3
"""Exercise a log produced by the 0.1.0 writer in an isolated checkout."""
import os
from pathlib import Path
import shutil
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]
BLOOD = os.environ.get("BLOOD", "blood")


def run_fixtures(source, name):
    with tempfile.TemporaryDirectory() as tmp:
        project = Path(tmp)
        shutil.copyfile(ROOT / "workspace.blood", project / "workspace.blood")
        for directory in ("packages", "examples"):
            shutil.copytree(ROOT / directory, project / directory)
        shutil.copyfile(ROOT / "fixtures/v0.1.0.log", project / "legacy.log")
        package, = (project / "packages").iterdir()
        (package / "independent_tests.blood").write_text("namespace " + name + "\n\n" + source)
        subprocess.run([BLOOD, "test", name, "--engine", "native", "--release", "--guard=underflow"],
                       cwd=project, check=True, timeout=180)

# This file was written with Blood-storage-ext 0.1.0 and Blood 0.0.25.
run_fixtures(r'''
test "restore 0.1.0 log through current compact backup" {
 provide { Native } {
  let check = verify(c"legacy.log")?
  assert check.frames == 2 && !check.incomplete_tail
  let db = open(c"legacy.log")?
  defer { let _ = try close(move db) }
  let out = [0u8;32]
  assert get(db,b"example",mut out)? is .Some(3)
  assert std.bytes.eq(out[0..3],b"two")
  assert get(db,b"removed",mut out)?.is_none()
  assert count(db) == 1
  compact(db,c"compact.log")?
  restore(c"compact.log",c"restored.log")?
  let saved = open(c"restored.log")?
  defer { let _ = try close(move saved) }
  assert get(saved,b"example",mut out)? is .Some(3)
  assert std.bytes.eq(out[0..3],b"two")
  assert count(saved) == 1
 }
}
''', "blood_storage_ext")
print("PASS 0.1.0 fixture replay, compaction and restore")
