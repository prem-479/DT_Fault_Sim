# Release verification summary

## Checks performed on the packaged source

- Python syntax compilation passed for `src/*.py` and `scripts/*.py`.
- Browser ES module syntax check passed with Node.js after extracting the module script from `web/viewer.html`.
- `scripts/validate_release.py` passed: 18 condition scenarios, maximum RPM boundary (6000 accepted / 6001 rejected), 12 reference combinations, 1 Hz FFT bins, sweep directions, waterfall dimensions, order tracking, envelope, bump/modal, orbit, single-plane balance and dual-plane balance.
- `scripts/validate_api.py` passed 38 API smoke checks on a test fixture: health and metadata, corrected assembly indexing, every condition endpoint at 6000 RPM, above-limit rejection, all 12 advanced endpoints, both balancing modes, raw X/Y data comparison and a code-based STEP dimension export.
- `scripts/audit_step_units.py` was tested against a STEP fixture with explicit millimetre SI metadata.
- `scripts/complete_geometry.py` completed against a test fixture with comparable bounding envelopes and a central disc bore: it exported a round nominal Ø15 shaft, two symmetrical discs, a base with 14 provisional mounting/counterbore locations, two support pedestals, four feet, three sensor pads, and a separate safety-cover concept. The report verified symmetry error 0, two rotor-like solids and one base.
- `scripts/validate_project.py` passed its generated output checks.
- The optional 15 mm round-shaft export passed on the same test fixture.

## What this does not verify

The real user STEP assembly lives on the user's Fedora computer and was not available inside this packaging sandbox. Therefore, geometry completion and API checks were run on a test fixture constructed to exercise the imported assembly's observed structure, not on the user's exact CAD bytes. The user should run `scripts/complete_and_run.sh` locally; it re-reads their real STEP assembly, performs geometry checks and stops on detected conflicts rather than exporting an invalid fit.

The DOCX plot references are raster screenshots without raw sample arrays. The generated plots confirm speed/condition coverage, FFT resolution and shaft-order placement only. They do not establish waveform-amplitude calibration, phase calibration, or quantitative similarity to the machine. Raw instrument X/Y data with sample rate, units, sensor positions/orientations and phase reference is required for that.

The datasheet provides the approximate base envelope, shaft options and broad experiment scope, but not the detailed mounting drawing, bearing dimensions, disc spacing, rotor balance masses, blade count, gear tooth count, cover/interlock details, or calibrated modal parameters. Hole pattern, support pedestals, feet, sensor pad locations and acrylic enclosure are provisional design placeholders. The enclosure is not a safety-certified enclosure and the app does not implement a physical emergency-stop circuit.
