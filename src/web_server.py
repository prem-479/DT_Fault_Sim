from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
from typing import Literal

import numpy as np
import pandas as pd
import cadquery as cq
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from src.signal_engine import (
    FAULTS, MAX_RPM, MIN_RPM, REFERENCE_RPMS,
    balance_calculation, envelope_analysis, modal_bump,
    orbit_data, run_sweep, simulate_signal, rotor_configuration, coupling_study, damping_study,
)

ROOT = Path(__file__).resolve().parents[1]
CAD_DIR = ROOT / "l"
WEB_DIR = ROOT / "web"
OUTPUT_DIR = ROOT / "outputs"
MESH_DIR = OUTPUT_DIR / "meshes"
STEP_DIR = OUTPUT_DIR / "modified_step"
RUN_DIR = OUTPUT_DIR / "runs"
for directory in (MESH_DIR, STEP_DIR, RUN_DIR):
    directory.mkdir(parents=True, exist_ok=True)

PARTS = {
    "FS_P1": "FS_P1.STEP",
    "FS_P2": "FS_P2.STEP",
    "FS_P3": "FS_P3.STEP",
    "Motor": "Motor.STEP",
    "Part4_FS": "Part4_FS.STEP",
}
ASSEMBLY_NAME = "Fault_Simluator_Assembly_SymmetricDualDisc_Base"
BROCHURE = {
    "product": "TIERA TMFSS Macro Series",
    "maximum_rpm": MAX_RPM,
    "motor": "1 HP, 3-phase AC motor; brochure also describes a 1 HP single-phase VFD drive/controller",
    "power_input": "230 V AC, single-phase, 50 Hz",
    "shaft_options": ["20 mm TGP stainless-steel shaft", "15 mm TGP stainless-steel shaft"],
    "base_approx_mm": [1200, 500, 25],
    "rotors": "Two anodized aluminium rotor discs with evenly spaced peripheral holes for unbalance weights",
    "support": "Two bearing blocks; bearing adapters; magnetic sensor pads and optional slotted sensor plates",
    "safety": "Acrylic safety cover and emergency-stop button described in the brochure; UI does not implement physical safety hardware",
    "source_note": "TMFSS Macro Rev. 2024 brochure. Imported STEP model variant and STEP unit metadata must be verified before manufacturing use.",
}

app = FastAPI(title="TMFSS Macro Digital Twin", version="2.0.0")
app.mount("/meshes", StaticFiles(directory=MESH_DIR), name="meshes")
app.mount("/runs", StaticFiles(directory=RUN_DIR), name="runs")
app.mount("/step-files", StaticFiles(directory=STEP_DIR), name="step-files")


class SimulationRequest(BaseModel):
    fault: str = Field(default="healthy")
    rpm: int = Field(default=1500, ge=MIN_RPM, le=MAX_RPM)


class AdvancedRequest(BaseModel):
    fault: str = Field(default="healthy")
    rpm: int = Field(default=1500, ge=MIN_RPM, le=MAX_RPM)
    points: int = Field(default=25, ge=5, le=51)


class DimensionRequest(BaseModel):
    part: str
    x_length: float | None = Field(default=None, gt=0, le=100000)
    y_length: float | None = Field(default=None, gt=0, le=100000)
    z_length: float | None = Field(default=None, gt=0, le=100000)


class PhasorInput(BaseModel):
    amplitude: float = Field(gt=0, le=1e9)
    phase_deg: float = Field(ge=-360000, le=360000)


class BalanceRequest(BaseModel):
    mode: Literal["single", "dual"] = "single"
    baseline: list[PhasorInput]
    trial1_response: list[PhasorInput]
    trial2_response: list[PhasorInput] | None = None
    trial_masses_g: list[float]
    trial_angles_deg: list[float]


class CompareDataRequest(BaseModel):
    fault: str = "healthy"
    rpm: int = Field(default=1500, ge=MIN_RPM, le=MAX_RPM)
    sample_rate_hz: float = Field(gt=0, le=1_000_000)
    time_s: list[float] = Field(min_length=16, max_length=1_000_000)
    x: list[float] = Field(min_length=16, max_length=1_000_000)
    y: list[float] | None = Field(default=None, min_length=16, max_length=1_000_000)
    amplitude_units: str = Field(default="user supplied", max_length=80)


@app.get("/")
def index():
    return FileResponse(WEB_DIR / "viewer.html", headers={"Cache-Control": "no-cache"})


@app.get("/health")
def health():
    return {"status": "ok", "service": "TMFSS Macro Digital Twin", "version": "2.0.0"}


@app.get("/api/metadata")
def metadata():
    return {
        "brochure": BROCHURE,
        "faults": FAULTS,
        "reference_rpms": REFERENCE_RPMS,
        "minimum_rpm": MIN_RPM,
        "maximum_rpm": MAX_RPM,
        "sample_rate_hz": 10000,
        "duration_s": 1.0,
        "reference_fft_max_hz": 250,
        "warning": "Signals and advanced experiments are synthetic demonstrations, not sensor readings or validated fault diagnoses.",
        "reference_data_limit": "The provided plots are images; numerical calibration requires raw time-series CSV/TXT data and sensor units.",
    }


def _mesh_dimension(name: str) -> dict | None:
    path = MESH_DIR / f"{name}.stl"
    if not path.is_file():
        return None
    try:
        import trimesh
        mesh = trimesh.load(str(path), force="mesh")
        extents = [float(v) for v in mesh.bounding_box.extents]
        solids = len(getattr(mesh, "split", lambda **_: [])(only_watertight=False)) or 1
    except Exception:
        extents = None
        solids = None
    return {
        "name": name,
        "label": name.replace("_", " "),
        "kind": "cover" if "Safety_Cover" in name else ("assembly" if "Assembly" in name else "part"),
        "dimensions": extents,
        "solids": solids,
    }


@app.get("/api/models")
def models():
    items = [r for p in sorted(MESH_DIR.glob("*.stl")) if (r := _mesh_dimension(p.stem))]
    items.sort(key=lambda item: (item["name"] != ASSEMBLY_NAME, item["kind"] == "cover", item["name"]))
    return {"models": items, "default_model": ASSEMBLY_NAME}


@app.post("/api/simulate")
def simulate(request: SimulationRequest):
    try:
        result = simulate_signal(request.fault, request.rpm)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    timestamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    filename = f"run_{timestamp}_{request.fault}_{request.rpm}rpm.csv"
    csv_path = RUN_DIR / filename
    result.dataframe.to_csv(csv_path, index=False)
    return {
        "waveform": result.waveform,
        "waveform_y": result.waveform_y,
        "channels": {"x": result.waveform, "y": result.waveform_y},
        "spectrum": result.spectrum,
        "spectrum_y": result.spectrum_y,
        "order_spectrum": result.order_spectrum,
        "metrics": result.metrics,
        "metadata": result.metadata,
        "csv_url": f"/runs/{filename}", "csv_name": filename,
    }


@app.post("/api/advanced/{experiment}")
def advanced(experiment: str, request: AdvancedRequest):
    try:
        if experiment in {"runup", "coastdown", "waterfall", "order_tracking"}:
            return run_sweep(request.fault, experiment, request.points)
        if experiment == "orbit":
            return orbit_data(request.fault, request.rpm)
        if experiment == "envelope":
            return envelope_analysis(request.rpm)
        if experiment in {"bump_test", "modal_ods"}:
            return modal_bump(experiment)
        if experiment in {"overhung_rotor", "multi_rotor"}:
            return rotor_configuration(experiment, request.rpm)
        if experiment == "coupling_study":
            return coupling_study(request.rpm)
        if experiment == "damping_study":
            return damping_study()
        raise HTTPException(status_code=404, detail=f"Unknown advanced experiment: {experiment}")
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.post("/api/balance")
def balance(request: BalanceRequest):
    try:
        def convert(items):
            return [p.model_dump() for p in items]
        result = balance_calculation(
            mode=request.mode,
            baseline=convert(request.baseline),
            trial1_response=convert(request.trial1_response),
            trial_masses_g=request.trial_masses_g,
            trial_angles_deg=request.trial_angles_deg,
            trial2_response=convert(request.trial2_response) if request.trial2_response is not None else None,
        )
        return {"status": "success", **result}
    except (ValueError, np.linalg.LinAlgError) as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.post("/api/compare-data")
def compare_data(request: CompareDataRequest):
    """Compare user-supplied raw channel arrays with the synthetic reference case."""
    if request.fault not in {f["id"] for f in FAULTS}:
        raise HTTPException(400, detail="Unknown fault condition.")
    t = np.asarray(request.time_s, dtype=float)
    x = np.asarray(request.x, dtype=float)
    y = np.asarray(request.y, dtype=float) if request.y is not None else None
    if len(t) != len(x) or (y is not None and len(y) != len(t)):
        raise HTTPException(400, detail="time_s, x and optional y arrays must have matching lengths.")
    if not (np.all(np.isfinite(t)) and np.all(np.isfinite(x)) and (y is None or np.all(np.isfinite(y)))):
        raise HTTPException(400, detail="Signal arrays contain NaN or infinite values.")
    if len(t) < 16 or np.any(np.diff(t) <= 0):
        raise HTTPException(400, detail="time_s must contain at least 16 strictly increasing samples.")

    def metrics(signal: np.ndarray, fs: float):
        signal = signal - np.mean(signal)
        f = np.fft.rfftfreq(len(signal), 1.0 / fs)
        a = 2 * np.abs(np.fft.rfft(signal)) / len(signal)
        if len(a): a[0] *= 0.5
        ix = int(np.argmax(a[1:]) + 1) if len(a) > 1 else 0
        return {"rms": float(np.sqrt(np.mean(signal**2))), "peak": float(np.max(np.abs(signal))), "dominant_frequency_hz": float(f[ix]), "frequency_resolution_hz": float(fs/len(signal))}

    measured_x = metrics(x, request.sample_rate_hz)
    measured_y = metrics(y, request.sample_rate_hz) if y is not None else None
    synthetic = simulate_signal(request.fault, request.rpm)
    syn_x = metrics(synthetic.dataframe["x_vibration_arbitrary_units"].to_numpy(), 10000)
    syn_y = metrics(synthetic.dataframe["y_vibration_arbitrary_units"].to_numpy(), 10000)
    return {
        "status": "comparison_only",
        "measured": {"x": measured_x, "y": measured_y, "units": request.amplitude_units, "samples": len(t)},
        "synthetic": {"x": syn_x, "y": syn_y, "units": "arbitrary units"},
        "rpm": request.rpm, "fault": request.fault,
        "note": "This reports side-by-side metrics; it does not calibrate the synthetic model automatically. Match sensor units, sampling, location and preprocessing before quantitative comparison.",
    }


@app.post("/api/modify")
def modify_dimensions(request: DimensionRequest):
    if request.part not in PARTS:
        raise HTTPException(status_code=400, detail="Choose an individual STEP part, not the full assembly.")
    targets = {"x": request.x_length, "y": request.y_length, "z": request.z_length}
    if all(v is None for v in targets.values()):
        raise HTTPException(status_code=400, detail="Enter at least one target dimension.")
    source = CAD_DIR / PARTS[request.part]
    if not source.is_file():
        raise HTTPException(status_code=404, detail=f"Source STEP file not found: {source.name}")
    try:
        shape = cq.importers.importStep(str(source)).val()
        if shape.isNull(): raise ValueError("STEP import returned an empty shape.")
        box = shape.BoundingBox()
        old = {"x": box.xlen, "y": box.ylen, "z": box.zlen}
        lows = {"x": box.xmin, "y": box.ymin, "z": box.zmin}
        scales = {axis: targets[axis] / old[axis] if targets[axis] is not None else 1.0 for axis in ("x", "y", "z")}
        sx, sy, sz = scales["x"], scales["y"], scales["z"]
        xmin, ymin, zmin = lows["x"], lows["y"], lows["z"]
        matrix = cq.Matrix([[sx,0,0,xmin*(1-sx)],[0,sy,0,ymin*(1-sy)],[0,0,sz,zmin*(1-sz)],[0,0,0,1]])
        modified = shape.transformGeometry(matrix)
        if modified.isNull(): raise ValueError("Transform generated an empty shape.")
        stem = f"{request.part}_modified"
        step_path = STEP_DIR / f"{stem}.STEP"
        mesh_path = MESH_DIR / f"{stem}.stl"
        modified.exportStep(str(step_path), unit="MM")
        cq.exporters.export(modified, str(mesh_path), exportType="STL")
        nb = modified.BoundingBox()
        new = {"x": nb.xlen, "y": nb.ylen, "z": nb.zlen}
        return {"status":"success","part":request.part,"modified_name":stem,"original_dimensions":old,"new_dimensions":new,"scale_factors":scales,"mesh_url":f"/meshes/{stem}.stl","step_url":f"/step-files/{stem}.STEP","note":"Uniform axis scaling of imported B-rep; does not edit feature history or independently resize functional interfaces. Verify units and fit before use."}
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Dimension modification failed: {exc}") from exc
