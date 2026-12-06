#!/usr/bin/env python3
"""Apply source-checked datasheet and reference-plot alignment updates.

Run from the project root:
    python scripts/apply_datasheet_plot_alignment.py

Creates timestamp-free .pre_datasheet_alignment.bak backups before editing.
"""
from __future__ import annotations

from pathlib import Path
import re
import sys

ROOT = Path.cwd()
SERVER = ROOT / "src" / "web_server.py"
ENGINE = ROOT / "src" / "signal_engine.py"
VIEWER = ROOT / "web" / "viewer.html"
FILES = [SERVER, ENGINE, VIEWER]

for path in FILES:
    if not path.is_file():
        raise SystemExit(f"Run this script from the project root; missing {path.relative_to(ROOT)}")

contents = {p: p.read_text() for p in FILES}
server = contents[SERVER]
engine = contents[ENGINE]
viewer = contents[VIEWER]

# Validate exact expected source markers first. No file is written until all
# transformations have succeeded, so a mismatch cannot leave a partial patch.
if '"maximum_rpm": 5000' not in server:
    raise SystemExit('Expected BROCHURE maximum_rpm=5000 marker not found; no files changed.')
if 'le=5000' not in server:
    raise SystemExit('Expected API RPM limit le=5000 marker not found; no files changed.')
if 'not 1000 <= int(rpm) <= 5000' not in engine:
    raise SystemExit('Expected signal engine 1000..5000 RPM validation not found; no files changed.')
if 'spectrum_mask = freq <= 2000' not in engine or 'selected_freq = freq[spectrum_mask][::3]' not in engine:
    raise SystemExit('Expected spectrum sampling block not found; no files changed.')
if 'drawChart($(\'fftChart\'),data.spectrum.frequency,data.spectrum.amplitude,\'Frequency (Hz)\',\'#ff653b\',2000);' not in viewer:
    raise SystemExit('Expected FFT chart call not found; no files changed.')
if 'max="5000"' not in viewer or 'Brochure maximum: 5000 RPM' not in viewer or '>5000 RPM</div>' not in viewer:
    raise SystemExit('Expected viewer RPM limit labels not found; no files changed.')

# Datasheet correction: the rendered Rev. 2024 brochure page 4 states 6000 RPM.
server = server.replace('"maximum_rpm": 5000', '"maximum_rpm": 6000', 1)
server = server.replace('le=5000)', 'le=6000)', 1)
engine = engine.replace('not 1000 <= int(rpm) <= 5000', 'not 1000 <= int(rpm) <= 6000', 1)
engine = engine.replace(
    'RPM must be an integer from 1000 to 5000, per the brochure\'s maximum speed.',
    'RPM must be an integer from 1000 to 6000, per the brochure\'s maximum speed.',
    1,
)

# Use all 1-Hz FFT bins up to 250 Hz for the 3 conditions in the supplied plot
# document. Other synthetic scenarios retain a 0-2000 Hz spectrum with decimation.
pattern = re.compile(
    r"    # Keep charts responsive:.*?    return SimulationResult\(",
    re.S,
)
replacement = '''    # Keep charts responsive while preserving the frequency detail needed by the
    # supplied reference plots. Those plots span approximately 0-195/250 Hz.
    waveform_step = max(1, len(t) // 1250)
    reference_plot_faults = {
        "healthy", "single_plane_unbalance", "different_plane_unbalance"
    }
    ref_supported = fault in reference_plot_faults and rpm in REFERENCE_RPMS
    reference_note = (
        "This condition and RPM appear in the supplied vibration-plot document, "
        "but this waveform is still synthetic because raw samples were not supplied."
        if ref_supported else
        "Synthetic demonstration only; no matching raw reference waveform was supplied."
    )
    spectrum_max_hz = 250.0 if fault in reference_plot_faults else 2000.0
    spectrum_mask = freq <= spectrum_max_hz
    if spectrum_max_hz <= 250.0:
        # Retain the full 1-Hz FFT grid for useful 1x/2x peaks at reference RPMs.
        selected_freq = freq[spectrum_mask]
        selected_amp = amp[spectrum_mask]
    else:
        selected_freq = freq[spectrum_mask][::3]
        selected_amp = amp[spectrum_mask][::3]

    return SimulationResult('''
engine, count = pattern.subn(replacement, engine, count=1)
if count != 1:
    raise SystemExit('Could not safely replace the engine spectrum block; no files changed.')
if '"spectrum_max_hz": spectrum_max_hz' not in engine:
    anchor = '            "duration_s": DURATION_SECONDS,\n'
    if anchor not in engine:
        raise SystemExit('Could not find simulation metadata insertion point; no files changed.')
    engine = engine.replace(anchor, anchor + '            "spectrum_max_hz": spectrum_max_hz,\n', 1)

# Update the speed controls and switch FFT display range based on signal metadata.
viewer = viewer.replace('max="5000"', 'max="6000"')
viewer = viewer.replace('Brochure maximum: 5000 RPM', 'Brochure maximum: 6000 RPM')
viewer = viewer.replace('>5000 RPM</div>', '>6000 RPM</div>')
viewer = viewer.replace('Math.min(5000,Math.max(1000,Number(value)||1500))', 'Math.min(6000,Math.max(1000,Number(value)||1500))')
viewer = viewer.replace(
    '<span class="pill">0–2000 Hz</span>',
    '<span class="pill" id="fftRangeLabel">0–2000 Hz</span>',
    1,
)
viewer = viewer.replace(
    "function drawSimulationCharts(data){\n  drawChart($('waveChart'),data.waveform.time,data.waveform.value,'Time (s)','#62c9dd');\n  drawChart($('fftChart'),data.spectrum.frequency,data.spectrum.amplitude,'Frequency (Hz)','#ff653b',2000);\n}",
    "function drawSimulationCharts(data){\n  drawChart($('waveChart'),data.waveform.time,data.waveform.value,'Time (s)','#62c9dd');\n  const spectrumMax = Number(data.metadata.spectrum_max_hz) || 2000;\n  const fftLabel = $('fftRangeLabel');\n  if(fftLabel) fftLabel.textContent = `0–${spectrumMax} Hz`;\n  drawChart($('fftChart'),data.spectrum.frequency,data.spectrum.amplitude,'Frequency (Hz)','#ff653b',spectrumMax);\n}",
    1,
)
if 'spectrumMax = Number(data.metadata.spectrum_max_hz)' not in viewer:
    raise SystemExit('Could not patch FFT chart range; no files changed.')

# Create backups and write files only after all checks and transformations passed.
for path in FILES:
    backup = path.with_name(path.name + '.pre_datasheet_alignment.bak')
    if not backup.exists():
        backup.write_text(path.read_text())

SERVER.write_text(server)
ENGINE.write_text(engine)
VIEWER.write_text(viewer)
print('Datasheet/plot alignment patch applied.')
print('  - Maximum RPM corrected to 6000 in API, signal validation, and UI.')
print('  - Reference-condition FFT uses 0-250 Hz and retains all 1-Hz bins.')
print('  - Other synthetic fault spectra continue to use 0-2000 Hz.')
print('  - Backups created next to each modified source file.')
print('NOTE: waveform amplitudes remain synthetic until raw plot data are available.')
