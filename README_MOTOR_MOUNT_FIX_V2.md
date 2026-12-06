# TMFSS motor mount fix v2 (correct project-root layout)

This archive intentionally places `scripts/complete_geometry.py` at the archive root so extracting it directly over the existing project replaces the script you actually execute.

From `/home/sushma/projects/DT_Fault_Sim`, stop Uvicorn with Ctrl+C, then run:

```bash
unzip -o ~/Downloads/tmfs_motor_mount_fix_v2_root.zip -d .
source .venv/bin/activate
python -m py_compile scripts/complete_geometry.py
python scripts/complete_geometry.py
```

This fix uses the revised detector that groups horizontal planar faces by elevation rather than only testing faces at the absolute bottom envelope. It preserves the safety stop if two mounting rails cannot be identified. Original STEP files remain unchanged.
