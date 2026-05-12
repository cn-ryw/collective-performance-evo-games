"""Run the full reproduction pipeline end-to-end."""

from __future__ import annotations

import argparse
import subprocess
import sys

from _bootstrap import ROOT


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--mode", choices=("debug", "final"), default="debug")
    parser.add_argument("--runs", type=int, default=None)
    parser.add_argument("--seed", type=int, default=20260511)
    args = parser.parse_args()

    base_command = [sys.executable]
    static_cmd = base_command + [str(ROOT / "scripts" / "run_static_reproduction.py"), "--mode", args.mode, "--seed", str(args.seed)]
    dynamic_cmd = base_command + [str(ROOT / "scripts" / "run_dynamic_reproduction.py"), "--mode", args.mode, "--seed", str(args.seed)]
    if args.runs is not None:
        static_cmd.extend(["--runs", str(args.runs)])
        dynamic_cmd.extend(["--runs", str(args.runs)])
    for command in (static_cmd, dynamic_cmd):
        subprocess.run(command, cwd=ROOT, check=True)


if __name__ == "__main__":
    main()
