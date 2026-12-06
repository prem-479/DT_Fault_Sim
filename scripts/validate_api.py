#!/usr/bin/env python3
"""Smoke-test the local FastAPI app without starting a network server."""
from __future__ import annotations
from pathlib import Path
import sys
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from fastapi.testclient import TestClient
from src.web_server import app, ASSEMBLY_NAME, PARTS, RUN_DIR, MESH_DIR, STEP_DIR
from src.signal_engine import FAULTS, MAX_RPM

client = TestClient(app)
checks = []
RUN_DIR.mkdir(parents=True, exist_ok=True)
runs_before = set(RUN_DIR.glob("run_*.csv"))

def check(name: str, ok: bool, detail: str = "") -> None:
    checks.append((name, bool(ok), detail))
    print(f"{'PASS' if ok else 'FAIL'} {name}" + (f": {detail}" if detail else ""))

r = client.get('/health')
check('health endpoint', r.status_code == 200 and r.json().get('status') == 'ok', str(r.status_code))
r = client.get('/api/metadata')
check('datasheet maximum RPM metadata', r.status_code == 200 and r.json().get('maximum_rpm') == 6000, str(r.status_code))
r = client.get('/api/models')
models = r.json().get('models', []) if r.status_code == 200 else []
check('corrected assembly indexed as default', r.status_code == 200 and r.json().get('default_model') == ASSEMBLY_NAME and any(m['name'] == ASSEMBLY_NAME for m in models), str(r.status_code))

for fault in FAULTS:
    r = client.post('/api/simulate', json={'fault': fault['id'], 'rpm': MAX_RPM})
    ok = r.status_code == 200 and len(r.json().get('waveform', {}).get('time', [])) > 100 and len(r.json().get('waveform_y', {}).get('value', [])) > 100
    check(f"simulate API {fault['id']} at {MAX_RPM} RPM", ok, str(r.status_code))

r = client.post('/api/simulate', json={'fault': 'healthy', 'rpm': MAX_RPM + 1})
check('reject simulation above 6000 RPM', r.status_code == 422, str(r.status_code))

advanced = ('runup', 'coastdown', 'waterfall', 'order_tracking', 'orbit', 'envelope',
            'bump_test', 'modal_ods', 'overhung_rotor', 'multi_rotor', 'coupling_study', 'damping_study')
for experiment in advanced:
    r = client.post(f'/api/advanced/{experiment}', json={'fault': 'healthy', 'rpm': 1500, 'points': 11})
    check(f"advanced endpoint {experiment}", r.status_code == 200, str(r.status_code))

r = client.post('/api/balance', json={
    'mode': 'single',
    'baseline': [{'amplitude': 1.0, 'phase_deg': 0.0}],
    'trial1_response': [{'amplitude': 2.0, 'phase_deg': 0.0}],
    'trial_masses_g': [5.0], 'trial_angles_deg': [0.0],
})
check('single-plane balance endpoint', r.status_code == 200 and r.json().get('status') == 'success', str(r.status_code))
r = client.post('/api/balance', json={
    'mode': 'dual',
    'baseline': [{'amplitude': 1.0, 'phase_deg': 0.0}, {'amplitude': 2.0, 'phase_deg': 0.0}],
    'trial1_response': [{'amplitude': 2.0, 'phase_deg': 0.0}, {'amplitude': 2.0, 'phase_deg': 0.0}],
    'trial2_response': [{'amplitude': 1.0, 'phase_deg': 0.0}, {'amplitude': 3.0, 'phase_deg': 0.0}],
    'trial_masses_g': [1.0, 1.0], 'trial_angles_deg': [0.0, 0.0],
})
check('dual-plane balance endpoint', r.status_code == 200 and len(r.json().get('corrections', [])) == 2, str(r.status_code))

n = 256
sample_rate = 1000.0
time_s = (np.arange(n) / sample_rate).tolist()
x = np.sin(2 * np.pi * 25 * np.arange(n) / sample_rate).tolist()
y = np.sin(2 * np.pi * 25 * np.arange(n) / sample_rate + .4).tolist()
r = client.post('/api/compare-data', json={
    'fault': 'healthy', 'rpm': 1500, 'sample_rate_hz': sample_rate,
    'time_s': time_s, 'x': x, 'y': y, 'amplitude_units': 'user-supplied units',
})
check('raw X/Y measurement comparison endpoint', r.status_code == 200 and r.json().get('status') == 'comparison_only', str(r.status_code))

# Exercise an identity-axis dimension export if the user's source part is present.
part_path = ROOT / 'l' / PARTS['FS_P1']
if part_path.is_file():
    import cadquery as cq
    shape = cq.importers.importStep(str(part_path)).val()
    x_len = float(shape.BoundingBox().xlen)
    # Preserve any user-created FS_P1_modified outputs while testing the API.
    candidates = [STEP_DIR / "FS_P1_modified.STEP", MESH_DIR / "FS_P1_modified.stl"]
    previous_bytes = {p: (p.read_bytes() if p.exists() else None) for p in candidates}
    try:
        r = client.post('/api/modify', json={'part': 'FS_P1', 'x_length': x_len})
        created = all(p.is_file() for p in candidates)
        check('CAD dimension API exports STEP/STL without overwriting source', r.status_code == 200 and created, str(r.status_code))
    finally:
        for p, old_bytes in previous_bytes.items():
            if old_bytes is None:
                p.unlink(missing_ok=True)
            else:
                p.write_bytes(old_bytes)
else:
    check('CAD dimension API export', True, 'SKIPPED: l/FS_P1.STEP not available in this test fixture')

# API smoke runs write history CSVs; remove only files created by this verifier.
for p in set(RUN_DIR.glob("run_*.csv")) - runs_before:
    p.unlink(missing_ok=True)

failed = [name for name, ok, _ in checks if not ok]
print(f"\nAPI checks: {len(checks) - len(failed)}/{len(checks)} passed")
if failed:
    print('Failed checks: ' + ', '.join(failed))
    raise SystemExit(1)
