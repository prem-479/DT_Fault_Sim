# TMFSS Macro — brochure experiment coverage matrix

Source basis: TIERA TMFSS Macro Rev. 2024 brochure, “List of Experiments” page. Status terms are deliberately conservative: **prototype** means the endpoint computes an illustrative synthetic/data-analysis result; it does not imply that the actual TIERA bench has been instrumented or validated.

| Brochure experiment | Application implementation | Status / limitation |
|---|---|---|
| Static/dynamic unbalance; waveform, FFT, order spectrum, phase | `healthy`, `single_plane_unbalance`, `different_plane_unbalance`; X/Y waveform, FFT, order spectrum, phase metric | Synthetic signal prototype; no calibrated sensor samples |
| Multi-rotor and overhung-rotor unbalance | `/api/advanced/multi_rotor`, `/api/advanced/overhung_rotor` | Simplified configuration demonstrations; not a rotor finite-element model |
| Single-plane and dual-plane balancing | `/api/balance` | Influence-coefficient calculation with user-provided baseline/trial phasors and masses |
| Order spectrum, order tracking, orbit plots | `/api/advanced/order_tracking`, `/api/advanced/orbit`; order spectrum in `/api/simulate` | Synthetic; order and phase reference assumptions require instrument confirmation |
| Misalignment via FFT/order/phase | `misalignment` condition | Synthetic signature model |
| Run-up and coast-down with waterfall | `/api/advanced/runup`, `/api/advanced/coastdown`, `/api/advanced/waterfall` | Generated speed sweeps, not real controller data |
| Modal testing and ODS, cross-channel | `/api/advanced/modal_ods`; X/Y channels | Illustrative modes/responses only; no measured mode shapes or calibrated cross-channel sensors |
| Bump testing | `/api/advanced/bump_test` | Synthetic ring-down; actual natural frequencies/damping are unknown |
| Bearing condition monitoring with demodulation/envelope | `/api/advanced/envelope`; `bearing_fault`, `bearing_wear` | Envelope-analysis prototype; BPFO/BPFI/BSF need bearing geometry and measured data |
| Blade-pass frequency and blade/hub effects | `blade_pass`, `blade_hub_eccentricity` | Synthetic; six blades is an assumption, not a brochure dimension |
| Foundation looseness | `foundation_looseness` | Synthetic impact/subharmonic proxy |
| Bent shaft | `bent_shaft` | Synthetic harmonic proxy |
| Shaft crack | `cracked_shaft` | Synthetic response proxy; no crack stiffness model |
| Damping provision in bearing housing | `/api/advanced/damping_study` | Illustrative damping comparison; physical damping must be measured |
| Rubbing effects | `rubbing` | Synthetic nonlinear waveform proxy |
| Reciprocating mechanism | `reciprocating_mechanism` | Synthetic repeated-impact proxy |
| Belt-drive faults | `belt_misalignment` | Synthetic modulation proxy; pulley diameters, belt speed and tension are unknown |
| Gearbox faults | `gearbox_fault` | Synthetic mesh tone; the 20-tooth value is an illustrative assumption |
| Induction-motor faults | `motor_electrical_fault` | Synthetic 50 Hz / sideband proxy; not an electrical machine fault classifier |

The brochure also mentions coupling studies, electrical and pump-related optional experiments in its add-on pages. A coupling-study endpoint and pump-cavitation demonstration are included, but these are still synthetic models with assumed parameters.

## Reference-plot coverage

`outputs/reference_validation/` contains 12 generated reference cases: Healthy, Single-plane unbalance and Different-plane unbalance at 1000, 1500, 2000 and 2500 RPM. Every plot includes X/Y time traces and X/Y FFTs from 0–250 Hz. A 1 s signal sampled at 10 kHz has 1 Hz FFT-bin spacing.

The supplied `SM_LY-RAI.docx` contains raster plot screenshots, not raw samples. This therefore verifies condition/speed coverage and expected 1× frequency location only; it does **not** prove amplitude calibration or an exact match to the original plot traces. For that, export raw X/Y time-series CSV/TXT from the instrument with sample rate, sensor units, axis direction, sensor position, and phase reference.

## CAD and safety limits

The datasheet says the base is approximately 1200 × 500 × 25 mm, with pre-drilled mounting points, two rotor discs, support/bearing blocks, sensors, anti-vibration mounts, an acrylic cover, and an emergency stop. It does not supply full mounting drawings, exact rotor-disc spacing, bore tolerances, or cover/interlock drawings. The script therefore marks the hole pattern, support pedestals, feet, sensor pads, and cover as provisional geometry assumptions. The emergency stop and safety cover overlay are not functional safety hardware.
