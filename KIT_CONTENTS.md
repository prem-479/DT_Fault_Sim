# Portable Release Kit — Merge Instructions

This archive is an **additive documentation and launch kit** for the existing DT_Fault_Sim repository. It is not the full machine project and does not include the original STEP source files.

## Included

- `README.md` / `README_FINAL.md`: full operator and engineering project guide.
- `docs/`: architecture, file responsibility guide, operations and troubleshooting.
- `scripts/bootstrap_env.py`: cross-platform venv creation and dependency installation.
- `scripts/project.py`: one Python entry point for build, validate, diagnostic and serve modes.
- `scripts/setup.*`, `scripts/run.*`, `scripts/complete_and_run.sh`: operating-system launch shortcuts.
- `scripts/audit_geometry_pairs.py`: general pairwise distance/intersection report for the generated assembly.
- `requirements.txt`: conventional dependency-file alias.

## Merge safely

Extract these files into the **existing project root**, preserving folders. If asked to overwrite `README.md`, use the kit's newer README. The existing `scripts/complete_geometry.py` is deliberately not included, so the current geometry fixes stay in place.

Do not delete or replace:
- `l/` and its original STEP sources
- `src/` or `web/`
- the current patched `scripts/complete_geometry.py`
- current derived outputs until a backup has been made

After merging, run `python scripts/bootstrap_env.py`, then `python scripts/project.py --mode build-and-serve`. For the first build, read the unit-audit and CAD validation output carefully.

## Verification performed on this kit

- Python syntax compilation passed for the new Python helper scripts.
- `scripts/project.py --help` rendered successfully.
- The included packaged `scripts/validate_release.py` passed its signal-engine smoke suite in the build workspace.
- The full CAD build and API model-index validation were **not** run in this packaging workspace because the actual user project directory and original `l/*.STEP` sources are not mounted here. Run them in the complete project after merging.
