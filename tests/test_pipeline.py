import os
import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
LOCAL_LIB = ROOT / ".venv_lib"


def test_smoke_script_runs() -> None:
    env = dict(os.environ)
    env["PYTHONPATH"] = str(LOCAL_LIB) + ";" + str(ROOT / "src")
    process = subprocess.run(
        [sys.executable, str(ROOT / "scripts" / "run_smoke.py")],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=False,
        env=env,
    )
    assert process.returncode == 0, process.stderr
    assert (ROOT / "results" / "smoke_simulation.csv").exists()
    assert (ROOT / "figures" / "smoke.svg").exists()
