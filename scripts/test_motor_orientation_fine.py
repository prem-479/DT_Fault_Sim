"""Synthetic regression test for the geometry-inferred motor roll angle."""
import importlib.util
import sys
from pathlib import Path

import cadquery as cq

HERE = Path(__file__).resolve().parent
MODULE_PATH = HERE / "complete_geometry.py"
spec = importlib.util.spec_from_file_location("complete_geometry_test_module", MODULE_PATH)
if spec is None or spec.loader is None:
    raise RuntimeError(f"Could not load {MODULE_PATH}")
module = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = module
spec.loader.exec_module(module)

# Synthetic motor body with two longitudinal mounting rails. Intentionally roll
# it 15.64 degrees about the shaft axis to reproduce the measured normal angle
# reported in the actual assembly diagnostic.
body = cq.Solid.makeCylinder(65, 240, cq.Vector(0, 0, -270), cq.Vector(0, 0, 1))
rail1 = cq.Workplane("XY").box(30, 18, 140).val().translate((-52, -48, -150))
rail2 = cq.Workplane("XY").box(30, 18, 140).val().translate((52, -48, -150))
motor = body.fuse(rail1, rail2)
motor = motor.rotate((0, 0, -500), (0, 0, 500), 15.64)

shaft_bounds = {"cx": 0.0, "cy": 0.0, "zmin": 0.0, "zmax": 500.0}
rotated, angle, rails, mount_y, report = module.orient_motor_for_base(motor, shaft_bounds)
print(f"Selected roll: {angle:.3f} degrees")
print(f"Mount plane Y: {mount_y:.3f}")
print(f"Validated rails: {len(rails)}")

assert len(rails) == 2, "Expected two valid mounting rails"
assert abs(module._normalise_angle_deg(angle + 15.64)) < 1.0, (
    f"Expected a roll near -15.64 degrees, got {angle}"
)
print("Synthetic fine-angle motor-orientation test PASSED")
