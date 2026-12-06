#!/usr/bin/env python3
"""Verify generated application, geometry, reference-suite and audit outputs."""
from __future__ import annotations
import json
from pathlib import Path
import sys
ROOT=Path.cwd()
checks={
 "source assembly STEP":ROOT/"l"/"Fault_Simluator_Assembly.STEP",
 "web backend":ROOT/"src"/"web_server.py",
 "signal engine":ROOT/"src"/"signal_engine.py",
 "viewer HTML":ROOT/"web"/"viewer.html",
 "corrected assembly STEP":ROOT/"outputs"/"modified_step"/"Fault_Simluator_Assembly_SymmetricDualDisc_Base.STEP",
 "corrected assembly STL":ROOT/"outputs"/"meshes"/"Fault_Simluator_Assembly_SymmetricDualDisc_Base.stl",
 "safety cover concept STEP":ROOT/"outputs"/"modified_step"/"Safety_Cover_Concept.STEP",
 "safety cover concept STL":ROOT/"outputs"/"meshes"/"Safety_Cover.stl",
 "geometry report":ROOT/"outputs"/"modified_step"/"symmetric_disc_layout_report.json",
 "STEP units report":ROOT/"outputs"/"STEP_UNIT_AUDIT.md",
 "reference matrix metrics":ROOT/"outputs"/"reference_validation"/"reference_matrix_metrics.csv",
 "reference suite report":ROOT/"outputs"/"reference_validation"/"REFERENCE_SUITE_REPORT.md",
}
failed=False
for label,path in checks.items():
 exists=path.is_file()
 print(f"{'OK' if exists else 'MISSING'}  {label}: {path.relative_to(ROOT) if path.is_relative_to(ROOT) else path}")
 failed |= not exists
ref_dir=ROOT/"outputs"/"reference_validation"
if ref_dir.exists():
 plots=list(ref_dir.glob("*.png"))
 if len(plots)!=12:
  print(f"FAIL  expected 12 reference-condition PNGs, found {len(plots)}");failed=True
 else: print("OK  12 reference-condition plot images found")
report_path=checks["geometry report"]
if report_path.exists():
 try:
  report=json.loads(report_path.read_text()); error=float(report["symmetry_error"])
  rotor_count=int(report["validation"]["reimported_rotor_count"]);base_count=int(report["validation"]["reimported_base_count"])
  hole_count=int(report["base_mounting_hole_pattern_assumptions"]["hole_count"])
  cover=bool(report["files"].get("cover_stl"))
  shaft=report.get("shaft_reconstruction",{})
  shaft_ok=(shaft.get("shape")=="round cylinder" and abs(float(shaft.get("nominal_diameter_model_units",0))-15.0)<1e-6)
  pedestal_info=report.get("support_pedestals",{})
  pedestal_count=int(pedestal_info.get("count",-1))
  if error>=0.001 or rotor_count!=2 or base_count!=1 or hole_count<4 or not cover or not shaft_ok or pedestal_count<0:
   print("FAIL  geometry report validation did not meet expected checks");failed=True
  else: print(f"OK  symmetry error={error:.9f}; 2 discs; 1 base; round Ø15 shaft; {pedestal_count} support pedestal(s); {hole_count} provisional holes; cover overlay path logged")
 except Exception as exc:
  print(f"FAIL  could not validate geometry report: {exc}");failed=True
if failed:
 print("\nOne or more checks failed. Review missing output or diagnostic report.")
 sys.exit(1)
print("\nProject/output checks look complete. Synthetic vibration amplitudes are still not calibrated to measured samples.")
