# TMFSS motor mount diagnostic

This is a read-only probe for the actual source files. It compares the motor-like solid imported from `Fault_Simluator_Assembly.STEP` against the standalone `Motor.STEP`, listing planar face types, normals, face bounds and plausible horizontal surfaces.

Run from `/home/sushma/projects/DT_Fault_Sim`:

```bash
source .venv/bin/activate
python scripts/diagnose_motor_mount.py
```

It writes `outputs/modified_step/motor_mount_geometry_diagnostic.json` and prints a compact summary. It never changes or exports CAD geometry. Use the resulting report to decide whether to use the motor solid already in the assembly, substitute the standalone motor, or add explicit mounting feet as documented prototype geometry.
