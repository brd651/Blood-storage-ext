"""Simulate separate ACK and publication records on a disposable local store."""
from pathlib import Path
import subprocess
import tempfile

binary = Path(__file__).resolve().parents[1] / ".work/storage_qualification"
with tempfile.TemporaryDirectory(prefix="storage-qualification-") as tmp:
    def run(mode, success=True):
        result = subprocess.run([binary, mode], cwd=tmp, capture_output=True,
                                text=True, timeout=120)
        if (result.returncode == 0) != success:
            raise RuntimeError((mode, result))
        return result.stdout

    output = run("--prepare").splitlines(keepends=True)
    root = Path(tmp) / "blood-storage-ext-qualification"
    ack = [f"ACK {i}\n" for i in range(64)]
    pub = ["PUB replacement\n", "PUB backup\n"]
    assert output == ack + pub
    run("--prepare", False)
    files = {p: p.read_bytes() for p in root.iterdir() if p.is_file()}
    acknowledged = root / "acknowledged.txt"
    published = root / "published.txt"
    acknowledged.write_text("".join(ack))
    published.write_text("".join(pub))
    assert run("--reconcile").strip() == "RECONCILED acknowledged=64 present=64"
    acknowledged.write_text("".join(ack[:63]))
    run("--reconcile", False)
    published.write_text("")
    assert run("--reconcile").strip() == "RECONCILED acknowledged=63 present=64"
    acknowledged.write_text("ACK 0\nACK 2\n")
    run("--reconcile", False)
    acknowledged.write_text("".join(ack))
    published.write_text(pub[1])
    run("--reconcile", False)
    assert all(p.read_bytes() == data for p, data in files.items())
    print("PASS simulated reconciliation for 64 acknowledgements, uncertain tail and invalid logs")
