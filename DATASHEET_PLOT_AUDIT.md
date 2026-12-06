# Datasheet and supplied-plot alignment audit

## Source-supported facts

The TIERA TMFSS Macro Rev. 2024 brochure, specification page 4, states: maximum speed 6000 RPM; 1 HP three-phase AC motor, adjustable/position-adjustable; it also describes a 1 HP single-phase VFD drive/controller; 230 V AC single-phase 50 Hz input; 20 mm and 15 mm TGP stainless-steel shaft options; approximate 1200 × 500 × 25 mm anodized aluminium base with predrilled holes, Helicoil inserts/alternate holes; two anodized aluminium rotor discs with evenly spaced peripheral holes; two bearing blocks; magnetic sensor mounting pads and optional slotted plates; anti-vibration mounts; acrylic cover and emergency-stop button.

The user's `SM_LY-RAI.docx` plot document presents three identifiable conditions at four speeds (1000, 1500, 2000, 2500 RPM): healthy, single-plane unbalance, and different-plane unbalance. Each case includes time-domain and frequency plots, and legends refer to 1X / 1Y. The visible frequency axes span roughly 0–195/250 Hz. The document includes a few unlabeled numerical strings near the different-plane case; this build does not infer their meaning.

## What the completion overlay covers

- Enforces the 1000–6000 RPM API and UI range.
- Provides X and Y synthetic channels, X/Y RMS and phase at the nearest FFT bin to 1×, 1×/2× amplitudes, frequency-domain overlay and order spectrum.
- For those 12 reference condition/speed combinations, the generated 1-second record has 10 kHz sampling and 1 Hz FFT-bin spacing, with an X/Y spectrum plotted over 0–250 Hz.
- Generates a repeatable synthetic 12-case suite with CSV, PNG and summary table.
- Adds a user-facing CSV compare workflow for raw data if supplied later.
- Builds a round nominal Ø15 shaft and inserts support pedestals where a measurable holder/base gap exists, in the corrected-assembly output; both are geometry assumptions pending actual mounting drawings.
- Provides prototype implementations for run-up/coast-down, waterfall, order tracking, orbit, bearing envelope, bump-test and modal/ODS, plus single/dual-plane influence-coefficient calculation.
- Extends CAD geometry with provisional hole/counterbore pattern, foot placeholders, sensor pads and a separate safety-cover concept; adds optional round 15/20 mm shaft reconstruction with interference stop checks.

## Still cannot be claimed as verified

- Numerical waveform amplitude match or exact spectral peak-height match to the photographed plots.
- Actual X/Y axis orientation, sensor locations, phase convention and instrument calibration.
- Manufacturer disc spacing or balancing-hole/insert positions.
- Exact shaft fit/tolerance at the bearing blocks and rotor bores.
- Manufacturer mounting-hole locations, foot load/size, sensor-pad placement or cover fastening/hinge/interlock.
- The actual bearing defect frequencies (requires bearing geometry), gear mesh (tooth counts), blade pass (blade count) and real natural frequencies/damping (modal test).
- Functional emergency-stop, cover-interlock, motor drive or real-time sensor acquisition.

Obtain raw time-series export with time base, sample rate, sensor units, sensor directions/positions and channel phase reference for quantitative validation. Treat synthetic signals and provisional geometry as an educational engineering prototype only.
