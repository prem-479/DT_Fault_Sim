from pathlib import Path
import cadquery as cq

path = Path(
    "outputs/modified_step/"
    "Fault_Simluator_Assembly_SymmetricDualDisc_Base.STEP"
)
solids = list(cq.importers.importStep(str(path)).val().Solids())


def describe(s):
    b = s.BoundingBox()
    return (
        f"X[{b.xmin:.2f},{b.xmax:.2f}] "
        f"Y[{b.ymin:.2f},{b.ymax:.2f}] "
        f"Z[{b.zmin:.2f},{b.zmax:.2f}]"
    )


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
        f"Expected one motor; found "
        f"{[i + 1 for i, _ in motor_matches]}"
    )

motor_i, motor = motor_matches[0]
print(f"Motor = solid {motor_i + 1}")
print("Motor bounds:", describe(motor))
print("\nAll motor-to-component checks:")

for i, other in enumerate(solids):
    if i == motor_i:
        continue

    overlap = motor.intersect(other)
    volume = 0.0 if overlap.isNull() else float(overlap.Volume())
    distance = float(motor.distance(other))

    print(
        f"Solid {i + 1:2d} | "
        f"intersection={volume:12.6f} | "
        f"distance={distance:9.6f} | "
        f"{describe(other)}"
    )

print("\nRead-only check complete; no geometry was modified.")
