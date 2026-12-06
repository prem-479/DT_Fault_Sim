from pathlib import Path
import json
import cadquery as cq

ROOT = Path(__file__).resolve().parents[1]
STEP = ROOT / "outputs/modified_step/Fault_Simluator_Assembly_SymmetricDualDisc_Base.STEP"
OUT = ROOT / "outputs/modified_step/assembly_contact_audit.json"

if not STEP.exists():
    raise FileNotFoundError(f"Corrected assembly not found: {STEP}")

shape = cq.importers.importStep(str(STEP)).val()
solids = list(shape.Solids())

def describe(s, i):
    b = s.BoundingBox()
    return {
        "solid": i,
        "x": [round(b.xmin, 3), round(b.xmax, 3)],
        "y": [round(b.ymin, 3), round(b.ymax, 3)],
        "z": [round(b.zmin, 3), round(b.zmax, 3)],
        "size_xyz": [round(b.xlen, 3), round(b.ylen, 3), round(b.zlen, 3)],
        "center_xyz": [
            round((b.xmin + b.xmax) / 2, 3),
            round((b.ymin + b.ymax) / 2, 3),
            round((b.zmin + b.zmax) / 2, 3),
        ],
        "volume": round(s.Volume(), 3),
    }

records = [describe(s, i + 1) for i, s in enumerate(solids)]

# Identify the physical base by its nominal 500 x 25 x 1200 envelope.
base_candidates = [
    r for r in records
    if abs(r["size_xyz"][0] - 500) < 2
    and abs(r["size_xyz"][1] - 25) < 2
    and abs(r["size_xyz"][2] - 1200) < 2
]

if len(base_candidates) != 1:
    raise RuntimeError(
        f"Expected exactly one 500 x 25 x 1200 base; "
        f"found {len(base_candidates)}. See {records}"
    )

base = base_candidates[0]
base_top = base["y"][1]

for r in records:
    if r["solid"] == base["solid"]:
        r["role"] = "BASE"
        continue

    # Positive means the solid's lowest point is above the base top.
    r["bottom_clearance_from_base"] = round(r["y"][0] - base_top, 3)

report = {
    "step_file": str(STEP),
    "solid_count": len(solids),
    "base_solid_index": base["solid"],
    "base_top_y": base_top,
    "solids": records,
    "interpretation": (
        "Positive clearance alone does not prove a component is floating: "
        "a designed pedestal may bridge the gap. Check the motor rails and "
        "support feet against their corresponding pedestal tops."
    ),
}

OUT.parent.mkdir(parents=True, exist_ok=True)
OUT.write_text(json.dumps(report, indent=2))

print(f"Assembly solids: {len(solids)}")
print(f"Base solid:      {base['solid']}")
print(f"Base top Y:      {base_top:.3f}")
print("\nSolid | Size X,Y,Z | Bottom Y | Clearance from base top")
print("-" * 68)

for r in records:
    if r.get("role") == "BASE":
        print(f'{r["solid"]:5} | BASE')
    else:
        print(
            f'{r["solid"]:5} | {r["size_xyz"]} | '
            f'{r["y"][0]:8.3f} | '
            f'{r["bottom_clearance_from_base"]:8.3f}'
        )

print(f"\nFull report: {OUT}")
