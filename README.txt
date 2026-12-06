TMFSS Datasheet / Plot Alignment Patch

This patch corrects two verified inconsistencies in the current app:
1. Datasheet maximum RPM: 5000 -> 6000, as stated on page 4 of the supplied brochure.
2. Reference-plot spectrum display: 0-250 Hz with the full 1-Hz FFT grid for healthy, single-plane unbalance, and different-plane unbalance; other synthetic fault modes continue to show 0-2000 Hz.

Apply from the root of /home/sushma/projects/DT_Fault_Sim:

  unzip -o ~/Downloads/tmfss_datasheet_plot_alignment_patch.zip -d .
  source .venv/bin/activate
  python scripts/apply_datasheet_plot_alignment.py

Then restart the app:

  uvicorn src.web_server:app --host 127.0.0.1 --port 8000

Hard-refresh http://127.0.0.1:8000 with Ctrl+Shift+R.

The patch script checks expected source markers before writing and creates .pre_datasheet_alignment.bak backups. It does not modify STEP files.

For the verification findings and remaining work, read DATASHEET_PLOT_AUDIT.md.

Validation performed on a copy of the build: Python compileall passed; 12 reference condition/RPM combinations passed; 6000 RPM was accepted and 6001 RPM rejected; FastAPI health/metadata/simulation smoke checks passed.

Important: this does NOT calibrate synthetic waveforms to the instrument plots. Raw vibration data is still needed for quantitative matching. Geometry unit metadata and mounting fits remain unverified.
