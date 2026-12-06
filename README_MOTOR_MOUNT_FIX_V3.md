# TMFSS Motor Mount Fix v3 — Geometry-Inferred Roll Angle

## Why v2 failed

The latest diagnostic reported large, elongated motor faces with normals close to `(-0.26923, +0.96308, 0)` and `(+0.26923, -0.96308, 0)`. Those normals are approximately 15.64 degrees away from the assumed vertical direction. The previous script only tested 0/90/180/270-degree rolls around the shaft, so it could not align these candidate contact surfaces.

## What v3 changes

- Infers roll candidates from the normals of large planar faces elongated along the shaft direction.
- Tests the inferred angles plus small offsets and right-angle fallback candidates.
- Still requires two separated, downward-facing mounting rails with overlapping longitudinal span.
- Keeps the shaft-axis rotation, so the motor is rolled around the shaft centreline rather than translated arbitrarily.
- Writes a richer `outputs/modified_step/motor_mount_diagnostic.json` if no pair passes the checks.
- Leaves the original STEP assembly unchanged.

## Install

Extract this ZIP into the project root, so `scripts/complete_geometry.py` overwrites the current script:

```bash
cd /home/sushma/projects/DT_Fault_Sim
unzip -o ~/Downloads/tmfs_motor_mount_fix_v3_angle_search.zip -d .
source .venv/bin/activate
python -m py_compile scripts/complete_geometry.py
python scripts/test_motor_orientation_fine.py
python scripts/complete_geometry.py
```

The synthetic test should select approximately `-15.64` degrees and detect two rails. It is a regression test for the angle-search algorithm, not verification of the local vendor STEP assembly.

If geometry completion succeeds, restart the web server and hard-refresh the browser. If it still refuses to export, preserve the new diagnostic JSON and share it; do not bypass validation.

## Caveats

This is geometric alignment, not a vendor-certified fit. Check source STEP units, shaft/bore clearances, actual feet, base holes, and interferences against dimensioned manufacturer drawings before manufacturing.
