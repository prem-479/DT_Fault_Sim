# TIERA TMFSS Macro Digital Twin

**Local CAD viewer + vibration/fault-signature simulator + engineering utilities**  
**Project type:** Python / FastAPI / Three.js / CadQuery  
**Recommended environment:** Python 3.11 or 3.12, a supported CadQuery build, and a modern browser  
**Default local URL:** <http://127.0.0.1:8000>

> **Distribution note:** the *Portable Release Kit* is a documentation and launch-workflow overlay for the existing `DT_Fault_Sim` project. It does not contain the original machine STEP files, and it is not a self-contained copy of the full application. Merge these files into the complete project, preserving `l/`, your existing `src/`, `web/`, outputs, and especially your current `scripts/complete_geometry.py` CAD fixes. Do not replace the current CAD script with an older script from an earlier archive.

## 1. What this project does

This project combines three related tools:

1. **Interactive machine view.** The browser loads a generated STL representation of the machine and displays it in an orbit/zoom/pan 3D viewer. CAD generation and editing happen on the Python side; the browser consumes triangle meshes for visualization.
2. **Vibration signal demonstration.** A Python signal engine generates X/Y synthetic vibration channels over an RPM range of 1000–6000 RPM. It computes example time traces, FFT spectra, order spectra and metrics, and saves each simulation run as CSV.
3. **Engineering workflow.** Scripts audit STEP unit declarations, rebuild a derived CAD assembly, generate reference plot cases, validate simulation/API behavior, and report geometric contacts/intersections.

The intent is a reproducible engineering prototype and digital-twin interface. It is not a verified manufacturing drawing package, a real-time DAQ driver, a certified fault classifier, or a safety controller.

## 1.1 Apply the portable kit to the existing project

The ZIP is an overlay. Extract its contents into the root of your **existing** project so that `README.md`, `docs/`, and the new `scripts/` helpers land beside `l/`, `src/`, and `web/`. For example, on Linux:

```bash
cd /home/sushma/projects/DT_Fault_Sim
unzip -o /path/to/DT_Fault_Sim_Portable_Kit.zip -d .
```

On Windows PowerShell, with the project root as the current directory:

```powershell
Expand-Archive -Path C:\path\to\DT_Fault_Sim_Portable_Kit.zip -DestinationPath . -Force
```

The kit intentionally does **not** include `scripts/complete_geometry.py`, `src/`, `web/`, `l/`, or generated geometry. That prevents an older archived geometry implementation from overwriting the latest motor-mount patches. It replaces the README/portable launcher and adds the setup, orchestration, and pairwise-audit scripts. Still make a backup before merging any update into a working repository.

## 2. Start it on another computer

The project must be copied as a **complete folder**. Include the source CAD files; the launch kit alone does not contain them.

Expected source paths include:

```text
l/
├── Fault_Simluator_Assembly.STEP
├── FS_P1.STEP
├── FS_P2.STEP
├── FS_P3.STEP
├── Motor.STEP
└── Part4_FS.STEP
```

Keep the historical source filename `Fault_Simluator_Assembly.STEP` exactly as shown—the spelling is used by the scripts. Do not rename it without updating the configuration and all file references.

### Linux (Fedora/Ubuntu) and macOS

Install Python 3.11 or 3.12. Open a terminal at the project root (the folder containing `l/`, `src/`, `web/`, `scripts/` and `requirements-final.txt`), then run:

```bash
python3 scripts/bootstrap_env.py
python3 scripts/project.py --mode build-and-serve
```

The project runner resolves its root from its own file path, so it does not depend on the terminal starting directory. The first invocation creates `.venv` and installs dependencies if the environment is missing or incomplete; it then runs release and unit checks, generates the reference suite, rebuilds the derived CAD outputs, runs validations and starts the web server. Stop the server with `Ctrl+C`.

The shell shortcuts are equivalent:

```bash
./scripts/setup.sh
./scripts/run.sh --mode build-and-serve
```

If the source STEP is already audited and the generated STL is current, start only the web app:

```bash
python3 scripts/project.py --mode serve
```

### Windows 10/11 (PowerShell)

Install Python from <https://www.python.org/downloads/> and make `python` or the Python Launcher (`py -3`) available in a terminal. Open PowerShell in the project root:

```powershell
py -3 scripts/bootstrap_env.py
py -3 scripts/project.py --mode build-and-serve
```

Or use the wrappers:

```powershell
.\scripts\setup.ps1
.\scripts\run.ps1 -Mode build-and-serve
```

For a previously built assembly, run only the server:

```powershell
py -3 scripts/project.py --mode serve
```

From Command Prompt, use:

```bat
scripts\run.bat --mode build-and-serve
```

If the PowerShell execution policy prevents running a `.ps1` file, the direct `py -3 scripts/project.py ...` command avoids needing to change the machine-wide policy.

### One-command launch

After merging this kit, the standard launch flow is:

```bash
python scripts/project.py
```

The default mode is `build-and-serve`. It automatically prepares `.venv` if it is missing or does not contain the required imports, then re-runs inside that environment. On first use, installation may take several minutes because CadQuery and scientific Python packages are included.

### Python/CAD compatibility

- Python 3.11/3.12 is the recommended portability baseline for CadQuery across operating systems.
- This project has also been used in a Fedora environment with Python 3.13; package-wheel availability can vary by OS, architecture and Python release.
- If CadQuery installation fails on a new computer, use a clean Python 3.11/3.12 environment, then rerun `python scripts/bootstrap_env.py`.
- A `.venv` folder is tied to the computer/OS/Python install that created it. **Do not copy `.venv` between machines.** Copy the source project and recreate the environment on the destination computer. If setup detects that a copied environment cannot start, it preserves that folder under `.venv.incompatible-*` and creates a fresh `.venv`.
- CadQuery and its OpenCascade dependency are required for CAD generation, CAD dimension export, and geometric audits. The web app also imports CadQuery, so installing only FastAPI is not enough.

## 3. Runner modes

Use the orchestrator instead of manually executing steps out of order.

| Command | Purpose |
|---|---|
| `python scripts/project.py --mode doctor` | Inspect expected source files, key modules, and the virtual environment. Uses the Python interpreter from which it was called. |
| `python scripts/project.py --mode release-test` | Run synthetic signal/analysis acceptance tests, without rebuilding the CAD. |
| `python scripts/project.py --mode api-test` | Smoke-test FastAPI endpoints against the current generated outputs. |
| `python scripts/project.py --mode geometry` | Audit STEP units and rebuild CAD outputs. Does not launch the server. |
| `python scripts/project.py --mode build` | Run the full build and validation sequence, but do not launch Uvicorn. |
| `python scripts/project.py --mode build-and-serve` | Full build, validation, then start the web server. This is the default. |
| `python scripts/project.py --mode validate` | Validate the current generated project and run the API smoke tests without rebuilding geometry. |
| `python scripts/project.py --mode serve` | Serve existing generated outputs without rebuilding. Requires the assembly STL to exist. |

Port and host can be changed with flags:

```bash
python scripts/project.py --mode serve --host 127.0.0.1 --port 8010
```

The default bind address is `127.0.0.1`, so the service is reachable from the same computer only. To expose it to a trusted LAN, use `--host 0.0.0.0` and an appropriate port, then configure the host firewall. Do not expose this development server directly to the public internet.

## 4. Build pipeline: order and purpose

The default `build-and-serve` mode performs these stages in order. The runner stops on a failed command instead of continuing and presenting a partial build as a successful release.

1. **Release tests** — checks the configured 6000 RPM bound, all 18 condition IDs, the 12 reference cases, FFT bin spacing, sweep direction, waterfall/order outputs, envelope and orbit structures, and balance calculation examples.
2. **STEP unit audit** — inspects declared unit markers in source STEP text and writes `outputs/STEP_UNIT_AUDIT.md`. It reports unit metadata; it does not infer trustworthy units from bounding-box size alone.
3. **Reference-suite generation** — writes 12 synthetic CSV/PNG reference cases and a summary under `outputs/reference_validation/`.
4. **CAD rebuild** — uses the current local `scripts/complete_geometry.py` and the original assembly in `l/` to create derived STEP/STL outputs. This is the stage to review most carefully; keep the current patched geometry script.
5. **Output validation** — checks that expected CAD, mesh, unit-audit and reference-suite outputs exist and that selected geometry report invariants are met.
6. **API smoke tests** — calls the FastAPI app in-process to check health, metadata, all conditions at 6000 RPM, rejected out-of-range RPM, advanced analysis endpoints, balance calculations, measurement comparison, and dimension-export behavior when the source part is present.
7. **Pairwise geometry audit** — reimports the generated assembly and creates `outputs/modified_step/geometry_pairwise_audit.json` with candidate contact and overlap pairs. It reports possible intersections for review; it cannot automatically decide which overlaps are mechanically intended.
8. **Web server** — starts Uvicorn only after the preceding stages finish successfully.

The runner calls scripts using the selected virtual-environment Python and sets the project root as the working directory. This matters because older CAD routines use project-relative paths.

### Unknown STEP units

If `complete_geometry.py` stops because it cannot verify millimetres, do **not** immediately bypass the error. Inspect `outputs/STEP_UNIT_AUDIT.md` and check the exporting CAD document or the source part dimensions. Only if you independently confirm that the source coordinates are in millimetres should you run:

```bash
python scripts/project.py --mode build --assume-mm
```

The `--assume-mm` flag only makes the assumption explicit; it does not prove the units are correct. After the build succeeds, start the server separately with `python scripts/project.py --mode serve`.

## 5. Application architecture

```text
Browser (web/viewer.html)
   │  HTTP / JSON
   ▼
FastAPI + Uvicorn (src/web_server.py)
   ├── /api/metadata       Machine metadata and available conditions
   ├── /api/models         Generated STL catalogue and extents
   ├── /api/simulate       Synthetic X/Y vibration, FFT, order spectrum, metrics, CSV
   ├── /api/advanced/...  Sweeps, orbit, envelope, bump/modal and rotor demos
   ├── /api/balance        Single-plane / dual-plane influence-coefficient maths
   ├── /api/compare-data   Compare uploaded X/Y time-series metrics with a synthetic case
   ├── /api/modify         Export a scaled copy of one source STEP part
   ├── /meshes/*           STL files for the viewer
   ├── /runs/*             Generated simulation CSV files
   └── /step-files/*       Generated STEP files
       │
       ▼
src/signal_engine.py — synthetic signals and analysis math
scripts/*.py             — CAD generation, audits, test and report utilities
l/*.STEP                 — original CAD inputs (preserve these)
outputs/                  — derived files and diagnostics
```

The HTML viewer uses Three.js ES modules referenced from jsDelivr in `web/viewer.html`. Therefore, the current viewer requires internet access to load those frontend modules even though the Python backend runs locally. On a fully offline computer, vendor the matching Three.js files locally and update the import map/static route before claiming offline support. The browser must be able to reach the selected `http://host:port` address.

## 6. Directory and file guide

The full project should look broadly like this; some generated reports and optional scripts may appear only after a build.

```text
DT_Fault_Sim/
├── l/                                     # Original input CAD; never overwrite
│   ├── Fault_Simluator_Assembly.STEP
│   ├── FS_P1.STEP / FS_P2.STEP / FS_P3.STEP
│   ├── Motor.STEP
│   └── Part4_FS.STEP
├── src/
│   ├── web_server.py                      # FastAPI routes, static files, validation
│   ├── signal_engine.py                   # Synthetic X/Y signals and analysis functions
│   └── __init__.py
├── web/
│   └── viewer.html                        # Responsive Three.js UI and API client
├── scripts/
│   ├── bootstrap_env.py                   # Create/update .venv and install dependencies
│   ├── project.py                         # Cross-platform pipeline and run modes
│   ├── setup.sh / setup.ps1               # Environment wrappers
│   ├── run.sh / run.ps1 / run.bat         # Cross-platform launcher wrappers
│   ├── complete_and_run.sh                # One-command POSIX launcher
│   ├── complete_geometry.py               # Build derived machine geometry from source STEP
│   ├── build_shaft_variant.py             # Optional nominal 15/20 mm shaft variants, if present
│   ├── audit_step_units.py                 # Inspect declared STEP unit markers
│   ├── audit_assembly_contacts.py          # Bounding-box/contact review, if present
│   ├── diagnose_motor_intersections.py     # Motor/component intersection report, if present
│   ├── audit_geometry_pairs.py             # General pairwise intersection/contact report
│   ├── generate_reference_suite.py         # 12 reference-condition CSV/PNG cases
│   ├── validate_release.py                 # Signal and numerical smoke checks
│   ├── validate_api.py                     # API smoke tests
│   └── validate_project.py                 # Required output/report checks
├── outputs/
│   ├── modified_step/                     # Derived STEP, cover concept, JSON reports
│   ├── meshes/                             # Derived STL meshes loaded by the viewer
│   ├── runs/                               # Per-run simulation CSVs
│   └── reference_validation/               # Reference synthetic plots/CSV and summary
├── docs/
│   ├── ARCHITECTURE.md                     # System components and request flow
│   ├── FILE_GUIDE.md                       # Component/function responsibility map
│   └── OPERATIONS.md                       # Setup, validation, issues and recovery
├── requirements-final.txt                 # Direct Python runtime dependencies
├── requirements.txt                       # Conventional dependency-file alias
├── README.md                              # Main project and run guide
└── .venv/                                 # Machine-specific, generated locally; do not copy
```

### Important source and output distinction

- `l/` is the authoritative **read-only input** directory for the geometry scripts.
- `outputs/modified_step/` and `outputs/meshes/` contain derived outputs and can be recreated by a successful build. Back up any deliverable you need before rebuilding.
- `outputs/runs/` contains simulation-generated CSV logs. These are data outputs, not raw measurements from the real rig.
- `outputs/reference_validation/` contains generated synthetic reference cases; it is not a copy of calibrated machine measurements.
- `.venv/` is disposable per-machine tooling, not source code.

## 7. How to use the web UI

1. Open `http://127.0.0.1:8000` after the terminal reports Uvicorn is running.
2. Wait for the health indicator and model catalogue to finish loading.
3. Inspect the assembly in the 3D viewport. Drag to orbit, use the scroll wheel to zoom, and right-drag to pan. Use the model selector to view individual exported meshes when available.
4. Select a condition and RPM, then run a simulation to generate X/Y traces, spectra, metrics and a downloadable CSV.
5. Use the advanced analysis controls for speed sweeps, waterfall/order tracking, orbit, envelope, bump-test and illustrative modal/rotor studies.
6. Use single- or dual-plane balancing with the required baseline/trial response amplitudes and phases. Inputs must correspond to a consistent measurement setup.
7. Use measurement comparison only with valid sample times, a known sample rate, channel arrays of equal length, and documented units.
8. Use the dimension editor carefully. It scales an imported B-rep along selected global bounding axes; it does **not** edit the native SolidWorks feature tree and may change functional interfaces. Treat the exported part as a geometry experiment until all fits are inspected.

## 8. API reference

| Method and route | Purpose |
|---|---|
| `GET /` | Serves `web/viewer.html`. |
| `GET /health` | Returns service health/version. |
| `GET /api/metadata` | Returns machine metadata, supported RPM limits, condition catalogue and signal caveats. |
| `GET /api/models` | Lists generated STL meshes and their measured extents. |
| `POST /api/simulate` | Body: `{"fault":"healthy","rpm":1500}`. Returns X/Y waveforms, FFT/order spectra, metrics and CSV URL. |
| `POST /api/advanced/{experiment}` | `runup`, `coastdown`, `waterfall`, `order_tracking`, `orbit`, `envelope`, `bump_test`, `modal_ods`, `overhung_rotor`, `multi_rotor`, `coupling_study`, `damping_study`. Body includes `fault`, `rpm`, and optional `points`. |
| `POST /api/balance` | Single/dual-plane influence-coefficient calculation from baseline/trial phasors, trial masses and angles. |
| `POST /api/compare-data` | Accepts actual user-supplied time/X/optional Y arrays and reports side-by-side metrics against a synthetic case. It does not auto-calibrate the simulation. |
| `POST /api/modify` | Exports an axis-scaled copy of a source part as STEP and STL; it does not resize CAD feature history. |
| `/meshes/{name}.stl` | Static STL files. |
| `/runs/{file}.csv` | Generated simulation CSV downloads. |
| `/step-files/{file}.STEP` | Derived STEP files. |

FastAPI's generated schema is available at <http://127.0.0.1:8000/docs> and <http://127.0.0.1:8000/openapi.json> while the server is running.

## 9. Simulation assumptions and data provenance

The reference document `SM_LY-RAI.docx` contains plot screenshots, not raw numeric sample arrays. Consequently, current vibration signals are **synthetic**. They demonstrate the expected analysis workflow and broad order/frequency behavior; they do not claim exact trace reproduction, calibrated amplitude, measured phase, or validated fault diagnosis.

Current reference cases are:

- Healthy.
- Single-plane unbalance.
- Different-plane/dual-plane unbalance.
- RPM values 1000, 1500, 2000 and 2500.
- 10 kHz sample rate and a 1-second signal record, giving nominal 1 Hz FFT-bin spacing.
- Reference FFT displayed from 0 to 250 Hz.

There are 18 selectable condition/fault scenarios. The conditions include misalignment, bent/cracked shaft proxies, looseness, bearing-fault/wear proxies, rubbing, belt/gear/blade-pass proxies, motor electrical fault, pump cavitation, reciprocating mechanism and shaft resonance demonstration. Several signatures use assumed parameters because the actual bearings, gearbox, blades, pump or rotor dynamic model are not fully specified.

For quantitative comparison against a real rig, collect raw X/Y CSV/TXT with timestamps or sample rate, physical units, sensor locations and directions, RPM reference/tachometer data, phase convention, sensor calibration and preprocessing details. Without those, model metrics are illustrative only.

## 10. CAD dimensions and limits

The supplied brochure indicates a maximum operating speed of 6000 RPM, nominal shaft alternatives of 15 mm and 20 mm, and an approximate 1200 × 500 × 25 mm base. These are not substitutes for a complete manufacturer drawing. The source STEP variant, unit metadata, bore sizes, shaft fits, rotor spacing and mounting surfaces must be independently checked.

The current geometry workflow creates derived geometry, not a native SolidWorks parametric feature history. Some details are prototype assumptions because a dimensioned mounting drawing was not supplied: the base hole/counterbore pattern, support pad footprints, feet sizes, motor support profile, exact sensor locations and acrylic cover. Check `outputs/modified_step/symmetric_disc_layout_report.json` and the diagnostic reports to see the assumptions used by the latest local build.

**Current known CAD review item:** the latest available local diagnostic reported zero motor/pedestal intersection for the two support solids and zero distance at the base interfaces. It also reported an overlap of approximately 74.676 cubic model units between the motor and an adjacent component (previously solid 5 in that STEP import). This could be an intended coupling engagement or an unintended housing collision; it remains an engineering review item until that component is identified in the CAD viewer/source model. Solid indices are import-order-dependent and are not stable part IDs.

The acrylic cover is a visual concept only. There is no functional interlock or physical emergency-stop circuit in this software. Never use this model alone as a basis for machining, assembly release, or operating the actual rig at speed.

## 11. Validation and quality-control commands

Full reproducible pipeline:

```bash
python scripts/project.py --mode build
```

Signal calculations only:

```bash
python scripts/project.py --mode release-test
```

API smoke tests after a valid build:

```bash
python scripts/project.py --mode api-test
```

Generic pairwise CAD report after a valid export:

```bash
python scripts/project.py --mode geometry
python scripts/audit_geometry_pairs.py
```

The pairwise audit reports minimum distance and intersection volume for candidate solid pairs into `outputs/modified_step/geometry_pairwise_audit.json`. It deliberately does not decide intent automatically; use the CAD drawings and component interfaces to classify the listed contacts/overlaps. Use `--fail-on-overlap` only when the expected assembly has been classified so intended engagements do not trigger false failures.

A successful Python test or STEP export is not by itself proof of mechanical validity. Review the geometry report, pairwise report and critical interfaces after every major CAD change.

## 12. Troubleshooting

### `No STEP files in .../l` or required assembly missing

- Open a terminal at the actual project root.
- Confirm `l/Fault_Simluator_Assembly.STEP` exists with that exact spelling/case.
- Copy all required source CAD files with the project; the release kit does not contain them.
- Do not substitute a SolidWorks `.SLDASM`/`.SLDPRT` file for a `.STEP` input unless you first export a verified STEP copy and update the intended paths.

### `Could not verify millimetre units`

Read `outputs/STEP_UNIT_AUDIT.md`. Confirm the original CAD document export units. Use `--assume-mm` only after independently verifying millimetres.

### CadQuery/OpenCascade fails to install

- Use a clean Python 3.11/3.12 installation.
- Remove only the destination machine's `.venv` after confirming it contains no user data, then rerun setup. Do not remove `l/` or `outputs/` as a generic fix.
- Review the full pip error; a compiler or wheel mismatch is not fixed by repeatedly rerunning the same command under the same interpreter.

### Port 8000 is already in use

```bash
python scripts/project.py --mode serve --port 8010
```

Then open `http://127.0.0.1:8010`.

### Page loads but the 3D viewport is blank

- Check the backend health endpoint and browser developer console.
- Confirm `outputs/meshes/Fault_Simluator_Assembly_SymmetricDualDisc_Base.stl` exists and `/api/models` lists the assembly.
- The viewer imports Three.js from jsDelivr; allow that HTTPS host or vendor the exact compatible modules locally for offline use.
- Hard-refresh after rebuilding: `Ctrl+Shift+R` (Windows/Linux) or `Cmd+Shift+R` (macOS).

### CAD export fails an intersection or fit check

- Preserve the complete traceback and `outputs/modified_step/*diagnostic*.json` files.
- Do not weaken a collision check merely to force export.
- Inspect actual mating faces and axes, then decide whether overlap is an intended shaft/coupling engagement or a modeling error.
- Preserve the previous accepted export before trying a new geometry patch.

### API says a source part is missing

The part-modification endpoint requires the individual STEP names in the `l/` directory listed above. Running the full-assembly viewer does not automatically create those individual source files.

## 13. Safe rebuild and backup practice

Before changing the motor orientation, shaft reconstruction, disc layout or mount geometry, preserve at least:

- `scripts/complete_geometry.py`.
- The current derived assembly STEP/STL.
- `outputs/modified_step/symmetric_disc_layout_report.json`.
- Any motor/assembly diagnostic JSON reports.

Use Git or a timestamped backup directory. The original source STEP files should remain immutable. Rebuilds regenerate derived outputs; retain a known-good version when you need to compare geometry changes.

## 14. What “ready” means for this project

The software launch path is ready when the virtual environment can be recreated, the tests pass, the input files are found, the CAD build succeeds, the API checks pass, and the viewer loads the newly generated model.

The mechanical design is ready for manufacturing only after the true unit system, fit dimensions, mounting-hole pattern, coupling engagement, support contact areas, materials/tolerances, and safety provisions are verified against authoritative drawings and engineering analysis. Current simulation signals also remain uncalibrated until raw measured data are supplied.

Keep these two release decisions separate: **software reproducibility is not the same as mechanical certification.**
# DT_Fault_Sim
# DT_Fault_Sim
