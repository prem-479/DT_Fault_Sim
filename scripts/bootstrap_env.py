#!/usr/bin/env python3
"""Create/update the project virtual environment on Windows, macOS, or Linux."""
from __future__ import annotations

import argparse
from datetime import datetime
import os
from pathlib import Path
import subprocess
import sys
import venv

ROOT = Path(__file__).resolve().parents[1]
VENV_DIR = ROOT / ".venv"
REQ_CANDIDATES = (ROOT / "requirements-final.txt", ROOT / "requirements.txt")


def venv_python() -> Path:
    if os.name == "nt":
        return VENV_DIR / "Scripts" / "python.exe"
    return VENV_DIR / "bin" / "python"


def run(command: list[str]) -> None:
    print("\n> " + subprocess.list2cmdline(command), flush=True)
    subprocess.run(command, cwd=ROOT, check=True)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--skip-pip-upgrade", action="store_true",
        help="Do not update pip/setuptools/wheel before installing project requirements.",
    )
    args = parser.parse_args()

    if sys.version_info < (3, 10):
        raise SystemExit(
            f"Python 3.10 or newer is required; found {sys.version.split()[0]}. "
            "Python 3.11 or 3.12 is the conservative cross-platform choice for CadQuery."
        )

    requirements = next((p for p in REQ_CANDIDATES if p.is_file()), None)
    if requirements is None:
        raise SystemExit(
            "Could not find requirements-final.txt or requirements.txt at the project root.\n"
            "Merge this kit into the existing DT_Fault_Sim project root first."
        )

    py = venv_python()
    # Virtualenvs are tied to OS, architecture and the base Python install. If a
    # copied/incomplete environment cannot start, preserve it under a diagnostic
    # name and create a fresh environment rather than trying to repair it in place.
    env_usable = False
    if py.is_file():
        probe = subprocess.run(
            [str(py), "-c", "import sys; print(sys.version)"],
            cwd=ROOT, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        )
        env_usable = probe.returncode == 0

    if not env_usable:
        if VENV_DIR.exists():
            backup = ROOT / f".venv.incompatible-{datetime.now().strftime('%Y%m%d-%H%M%S')}"
            print(f"Existing environment is missing or cannot run; preserving it at {backup}", flush=True)
            VENV_DIR.rename(backup)
        print(f"Creating virtual environment: {VENV_DIR}", flush=True)
        venv.EnvBuilder(with_pip=True, clear=False).create(VENV_DIR)
        py = venv_python()

    if not args.skip_pip_upgrade:
        run([str(py), "-m", "pip", "install", "--upgrade", "pip", "setuptools", "wheel"])
    run([str(py), "-m", "pip", "install", "-r", str(requirements)])

    probe = (
        "import fastapi, uvicorn, numpy, scipy, pandas, matplotlib, cadquery, trimesh, httpx; "
        "print('Dependency imports: OK')"
    )
    run([str(py), "-c", probe])

    print("\nEnvironment is ready.")
    print(f"Project root: {ROOT}")
    print(f"Virtual environment: {VENV_DIR}")
    print("Next: run scripts/project.py --mode build-and-serve")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except subprocess.CalledProcessError as exc:
        print("\nEnvironment setup failed.", file=sys.stderr)
        print("Check the full pip error above. If CadQuery has no compatible wheel for your Python/OS,", file=sys.stderr)
        print("create a fresh Python 3.11 or 3.12 environment and run this setup again.", file=sys.stderr)
        raise SystemExit(exc.returncode or 1)
