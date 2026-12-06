from pathlib import Path
import cadquery as cq

root = Path(__file__).resolve().parents[1]
step = root / "outputs/modified_step/Fault_Simluator_Assembly_SymmetricDualDisc_Base.STEP"

if not step.exists():
    raise FileNotFoundError(step)

shape = cq.importers.importStep(str(step)).val()
solids = list(shape.Solids())

def bbox(s):
    b = s.BoundingBox()
    return {
        "x": (b.xmin, b.xmax),
        "y": (b.ymin, b.ymax),
        "z": (b.zmin, b.zmax),
        "size": (b.xlen, b.ylen, b.zlen),
        "center": (
            (b.xmin + b.xmax) / 2,
            (b.ymin + b.ymax) / 2,
            (b.zmin + b.zmax) / 2,
        ),
    }

info = [bbox(s) for s in solids]

base_ids = [
    i for i, b in enumerate(info)
    if abs(b["size"][0] - 500) < 2
    and abs(b["size"][1] - 25) < 2
    and abs(b["size"][2] - 1200) < 2
]
motor_ids = [
    i for i, b in enumerate(info)
    if abs(b["size"][0] - 190.8) < 3
    and abs(b["size"][1] - 160) < 3
    and abs(b["size"][2] - 240) < 3
]
pad_ids = [
    i for i, b in enumerate(info)
    if 55 <= b["size"][0] <= 65
    and 14 <= b["size"][1] <= 22
    and 18 <= b["size"][2] <= 25
]

if len(base_ids) != 1 or len(motor_ids) != 1 or len(pad_ids) != 2:
    print("Could not uniquely identify base, motor, and two motor pads.")
    print("Inspect all solid dimensions below; no files were changed.")

for i, b in enumerate(info, start=1):
    print(
        f"Solid {i:2}: size={tuple(round(v, 3) for v in b['size'])}, "
        f"center={tuple(round(v, 3) for v in b['center'])}"
    )

if len(base_ids) == 1 and len(motor_ids) == 1 and len(pad_ids) == 2:
    base_i, motor_i = base_ids[0], motor_ids[0]
    base, motor = solids[base_i], solids[motor_i]
    base_top = info[base_i]["y"][1]

    print("\n--- Motor contact check ---")
    print(f"Base top Y: {base_top:.3f}")
    print(f"Motor bbox bottom Y: {info[motor_i]['y'][0]:.3f}")

    for i in pad_ids:
        pad = solids[i]
        print(f"\nMotor pad: solid {i + 1}")
        print(f"  bottom Y: {info[i]['y'][0]:.3f}")
        print(f"  top Y:    {info[i]['y'][1]:.3f}")
        print(f"  center:   {tuple(round(v, 3) for v in info[i]['center'])}")

        for name, other in [("base", base), ("motor", motor)]:
            try:
                dist = pad.distToShape(other)[0]
                overlap = pad.intersect(other).Volume()
                print(
                    f"  vs {name}: surface distance={dist:.4f}, "
                    f"intersection volume={overlap:.4f}"
                )
            except Exception as exc:
                print(f"  vs {name}: check failed: {exc}")

print("\nRead-only diagnostic complete.")
