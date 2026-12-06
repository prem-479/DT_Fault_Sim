#!/usr/bin/env python3
"""Diagnose motor mounting geometry in the assembly and standalone Motor.STEP.
Run from project root: python scripts/diagnose_motor_mount.py
Read-only: does not modify or export any CAD files.
"""
from pathlib import Path
import json
import math
import re
import sys

import cadquery as cq

ROOT = Path.cwd()
CAD_DIR = ROOT / "l"
OUT = ROOT / "outputs" / "modified_step" / "motor_mount_geometry_diagnostic.json"
ASSEMBLY_PATH = CAD_DIR / "Fault_Simluator_Assembly.STEP"
MOTOR_PATH = CAD_DIR / "Motor.STEP"


def box_dict(shape):
    b = shape.BoundingBox()
    return {
        "min": [round(float(b.xmin), 4), round(float(b.ymin), 4), round(float(b.zmin), 4)],
        "max": [round(float(b.xmax), 4), round(float(b.ymax), 4), round(float(b.zmax), 4)],
        "extent_xyz": [round(float(b.xlen), 4), round(float(b.ylen), 4), round(float(b.zlen), 4)],
        "center_xyz": [round(float((b.xmin+b.xmax)/2), 4), round(float((b.ymin+b.ymax)/2), 4), round(float((b.zmin+b.zmax)/2), 4)],
    }


def inspect_shape(label, shape):
    solids = list(shape.Solids())
    out = {"label": label, "shape_bounds": box_dict(shape), "solid_count": len(solids), "solids": []}
    for i, solid in enumerate(solids, 1):
        sb = box_dict(solid)
        face_types = {}
        planar = []
        horizontal_candidates = []
        for fi, face in enumerate(solid.Faces(), 1):
            try:
                typ = str(face.geomType())
                face_types[typ] = face_types.get(typ, 0) + 1
                fb = face.BoundingBox()
                area = float(face.Area())
                item = {
                    "face_index": fi,
                    "type": typ,
                    "area": round(area, 4),
                    "center_xyz": [round(float(face.Center().x), 4), round(float(face.Center().y), 4), round(float(face.Center().z), 4)],
                    "bbox_extent_xyz": [round(float(fb.xlen), 4), round(float(fb.ylen), 4), round(float(fb.zlen), 4)],
                }
                if typ == "PLANE":
                    n = face.normalAt()
                    item["normal_xyz"] = [round(float(n.x), 5), round(float(n.y), 5), round(float(n.z), 5)]
                    planar.append(item)
                    # Loose candidate test: ignore face normal orientation and use a broad Y-flat tolerance.
                    if abs(float(fb.ylen)) <= max(1.0, sb["extent_xyz"][1] * 0.02) and area >= 1.0:
                        horizontal_candidates.append(item)
            except Exception as e:
                face_types["<face-read-error>"] = face_types.get("<face-read-error>", 0) + 1
        out["solids"].append({
            "solid_index_1based": i,
            **sb,
            "face_type_counts": face_types,
            "planar_face_count": len(planar),
            "largest_planar_faces": sorted(planar, key=lambda x: x["area"], reverse=True)[:30],
            "loose_horizontal_candidate_count": len(horizontal_candidates),
            "loose_horizontal_candidates": sorted(horizontal_candidates, key=lambda x: x["area"], reverse=True)[:20],
        })
    return out


def main():
    for p in (ASSEMBLY_PATH, MOTOR_PATH):
        if not p.is_file():
            raise FileNotFoundError(f"Required STEP file not found: {p}")

    assembly_shape = cq.importers.importStep(str(ASSEMBLY_PATH)).val()
    motor_shape = cq.importers.importStep(str(MOTOR_PATH)).val()
    asm = inspect_shape("assembly", assembly_shape)
    motor = inspect_shape("standalone_motor", motor_shape)

    # Mark which assembly solid matches the current motor-size heuristic.
    for s in asm["solids"]:
        x, y, z = s["extent_xyz"]
        s["matches_current_motor_heuristic"] = x > 120 and y > 100 and z > 100

    report = {
        "purpose": "Read-only diagnostic to determine why motor-foot planar-face detection returns zero candidates.",
        "files": {"assembly": str(ASSEMBLY_PATH), "standalone_motor": str(MOTOR_PATH)},
        "assembly": asm,
        "standalone_motor": motor,
        "notes": [
            "Face normals and candidate faces are reported; no geometry is modified.",
            "STEP extents are model units until unit metadata is checked.",
            "Use the standalone motor's face list to determine whether the assembly motor solid lacks the actual motor feet.",
        ],
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(report, indent=2))

    print("MOTOR MOUNT DIAGNOSTIC COMPLETE (read-only)")
    for block in (asm, motor):
        print(f"\n{block['label']}: bounds={block['shape_bounds']['extent_xyz']}, solids={block['solid_count']}")
        for solid in block["solids"]:
            print(
                f"  solid {solid['solid_index_1based']}: extent={solid['extent_xyz']}, "
                f"center={solid['center_xyz']}, faces={solid['face_type_counts']}, "
                f"planar={solid['planar_face_count']}, "
                f"loose horizontal candidates={solid['loose_horizontal_candidate_count']}, "
                f"assembly-motor-match={solid.get('matches_current_motor_heuristic', False)}"
            )
            for f in solid["loose_horizontal_candidates"][:6]:
                print(
                    f"    face {f['face_index']}: area={f['area']}, normal={f.get('normal_xyz')}, "
                    f"center={f['center_xyz']}, bbox={f['bbox_extent_xyz']}"
                )
    print(f"\nFull JSON report: {OUT}")
    print("This diagnostic does not modify the assembly or bypass mounting validation.")


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print(f"DIAGNOSTIC FAILED: {type(exc).__name__}: {exc}", file=sys.stderr)
        raise
