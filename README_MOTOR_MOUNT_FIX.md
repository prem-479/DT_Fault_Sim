# TMFSS Macro — Motor Mounting Geometry Fix

This patch updates `scripts/complete_geometry.py` in the existing TMFSS Macro Digital Twin project.

## What it fixes

- Tests motor orientations at 0°, 90°, 180°, and 270° about the shaft centreline and selects the orientation that exposes two separated, broad, coplanar mounting rails facing down.
- Rebuilds the base using the lowest actual motor-rail / bearing-foot mounting plane instead of the overall geometry bounding-box minimum.
- Adds two support pads under the motor rails only if the bearing feet determine a lower base plane; these pads close the gap without translating the motor relative to its shaft.
- Keeps the main shaft and motor aligned on the same rotation axis.
- Removes synthetic sensor-pad cylinders previously generated at component bounding-box centres; those were not specified in the source CAD and could appear as floating circles.
- Retains validation and JSON diagnostics. If it cannot confidently detect two motor mounting rails, it stops and writes `outputs/modified_step/motor_mount_diagnostic.json` instead of silently guessing.
- Does not overwrite the original `l/Fault_Simluator_Assembly.STEP`.

The brochure does not provide detailed motor-foot or base-hole coordinates. The motor orientation is inferred from planar faces in the supplied STEP; verify the resulting assembly visually and check the real mounting dimensions before manufacturing.

## Install

Stop Uvicorn with `Ctrl+C`. Extract this ZIP from the project root so `scripts/complete_geometry.py` is replaced:

```bash
cd /home/sushma/projects/DT_Fault_Sim
unzip -o ~/Downloads/tmfs_motor_mount_fix.zip -d .
source .venv/bin/activate
python scripts/complete_geometry.py
```

If the STEP unit marker is not recognized, review `outputs/STEP_UNIT_AUDIT.md`. Only use `--assume-mm` if you have independently verified the original STEP is in millimetres.

On success, the script writes a fresh STEP and STL in `outputs/modified_step/` and `outputs/meshes/`, updates the app's default assembly, and emits `symmetric_disc_layout_report.json` with the selected motor rotation and contact-plane measurements.

Restart the viewer:

```bash
uvicorn src.web_server:app --host 127.0.0.1 --port 8000
```

Then hard-refresh `http://127.0.0.1:8000` using `Ctrl+Shift+R`.

## Test status

- Python syntax compilation: passed.
- Geometry test fixture with deliberately sideways motor feet: selected 90° rotation, detected two mounting rails, set base top exactly to motor rail plane, preserved the shaft axis, reimported the STEP, and passed the two-disc/base validation.
- The user's actual local STEP assembly is not available in this build environment; run the script locally to validate the exact input geometry.
