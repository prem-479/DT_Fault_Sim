#!/usr/bin/env python3
"""Complete the TMFSS Macro prototype geometry using code only.

Run from the existing project root (the directory containing l/, src/ and web/):
    source .venv/bin/activate
    python scripts/complete_geometry.py

The original STEP assembly is read-only. The script creates a new STEP/STL output,
removes only a uniquely identified compact off-axis coupling, rotates the motor about
the shaft centreline so both mounting feet face the base, replaces one rotor with two
evenly spaced copies between the supports, creates a physical base plate and mount pads,
validates the exported geometry, and configures the app to load that output first.
"""
from __future__ import annotations

import json
import math
from pathlib import Path
import re
import shutil
import sys
from typing import Any

try:
    import cadquery as cq
except ImportError as exc:  # pragma: no cover
    raise SystemExit(
        "CadQuery is not installed in this environment. Activate .venv and run "
        "python -m pip install -r requirements-final.txt."
    ) from exc

ROOT = Path.cwd()
CAD_DIR = ROOT / "l"
SRC_DIR = ROOT / "src"
WEB_DIR = ROOT / "web"
OUTPUT_DIR = ROOT / "outputs"
MESH_DIR = OUTPUT_DIR / "meshes"
STEP_DIR = OUTPUT_DIR / "modified_step"
SOURCE = CAD_DIR / "Fault_Simluator_Assembly.STEP"
NEW_NAME = "Fault_Simluator_Assembly_SymmetricDualDisc_Base"

# TIERA brochure approximate base: 1200 x 500 x 25 mm. Since the shaft is Z and
# vertical is Y in this imported model, map length->Z, width->X, thickness->Y.
BASE_X, BASE_Y, BASE_Z = 500.0, 25.0, 1200.0
# The supplied brochure specifies round 15 mm and 20 mm TGP stainless shafts.
# The current STEP shaft has a 15 x 15 x 500 bounding box; reconstruct a round
# nominal 15 mm shaft for this default configuration, then validate all clearances.
DEFAULT_SHAFT_DIAMETER = 15.0
# Symmetric placement is derived from support coordinates, not this nominal span.
GEOMETRY_TOLERANCE = 0.5


def bounds(shape: cq.Shape) -> dict[str, float]:
    b = shape.BoundingBox()
    return {
        "xmin": float(b.xmin), "xmax": float(b.xmax),
        "ymin": float(b.ymin), "ymax": float(b.ymax),
        "zmin": float(b.zmin), "zmax": float(b.zmax),
        "xlen": float(b.xlen), "ylen": float(b.ylen), "zlen": float(b.zlen),
        "cx": float((b.xmin + b.xmax) / 2),
        "cy": float((b.ymin + b.ymax) / 2),
        "cz": float((b.zmin + b.zmax) / 2),
    }


def shape_summary(solids: list[cq.Shape], info: list[dict[str, float]], shaft: dict[str, float]) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for index, (solid, b) in enumerate(zip(solids, info), start=1):
        radial = math.hypot(b["cx"] - shaft["cx"], b["cy"] - shaft["cy"])
        rows.append({
            "index_1based": index,
            "bbox_xyz": [round(b["xlen"], 4), round(b["ylen"], 4), round(b["zlen"], 4)],
            "center_xyz": [round(b["cx"], 4), round(b["cy"], 4), round(b["cz"], 4)],
            "radial_offset_from_shaft_axis": round(radial, 4),
            "faces": len(solid.Faces()),
            "volume": round(float(solid.Volume()), 4),
        })
    return rows


def intersection_volume(a: cq.Shape, b: cq.Shape) -> float:
    overlap = a.intersect(b)
    return 0.0 if overlap.isNull() else float(overlap.Volume())


def motor_contact_rails(shape: cq.Shape) -> tuple[list[dict[str, float]], float, dict[str, Any]]:
    """Find two longitudinal downward-facing motor foot pads from planar faces.

    STEP imports frequently split a single foot underside into several faces, and
    the motor housing or cooling features may extend below the feet. Therefore this
    routine groups all horizontal planar faces by Y elevation first; it does not
    assume the feet coincide with the body's absolute minimum-Y bounding plane.
    A valid pair must be separated across X and have substantial common Z coverage.
    """
    b = bounds(shape)
    plane_tol = max(0.15, min(0.8, b["ylen"] * 0.004))
    raw: list[dict[str, float]] = []

    for face in shape.Faces():
        try:
            if face.geomType() != "PLANE":
                continue
            normal = face.normalAt()
            ny = float(normal.y)
            if abs(ny) < 0.985:
                continue
            fb = face.BoundingBox()
            # A horizontal planar face has essentially constant Y extent.
            if float(fb.ylen) > plane_tol:
                continue
            area = float(face.Area())
            if area < 2.0:
                continue
            raw.append({
                "cx": float(face.Center().x),
                "cy": float(face.Center().y),
                "normal_y": ny,
                "xmin": float(fb.xmin), "xmax": float(fb.xmax),
                "ymin": float(fb.ymin), "ymax": float(fb.ymax),
                "zmin": float(fb.zmin), "zmax": float(fb.zmax),
                "area": area,
            })
        except Exception:
            continue

    if not raw:
        return [], b["ymin"], {
            "candidate_face_count": 0,
            "reason": "No horizontal planar faces found on the motor solid.",
            "bounds": b,
        }

    # Cluster faces that belong to the same physical Y plane (holes can split a foot
    # underside into multiple faces but all keep the same plane elevation).
    raw.sort(key=lambda row: row["cy"])
    plane_groups: list[list[dict[str, float]]] = []
    for row in raw:
        if not plane_groups:
            plane_groups.append([row])
            continue
        current_y = sum(r["cy"] for r in plane_groups[-1]) / len(plane_groups[-1])
        if abs(row["cy"] - current_y) <= plane_tol * 2.0:
            plane_groups[-1].append(row)
        else:
            plane_groups.append([row])

    cluster_tol = max(3.0, min(10.0, b["xlen"] * 0.04))
    min_separation = max(15.0, b["xlen"] * 0.08)
    min_z_span = max(12.0, b["zlen"] * 0.08)
    plane_diagnostics: list[dict[str, Any]] = []

    # Process low Y planes first; the first level with a credible downward-facing
    # pair is the mounting plane candidate. This prefers actual feet over upper faces.
    for plane_group in plane_groups:
        plane_y = sum(row["cy"] for row in plane_group) / len(plane_group)
        clusters: list[list[dict[str, float]]] = []
        x_sorted = sorted(plane_group, key=lambda row: row["cx"])
        for row in x_sorted:
            if not clusters:
                clusters.append([row])
                continue
            cx = sum(r["cx"] for r in clusters[-1]) / len(clusters[-1])
            if abs(row["cx"] - cx) <= cluster_tol:
                clusters[-1].append(row)
            else:
                clusters.append([row])

        rails: list[dict[str, float]] = []
        for group in clusters:
            xmin = min(row["xmin"] for row in group)
            xmax = max(row["xmax"] for row in group)
            zmin = min(row["zmin"] for row in group)
            zmax = max(row["zmax"] for row in group)
            area = sum(row["area"] for row in group)
            zspan = zmax - zmin
            mean_ny = sum(row["normal_y"] * row["area"] for row in group) / max(area, 1e-9)
            if area < 10.0 or zspan < min_z_span:
                continue
            rails.append({
                "cx": (xmin + xmax) / 2.0,
                "cy": plane_y,
                "normal_y": mean_ny,
                "xmin": xmin, "xmax": xmax,
                "zmin": zmin, "zmax": zmax,
                "xspan": xmax - xmin,
                "zspan": zspan,
                "area": area,
                "face_count": len(group),
            })

        pairs = []
        for i in range(len(rails)):
            for j in range(i + 1, len(rails)):
                first, second = sorted((rails[i], rails[j]), key=lambda row: row["cx"])
                separation = second["cx"] - first["cx"]
                if separation < min_separation:
                    continue
                z_overlap = max(0.0, min(first["zmax"], second["zmax"]) - max(first["zmin"], second["zmin"]))
                shortest_span = max(1e-9, min(first["zspan"], second["zspan"]))
                overlap_ratio = z_overlap / shortest_span
                if overlap_ratio < 0.20:
                    continue
                downward = first["normal_y"] < -0.75 and second["normal_y"] < -0.75
                if not downward:
                    continue
                pair_score = (
                    overlap_ratio,
                    min(first["zspan"], second["zspan"]),
                    first["area"] + second["area"],
                    separation,
                )
                pairs.append((pair_score, [first, second]))

        plane_diagnostics.append({
            "plane_y": plane_y,
            "face_count": len(plane_group),
            "rail_candidates": rails,
            "accepted_pair_count": len(pairs),
        })
        if pairs:
            pairs.sort(key=lambda item: item[0], reverse=True)
            selected = pairs[0][1]
            return selected, plane_y, {
                "candidate_face_count": len(raw),
                "plane_groups_examined": plane_diagnostics,
                "selected_pair": selected,
                "selected_plane_y": plane_y,
                "min_required_x_separation": min_separation,
                "min_required_z_span": min_z_span,
                "method": "clustered horizontal planar face pairs, downward normals, overlapping longitudinal span",
            }

    return [], b["ymin"], {
        "candidate_face_count": len(raw),
        "plane_groups_examined": plane_diagnostics,
        "bounds": b,
        "reason": "No pair of sufficiently long, downward-facing, separated contact faces was found at a common Y plane.",
    }

def _normalise_angle_deg(angle: float) -> float:
    """Return an equivalent rotation in [-180, 180)."""
    return (float(angle) + 180.0) % 360.0 - 180.0


def _motor_rotation_candidates(motor: cq.Shape) -> tuple[list[float], list[dict[str, Any]]]:
    """Infer useful roll angles from elongated planar motor-foot faces.

    The source assembly shows broad candidate faces with normals near
    (+/-0.269, -/+0.963, 0), i.e. about 15.6 degrees away from the vertical
    direction. Testing only 0/90/180/270 degree rotations misses these faces.
    For a face normal in the XY plane, the rotation needed to point it down is
    -90deg - atan2(ny, nx). Long faces parallel to the shaft are prioritized.
    """
    b = bounds(motor)
    base_angles: list[float] = [0.0, 90.0, -90.0, 180.0]
    face_notes: list[dict[str, Any]] = []
    min_long_span = max(30.0, b["zlen"] * 0.25)

    for idx, face in enumerate(motor.Faces(), start=1):
        try:
            if face.geomType() != "PLANE" or float(face.Area()) < 40.0:
                continue
            normal = face.normalAt()
            nx, ny, nz = float(normal.x), float(normal.y), float(normal.z)
            fb = face.BoundingBox()
            zspan = float(fb.zlen)
            # The motor shaft is global Z in the assembly; candidate rail faces
            # are elongated along Z and have normals mostly in the XY plane.
            if abs(nz) > 0.08 or abs(ny) < 0.55 or abs(nx) < 0.05:
                continue
            if zspan < min_long_span:
                continue

            angle = _normalise_angle_deg(-90.0 - math.degrees(math.atan2(ny, nx)))
            base_angles.append(angle)
            face_notes.append({
                "face_index_1based": idx,
                "area": float(face.Area()),
                "normal_xyz": [nx, ny, nz],
                "z_span": zspan,
                "rotation_to_down_deg": angle,
                "center_xyz": [float(face.Center().x), float(face.Center().y), float(face.Center().z)],
            })
        except Exception:
            continue

    # Candidate normals may be repeated on many split faces. Deduplicate angles
    # and add small offsets around each inferred value to account for STEP rounding.
    expanded: list[float] = []
    for angle in base_angles:
        for offset in (-0.75, -0.35, 0.0, 0.35, 0.75):
            expanded.append(_normalise_angle_deg(angle + offset))

    unique: list[float] = []
    for angle in sorted(expanded):
        if not any(abs(_normalise_angle_deg(angle - saved)) < 0.20 for saved in unique):
            unique.append(angle)
    # Keep coarse alternatives and face-inferred alternatives; typically this is
    # fewer than 50 trials, far below a brute-force all-degree sweep.
    return unique, face_notes


def orient_motor_for_base(
    motor: cq.Shape,
    shaft_box: dict[str, float],
    holder_mount_y: float,
) -> tuple[cq.Shape, float, list[dict[str, float]], float, dict[str, Any]]:
    """Roll motor around the shaft centreline until two valid foot rails face down.

    The roll axis passes through the shaft centreline, so this operation preserves
    coaxiality with the shaft. Angles are inferred from the motor's own elongated
    planar-face normals, rather than relying only on right-angle rotations.
    """
    axis_x, axis_y = shaft_box["cx"], shaft_box["cy"]
    original_box = bounds(motor)
    start = (axis_x, axis_y, original_box["zmin"])
    end = (axis_x, axis_y, original_box["zmax"])
    angles, inferred_faces = _motor_rotation_candidates(motor)
    trials = []

    for angle in angles:
        candidate = motor if abs(angle) < 1e-9 else motor.rotate(start, end, angle)
        rails, contact_y, diagnostic = motor_contact_rails(candidate)
        cb = bounds(candidate)
        rail_area = sum(r["area"] for r in rails)
        rail_span = min((r["zspan"] for r in rails), default=0.0)
        mount_gap_to_envelope = abs(contact_y - cb["ymin"])
        separation = abs(rails[1]["cx"] - rails[0]["cx"]) if len(rails) == 2 else 0.0

        # Test candidate supports against this motor orientation BEFORE selecting it.
        # Use the same base-top rule as the assembly builder.
        trial_base_top = min(cb["ymin"], holder_mount_y) - 0.5
        trial_pad_height = contact_y - trial_base_top
        pad_intersections = []
        pad_valid = len(rails) == 2 and trial_pad_height > 0.0

        if pad_valid:
            for rail in rails:
                pad_x = min(65.0, rail["xspan"] - 2.0)
                pad_z = min(180.0, rail["zspan"] - 2.0)

                if pad_x <= 0.0 or pad_z <= 0.0:
                    pad_valid = False
                    break

                pad = cq.Workplane("XY").box(
                    pad_x, trial_pad_height, pad_z
                ).val().translate((
                    rail["cx"],
                    trial_base_top + trial_pad_height / 2.0,
                    (rail["zmin"] + rail["zmax"]) / 2.0,
                ))
                overlap_volume = intersection_volume(candidate, pad)
                pad_intersections.append(overlap_volume)

                if overlap_volume > GEOMETRY_TOLERANCE:
                    pad_valid = False

        # Require each rail to span at least a quarter of the motor's shaft-axis
        # dimension. This rejects short incidental faces masquerading as feet.
        minimum_rail_span = max(30.0, cb["zlen"] * 0.25)
        sufficiently_long = rail_span >= minimum_rail_span

        # Prefer long, non-interfering support rails—not merely a plane close
        # to the motor's overall bounding-box minimum.
        total_pad_intersection = sum(pad_intersections)
        score = (
            int(len(rails) == 2),
            int(sufficiently_long),
            -total_pad_intersection,
            rail_span,
            rail_area,
            separation,
            -mount_gap_to_envelope,
            -abs(angle),
        )
        trials.append({
            "angle_deg": float(angle),
            "score": list(score),
            "mount_gap_to_motor_ymin": float(mount_gap_to_envelope),
            "motor_bounds_xyz": [cb["xlen"], cb["ylen"], cb["zlen"]],
            "mount_y": float(contact_y),
            "rail_span": float(rail_span),
            "minimum_required_rail_span": float(minimum_rail_span),
            "pad_intersection_volumes": pad_intersections,
            "pad_valid_no_overlap": pad_valid,
            "sufficiently_long_rails": sufficiently_long,
            "diagnostic": diagnostic,
            "shape": candidate,
            "rails": rails,
        })

    valid = [
        trial for trial in trials
        if len(trial["rails"]) == 2
        and trial["sufficiently_long_rails"]
    ]
    if not valid:
        note = {
            "reason": "Could not identify two separated, downward-facing motor mounting rails after testing geometry-inferred roll angles.",
            "detector": "elongated planar face normals + inferred rotation angles + paired contact-face validation",
            "shaft_axis_xy": [axis_x, axis_y],
            "inferred_face_count": len(inferred_faces),
            "inferred_face_examples": sorted(inferred_faces, key=lambda row: row["area"], reverse=True)[:20],
            "angles_tested_deg": angles,
            "trials": [{k: v for k, v in trial.items() if k not in ("shape", "rails")} for trial in trials],
        }
        STEP_DIR.mkdir(parents=True, exist_ok=True)
        (STEP_DIR / "motor_mount_diagnostic.json").write_text(json.dumps(note, indent=2))
        raise RuntimeError(
            "Could not confidently detect both motor feet after testing geometry-inferred roll angles. "
            f"No assembly was exported. Review {STEP_DIR / 'motor_mount_diagnostic.json'}."
        )

    best = max(valid, key=lambda trial: tuple(trial["score"]))
    report = {
        "rotation_about_global_shaft_axis_deg": best["angle_deg"],
        "shaft_axis_xy": [axis_x, axis_y],
        "mounting_plane_y": best["mount_y"],
        "rails": best["rails"],
        "inferred_face_count": len(inferred_faces),
        "selected_score": best["score"],
        "candidate_scores": [
            {k: v for k, v in trial.items() if k not in ("shape", "rails")}
            for trial in trials
        ],
        "method": "continuous candidate angles inferred from elongated planar motor-foot face normals; paired rails validated before export",
    }
    return best["shape"], best["angle_deg"], best["rails"], best["mount_y"], report

def write_diagnostic(solids: list[cq.Shape], info: list[dict[str, float]], shaft: dict[str, float], reason: str) -> Path:
    STEP_DIR.mkdir(parents=True, exist_ok=True)
    path = STEP_DIR / "geometry_diagnostic.json"
    path.write_text(json.dumps({"reason": reason, "solids": shape_summary(solids, info, shaft)}, indent=2))
    return path


def identify_parts(solids: list[cq.Shape]) -> tuple[int, int, list[int], int, list[int]]:
    info = [bounds(s) for s in solids]
    # Known imported assembly: long, slender shaft aligned to global Z.
    shafts = [i for i, b in enumerate(info) if b["zlen"] > 400 and b["xlen"] < 30 and b["ylen"] < 30]
    if len(shafts) != 1:
        raise RuntimeError(f"Expected one shaft-like solid along Z; found {[i + 1 for i in shafts]}.")
    shaft_i = shafts[0]
    shaft_b = info[shaft_i]

    # Two bearing/holding plates: relatively broad in X/Y and thin in Z.
    supports = [i for i, b in enumerate(info)
                if 50 <= b["xlen"] <= 85 and 80 <= b["ylen"] <= 120 and 5 <= b["zlen"] <= 20]
    if len(supports) != 2:
        diagnostic = write_diagnostic(solids, info, shaft_b, f"Expected two holding-point solids, detected {[i + 1 for i in supports]}.")
        raise RuntimeError(f"Could not uniquely identify both holding points. Diagnostic: {diagnostic}")
    supports.sort(key=lambda i: info[i]["cz"])

    # Original circular rotor/disc approximation, thin along shaft axis.
    discs = [i for i, b in enumerate(info)
             if i not in [shaft_i, *supports]
             and 55 <= b["xlen"] <= 85 and 55 <= b["ylen"] <= 85 and 8 <= b["zlen"] <= 25]
    if len(discs) != 1:
        diagnostic = write_diagnostic(solids, info, shaft_b, f"Expected one rotor disc, detected {[i + 1 for i in discs]}.")
        raise RuntimeError(f"Could not uniquely identify the original rotor disc. Diagnostic: {diagnostic}")
    disc_i = discs[0]

    # Motor body is the large solid. Exclude it from compact-coupling candidates.
    motors = [i for i, b in enumerate(info) if b["xlen"] > 120 and b["ylen"] > 100 and b["zlen"] > 100]
    reserved = {shaft_i, disc_i, *supports, *motors}
    candidates = []
    for i, b in enumerate(info):
        if i in reserved:
            continue
        dimensions = (b["xlen"], b["ylen"], b["zlen"])
        if max(dimensions) <= 55 and min(dimensions) >= 15:
            radial = math.hypot(b["cx"] - shaft_b["cx"], b["cy"] - shaft_b["cy"])
            # A compact solid displaced from the shaft axis is a likely floating extra.
            if radial >= 18:
                candidates.append((radial, i))

    if len(candidates) == 1:
        remove_i = candidates[0][1]
    elif len(candidates) > 1:
        candidates.sort(reverse=True)
        if candidates[0][0] - candidates[1][0] >= 10:
            remove_i = candidates[0][1]
        else:
            diagnostic = write_diagnostic(solids, info, shaft_b, "Multiple plausible floating coupling candidates; no component was removed.")
            raise RuntimeError(f"Ambiguous floating-coupling detection. Review {diagnostic}")
    else:
        diagnostic = write_diagnostic(solids, info, shaft_b, "No unique compact off-axis coupling found; no component was removed.")
        raise RuntimeError(f"Could not safely identify the floating coupling. Review {diagnostic}")

    return shaft_i, disc_i, supports, remove_i, motors


def patch_application() -> None:
    server_path = SRC_DIR / "web_server.py"
    viewer_path = WEB_DIR / "viewer.html"
    if not server_path.is_file() or not viewer_path.is_file():
        raise FileNotFoundError("Expected src/web_server.py and web/viewer.html in this project.")

    server = server_path.read_text()
    assembly_pattern = re.compile(r'(?m)^ASSEMBLY_NAME\s*=\s*["\'][^"\']+["\']')
    server_new, count = assembly_pattern.subn(f'ASSEMBLY_NAME = "{NEW_NAME}"', server, count=1)
    if count != 1:
        raise RuntimeError("Could not patch ASSEMBLY_NAME in src/web_server.py.")

    viewer = viewer_path.read_text()
    # Make corrected assembly selected on first load; model list is populated from /api/models.
    select_pattern = re.compile(r'(<select\s+id=["\']modelSelect["\'][^>]*>)(.*?)(</select>)', re.S)
    match = select_pattern.search(viewer)
    if not match:
        raise RuntimeError('Could not find <select id="modelSelect"> in web/viewer.html.')
    opening, options, closing = match.groups()
    option = f'<option value="{NEW_NAME}">Corrected assembly — symmetric dual discs + base</option>'
    options = re.sub(r'<option\b[^>]*value=["\']' + re.escape(NEW_NAME) + r'["\'][^>]*>.*?</option>', "", options, flags=re.S)
    viewer_new = viewer[:match.start()] + opening + option + options + closing + viewer[match.end():]

    # Ensure floor grid is positioned directly below the active mesh, rather than at origin.
    needle = '  const center = box.getCenter(new THREE.Vector3());'
    grid_snippet = '''  const center = box.getCenter(new THREE.Vector3());
  // Reposition/scale the floor grid for the selected CAD model.
  grid.position.set(center.x, box.min.y - Math.max(size.y * 0.002, 0.5), center.z);
  const floorSpan = Math.max(size.x, size.z, 500) * 1.20;
  grid.scale.set(floorSpan / 1000, 1, floorSpan / 1000);'''
    if 'const floorSpan = Math.max(size.x, size.z, 500) * 1.20;' not in viewer_new:
        if needle not in viewer_new:
            raise RuntimeError("Could not locate frame() code for floor-grid alignment.")
        viewer_new = viewer_new.replace(needle, grid_snippet, 1)

    # Back up before editing application code.
    for source in (server_path, viewer_path):
        backup = source.with_name(source.name + ".before_geometry_completion.bak")
        if not backup.exists():
            shutil.copy2(source, backup)
    server_path.write_text(server_new)
    viewer_path.write_text(viewer_new)


def inspect_source_units(path: Path, assume_mm: bool = False) -> str:
    """Require explicit mm metadata or an explicit operator assumption."""
    text = path.read_text(errors="ignore")
    if re.search(r"SI_UNIT\s*\(\s*\.MILLI\.\s*,\s*\.METRE\.\s*\)", text, re.I):
        return "STEP declares millimetres"
    if re.search(r"CONVERSION_BASED_UNIT\s*\(\s*['\"]INCH", text, re.I):
        raise RuntimeError("Source STEP declares inches; export a millimetre copy before adding the brochure's mm base.")
    if re.search(r"SI_UNIT\s*\(\s*\$\s*,\s*\.METRE\.\s*\)", text, re.I):
        raise RuntimeError("Source STEP declares metres; export a millimetre copy before adding the brochure's mm base.")
    if assume_mm:
        return "unit marker not recognized; operator explicitly assumed millimetres"
    raise RuntimeError(
        "Could not verify millimetre units in the source STEP text. No geometry was exported. "
        "Review outputs/STEP_UNIT_AUDIT.md; if you have confirmed the source is in mm, run "
        "python scripts/complete_geometry.py --assume-mm."
    )


def build(assume_mm: bool = False) -> dict[str, Any]:
    if not SOURCE.is_file():
        raise FileNotFoundError(f"Missing source assembly: {SOURCE}. Run this from project root containing l/.")
    source_units_status = inspect_source_units(SOURCE, assume_mm=assume_mm)
    source_shape = cq.importers.importStep(str(SOURCE)).val()
    solids = list(source_shape.Solids())
    if len(solids) < 5:
        raise RuntimeError(f"Expected a multi-solid machine assembly; found {len(solids)} solids.")
    info = [bounds(s) for s in solids]
    shaft_i, disc_i, support_ids, remove_i, motor_ids = identify_parts(solids)
    if len(motor_ids) != 1:
        raise RuntimeError(
            f"Expected exactly one motor solid; found {[i + 1 for i in motor_ids]}. "
            "No assembly was exported."
        )
    shaft_b = info[shaft_i]
    motor_i = motor_ids[0]
    support_mount_y = min(info[i]["ymin"] for i in support_ids)
    oriented_motor, motor_rotation_deg, motor_rails, motor_mount_y, motor_mount_report = orient_motor_for_base(
        solids[motor_i], shaft_b, support_mount_y
    )
    solids[motor_i] = oriented_motor
    info[motor_i] = bounds(oriented_motor)
    # Rotating about the shaft axis must preserve the shaft centreline. Re-read extents
    # for all component selections after the motor's cross-section changes orientation.
    shaft_b = info[shaft_i]
    disc_b = info[disc_i]
    support_ids.sort(key=lambda i: info[i]["cz"])
    left_b, right_b = info[support_ids[0]], info[support_ids[1]]

    if left_b["cz"] >= right_b["cz"]:
        raise RuntimeError("Holding points cannot be ordered along the shaft axis.")
    inner_left, inner_right = left_b["zmax"], right_b["zmin"]
    span_centres = right_b["cz"] - left_b["cz"]
    inner_span = inner_right - inner_left
    if inner_span <= disc_b["zlen"] * 2 + 2:
        raise RuntimeError(f"Insufficient inner support span ({inner_span:.3f}) for two discs.")

    # Align the copy to the shaft centreline, and put disc centres symmetrically at thirds
    # of the distance between holder centres. This equalizes centre-to-centre spacing.
    dx = shaft_b["cx"] - disc_b["cx"]
    dy = shaft_b["cy"] - disc_b["cy"]
    if abs(dx) > 25 or abs(dy) > 25:
        raise RuntimeError(f"Original disc is too far from shaft centreline (dx={dx:.2f}, dy={dy:.2f}); refusing automatic repositioning.")
    aligned = solids[disc_i].translate((dx, dy, 0))
    aligned_b = bounds(aligned)
    target_centres = [left_b["cz"] + span_centres / 3, left_b["cz"] + 2 * span_centres / 3]
    discs = [aligned.translate((0, 0, zc - aligned_b["cz"])) for zc in target_centres]

    # Require discs to fit strictly inside the two support inner faces.
    for disc in discs:
        db = bounds(disc)
        if db["zmin"] < inner_left + 1.0 or db["zmax"] > inner_right - 1.0:
            raise RuntimeError(f"Symmetric disc at Z={db['cz']:.2f} does not clear both holders.")

    # The input shaft is represented by a 15 x 15 x 500 solid in the imported
    # STEP. The brochure specifies a round TGP stainless shaft. Reconstruct the
    # default nominal Ø15 mm cylindrical shaft along the imported global Z axis,
    # retaining its measured centre and endpoints. This is explicit geometry
    # reconstruction, not a silent claim that the source part's feature history is known.
    shaft_diameter = DEFAULT_SHAFT_DIAMETER
    round_shaft = cq.Solid.makeCylinder(
        shaft_diameter / 2.0,
        shaft_b["zlen"],
        cq.Vector(shaft_b["cx"], shaft_b["cy"], shaft_b["zmin"]),
        cq.Vector(0, 0, 1),
    )
    if round_shaft.isNull() or not round_shaft.isValid():
        raise RuntimeError("Could not reconstruct the default round shaft geometry.")

    # Drop only the identified floating coupling and replace the source shaft with
    # the nominal round shaft. Keep all remaining original solids.
    keep = [
        round_shaft if i == shaft_i else s
        for i, s in enumerate(solids)
        if i not in (disc_i, remove_i)
    ]
    obstacle_pairs = [
        (i, round_shaft if i == shaft_i else s)
        for i, s in enumerate(solids)
        if i not in (disc_i, remove_i)
    ]

    # Confirm that the reconstructed shaft fits within the bearing and disc bores
    # and has no unexpected intersections with other stationary parts.
    for obstacle_i, obstacle in obstacle_pairs:
        if obstacle_i == shaft_i:
            continue
        overlap = intersection_volume(round_shaft, obstacle)
        if overlap > GEOMETRY_TOLERANCE:
            raise RuntimeError(
                f"Nominal round shaft Ø{shaft_diameter:g} intersects source solid "
                f"{obstacle_i + 1} by {overlap:.3f} cubic units. This suggests a shaft/bore "
                "fit mismatch or uncertain units; no assembly was exported."
            )

    # Validate each disc against shaft, holders, motor and fixtures. The annular
    # disc bore must actually clear the reconstructed shaft.
    for disc_num, disc in enumerate(discs, start=1):
        for obstacle_i, obstacle in obstacle_pairs:
            overlap = intersection_volume(disc, obstacle)
            if overlap > GEOMETRY_TOLERANCE:
                obstacle_name = "shaft" if obstacle_i == shaft_i else f"source solid {obstacle_i + 1}"
                raise RuntimeError(
                    f"Proposed disc {disc_num} intersects {obstacle_name} by {overlap:.3f} cubic units. "
                    "This may indicate a bore/axis mismatch or incorrect disc location; no assembly was exported."
                )
    overlap_discs = intersection_volume(discs[0], discs[1])
    if overlap_discs > GEOMETRY_TOLERANCE:
        raise RuntimeError(f"The two discs overlap by {overlap_discs:.3f} cubic units.")

    # Physical base with an explicitly ASSUMED mounting-hole pattern and counterbore seats.
    # The brochure specifies a pre-drilled base and inserts but does not publish a hole drawing;
    # all hole coordinates below are editable prototype assumptions, not manufacturer dimensions.
    machine = cq.Compound.makeCompound(keep + discs)
    machine_b = bounds(machine)
    # Put the base top at the lowest intended mounting face: motor rails or bearing-holder
    # feet. This replaces the previous overall-bounding-box minimum, which can be the
    # motor housing itself and leave its actual feet floating.
    support_mount_y = min(info[i]["ymin"] for i in support_ids)

    # Place the base below the lowest point of the motor body, preventing
    # the motor housing from intersecting the base plate.
    motor_body_bottom_y = info[motor_i]["ymin"]
    base_top_y = min(motor_body_bottom_y, support_mount_y) - 0.5
    base_center = (machine_b["cx"], base_top_y - BASE_Y / 2, machine_b["cz"])
    base = cq.Workplane("XY").box(BASE_X, BASE_Y, BASE_Z).val().translate(base_center)

    primary_holes = [(sx * (BASE_X / 2 - 50), sz * (BASE_Z / 2 - 60))
                     for sx in (-1, 1) for sz in (-1, 1)]
    alternate_holes = []
    for sx in (-1, 1):
        for zoff in (-360, 0, 360):
            alternate_holes.append((sx * (BASE_X / 2 - 50), zoff))
    for sz in (-1, 1):
        for xoff in (-120, 120):
            alternate_holes.append((xoff, sz * (BASE_Z / 2 - 60)))
    # Deduplicate exact pattern overlaps.
    all_holes = list(dict.fromkeys(primary_holes + alternate_holes))
    for xoff, zoff in all_holes:
        x = machine_b["cx"] + xoff
        z = machine_b["cz"] + zoff
        through = cq.Solid.makeCylinder(4.5, BASE_Y + 0.4,
            cq.Vector(x, base_top_y + 0.2, z), cq.Vector(0, -1, 0))
        counterbore = cq.Solid.makeCylinder(7.5, 4.0,
            cq.Vector(x, base_top_y + 0.1, z), cq.Vector(0, -1, 0))
        base = base.cut(through).cut(counterbore)

    # Reject a base that penetrates any retained machine component.
    for component_index, component in enumerate(keep + discs, start=1):
        overlap = intersection_volume(base, component)
        if overlap > GEOMETRY_TOLERANCE:
            raise RuntimeError(
                f"Base intersects retained component {component_index} "
                f"by {overlap:.3f} cubic units. No assembly exported."
            )

    # Support pedestals connect the raised holder solids to the physical base.
    # Their footprint is an editable prototype assumption; exact attachment
    # geometry should follow a manufacturer mounting drawing when available.
    support_pedestals = []
    for support_index in support_ids:
        holder = info[support_index]
        gap = holder["ymin"] - base_top_y
        if gap > 0.25:
            pedestal_height = gap + 0.25  # small overlap into holder for visual continuity
            pedestal = cq.Workplane("XY").box(
                min(60.0, holder["xlen"] * 0.9),
                pedestal_height,
                max(20.0, holder["zlen"] * 1.5),
            ).val().translate((
                holder["cx"],
                base_top_y + pedestal_height / 2,
                holder["cz"],
            ))
            support_pedestals.append(pedestal)

    # Motor feet should directly touch the base. If the bearing-holder feet define a lower
    # mounting plane, create two pads under the motor's detected mounting rails to close
    # the gap. The pads are derived from the actual rail face extents and are not guessed
    # from the motor housing bounding box.
    motor_mount_pedestals = []
    motor_mount_gap = max(0.0, motor_mount_y - base_top_y)
    if motor_mount_gap > 0.25:
        for rail in motor_rails:
            # Keep the support footprint inside the detected contact-face bounds.
            # The 1-unit edge inset is a geometric prototype allowance, not a
            # manufacturer-specified clearance.
            edge_inset = 1.0
            pad_x = min(65.0, rail["xspan"] - 2.0 * edge_inset)
            pad_z = min(180.0, rail["zspan"] - 2.0 * edge_inset)

            if pad_x <= 0 or pad_z <= 0:
                raise RuntimeError(
                    f"Invalid motor support footprint: "
                    f"xspan={rail['xspan']:.3f}, "
                    f"zspan={rail['zspan']:.3f}. No assembly exported."
                )

            # Finish exactly at the selected rail plane instead of deliberately
            # penetrating the motor by 0.4 units.
            # Extend the temporary envelope above the selected rail plane;
            # the subsequent Boolean cut trims it to the motor surface.
            profile_trim_allowance = 1.0  # prototype model units
            pad_height = motor_mount_y + profile_trim_allowance - base_top_y
            if pad_height <= 0:
                raise RuntimeError(
                    "Motor mounting plane is not above the base top. "
                    "No assembly exported."
                )

            pad = cq.Workplane("XY").box(
                pad_x, pad_height, pad_z
            ).val().translate((
                rail["cx"],
                base_top_y + pad_height / 2.0,
                (rail["zmin"] + rail["zmax"]) / 2.0,
            ))

            # Fit the support to the exported motor surface by removing
            # intersecting motor volume. This is a prototype geometric fit,
            # not confirmation of the manufacturer's mounting-foot design.
            trimmed = pad.cut(oriented_motor)
            pieces = [
                piece for piece in trimmed.Solids()
                if piece.Volume() > GEOMETRY_TOLERANCE
            ]

            if not pieces:
                raise RuntimeError(
                    f"Motor support at X={rail['cx']:.3f} was removed "
                    "entirely by profile fitting. No assembly exported."
                )

            for piece in pieces:
                overlap = intersection_volume(piece, oriented_motor)
                if overlap > GEOMETRY_TOLERANCE:
                    raise RuntimeError(
                        f"Profile-fitted motor support still intersects "
                        f"the motor by {overlap:.6f}. No assembly exported."
                    )
                motor_mount_pedestals.append(piece)

    # Four anti-vibration feet. Their size and locations are configurable prototype assumptions;
    # confirm isolation mount type, load capacity and hole locations against the hardware.
    feet = []
    base_bottom_y = base_top_y - BASE_Y
    for sx in (-1, 1):
        for sz in (-1, 1):
            x = machine_b["cx"] + sx * (BASE_X / 2 - 65)
            z = machine_b["cz"] + sz * (BASE_Z / 2 - 75)
            feet.append(cq.Solid.makeCylinder(25.0, 30.0,
                cq.Vector(x, base_bottom_y - 30.0, z), cq.Vector(0, 1, 0)))

    # Do not invent circular sensor pads from bounding-box centres. The supplied
    # STEP/datasheet does not provide their mounting coordinates, and earlier
    # placeholder pads appeared as floating discs on top of the motor/supports.
    # Real sensor pads can be added later from a dimensioned mounting drawing.
    sensor_pads = []
    sensor_targets: list[int] = []

    corrected = cq.Compound.makeCompound(
        keep + discs + [base] + support_pedestals + motor_mount_pedestals + feet
    )

    # A separate, transparent-view overlay representing an acrylic safety enclosure.
    # It is deliberately kept out of the base assembly so the machine remains inspectable.
    cover_width = BASE_X - 24.0
    cover_length = BASE_Z - 24.0
    cover_thickness = 6.0
    cover_height = max(250.0, machine_b["ymax"] - base_top_y + 45.0)
    cx, cz = machine_b["cx"], machine_b["cz"]
    cover_y = base_top_y + cover_height / 2
    cover_panels = [
        cq.Workplane("XY").box(cover_thickness, cover_height, cover_length).val().translate((cx-cover_width/2+cover_thickness/2, cover_y, cz)),
        cq.Workplane("XY").box(cover_thickness, cover_height, cover_length).val().translate((cx+cover_width/2-cover_thickness/2, cover_y, cz)),
        cq.Workplane("XY").box(cover_width, cover_height, cover_thickness).val().translate((cx, cover_y, cz-cover_length/2+cover_thickness/2)),
        cq.Workplane("XY").box(cover_width, cover_height, cover_thickness).val().translate((cx, cover_y, cz+cover_length/2-cover_thickness/2)),
        cq.Workplane("XY").box(cover_width, cover_thickness, cover_length).val().translate((cx, base_top_y+cover_height-cover_thickness/2, cz)),
    ]
    safety_cover = cq.Compound.makeCompound(cover_panels)

    STEP_DIR.mkdir(parents=True, exist_ok=True)
    MESH_DIR.mkdir(parents=True, exist_ok=True)
    step_path = STEP_DIR / f"{NEW_NAME}.STEP"
    stl_path = MESH_DIR / f"{NEW_NAME}.stl"
    cover_step_path = STEP_DIR / "Safety_Cover_Concept.STEP"
    cover_stl_path = MESH_DIR / "Safety_Cover.stl"
    report_path = STEP_DIR / "symmetric_disc_layout_report.json"

    if not corrected.isValid():
        raise RuntimeError("Resulting compound failed CAD validity checks; no output exported.")
    corrected.exportStep(str(step_path), unit="MM")
    cq.exporters.export(corrected, str(stl_path), exportType="STL")
    safety_cover.exportStep(str(cover_step_path), unit="MM")
    cq.exporters.export(safety_cover, str(cover_stl_path), exportType="STL")

    # Re-import the deliverables and verify the rotor count/base envelope.
    reloaded = cq.importers.importStep(str(step_path)).val()
    out_solids = list(reloaded.Solids())
    out_info = [bounds(s) for s in out_solids]
    rotor_like = [b for b in out_info if 55 <= b["xlen"] <= 85 and 55 <= b["ylen"] <= 85 and 8 <= b["zlen"] <= 25]
    base_like = [b for b in out_info if abs(b["xlen"] - BASE_X) < 0.1 and abs(b["ylen"] - BASE_Y) < 0.1 and abs(b["zlen"] - BASE_Z) < 0.1]
    if len(rotor_like) != 2:
        raise RuntimeError(f"Export validation expected 2 rotor discs but re-imported {len(rotor_like)}. Files were written for inspection, app not patched.")
    if len(base_like) != 1:
        raise RuntimeError(f"Export validation expected one 500x25x1200 base; re-imported {len(base_like)}. Files were written for inspection, app not patched.")

    centre_spacing = target_centres[1] - target_centres[0]
    left_clearance = target_centres[0] - left_b["cz"]
    right_clearance = right_b["cz"] - target_centres[1]
    report: dict[str, Any] = {
        "source_assembly": str(SOURCE),
        "source_step_units": source_units_status,
        "output_name": NEW_NAME,
        "source_solids": len(solids),
        "output_solids_verified": len(out_solids),
        "shaft_axis": "global Z; vertical assumed global Y",
        "shaft_center_xy": [shaft_b["cx"], shaft_b["cy"]],
        "shaft_reconstruction": {
            "shape": "round cylinder",
            "nominal_diameter_model_units": shaft_diameter,
            "length_model_units": shaft_b["zlen"],
            "reason": "brochure lists 15 mm and 20 mm round TGP stainless shaft options; source STEP shaft is bounded 15 x 15 x 500",
            "status": "round 15 unit default reconstructed; verify declared STEP units and fit before manufacturing",
        },
        "holders_center_z": [left_b["cz"], right_b["cz"]],
        "holder_center_span": span_centres,
        "disc_center_z": target_centres,
        "disc_center_spacing": centre_spacing,
        "holder_center_to_disc_center_spacing": [left_clearance, right_clearance],
        "symmetry_error": abs(left_clearance - right_clearance),
        "disc_axis_alignment_delta_xy": [dx, dy],
        "removed_floating_coupling": {
            "source_solid_index_1based": remove_i + 1,
            "bounding_box_xyz": [info[remove_i]["xlen"], info[remove_i]["ylen"], info[remove_i]["zlen"]],
            "center_xyz": [info[remove_i]["cx"], info[remove_i]["cy"], info[remove_i]["cz"]],
        },
        "motor_mounting": {
            "motor_solid_index_1based": motor_i + 1,
            "rotation_about_shaft_axis_deg": motor_rotation_deg,
            "shaft_axis_xy": [shaft_b["cx"], shaft_b["cy"]],
            "motor_mount_plane_y": motor_mount_y,
            "base_top_y": base_top_y,
            "motor_mount_gap_before_pedestals": motor_mount_gap,
            "motor_mount_pedestal_count": len(motor_mount_pedestals),
            "motor_contact_rails": motor_rails,
            "orientation_diagnostic": motor_mount_report,
            "validation_status": "two motor contact rails detected; base/feet contact closed geometrically; confirm visually",
        },
        "base_dimensions_xyz_model_units": [BASE_X, BASE_Y, BASE_Z],
        "base_top_y": base_top_y,
        "base_mounting_hole_pattern_assumptions": {
            "hole_count": len(all_holes), "through_hole_diameter": 9.0,
            "counterbore_diameter": 15.0, "counterbore_depth": 4.0,
            "relative_offsets_x_z": [list(v) for v in all_holes],
            "status": "prototype assumption only; manufacturer mounting drawing not supplied",
        },
        "support_pedestals": {
            "count": len(support_pedestals),
            "purpose": "bridge vertical gap between holder bottoms and physical base top",
            "status": "prototype geometry derived from bbox gap; exact fastener footprint is not specified in brochure",
        },
        "anti_vibration_feet": {"count": len(feet), "diameter": 50.0, "height": 30.0, "status": "prototype placeholder; verify loads and hardware"},
        "sensor_mount_pads": {"count": 0, "status": "omitted because exact sensor mounting locations are not specified; prevents floating placeholder discs"},
        "safety_cover_overlay": {"file_step": str(cover_step_path), "file_stl": str(cover_stl_path), "outer_xyz_model_units": [cover_width, cover_height, cover_length], "status": "visual concept only; access door, fasteners, interlocks and emergency stop are not functional"},
        "files": {"step": str(step_path), "stl": str(stl_path), "cover_step": str(cover_step_path), "cover_stl": str(cover_stl_path)},
        "validation": {
            "cad_shape_valid": True,
            "reimported_rotor_count": len(rotor_like),
            "reimported_base_count": len(base_like),
            "symmetry_error_less_than_0_001": abs(left_clearance - right_clearance) < 0.001,
        },
        "assumptions_and_cautions": [
            "The floating coupling was identified from its compact geometry and offset from the shaft axis; review its solid index and bounding box in this report.",
            "Disc centers are placed at one-third and two-thirds between the holding-point centers, giving equal center-to-center offsets from those points.",
            "Base dimensions come from the supplied TMFSS Macro brochure; source STEP units and model variant must be confirmed before manufacturing.",
            "Geometry is transformed by code from STEP solids; this is not a parametric feature-history edit.",
            "Base hole/counterbore positions, support pedestals, motor mount pads and feet are provisional assumptions because detailed mounting drawings were not provided.",
            "No synthetic sensor pads are added; exact mounting coordinates are not available in the source model or brochure.",
            "Motor is rotated only about the shaft centreline based on detecting two broad coplanar mounting-rail faces; verify the final result against the vendor drawing and local source model.",
            "The source shaft is replaced with an explicit nominal round Ø15 model-unit cylinder based on the brochure shaft option; this must be confirmed against source STEP unit metadata and real fits.",
            "The acrylic cover is a separate visual concept overlay; it is not a validated protective enclosure and has no functional interlock or emergency-stop circuit.",
        ],
    }
    report_path.write_text(json.dumps(report, indent=2))
    return report


def main() -> None:
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--assume-mm", action="store_true",
        help="Proceed only when the STEP unit marker is unrecognized and you have independently confirmed the source units are millimetres.",
    )
    args = parser.parse_args()
    if not (ROOT / "src").is_dir() or not (ROOT / "web").is_dir() or not CAD_DIR.is_dir():
        raise SystemExit("Run this from the project root containing l/, src/ and web/.")
    STEP_DIR.mkdir(parents=True, exist_ok=True)
    report = build(assume_mm=args.assume_mm)
    patch_application()
    print("\nTMFSS GEOMETRY COMPLETION SUCCESSFUL")
    print(f"Output assembly: {NEW_NAME}")
    print(f"Removed floating component: source solid #{report['removed_floating_coupling']['source_solid_index_1based']}")
    print(f"Disc centres Z: {report['disc_center_z']}")
    print(f"Disc centre spacing: {report['disc_center_spacing']:.3f}")
    print(f"Holder-to-disc-centre distances: {report['holder_center_to_disc_center_spacing']}")
    print(f"Symmetry error: {report['symmetry_error']:.9f}")
    print(f"Base XYZ: {report['base_dimensions_xyz_model_units']}")
    print(f"Motor rotation about shaft axis: {report['motor_mounting']['rotation_about_shaft_axis_deg']} deg")
    print(f"Motor mounting rails detected: {len(report['motor_mounting']['motor_contact_rails'])}")
    print(f"Motor mounting pedestals added: {report['motor_mounting']['motor_mount_pedestal_count']}")
    print(f"Base top Y: {report['motor_mounting']['base_top_y']:.3f}; motor rail Y: {report['motor_mounting']['motor_mount_plane_y']:.3f}")
    print(f"STEP: {report['files']['step']}")
    print(f"STL:  {report['files']['stl']}")
    print(f"Report: {STEP_DIR / 'symmetric_disc_layout_report.json'}")
    print("Original input STEP files were not overwritten.")
    print("Restart Uvicorn and hard-refresh the browser (Ctrl+Shift+R).")


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print(f"\nERROR: {exc}", file=sys.stderr)
        raise
