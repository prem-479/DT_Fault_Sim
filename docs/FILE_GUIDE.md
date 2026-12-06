# Project file/function guide

This guide describes the expected full repository. The portable kit is a companion overlay and does not include the original STEP sources.

| Path | Responsibility | Why it exists / operational notes |
|---|---|---|
| `l/Fault_Simluator_Assembly.STEP` | Original machine assembly | Input to the geometry-completion script. Filename spelling is referenced by code. Keep read-only. |
| `l/FS_P1.STEP`, `FS_P2.STEP`, `FS_P3.STEP` | Individual source parts | Used for inspection or the dimension-export route where applicable. |
| `l/Motor.STEP` | Motor source part | Standalone motor geometry may be used for reference; assembly input remains authoritative for current assembly transforms. |
| `l/Part4_FS.STEP` | Additional source component | Retain it with the project; its role should be verified from CAD rather than inferred from filename alone. |
| `src/web_server.py` | FastAPI app | Declares routes, request schemas, static output directories, unit metadata, and browser entry point. |
| `src/signal_engine.py` | Vibration analysis model | Contains condition catalogue, X/Y synthetic waveform generation, FFT/order calculations, advanced demo signals, and balance calculations. |
| `src/__init__.py` | Python package marker | Makes `src` importable as the application package. |
| `web/viewer.html` | Frontend UI | 3D viewport, model inspector, controls, plots, fetch requests and result rendering. Currently loads Three.js from CDN. |
| `requirements-final.txt` | Dependency list | Source-of-truth list for the application/CAD runtime. `requirements.txt` is supplied as a conventional alias in the kit. Keep them aligned if dependencies change. |
| `scripts/bootstrap_env.py` | Setup | Creates `.venv`, upgrades pip tooling and installs project requirements. Run again after changing Python version or dependencies. |
| `scripts/project.py` | Main runner | Cross-platform entry point. Coordinates release tests, geometry build, validations and the web server. |
| `scripts/complete_geometry.py` | Geometry build | Reads the original assembly, derives the output assembly and meshes, writes the symmetry/assumptions report, and may patch the app to default to the generated assembly. Preserve the current patched version. |
| `scripts/audit_step_units.py` | Unit audit | Inspects STEP unit markers and writes `outputs/STEP_UNIT_AUDIT.md`. Unit markers do not independently prove the part dimensions are correct. |
| `scripts/generate_reference_suite.py` | Reference suite | Generates the 12 synthetic condition/speed datasets and plots. |
| `scripts/validate_release.py` | Signal regression tests | Exercises expected limits and output shapes for the synthetic signal/analysis paths. |
| `scripts/validate_project.py` | Build output checks | Confirms required source/output/report paths and selected geometry invariants. |
| `scripts/validate_api.py` | API smoke tests | Exercises routes through FastAPI's in-process TestClient. |
| `scripts/audit_geometry_pairs.py` | Pairwise geometry audit | Creates a JSON report of close/intersecting component pairs after STEP reimport; it does not know which overlaps are intended. |
| `scripts/audit_assembly_contacts.py` | Detailed contact audit, if present | Reports solid bounds and separation relative to the base; bounding boxes do not prove face contact. |
| `scripts/diagnose_motor_intersections.py` | Motor-focused diagnostic, if present | Prints motor-to-component distance and intersection volumes for the current reimported STEP. Solid indices are import-order-dependent. |
| `scripts/build_shaft_variant.py` | Optional shaft variant, if present | Attempts nominal diameter variants and rejects detected geometric interference. A successful export still requires fit review. |
| `outputs/modified_step/Fault_Simluator_Assembly_SymmetricDualDisc_Base.STEP` | Derived CAD assembly | Main engineering-format output. Recreate from source rather than editing the original. |
| `outputs/meshes/Fault_Simluator_Assembly_SymmetricDualDisc_Base.stl` | Viewer mesh | Triangulated geometry served to Three.js. Rebuild after accepting CAD changes. |
| `outputs/modified_step/Safety_Cover_Concept.STEP` | Cover concept geometry | Presentation overlay only; no validated interlock, access door or emergency-stop hardware. |
| `outputs/modified_step/symmetric_disc_layout_report.json` | Build report | Records centers, symmetry, base, motor mounting details, assumptions and output paths for the latest build. |
| `outputs/modified_step/motor_mount_diagnostic.json` | Motor orientation diagnostics, when emitted | Candidate angles/rails and failure context when the geometry builder cannot accept a mounting orientation. |
| `outputs/modified_step/assembly_contact_audit.json` | Contact report, if generated | Stores the detailed output of the project-specific audit. |
| `outputs/modified_step/geometry_pairwise_audit.json` | General pair report | Lists candidate contact/intersection pairs, bounding boxes, distances and overlap volumes. Review every positive volume. |
| `outputs/runs/*.csv` | Simulation logs | CSVs created by individual runs; they are synthetic unless explicitly generated from imported measurement data. |
| `outputs/reference_validation/` | Regression/reference suite | 12 synthetic case plots, CSVs, aggregate metrics and suite summary. |
| `DATASHEET_PLOT_AUDIT.md` | Plot assumptions | Documents which brochure features and plot dimensions informed simulation defaults. |
| `EXPERIMENT_COVERAGE.md` | Coverage matrix | Maps brochure experiments to UI/API demonstrations and records limitations. |
| `RELEASE_VERIFICATION.md` | Earlier packaged tests | Records tests performed on the packaged overlay and explicitly notes which checks used a fixture rather than the user's live source STEP. Do not reinterpret it as proof that every local source assembly passed. |
| `README.md` | Main operator guide | Install, run, maintain and troubleshoot the project. |

## Which files should be edited?

- UI layout/control behavior: `web/viewer.html`.
- Backend API/request validation: `src/web_server.py`.
- Signal model/analysis: `src/signal_engine.py`.
- CAD geometry: the **current** `scripts/complete_geometry.py` in the working project.
- Setup and launch workflow: `scripts/bootstrap_env.py`, `scripts/project.py` and platform wrappers.
- Dependencies: `requirements-final.txt` (and keep `requirements.txt` in sync).

Do not edit generated files under `outputs/` as if they were source definitions. Change the build script/parameters, regenerate, then compare the outputs and reports.
