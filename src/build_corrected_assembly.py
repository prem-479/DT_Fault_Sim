from pathlib import Path
import argparse
import json

import cadquery as cq

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "l" / "Fault_Simluator_Assembly.STEP"
OUT_STEP = ROOT / "outputs" / "modified_step"
OUT_MESH = ROOT / "outputs" / "meshes"

# Initial base dimensions from the TIERA brochure.
# The STEP model's length axis is Z and its vertical axis is Y.
BASE_X = 500.0
BASE_Y = 25.0
BASE_Z = 1200.0


def bounds(shape):
    b = shape.BoundingBox()
    return {
        "xmin": b.xmin, "xmax": b.xmax,
        "ymin": b.ymin, "ymax": b.ymax,
        "zmin": b.zmin, "zmax": b.zmax,
        "xlen": b.xlen, "ylen": b.ylen, "zlen": b.zlen,
        "cx": (b.xmin + b.xmax) / 2,
        "cy": (b.ymin + b.ymax) / 2,
        "cz": (b.zmin + b.zmax) / 2,
    }


def has_collision(candidate, obstacles):
    for other in obstacles:
        try:
            overlap = candidate.intersect(other)
            if not overlap.isNull() and overlap.Volume() > 0.5:
                return True
        except Exception as exc:
            raise RuntimeError(
                f"Could not verify component clearance: {exc}"
            ) from exc
    return False


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--disc-spacing",
        type=float,
        default=150.0,
        help="Initial target center-to-center disc spacing in model units.",
    )
    args = parser.parse_args()

    if not SOURCE.exists():
        raise FileNotFoundError(f"Assembly not found: {SOURCE}")
    if not 60 <= args.disc_spacing <= 400:
        raise ValueError("Disc spacing must be between 60 and 400 units.")

    OUT_STEP.mkdir(parents=True, exist_ok=True)
    OUT_MESH.mkdir(parents=True, exist_ok=True)

    assembly = cq.importers.importStep(str(SOURCE)).val()
    solids = list(assembly.Solids())

    if not solids:
        raise RuntimeError("The STEP assembly contains no solids.")

    info = [bounds(s) for s in solids]

    # Detect the long, slender shaft along the Z axis.
    shaft_candidates = [
        i for i, b in enumerate(info)
        if b["zlen"] > 400 and b["xlen"] < 30 and b["ylen"] < 30
    ]
    if len(shaft_candidates) != 1:
        raise RuntimeError(
            f"Expected one shaft-like solid; found {shaft_candidates}. "
            "Inspect solid positions before modifying the assembly."
        )
    shaft_idx = shaft_candidates[0]
    shaft_box = info[shaft_idx]

    # Detect the circular disc by its approximate 70 x 70 x 15 envelope.
    disc_candidates = [
        i for i, b in enumerate(info)
        if 55 <= b["xlen"] <= 85
        and 55 <= b["ylen"] <= 85
        and 8 <= b["zlen"] <= 25
    ]
    if len(disc_candidates) != 1:
        raise RuntimeError(
            f"Expected one disc-like solid; found {disc_candidates}. "
            "No assembly output was written."
        )

    disc_idx = disc_candidates[0]
    disc = solids[disc_idx]
    disc_box = info[disc_idx]

    # Align the disc's center with the shaft center in X and Y.
    dx = shaft_box["cx"] - disc_box["cx"]
    dy = shaft_box["cy"] - disc_box["cy"]

    aligned_disc = disc.translate((dx, dy, 0))
    aligned_box = bounds(aligned_disc)

    if abs(dx) > 20 or abs(dy) > 20:
        raise RuntimeError(
            f"The disc appears substantially off-axis (dx={dx:.2f}, "
            f"dy={dy:.2f}). Inspect component positions before continuing."
        )

    shaft_mid = (shaft_box["zmin"] + shaft_box["zmax"]) / 2
    preferred_sign = 1 if aligned_box["cz"] < shaft_mid else -1

    # Exclude the shaft and source disc from interference checks.
    obstacles = [
        s for i, s in enumerate(solids)
        if i not in (shaft_idx, disc_idx)
    ]

    selected_disc = None
    selected_spacing = None
    selected_sign = None

    # Prefer the requested spacing. Reduce it only when needed to avoid
    # shaft-end violations or intersection with another machine component.
    spacing_options = []
    current_spacing = args.disc_spacing
    while current_spacing >= 60:
        spacing_options.append(current_spacing)
        current_spacing -= 10
    if spacing_options[-1] != 60:
        spacing_options.append(60.0)

    for spacing in spacing_options:
        for sign in (preferred_sign, -preferred_sign):
            candidate = aligned_disc.translate((0, 0, sign * spacing))
            cb = bounds(candidate)

            end_margin = 5.0
            fits_shaft = (
                cb["zmin"] >= shaft_box["zmin"] + end_margin
                and cb["zmax"] <= shaft_box["zmax"] - end_margin
            )
            if not fits_shaft:
                continue
            if has_collision(candidate, obstacles):
                continue

            selected_disc = candidate
            selected_spacing = spacing
            selected_sign = sign
            break

        if selected_disc is not None:
            break

    if selected_disc is None:
        raise RuntimeError(
            "Could not find a collision-free location for the second disc. "
            "No corrected assembly was exported."
        )

    # Replace the original disc with its axis-aligned version, add the new
    # disc, and create a real base plate beneath the assembly.
    corrected_solids = [
        aligned_disc if i == disc_idx else s
        for i, s in enumerate(solids)
    ]
    corrected_solids.append(selected_disc)

    overall = bounds(assembly)
    base_top_y = overall["ymin"] + 0.5  # slight visual overlap with feet
    base = (
        cq.Workplane("XY")
        .box(BASE_X, BASE_Y, BASE_Z)
        .val()
        .translate((
            overall["cx"],
            base_top_y - BASE_Y / 2,
            overall["cz"],
        ))
    )
    corrected_solids.append(base)

    corrected = cq.Compound.makeCompound(corrected_solids)

    out_step = OUT_STEP / "Fault_Simluator_Assembly_DualDisc_Base.STEP"
    out_stl = OUT_MESH / "Fault_Simluator_Assembly_DualDisc_Base.stl"
    out_json = OUT_STEP / "assembly_correction_report.json"

    corrected.exportStep(str(out_step), unit="MM")
    cq.exporters.export(corrected, str(out_stl))

    report = {
        "source": str(SOURCE),
        "shaft_dimensions": {
            "x": shaft_box["xlen"],
            "y": shaft_box["ylen"],
            "z": shaft_box["zlen"],
        },
        "disc_alignment_adjustment": {"dx": dx, "dy": dy},
        "disc_center_spacing": selected_spacing,
        "disc_shift_direction_z": selected_sign,
        "base_dimensions_x_y_z": [BASE_X, BASE_Y, BASE_Z],
        "base_top_y": base_top_y,
        "outputs": [str(out_step), str(out_stl)],
        "warning": (
            "Disc spacing is an adjustable initial estimate. "
            "Verify actual units, mounting positions and clearances."
        ),
    }
    out_json.write_text(json.dumps(report, indent=2))

    print("\nCORRECTED ASSEMBLY EXPORTED")
    print(f"Original disc solid: {disc_idx + 1}")
    print(f"Second disc spacing: {selected_spacing:.2f} model units")
    print(f"Disc alignment: dx={dx:.3f}, dy={dy:.3f}")
    print(f"Base size X/Y/Z: {BASE_X:.1f} / {BASE_Y:.1f} / {BASE_Z:.1f}")
    print(f"STEP: {out_step}")
    print(f"STL:  {out_stl}")
    print(f"Report: {out_json}")
    print("\nOriginal STEP files remain unchanged.")


if __name__ == "__main__":
    main()
