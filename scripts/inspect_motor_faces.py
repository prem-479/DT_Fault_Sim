from pathlib import Path
import cadquery as cq

path = Path(
    "outputs/modified_step/"
    "Fault_Simluator_Assembly_SymmetricDualDisc_Base.STEP"
)
solids = list(cq.importers.importStep(str(path)).val().Solids())

matches = []
for i, solid in enumerate(solids):
    b = solid.BoundingBox()
    dims = sorted([b.xlen, b.ylen, b.zlen])
    if (
        abs(dims[0] - 160.0) < 3
        and abs(dims[1] - 190.8) < 3
        and abs(dims[2] - 240.0) < 3
    ):
        matches.append((i, solid))

if len(matches) != 1:
    raise RuntimeError(
        f"Expected one motor solid; found indices "
        f"{[i + 1 for i, _ in matches]}"
    )

index, motor = matches[0]
print(f"Motor solid: {index + 1}")
print("Broad planar faces with mostly vertical normals:\n")

faces = []
for face_index, face in enumerate(motor.Faces(), start=1):
    if face.geomType() != "PLANE" or face.Area() < 50:
        continue

    center = face.Center()
    normal = face.normalAt()
    if abs(normal.y) < 0.90:
        continue

    b = face.BoundingBox()
    faces.append({
        "index": face_index,
        "area": face.Area(),
        "center_y": center.y,
        "normal_y": normal.y,
        "x": b.xlen,
        "z": b.zlen,
    })

faces.sort(key=lambda f: f["center_y"])

for f in faces:
    print(
        f"Face {f['index']:3d} | area={f['area']:9.2f} | "
        f"centerY={f['center_y']:9.3f} | "
        f"normalY={f['normal_y']:6.3f} | "
        f"spanX={f['x']:7.2f} | spanZ={f['z']:7.2f}"
    )

print("\nNo geometry was modified.")
