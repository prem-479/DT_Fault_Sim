from pathlib import Path

import cadquery as cq
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
CAD_DIR = ROOT / "l"
MESH_DIR = ROOT / "outputs" / "meshes"
MESH_DIR.mkdir(parents=True, exist_ok=True)

rows = []

for path in sorted(CAD_DIR.glob("*.STEP")):
    model = cq.importers.importStep(str(path))
    shape = model.val()

    if shape.isNull():
        print(f"Skipping empty shape: {path.name}")
        continue

    box = shape.BoundingBox()

    # Export the imported geometry as an STL mesh.
    output_path = MESH_DIR / f"{path.stem}.stl"
    cq.exporters.export(shape, str(output_path), exportType="STL")

    rows.append({
        "file": path.name,
        "x_extent": box.xlen,
        "y_extent": box.ylen,
        "z_extent": box.zlen,
        "solid_count": len(shape.Solids()),
        "face_count": len(shape.Faces()),
        "edge_count": len(shape.Edges()),
        "stl_file": str(output_path.relative_to(ROOT)),
    })

    print(f"Exported {path.name} -> {output_path}")

report = pd.DataFrame(rows)
report.to_csv(ROOT / "outputs" / "cad_report.csv", index=False)

print("\nCAD export complete.")
print(f"Mesh directory: {MESH_DIR}")
print(f"Report: {ROOT / 'outputs' / 'cad_report.csv'}")
print("\n", report.to_string(index=False))
