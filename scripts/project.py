#!/usr/bin/env python3
"""Portable project runner for the TMFSS Macro Digital Twin.

Run from any working directory; paths are resolved relative to this file.
On first use it bootstraps .venv, then re-executes itself inside that environment.
"""
from __future__ import annotations

import argparse
import importlib.util
import os
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
VENV_DIR = ROOT / ".venv"
BOOTSTRAP = ROOT / "scripts" / "bootstrap_env.py"
ASSEMBLY_SOURCE = ROOT / "l" / "Fault_Simluator_Assembly.STEP"
ASSEMBLY_MESH = ROOT / "outputs" / "meshes" / "Fault_Simluator_Assembly_SymmetricDualDisc_Base.stl"
REQUIRED_IMPORTS = ("fastapi", "uvicorn", "numpy", "scipy", "pandas", "matplotlib", "cadquery", "trimesh", "httpx")


def py_in_venv() -> Path:
    if os.name == "nt":
        return VENV_DIR / "Scripts" / "python.exe"
    return VENV_DIR / "bin" / "python"


def run(command: list[str]) -> None:
    print("\n> " + subprocess.list2cmdline(command), flush=True)
    subprocess.run(command, cwd=ROOT, check=True)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=(
            "Examples:\n"
            "  python scripts/project.py --mode build-and-serve\n"
            "  python scripts/project.py --mode serve\n"
            "  python scripts/project.py --mode validate\n"
            "  python scripts/project.py --mode geometry --assume-mm\n"
        ),
    )
    parser.add_argument(
        "--mode",
        choices=("doctor", "release-test", "api-test", "geometry", "build", "build-and-serve", "validate", "serve"),
        default="build-and-serve",
        help="Action to run (default: build-and-serve).",
    )
    parser.add_argument(
        "--assume-mm", action="store_true",
        help="Pass --assume-mm to the CAD builder only when the source unit marker is unknown and you independently confirmed millimetres.",
    )
    parser.add_argument("--host", default=os.environ.get("DTFSS_HOST", "127.0.0.1"), help="Bind address (default: 127.0.0.1).")
    parser.add_argument("--port", type=int, default=int(os.environ.get("DTFSS_PORT", "8000")), help="HTTP port (default: 8000).")
    return parser.parse_args()


def doctor() -> int:
    print("TMFSS Macro Digital Twin — environment doctor")
    print(f"Project root: {ROOT}")
    print(f"Python: {sys.version.split()[0]} ({sys.executable})")
    checks: list[tuple[str, bool, str]] = []
    required_paths = {
        "source assembly STEP": ASSEMBLY_SOURCE,
        "backend": ROOT / "src" / "web_server.py",
        "signal engine": ROOT / "src" / "signal_engine.py",
        "viewer": ROOT / "web" / "viewer.html",
        "CAD build script": ROOT / "scripts" / "complete_geometry.py",
        "release test": ROOT / "scripts" / "validate_release.py",
        "project validation": ROOT / "scripts" / "validate_project.py",
        "API validation": ROOT / "scripts" / "validate_api.py",
    }
    for name, path in required_paths.items():
        checks.append((name, path.is_file(), str(path.relative_to(ROOT))))
    for module in REQUIRED_IMPORTS:
        checks.append((f"Python import: {module}", importlib.util.find_spec(module) is not None, module))
    vpy = py_in_venv()
    checks.append(("project virtual environment", vpy.is_file(), str(vpy.relative_to(ROOT))))
    for name, ok, detail in checks:
        print(f"{'OK' if ok else 'MISSING'}  {name}: {detail}")
    missing = [name for name, ok, _ in checks if not ok]
    print(f"\n{len(checks)-len(missing)}/{len(checks)} checks present.")
    if missing:
        print("Doctor found missing items; follow README.md setup instructions.")
        return 1
    return 0


def ensure_venv_or_reexec(argv: list[str]) -> int | None:
    """Return a process exit code when re-executing, otherwise None in .venv."""
    try:
        in_expected_venv = Path(sys.prefix).resolve() == VENV_DIR.resolve()
    except OSError:
        in_expected_venv = False
    if in_expected_venv:
        return None

    py = py_in_venv()
    imports_ok = False
    if py.is_file():
        probe = ";".join(f"import {name}" for name in REQUIRED_IMPORTS)
        result = subprocess.run([str(py), "-c", probe], cwd=ROOT, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        imports_ok = result.returncode == 0

    if not imports_ok:
        print("Project environment missing or incomplete; running first-time setup…", flush=True)
        subprocess.run([sys.executable, str(BOOTSTRAP)], cwd=ROOT, check=True)
        py = py_in_venv()

    env = os.environ.copy()
    env["DTFSS_PROJECT_IN_VENV"] = "1"
    command = [str(py), str(Path(__file__).resolve()), *argv]
    print("\n> " + subprocess.list2cmdline(command), flush=True)
    return subprocess.run(command, cwd=ROOT, env=env).returncode


def require_project_files(needs_source: bool) -> None:
    must_exist = [ROOT / "src" / "web_server.py", ROOT / "src" / "signal_engine.py", ROOT / "web" / "viewer.html"]
    if needs_source:
        must_exist.extend([
            ASSEMBLY_SOURCE,
            ROOT / "l" / "FS_P1.STEP",
            ROOT / "l" / "FS_P2.STEP",
            ROOT / "l" / "FS_P3.STEP",
            ROOT / "l" / "Motor.STEP",
            ROOT / "l" / "Part4_FS.STEP",
        ])
        must_exist.extend([
            ROOT / "scripts" / "audit_step_units.py",
            ROOT / "scripts" / "generate_reference_suite.py",
            ROOT / "scripts" / "complete_geometry.py",
            ROOT / "scripts" / "validate_release.py",
            ROOT / "scripts" / "validate_project.py",
            ROOT / "scripts" / "validate_api.py",
            ROOT / "scripts" / "audit_geometry_pairs.py",
        ])
    missing = [p for p in must_exist if not p.is_file()]
    if missing:
        listing = "\n".join(f"  - {p}" for p in missing)
        raise SystemExit(
            "Required project files are missing:\n" + listing +
            "\nMerge the release kit into the complete project; do not move or rename source STEP files silently."
        )


def run_script(name: str, *arguments: str) -> None:
    script = ROOT / "scripts" / name
    if not script.is_file():
        raise SystemExit(f"Required script not found: {script}")
    run([sys.executable, str(script), *arguments])


def build_pipeline(assume_mm: bool) -> None:
    require_project_files(needs_source=True)
    print("\n=== Stage 1/7: release and simulation checks ===")
    run_script("validate_release.py")
    print("\n=== Stage 2/7: source STEP unit audit ===")
    run_script("audit_step_units.py")
    print("\n=== Stage 3/7: generate reference case data and plots ===")
    run_script("generate_reference_suite.py")
    print("\n=== Stage 4/7: rebuild CAD outputs from source STEP ===")
    run_script("complete_geometry.py", *( ["--assume-mm"] if assume_mm else [] ))
    print("\n=== Stage 5/7: verify generated project outputs ===")
    run_script("validate_project.py")
    print("\n=== Stage 6/7: API smoke tests ===")
    run_script("validate_api.py")
    print("\n=== Stage 7/7: pairwise CAD contact/intersection audit ===")
    run_script("audit_geometry_pairs.py")


def serve(host: str, port: int) -> None:
    require_project_files(needs_source=False)
    if not ASSEMBLY_MESH.is_file():
        raise SystemExit(
            f"The assembly mesh is missing: {ASSEMBLY_MESH}\n"
            "Build it with: python scripts/project.py --mode build"
        )
    if not (1 <= port <= 65535):
        raise SystemExit("Port must be in the range 1..65535.")
    print(f"\nStarting TMFSS Macro Digital Twin at http://{host if host != '0.0.0.0' else '127.0.0.1'}:{port}")
    print("Press Ctrl+C to stop the server.")
    subprocess.run(
        [sys.executable, "-m", "uvicorn", "src.web_server:app", "--host", host, "--port", str(port)],
        cwd=ROOT,
        check=True,
    )


def main() -> int:
    args = parse_args()
    if args.mode == "doctor":
        return doctor()

    if Path(sys.prefix).resolve() != VENV_DIR.resolve():
        code = ensure_venv_or_reexec(sys.argv[1:])
        if code is not None:
            return code

    if args.mode == "release-test":
        run_script("validate_release.py")
    elif args.mode == "api-test":
        require_project_files(needs_source=False)
        run_script("validate_api.py")
    elif args.mode == "geometry":
        require_project_files(needs_source=True)
        run_script("audit_step_units.py")
        run_script("complete_geometry.py", *( ["--assume-mm"] if args.assume_mm else [] ))
        run_script("audit_geometry_pairs.py")
    elif args.mode in ("build", "build-and-serve"):
        build_pipeline(args.assume_mm)
        if args.mode == "build-and-serve":
            serve(args.host, args.port)
    elif args.mode == "validate":
        require_project_files(needs_source=True)
        run_script("validate_release.py")
        run_script("validate_project.py")
        run_script("validate_api.py")
        run_script("audit_geometry_pairs.py")
    elif args.mode == "serve":
        serve(args.host, args.port)
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except subprocess.CalledProcessError as exc:
        print(f"\nFAILED: command exited with status {exc.returncode}.", file=sys.stderr)
        print("Read the first preceding traceback/error; do not ignore a failed geometry safety check.", file=sys.stderr)
        raise SystemExit(exc.returncode or 1)
