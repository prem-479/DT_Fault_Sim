# Operations, validation and recovery

## Normal daily workflow

1. Open a terminal in the project root.
2. Start the existing generated assembly without rebuilding:
   `python scripts/project.py --mode serve`
3. Open `http://127.0.0.1:8000`.
4. Stop with `Ctrl+C`.

Use the full `build-and-serve` pipeline only when the source geometry, CAD build script, signal logic, dependencies or expected validation outputs have changed. A full geometry build regenerates outputs, so back up a known-good export before trying a new CAD patch.

## First setup / dependency update

```bash
python scripts/bootstrap_env.py
```

It creates `.venv` if necessary, updates pip build tooling, installs `requirements-final.txt`, and imports the expected modules to confirm installation. Run it again after an OS/Python version change or a deliberate dependency change.

Do not copy `.venv` to a different OS/architecture. Do not remove `l/` or source data as a generic troubleshooting step.

## Build with millimetre assumption

The unit audit should be reviewed before accepting the dimensional scale. The only supported explicit override is:

```bash
python scripts/project.py --mode geometry --assume-mm
```

Use this only after confirming the source STEP's coordinate units from the CAD exporter/source document. Otherwise allow the geometry builder to stop.

## Reports to review after geometry changes

- `outputs/STEP_UNIT_AUDIT.md`
- `outputs/modified_step/symmetric_disc_layout_report.json`
- `outputs/modified_step/motor_mount_diagnostic.json`, if written
- `outputs/modified_step/assembly_contact_audit.json`, if generated
- `outputs/modified_step/geometry_pairwise_audit.json`

Read the detailed JSON values; do not rely only on the final console message. Specifically review motor-to-support and motor-to-adjacent-part intersections, base contact, shaft alignment, rotor placement and symmetry. An overlap may represent intended insertion or an error—only the interface design or source drawing can classify it.

## Network and browser behavior

Default server binding is local only (`127.0.0.1`). The frontend requests Three.js modules from `cdn.jsdelivr.net`, which means the browser needs internet access for the 3D view. The backend may still respond locally, but the viewport can remain blank when the CDN is unreachable. Fully offline operation requires storing the matching Three.js build/addons under the project and updating the HTML import map and FastAPI static route.

For LAN access, use a trusted local network, an explicit host and port, and appropriate firewall rules. A development Uvicorn process should not be placed directly on a public internet-facing interface.

## Common failures

### Missing STEP source

Confirm `l/Fault_Simluator_Assembly.STEP` exists exactly, and copy all individual source part files needed by the API. The kit deliberately excludes the original machine CAD.

### Unit marker not recognized

Read the unit report and verify the original export settings. Do not infer millimetres from the model's appearance. Only after verification should `--assume-mm` be used.

### Motor mounting candidate rejected

Keep the failure JSON and traceback. This may mean no tested rail pair satisfies the geometric constraints. Do not loosen thresholds simply to get an export. Inspect true motor mounting surfaces and shaft alignment in the source CAD.

### Positive-volume intersection

Use `audit_geometry_pairs.py` to identify the two solids. Check bounding boxes, minimum distance, intersection volume and source geometry. For a coupling, shaft, bore or hub, some insertion is expected; for a motor housing and a rectangular mount pedestal, positive volume is usually a warning. The script intentionally reports rather than guessing.

### `Port 8000 already in use`

Run `python scripts/project.py --mode serve --port 8010` and navigate to `http://127.0.0.1:8010`.

### Viewer does not show the latest mesh

Rebuild if necessary, confirm the new STL timestamp and `/api/models`, then hard-refresh (`Ctrl+Shift+R`, or `Cmd+Shift+R` on macOS). Inspect browser Console and Network panels for a missing STL or external module.

### API dimension change modifies functional fits

The dimension editor transforms the imported B-rep by axis scale. It does not preserve all native feature intent or independently constrain every bore/keyway. Use it for prototypes only; inspect every resulting interface before use.

## Suggested backup procedure

Before a geometry patch, copy `scripts/complete_geometry.py`, the currently accepted output STEP/STL, and `symmetric_disc_layout_report.json` into a timestamped backup or commit them to version control. Keep source STEP files immutable. After a patch, regenerate, compare geometry, run API/release tests and review the pairwise intersection report before accepting the new output.

## Limits of validation

- The regression test suite verifies software behavior and numeric invariants, not physical machine calibration.
- Input reference plots are raster screenshots; raw measurement arrays are not supplied.
- The base hole pattern, support footprints, feet, sensor placements and clear cover design are not fully dimensioned by the brochure.
- The cover overlay is not a certified guard and the software does not implement a physical emergency-stop circuit.
- A mechanically plausible CAD model still needs proper materials, fits/tolerances, structural/dynamic analysis, and review against manufacturer drawings before manufacture or operation.
