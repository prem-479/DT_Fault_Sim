#!/usr/bin/env python3
"""Report pairwise distances and solid intersections in the generated CAD STEP.

This is a diagnostic, not a manufacturing certification. A positive intersection
can be an error or an intentional shaft/bore/coupling engagement; review each pair.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys
from typing import Any

try:
    import cadquery as cq
except ImportError as exc:
    raise SystemExit("CadQuery missing. Run: python scripts/bootstrap_env.py") from exc

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_STEP = ROOT / "outputs" / "modified_step" / "Fault_Simluator_Assembly_SymmetricDualDisc_Base.STEP"
DEFAULT_REPORT = ROOT / "outputs" / "modified_step" / "geometry_pairwise_audit.json"


def bbox_dict(shape: cq.Shape) -> dict[str, float]:
    b = shape.BoundingBox()
    return {
        "xmin": float(b.xmin), "xmax": float(b.xmax),
        "ymin": float(b.ymin), "ymax": float(b.ymax),
        "zmin": float(b.zmin), "zmax": float(b.zmax),
        "xlen": float(b.xlen), "ylen": float(b.ylen), "zlen": float(b.zlen),
    }


def bbox_may_touch(a: dict[str, float], b: dict[str, float], tol: float) -> bool:
    for axis in ("x", "y", "z"):
        if a[f"{axis}max"] < b[f"{axis}min"] - tol or b[f"{axis}max"] < a[f"{axis}min"] - tol:
            return False
    return True


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--step", type=Path, default=DEFAULT_STEP, help="STEP assembly to audit.")
    parser.add_argument("--report", type=Path, default=DEFAULT_REPORT, help="JSON report output path.")
    parser.add_argument("--distance-tolerance", type=float, default=0.05, help="Distance tolerance in model units.")
    parser.add_argument("--volume-tolerance", type=float, default=1e-5, help="Intersection-volume tolerance in model-units cubed.")
    parser.add_argument("--fail-on-overlap", action="store_true", help="Return exit code 2 if any pair has intersection volume above tolerance.")
    args = parser.parse_args()

    step_path = args.step if args.step.is_absolute() else ROOT / args.step
    report_path = args.report if args.report.is_absolute() else ROOT / args.report
    if not step_path.is_file():
        raise SystemExit(f"STEP file not found: {step_path}. Build the assembly first.")
    if args.distance_tolerance < 0 or args.volume_tolerance < 0:
        raise SystemExit("Tolerances must be non-negative.")

    assembly = cq.importers.importStep(str(step_path)).val()
    solids = list(assembly.Solids())
    if len(solids) < 2:
        raise SystemExit(f"Expected multiple solids in assembly; found {len(solids)}.")

    boxes = [bbox_dict(s) for s in solids]
    pairs: list[dict[str, Any]] = []
    overlap_pairs = 0
    contact_pairs = 0
    tested_pairs = 0

    for i in range(len(solids)):
        for j in range(i + 1, len(solids)):
            if not bbox_may_touch(boxes[i], boxes[j], args.distance_tolerance):
                continue
            tested_pairs += 1
            distance = float(solids[i].distance(solids[j]))
            volume = 0.0
            if distance <= args.distance_tolerance:
                common = solids[i].intersect(solids[j])
                if not common.isNull():
                    try:
                        volume = max(0.0, float(common.Volume()))
                    except Exception:
                        volume = 0.0
            has_overlap = volume > args.volume_tolerance
            has_contact = distance <= args.distance_tolerance
            overlap_pairs += int(has_overlap)
            contact_pairs += int(has_contact)
            if has_contact or has_overlap:
                pairs.append({
                    "solid_a_1based": i + 1,
                    "solid_b_1based": j + 1,
                    "bbox_a": boxes[i],
                    "bbox_b": boxes[j],
                    "minimum_distance_model_units": distance,
                    "intersection_volume_model_units_cubed": volume,
                    "classification": "OVERLAP_REVIEW" if has_overlap else "CONTACT_OR_NEAR_CONTACT",
                    "engineering_interpretation": "UNCLASSIFIED: verify whether this pair is intended contact/engagement or an unintended collision.",
                })

    report = {
        "step_file": str(step_path),
        "solid_count": len(solids),
        "pair_checks_after_bounding_box_filter": tested_pairs,
        "distance_tolerance_model_units": args.distance_tolerance,
        "intersection_volume_tolerance_model_units_cubed": args.volume_tolerance,
        "pairs_in_contact_or_overlap": len(pairs),
        "overlap_pair_count": overlap_pairs,
        "contact_or_near_contact_pair_count": contact_pairs,
        "note": "Solid indices are local to this STEP import and are not stable part identifiers. Positive overlap requires engineering classification; this script cannot infer intent.",
        "pairs": pairs,
    }
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text(json.dumps(report, indent=2))

    print(f"STEP: {step_path}")
    print(f"Solids: {len(solids)} | candidate pairs tested: {tested_pairs}")
    print(f"Contact/near-contact pairs: {len(pairs)} | positive-volume overlaps: {overlap_pairs}")
    for p in pairs:
        print(
            f"Solid {p['solid_a_1based']:2d} ↔ {p['solid_b_1based']:2d} | "
            f"distance={p['minimum_distance_model_units']:.6f} | "
            f"intersection={p['intersection_volume_model_units_cubed']:.6f} | "
            f"{p['classification']}"
        )
    print(f"JSON report: {report_path}")
    print("Note: this is a review report; intended coupling/bore engagements may have positive overlap.")
    return 2 if args.fail_on_overlap and overlap_pairs else 0


if __name__ == "__main__":
    raise SystemExit(main())
