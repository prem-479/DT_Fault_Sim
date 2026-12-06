# TMFSS Macro Digital Twin — Completion Build

This overlay upgrades the existing code-only prototype. It is built for Fedora/Linux and assumes the project root contains `l/`, `src/`, `web/`, and an existing `.venv`.

## What is implemented

### CAD / 3D
- STEP-derived assembly viewer with model extents, orbit camera controls and a floor grid tied to the active model's bounding box.
- Code-only geometry completion script (`scripts/complete_geometry.py`) that verifies source STEP units, rebuilds a nominal round Ø15 shaft, positions two discs symmetrically between detected holder centres, removes only a uniquely identified compact off-axis floating solid, and creates a physical base plate.
- Two support pedestals are inserted from the calculated holder/base gap when a gap is present, so support feet do not visually float above the base.
- Parameterized provisional base mounting-hole/counterbore pattern, four anti-vibration feet, three inferred sensor mounting pads, and a separate acrylic-cover concept overlay that can be toggled in the viewer.
- Round shaft variant builder for 15 mm or 20 mm options (`scripts/build_shaft_variant.py`). It checks the candidate shaft against other solids and refuses export on detected intersections.
- Dimension editor that exports a modified STEP/STL copy through CadQuery. It scales imported geometry along its bounding axes; it does not edit native feature history or preserve local hole diameters.

### Vibration / condition-monitoring prototype
- Maximum speed range is 1000–6000 RPM, based on the TMFSS Macro Rev. 2024 brochure, page 4.
- All 18 synthetic condition/fault scenario categories in the current prototype remain available.
- Independent synthetic X and Y channels, RMS and peak metrics, kurtosis, 1×/2× amplitudes, 1× X/Y phase estimate, FFT overlays and order spectrum.
- The three conditions present in the source plot document—Healthy, Single-plane Unbalance, Different-plane Unbalance—at 1000, 1500, 2000 and 2500 RPM, with 1 Hz FFT bins across 0–250 Hz for the 1-second synthetic records.
- Advanced analysis demos: run-up, coast-down, waterfall matrix, order tracking vs RPM, bearing-envelope spectrum, X-Y orbit, bump-test ring-down and modal/ODS illustrative responses.
- Single-plane and dual-plane influence-coefficient balancing calculations from user-entered trial-run phasors.
- CSV measurement comparison endpoint and UI input for future raw instrument measurements.
- Output/reference suite generator creates 12 CSV/PNG cases and a summary report under `outputs/reference_validation/`.
- `EXPERIMENT_COVERAGE.md` maps every brochure experiment bullet to a specific endpoint or fault model and labels the validation limitations.

## Important limits

The supplied `SM_LY-RAI.docx` has plot screenshots rather than raw signal arrays. Consequently, the two-channel waveforms are synthetic, and this build cannot truthfully claim numerical amplitude calibration or direct waveform overlay against measured data. The X/Y axis orientation and the 1× phase convention are assumptions until confirmed from the instrument export.

The brochure specifies a 6000 RPM maximum, 15 mm and 20 mm TGP stainless shafts, a 230 V AC single-phase 50 Hz supply, an approximately 1200 × 500 × 25 mm base, two rotor discs with peripheral weight holes, two bearing blocks, magnetic sensor mounting points, anti-vibration isolation, and an acrylic cover/emergency stop. It does not provide exact mounting-hole coordinates, disc spacing, the shaft-bearing bore tolerances, the cover/interlock design, the bearing geometry, gear tooth counts, blade counts, actual natural frequencies or raw vibration values.

The new base-hole pattern, support-pedestal footprints, foot dimensions, sensor-pad positions and acrylic-cover shape are explicitly provisional visualization assumptions—not manufacturer geometry. The current default assembly reconstructs the shaft as a round nominal Ø15 model-unit cylinder to reflect the brochure's round-shaft description; confirm units and bore clearance first. A transparent visual cover and UI controls are not functioning safety hardware. Validate STEP units and physical clearances before design release or manufacturing.

## Install / update in an existing project

1. Stop Uvicorn with `Ctrl+C`.
2. Before extracting the overlay, back up the application files:

```bash
cd /home/sushma/projects/DT_Fault_Sim
mkdir -p backups/pre_final_build
cp src/web_server.py src/signal_engine.py web/viewer.html scripts/complete_geometry.py backups/pre_final_build/
```

3. Extract the overlay ZIP at the project root. Do not delete `l/`, `data/`, or other existing `outputs/` data.
4. Run the one-command completion pipeline from the project root:

```bash
source .venv/bin/activate
bash scripts/complete_and_run.sh
```

That pipeline validates the signal models and API, audits declared STEP units, generates the 12-case plot suite, rebuilds/validates the corrected geometry from the local original assembly, then starts Uvicorn. It intentionally stops rather than exporting if the real STEP geometry fails shaft/bore or disc-clearance checks. It also requires the source STEP to declare millimetres; if its unit marker is unrecognized, inspect `outputs/STEP_UNIT_AUDIT.md`, verify the original units independently, then run `python scripts/complete_geometry.py --assume-mm` only if you have confirmed millimetres.

Manual steps are available below if you prefer to review each stage individually:

1. Stop Uvicorn with `Ctrl+C`.
2. Extract the overlay ZIP at the project root (do not delete `l/`, `data/` or other `outputs/`).
3. Run:

```bash
source .venv/bin/activate
python -m pip install -r requirements-final.txt
python scripts/validate_release.py
python scripts/audit_step_units.py
python scripts/generate_reference_suite.py
python scripts/complete_geometry.py
python scripts/validate_project.py
python scripts/validate_api.py
```

4. Optionally generate one round-shaft alternative after geometry completion:

```bash
python scripts/build_shaft_variant.py --diameter 15
python scripts/build_shaft_variant.py --diameter 20
```

The script refuses to export a shaft variant if its geometry intersects other solids. A failed 20 mm variant means the source bores or units need engineering review; do not bypass the check.

5. Start the application:

```bash
uvicorn src.web_server:app --host 127.0.0.1 --port 8000
```

Open http://127.0.0.1:8000 and hard-refresh with Ctrl+Shift+R.

## Verification

`python scripts/validate_release.py` checks the max RPM acceptance/rejection boundary, all 18 scenario ids, the 12 reference-condition combinations, 1 Hz reference FFT bins, order spectrum, sweep direction, waterfall matrix, envelope signal, orbit arrays, modal/bump outputs and single/dual-plane balance math.

`python scripts/generate_reference_suite.py` generates all 12 synthetic reference cases. `EXPERIMENT_COVERAGE.md` maps the brochure's experiment list to the prototype. Neither the test suite nor generated plots quantitatively validate against the raster plots; obtaining raw instrument CSV/TXT traces is still required for that.
