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
        f"X=[{b.xmin:.3f}, {b.xmax:.3f}] "
        f"Y=[{b.ymin:.3f}, {b.ymax:.3f}] "
        f"Z=[{b.zmin:.3f}, {b.zmax:.3f}]"
    )


def center(shape):
    c = shape.Center()
    return f"({c.x:.3f}, {c.y:.3f}, {c.z:.3f})"


motor_matches = []
for i, solid in enumerate(solids):
    b = solid.BoundingBox()
    dims = sorted((b.xlen, b.ylen, b.zlen))
    if (
        abs(dims[0] - 160.0) < 3
        and abs(dims[1] - 190.8) < 3
        and abs(dims[2] - 240.0) < 3
    ):
        motor_matches.append((i, solid))

if len(motor_matches) != 1:
    raise RuntimeError(
        f"Expected one motor solid; found "
        f"{[i + 1 for i, _ in motor_matches]}"
    )

motor_index, motor = motor_matches[0]
print(f"MOTOR — solid {motor_index + 1}")
print("  " + bounds(motor))
print("\nCandidate downward-facing planar patches (Y centre <= 825):")

for face_index, face in enumerate(motor.Faces(), start=1):
    if face.geomType() != "PLANE" or face.Area() < 50:
        continue

    c = face.Center()
    n = face.normalAt()
    if c.y > 825 or n.y > -0.90:
        continue

    print(
        f"  Face {face_index:3d} | area={face.Area():8.2f} "
        f"| normalY={n.y:6.3f} | centre={center(face)}"
    )
    print(f"      {bounds(face)}")

print("\nExisting mount-related solids:")
for i, solid in enumerate(solids, start=1):
    if i in (8, 11, 12):
        print(f"  Solid {i}: centre={center(solid)}")
        print(f"      {bounds(solid)}")

print("\nRead-only diagnostic complete; no geometry was modified.")
