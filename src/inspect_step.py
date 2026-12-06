from pathlib import Path
import sys

import cadquery as cq

ROOT = Path(__file__).resolve().parents[1]
CAD_DIR = ROOT / "l"
OUTPUT_DIR = ROOT / "outputs"
OUTPUT_DIR.mkdir(exist_ok=True)


def inspect_step(path):
    print(f"\n{'=' * 65}")
    print(f"FILE: {path.name}")
    print("=" * 65)

    try:
        model = cq.importers.importStep(str(path))
        shape = model.val()

        if shape.isNull():
            print("ERROR: Imported shape is empty.")
            return

        bounds = shape.BoundingBox()

        print(f"X extent: {bounds.xlen:.3f} model units")
        print(f"Y extent: {bounds.ylen:.3f} model units")
        print(f"Z extent: {bounds.zlen:.3f} model units")
        print(f"Solids:   {len(shape.Solids())}")
        print(f"Faces:    {len(shape.Faces())}")
        print(f"Edges:    {len(shape.Edges())}")
        print(f"Vertices: {len(shape.Vertices())}")

        # Report each solid's bounding box separately.
        for i, solid in enumerate(shape.Solids(), start=1):
            box = solid.BoundingBox()
            print(
                f"  Solid {i}: "
                f"X={box.xlen:.3f}, "
                f"Y={box.ylen:.3f}, "
                f"Z={box.zlen:.3f}"
            )

    except Exception as exc:
        print(f"IMPORT FAILED: {type(exc).__name__}: {exc}")


def main():
    files = sorted(CAD_DIR.glob("*.STEP"))
    files += sorted(CAD_DIR.glob("*.step"))
    files += sorted(CAD_DIR.glob("*.stp"))
    files += sorted(CAD_DIR.glob("*.STP"))

    if not files:
        print(f"No STEP files found in {CAD_DIR}")
        sys.exit(1)

    for path in files:
        inspect_step(path)


if __name__ == "__main__":
    main()
