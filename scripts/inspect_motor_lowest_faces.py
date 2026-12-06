from pathlib import Path
import cadquery as cq

path = Path(
    "outputs/modified_step/"
    "Fault_Simluator_Assembly_SymmetricDualDisc_Base.STEP"
)
solids = list(cq.importers.importStep(str(path)).val().Solids())


def bounds(shape):
    b = shape.BoundingBox()
    return (
        f"X[{b.xmin:.2f},{b.xmax:.2f}] "
        f"Y[{b.ymin:.2f},{b.ymax:.2f}] "
        f"Z[{b.zmin:.2f},{b.zmax:.2f}]"
    )


motor_candidates = []
for i, solid in enumerate(solids):
    b = solid.BoundingBox()
    dims = sorted([b.xlen, b.ylen, b.zlen])
    if (
        abs(dims[0] - 160.0) < 3
        and abs(dims[1] - 190.8) < 3
        and abs(dims[2] - 240.0) < 3
    ):
        motor_candidates.append((i, solid))

if len(motor_candidates) != 1:
    raise RuntimeError(
        f"Expected one motor; found "
        f"{[i + 1 for i, _ in motor_candidates]}"
    )

motor_index, motor = motor_candidates[0]
base = solids[7]  # Solid 8 in the previously reported assembly

print("Motor:", bounds(motor))
print("Base: ", bounds(base))
print(f"Motor-to-base distance: {motor.distance(base):.6f}")
print("\nMotor faces sorted by lowest Y coordinate:")

records = []
for face_index, face in enumerate(motor.Faces(), start=1):
    b = face.BoundingBox()
    if b.ymin > 830:
        continue

    c = face.Center()
    try:
        n = face.normalAt()
        normal = f"({n.x:.2f},{n.y:.2f},{n.z:.2f})"
    except Exception:
        normal = "unavailable"

    records.append((
        b.ymin,
        face_index,
        face,
        c,
        normal,
        bounds(face),
    ))

for ymin, face_index, face, c, normal, face_bounds in sorted(records)[:35]:
    print(
        f"Face {face_index:3d} | type={face.geomType():8s} "
        f"| area={face.Area():9.2f} | "
        f"centre=({c.x:.2f},{c.y:.2f},{c.z:.2f}) "
        f"| normal={normal} | {face_bounds}"
    )

print("\nRead-only diagnostic complete; no geometry was modified.")
