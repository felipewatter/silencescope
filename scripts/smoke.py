"""Test a built wheel outside the checkout with no network or inherited imports."""
import hashlib
import json
import os
import subprocess
import sys
import tempfile
import venv
from pathlib import Path

root = Path(__file__).resolve().parents[1]
examples = root / "examples"
dist = Path(sys.argv[1]).resolve()
wheel, = dist.glob("*.whl")
with tempfile.TemporaryDirectory() as tmp:
    venv.EnvBuilder(with_pip=True).create(tmp)
    bin_dir = Path(tmp) / ("Scripts" if os.name == "nt" else "bin")
    python = bin_dir / ("python.exe" if os.name == "nt" else "python")
    exe = bin_dir / ("silencescope.exe" if os.name == "nt" else "silencescope")
    env = dict(os.environ)
    env.pop("PYTHONPATH", None)
    subprocess.run([python, "-I", "-m", "pip", "install", "--no-index", "--no-deps", wheel],
                   cwd=tmp, env=env, check=True)
    for name, code in [("approved", 0), ("candidate", 1), ("absent", 2)]:
        run = subprocess.run([exe, examples/"policy.json", examples/(name+".json"),
                              "--baseline", examples/"baseline.json", "--json"],
                             cwd=tmp, env=env, capture_output=True, text=True)
        if run.returncode != code:
            raise SystemExit(f"Unexpected status for {name}: {run.returncode} {run.stderr}")
        if name == "candidate" and json.loads(run.stdout) != json.loads((examples/"report.json").read_text()):
            raise SystemExit("Report did not match fixture")
        print(f"{name}: expected exit {code} verified")
files = sorted([wheel, *dist.glob("*.tar.gz")])
(dist/"SHA256SUMS").write_bytes("".join(
    f"{hashlib.sha256(f.read_bytes()).hexdigest()}  {f.name}\n" for f in files
).encode())
