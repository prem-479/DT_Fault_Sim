# Architecture and data flow

## Component boundaries

### Browser: `web/viewer.html`

The single-page frontend includes layout/CSS, Three.js mesh viewing, input controls, charts and an API client. It obtains the model list from `/api/models`, metadata from `/api/metadata`, sends simulation requests to `/api/simulate`, and uses the advanced/balance/compare/dimension routes. Three.js is currently imported from jsDelivr, so the 3D viewer needs network access to that CDN unless the project is updated to serve a local vendor copy.

### Service: `src/web_server.py`

FastAPI is the HTTP boundary between the browser and Python functionality. It provides the HTML, JSON API routes, validation/error responses, and static access to generated STL, CSV and STEP outputs. The service locates the project using `Path(__file__).resolve()`, rather than assuming it was launched from a particular terminal directory.

### Computation: `src/signal_engine.py`

The signal engine builds deterministic/synthetic X/Y records, calculates derived spectrum/metric data, implements sweep/orbit/envelope/modal examples and computes single- or dual-plane influence-coefficient balancing. Modelled vibration channels are demonstration data in arbitrary units until calibrated against raw machine exports.

### CAD/data tools: `scripts/`

Scripts are intended to run from the project root. The portable `scripts/project.py` runner sets that root explicitly when starting subprocesses, so project-relative paths used by geometry generation remain stable. `scripts/bootstrap_env.py` creates the machine-local virtual environment and installs direct requirements.

### Data separation

- `l/`: input STEP geometry. Treat as immutable.
- `outputs/modified_step/`: derived STEP files, CAD reports and diagnostics.
- `outputs/meshes/`: derived STL files consumed by the browser viewer.
- `outputs/runs/`: per-simulation CSV output.
- `outputs/reference_validation/`: synthetic test/reference CSV and plot suite.

## Typical request flows

### Render CAD

1. CAD generation imports the source assembly STEP with CadQuery/OpenCascade.
2. The geometry builder creates/repositions derived parts and checks selected invariants.
3. The assembly is exported to STEP and STL; reports describe what was produced.
4. The FastAPI model endpoint lists available STL meshes and dimensions.
5. Three.js loads the chosen STL and frames the bounding box in the viewport.

### Simulate vibration

1. The browser posts a condition ID and RPM to `/api/simulate`.
2. `web_server.py` validates the request and calls `signal_engine.simulate_signal`.
3. The signal engine returns X/Y time traces, spectra, order data, metrics, metadata and a DataFrame.
4. The service writes the run DataFrame to `outputs/runs/` and returns a downloadable CSV URL.

### Compare imported measurements

1. The client submits sample times, sampling rate, X and optional Y data, plus the units and intended condition.
2. The API verifies lengths, finiteness and increasing time values.
3. The service calculates metrics for measured input and the chosen synthetic example.
4. The API returns a side-by-side comparison; it does not fit/calibrate the model automatically.

### Rebuild a release

1. `project.py` ensures commands run with `.venv` Python.
2. The pipeline runs signal tests and audits source unit markers.
3. Reference plots/CSV are generated.
4. The current project's `complete_geometry.py` reads original STEP sources and writes derived CAD outputs.
5. Validation and API smoke checks run.
6. The pairwise geometry audit writes a review report; a human must classify any intersection as intended engagement or an error.
7. Uvicorn starts when the build-and-serve mode finishes its checks.

## Design principle

The web view, signal model and CAD engine are separated. Changing synthetic signal behavior should not alter source CAD. Changing CAD geometry should not silently imply that vibration amplitudes or fault signatures have been calibrated. Keep a known-good exported STEP and the corresponding geometry report for each major CAD change.
