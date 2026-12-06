#!/usr/bin/env python3
"""Create a round 15 mm or 20 mm shaft variant from the corrected assembly.

The script preserves the corrected assembly and checks the candidate shaft against
all other solids before export. Run after scripts/complete_geometry.py.
"""
from __future__ import annotations
import argparse, json, sys
from pathlib import Path
import cadquery as cq

ROOT = Path.cwd()
STEP_DIR = ROOT / "outputs" / "modified_step"
MESH_DIR = ROOT / "outputs" / "meshes"
BASE_NAME = "Fault_Simluator_Assembly_SymmetricDualDisc_Base"


def bbox(shape):
    b = shape.BoundingBox()
    return {"xmin":b.xmin,"xmax":b.xmax,"ymin":b.ymin,"ymax":b.ymax,
            "zmin":b.zmin,"zmax":b.zmax,"xlen":b.xlen,"ylen":b.ylen,
            "zlen":b.zlen,"cx":(b.xmin+b.xmax)/2,"cy":(b.ymin+b.ymax)/2,
            "cz":(b.zmin+b.zmax)/2}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--diameter", type=float, choices=[15.0,20.0], default=15.0)
    args = parser.parse_args()
    source = STEP_DIR / f"{BASE_NAME}.STEP"
    if not source.is_file():
        raise FileNotFoundError(f"Run scripts/complete_geometry.py first; missing {source}")
    model = cq.importers.importStep(str(source)).val()
    solids = list(model.Solids())
    info = [bbox(s) for s in solids]
    candidates = [i for i,b in enumerate(info) if b["zlen"] > 400 and b["xlen"] < 30 and b["ylen"] < 30]
    if len(candidates) != 1:
        raise RuntimeError(f"Expected one shaft-like solid aligned to Z, detected {candidates}")
    idx = candidates[0]; old = info[idx]
    shaft = cq.Solid.makeCylinder(args.diameter/2, old["zlen"],
        cq.Vector(old["cx"], old["cy"], old["zmin"]), cq.Vector(0,0,1))
    collisions = []
    for i, other in enumerate(solids):
        if i == idx: continue
        overlap = shaft.intersect(other)
        volume = 0 if overlap.isNull() else overlap.Volume()
        if volume > 0.5:
            collisions.append({"solid_index_1based":i+1,"overlap_volume":float(volume),"bbox_xyz":[info[i]["xlen"],info[i]["ylen"],info[i]["zlen"]]})
    if collisions:
        report = {"diameter":args.diameter,"status":"blocked_by_interference","collisions":collisions,
                  "note":"No variant exported because round shaft geometry intersects other components. Check bearing bore and rotor bore sizes."}
        report_path=STEP_DIR/f"shaft_{int(args.diameter)}mm_diagnostic.json"; report_path.write_text(json.dumps(report,indent=2))
        raise RuntimeError(f"New shaft intersects other solids; no variant exported. Diagnostic: {report_path}")
    result = cq.Compound.makeCompound([shaft if i==idx else s for i,s in enumerate(solids)])
    if not result.isValid(): raise RuntimeError("Resulting shaft assembly is invalid.")
    name=f"{BASE_NAME}_{int(args.diameter)}mmRoundShaft"
    STEP_DIR.mkdir(parents=True,exist_ok=True); MESH_DIR.mkdir(parents=True,exist_ok=True)
    out_step=STEP_DIR/f"{name}.STEP"; out_stl=MESH_DIR/f"{name}.stl"
    result.exportStep(str(out_step),unit="MM"); cq.exporters.export(result,str(out_stl),exportType="STL")
    loaded=cq.importers.importStep(str(out_step)).val(); loaded_solids=list(loaded.Solids())
    shaft_out=[bbox(s) for s in loaded_solids if bbox(s)["zlen"] > 400 and bbox(s)["xlen"] < 30 and bbox(s)["ylen"] < 30]
    report={"status":"success","source":str(source),"diameter_model_units":args.diameter,
            "shaft_length_model_units":old["zlen"],"shaft_axis":"global Z",
            "output_step":str(out_step),"output_stl":str(out_stl),"reimported_shaft_candidate_count":len(shaft_out),
            "caution":"Source STEP unit metadata must be confirmed; verify bearing and rotor bores before manufacturing."}
    (STEP_DIR/f"shaft_{int(args.diameter)}mm_report.json").write_text(json.dumps(report,indent=2))
    print(json.dumps(report,indent=2))

if __name__=="__main__":
    try: main()
    except Exception as exc:
        print(f"ERROR: {exc}",file=sys.stderr); raise
