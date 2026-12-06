from pathlib import Path
import argparse

import cadquery as cq

ROOT = Path(__file__).resolve().parents[1]
CAD_DIR = ROOT / "l"
STEP_OUT = ROOT / "outputs" / "modified_step"
MESH_OUT = ROOT / "outputs" / "meshes"

PARTS = {
    "FS_P1": "FS_P1.STEP",
    "FS_P2": "FS_P2.STEP",
    "FS_P3": "FS_P3.STEP",
    "Motor": "Motor.STEP",
    "Part4_FS": "Part4_FS.STEP",
}

def main():
    parser = argparse.ArgumentParser(
        description="Scale a STEP part along selected bounding-box axes."
    )
    parser.add_argument("--part", required=True, choices=PARTS.keys())
    parser.add_argument("--x-length", type=float)
    parser.add_argument("--y-length", type=float)
    parser.add_argument("--z-length", type=float)
    args = parser.parse_args()

    targets = {
        "x": args.x_length,
        "y": args.y_length,
        "z": args.z_length,
    }

    if all(value is None for value in targets.values()):
        parser.error("Specify at least one target dimension.")

    for value in targets.values():
        if value is not None and value <= 0:
            parser.error("Target dimensions must be positive.")

    source = CAD_DIR / PARTS[args.part]
    if not source.exists():
        raise FileNotFoundError(source)

    STEP_OUT.mkdir(parents=True, exist_ok=True)
    MESH_OUT.mkdir(parents=True, exist_ok=True)

    shape = cq.importers.importStep(str(source)).val()
    if shape.isNull():
        raise RuntimeError(f"Could not import geometry from {source}")

    box = shape.BoundingBox()
    old = {"x": box.xlen, "y": box.ylen, "z": box.zlen}
    low = {"x": box.xmin, "y": box.ymin, "z": box.zmin}

    scale = {
        axis: (targets[axis] / old[axis]
               if targets[axis] is not None else 1.0)
        for axis in ("x", "y", "z")
    }

    # Anchor the lowest coordinate on each axis.
    sx, sy, sz = scale["x"], scale["y"], scale["z"]
    xmin, ymin, zmin = low["x"], low["y"], low["z"]

    matrix = cq.Matrix([
        [sx, 0,  0,  xmin * (1 - sx)],
        [0,  sy, 0,  ymin * (1 - sy)],
        [0,  0,  sz, zmin * (1 - sz)],
        [0,  0,  0,  1],
    ])

    modified = shape.transformGeometry(matrix)

    if modified.isNull():
        raise RuntimeError("Geometry transformation produced an empty shape.")

    step_path = STEP_OUT / f"{args.part}_modified.STEP"
    mesh_path = MESH_OUT / f"{args.part}_modified.stl"

    modified.exportStep(str(step_path), unit="MM")
    cq.exporters.export(modified, str(mesh_path))

    new_box = modified.BoundingBox()

    print("\nDimension modification complete")
    print(f"Source: {source}")
    print(f"STEP:   {step_path}")
    print(f"STL:    {mesh_path}")
    print("\nAxis    Original    New       Scale")
    print("-------------------------------------")

    new = {"x": new_box.xlen, "y": new_box.ylen, "z": new_box.zlen}
    for axis in ("x", "y", "z"):
        print(
            f"{axis.upper():<8}"
            f"{old[axis]:<12.3f}"
            f"{new[axis]:<10.3f}"
            f"{scale[axis]:.4f}x"
        )

    print("\nNote: the original STEP file was not overwritten.")
    print("Other parts in the original assembly were not modified.")


if __name__ == "__main__":
    main()
