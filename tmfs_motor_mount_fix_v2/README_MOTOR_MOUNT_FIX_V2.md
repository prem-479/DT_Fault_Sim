# TMFSS Motor Mount Fix v2

This replaces `scripts/complete_geometry.py` in the existing project. It addresses the failure:

`Could not confidently detect both motor feet.`

## What changed

- Motor foot detection now examines all horizontal planar faces grouped by their Y elevation, instead of requiring every foot face to lie exactly at the motor solid's global minimum Y.
- It combines split faces, checks for two separated rails with overlapping longitudinal (Z) span, and requires downward-facing contact normals.
- Candidate-orientation diagnostics now record plane groups, candidate rails, mount-plane position, and the distance between that plane and the motor's lower envelope.
- The existing safe-stop behaviour remains: if two feet cannot be identified, no assembly is exported.

## Install

From your existing project root (`/home/sushma/projects/DT_Fault_Sim`), stop Uvicorn with Ctrl+C, then extract this ZIP over the project root. This archive contains only the corrected script and this README. It does not contain or replace any original CAD files.

```bash
cd /home/sushma/projects/DT_Fault_Sim
unzip -o ~/Downloads/tmfs_motor_mount_fix_v2.zip -d .
source .venv/bin/activate
python -m py_compile scripts/complete_geometry.py
python scripts/complete_geometry.py
```

If it still stops, inspect:

```bash
cat outputs/modified_step/motor_mount_diagnostic.json
```

That diagnostic now includes all horizontal face-plane groups tested for each orientation. Share that JSON so the geometry can be adapted to the actual STEP export; do not disable the check or manufacture parts from provisional geometry without confirming fit and units.
