"""Synthetic, brochure-informed vibration signatures for the TMFSS Macro twin.

Raw instrument exports were not supplied. All signals produced here are explicitly
synthetic demonstrations in arbitrary units; they are not measured data or a
validated fault classifier. Frequency/order/phase calculations are computed from
these generated channels.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import numpy as np
import pandas as pd
from scipy.signal import butter, hilbert, sosfiltfilt
from scipy.stats import kurtosis

SAMPLE_RATE = 10_000
DURATION_SECONDS = 1.0
MIN_RPM = 1000
MAX_RPM = 6000
REFERENCE_RPMS = [1000, 1500, 2000, 2500]
REFERENCE_CONDITIONS = {"healthy", "single_plane_unbalance", "different_plane_unbalance"}

FAULTS: list[dict[str, str]] = [
    {"id": "healthy", "label": "Healthy", "group": "Reference plots", "description": "Baseline rotation harmonics and background noise; synthetic."},
    {"id": "single_plane_unbalance", "label": "Unbalance — single plane", "group": "Reference plots", "description": "Dominant 1× shaft-frequency response; synthetic."},
    {"id": "different_plane_unbalance", "label": "Unbalance — different / dual plane", "group": "Reference plots", "description": "Two measurement channels with a modelled phase difference and harmonic content; synthetic."},
    {"id": "misalignment", "label": "Shaft misalignment", "group": "Brochure experiments", "description": "Illustrative 2×-elevated harmonic response."},
    {"id": "bent_shaft", "label": "Bent shaft", "group": "Brochure experiments", "description": "Illustrative 1× and harmonic response."},
    {"id": "cracked_shaft", "label": "Cracked shaft", "group": "Brochure experiments", "description": "Illustrative subharmonic and harmonic response; not crack-calibrated."},
    {"id": "foundation_looseness", "label": "Foundation / mechanical looseness", "group": "Brochure experiments", "description": "Synthetic impact train and subharmonic response."},
    {"id": "bearing_fault", "label": "Bearing fault", "group": "Brochure experiments", "description": "Impact/resonance proxy. True bearing frequencies require bearing geometry."},
    {"id": "bearing_wear", "label": "Bearing wear / clearance", "group": "Brochure experiments", "description": "Synthetic impact and broadband-energy proxy."},
    {"id": "rubbing", "label": "Rotor rubbing", "group": "Brochure experiments", "description": "Synthetic nonlinear contact waveform."},
    {"id": "belt_misalignment", "label": "Belt drive / belt misalignment", "group": "Brochure experiments", "description": "Synthetic modulation proxy; pulley and belt parameters are unknown."},
    {"id": "gearbox_fault", "label": "Gearbox fault", "group": "Brochure experiments", "description": "Synthetic gear-mesh tone; 20 teeth is an illustrative assumption."},
    {"id": "blade_pass", "label": "Blade pass / eccentric blade", "group": "Brochure experiments", "description": "Synthetic blade-pass tone; six blades is an illustrative assumption."},
    {"id": "blade_hub_eccentricity", "label": "Blade hub eccentricity", "group": "Brochure experiments", "description": "Synthetic blade-pass modulation and rotational eccentricity proxy."},
    {"id": "motor_electrical_fault", "label": "Induction motor electrical fault", "group": "Brochure experiments", "description": "Synthetic supply-related tones; not motor-specific diagnosis."},
    {"id": "pump_cavitation", "label": "Pump cavitation", "group": "Brochure experiments", "description": "Synthetic burst-noise proxy; pump hardware parameters are unknown."},
    {"id": "reciprocating_mechanism", "label": "Reciprocating mechanism", "group": "Brochure experiments", "description": "Synthetic repeated-impact proxy."},
    {"id": "shaft_resonance", "label": "Shaft resonance (demonstration)", "group": "Brochure experiments", "description": "Placeholder mode at 60 Hz; actual natural frequency must be measured."},
]
FAULT_BY_ID = {f["id"]: f for f in FAULTS}


@dataclass
class SimulationResult:
    waveform: dict[str, list[float]]       # backward compatible X-channel view
    spectrum: dict[str, list[float]]       # backward compatible X-channel view
    metrics: dict[str, float]
    metadata: dict[str, Any]
    dataframe: pd.DataFrame
    waveform_y: dict[str, list[float]]
    spectrum_y: dict[str, list[float]]
    order_spectrum: dict[str, list[float]]


def _tone(t: np.ndarray, hz: float, amp: float, phase: float = 0.0) -> np.ndarray:
    return amp * np.sin(2 * np.pi * hz * t + phase)


def _add_impacts(signal: np.ndarray, t: np.ndarray, repetition_hz: float, amplitude: float,
                 fs: int, resonance_hz: float = 1200.0, decay_s: float = 0.004) -> None:
    if repetition_hz <= 0 or len(t) == 0:
        return
    length = max(2, min(int(decay_s * fs), len(signal)))
    tau = np.arange(length) / fs
    pulse = amplitude * np.exp(-tau / max(decay_s / 3.0, 1e-5)) * np.sin(2 * np.pi * resonance_hz * tau)
    for impact_time in np.arange(0.03, t[-1], 1.0 / repetition_hz):
        start = int(round(impact_time * fs))
        end = min(len(signal), start + length)
        if end > start:
            signal[start:end] += pulse[:end - start]


def _generate_xy(fault: str, rpm: int, seed: int, fs: int = SAMPLE_RATE,
                 duration: float = DURATION_SECONDS) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    n = max(16, int(round(fs * duration)))
    t = np.arange(n, dtype=float) / fs
    shaft_hz = rpm / 60.0
    rng_x = np.random.default_rng(seed)
    rng_y = np.random.default_rng(seed + 7919)

    # Baseline channel response: X and Y are independent synthetic sensor axes.
    x = _tone(t, shaft_hz, 0.014) + _tone(t, 2 * shaft_hz, 0.006, 0.25)
    y = _tone(t, shaft_hz, 0.010, np.deg2rad(25)) + _tone(t, 2 * shaft_hz, 0.004, np.deg2rad(-10))
    x += rng_x.normal(0.0, 0.018, n)
    y += rng_y.normal(0.0, 0.017, n)

    if fault == "single_plane_unbalance":
        x += _tone(t, shaft_hz, 0.050, 0.15)
        y += _tone(t, shaft_hz, 0.032, np.deg2rad(-38))
    elif fault == "different_plane_unbalance":
        x += _tone(t, shaft_hz, 0.043, np.deg2rad(35)) + _tone(t, 2 * shaft_hz, 0.025, np.deg2rad(-20))
        y += _tone(t, shaft_hz, 0.039, np.deg2rad(-22)) + _tone(t, 2 * shaft_hz, 0.019, np.deg2rad(40))
    elif fault == "misalignment":
        x += _tone(t, shaft_hz, 0.018) + _tone(t, 2 * shaft_hz, 0.048, 0.3) + _tone(t, 3 * shaft_hz, 0.010, 0.8)
        y += _tone(t, shaft_hz, 0.015, 0.2) + _tone(t, 2 * shaft_hz, 0.040, 0.9)
    elif fault == "bent_shaft":
        x += _tone(t, shaft_hz, 0.043, 0.2) + _tone(t, 2 * shaft_hz, 0.024, 0.5)
        y += _tone(t, shaft_hz, 0.031, -0.5) + _tone(t, 2 * shaft_hz, 0.020, 0.7)
    elif fault == "cracked_shaft":
        x += _tone(t, 0.5 * shaft_hz, 0.013, 0.4) + _tone(t, shaft_hz, 0.025, 0.2) + _tone(t, 2 * shaft_hz, 0.018, 0.6)
        y += _tone(t, 0.5 * shaft_hz, 0.010, 0.8) + _tone(t, shaft_hz, 0.019, -0.3)
    elif fault == "foundation_looseness":
        _add_impacts(x, t, 2 * shaft_hz, 0.050, fs, 850, 0.006)
        _add_impacts(y, t, 2 * shaft_hz, 0.036, fs, 780, 0.007)
        x += _tone(t, 0.5 * shaft_hz, 0.008)
    elif fault == "bearing_fault":
        _add_impacts(x, t, 4.5 * shaft_hz, 0.050, fs, 1200, 0.003)
        _add_impacts(y, t, 3.8 * shaft_hz, 0.041, fs, 1350, 0.003)
    elif fault == "bearing_wear":
        _add_impacts(x, t, 3.5 * shaft_hz, 0.030, fs, 1450, 0.005)
        _add_impacts(y, t, 3.2 * shaft_hz, 0.024, fs, 1550, 0.005)
        x += rng_x.normal(0, 0.009, n); y += rng_y.normal(0, 0.010, n)
    elif fault == "rubbing":
        x += 0.035 * np.maximum(np.sin(2 * np.pi * shaft_hz * t), -0.15) + _tone(t, 2 * shaft_hz, 0.024)
        y += 0.027 * np.maximum(np.sin(2 * np.pi * shaft_hz * t + .4), -0.18) + _tone(t, 2 * shaft_hz, 0.020)
    elif fault == "belt_misalignment":
        belt_proxy = max(0.5, shaft_hz * 0.5)
        x += 0.043 * np.sin(2 * np.pi * shaft_hz * t) * (1 + 0.45 * np.sin(2 * np.pi * belt_proxy * t)) + _tone(t, 2 * shaft_hz, 0.012)
        y += 0.034 * np.sin(2 * np.pi * shaft_hz * t - 0.5) * (1 + 0.35 * np.sin(2 * np.pi * belt_proxy * t))
    elif fault == "gearbox_fault":
        mesh_hz = min(20 * shaft_hz, 0.40 * fs)
        x += _tone(t, mesh_hz, 0.035) + _tone(t, max(1.0, mesh_hz - shaft_hz), 0.012, 0.4) + _tone(t, min(mesh_hz + shaft_hz, 0.49 * fs), 0.012, 0.8)
        y += _tone(t, mesh_hz, 0.026, 0.6) + _tone(t, max(1.0, mesh_hz - shaft_hz), 0.009, -0.2)
    elif fault == "blade_pass":
        blade_hz = 6 * shaft_hz  # six-blade assumption for demonstration only
        x += _tone(t, blade_hz, 0.035) + _tone(t, 2 * blade_hz, 0.010)
        y += _tone(t, blade_hz, 0.029, 0.7) + _tone(t, 2 * blade_hz, 0.007, -0.3)
    elif fault == "blade_hub_eccentricity":
        blade_hz = 6 * shaft_hz  # six-blade assumption for demonstration only
        mod = 1 + 0.35 * np.sin(2 * np.pi * shaft_hz * t + 0.2)
        x += 0.030 * mod * np.sin(2 * np.pi * blade_hz * t) + _tone(t, shaft_hz, 0.025)
        y += 0.024 * mod * np.sin(2 * np.pi * blade_hz * t + 0.5) + _tone(t, shaft_hz, 0.020, -0.4)
    elif fault == "motor_electrical_fault":
        x += _tone(t, 50.0, 0.027, 0.3)
        y += _tone(t, 50.0, 0.022, -0.2)
        for sideband in (max(1.0, 50 - 2 * shaft_hz), min(50 + 2 * shaft_hz, 0.49 * fs)):
            x += _tone(t, sideband, 0.009, 0.5); y += _tone(t, sideband, 0.007, 0.1)
    elif fault == "pump_cavitation":
        envelope = 0.35 + 0.65 * (np.sin(2 * np.pi * 4 * shaft_hz * t) > 0)
        x += rng_x.normal(0.0, 0.034, n) * envelope
        y += rng_y.normal(0.0, 0.030, n) * envelope
        _add_impacts(x, t, 5 * shaft_hz, 0.020, fs, 1800, 0.002)
        _add_impacts(y, t, 4.5 * shaft_hz, 0.015, fs, 1700, 0.002)
    elif fault == "reciprocating_mechanism":
        _add_impacts(x, t, 2 * shaft_hz, 0.035, fs, 650, 0.008)
        _add_impacts(y, t, 2 * shaft_hz, 0.027, fs, 720, 0.008)
        x += _tone(t, 2 * shaft_hz, 0.018); y += _tone(t, 2 * shaft_hz, 0.015, 0.6)
    elif fault == "shaft_resonance":
        # Placeholder 60-Hz mode only; not measured from the actual machine.
        x += _tone(t, 60.0, 0.045) + _tone(t, shaft_hz, 0.025)
        y += _tone(t, 60.0, 0.038, 0.8) + _tone(t, shaft_hz, 0.019, -0.3)

    x -= np.mean(x); y -= np.mean(y)
    return t, x, y


def _spectral_metrics(x: np.ndarray, y: np.ndarray, rpm: int, fs: int) -> tuple[dict[str, float], dict[str, np.ndarray]]:
    n = len(x)
    freq = np.fft.rfftfreq(n, d=1.0 / fs)
    fft_x = np.fft.rfft(x); fft_y = np.fft.rfft(y)
    amp_x = 2.0 * np.abs(fft_x) / n; amp_y = 2.0 * np.abs(fft_y) / n
    if n and len(amp_x):
        amp_x[0] *= 0.5; amp_y[0] *= 0.5
    shaft_hz = rpm / 60.0
    idx1 = int(np.argmin(np.abs(freq - shaft_hz)))
    idx2 = int(np.argmin(np.abs(freq - 2 * shaft_hz)))
    pos = amp_x.copy()
    pos[0] = 0
    dominant_idx = int(np.argmax(pos))
    rms_x = float(np.sqrt(np.mean(x ** 2))); rms_y = float(np.sqrt(np.mean(y ** 2)))
    rms_vector = float(np.sqrt(np.mean((x ** 2 + y ** 2) / 2.0)))
    peak_vector = float(max(np.max(np.abs(x)), np.max(np.abs(y))))
    phase = float(np.rad2deg(np.angle(fft_y[idx1] * np.conj(fft_x[idx1]))))
    metrics = {
        "rms": rms_x, "rms_x": rms_x, "rms_y": rms_y, "rms_vector": rms_vector,
        "peak": peak_vector, "peak_x": float(np.max(np.abs(x))), "peak_y": float(np.max(np.abs(y))),
        "crest_factor": float(peak_vector / rms_vector) if rms_vector else 0.0,
        "kurtosis_x": float(kurtosis(x, fisher=False, bias=False)) if len(x) > 4 else 0.0,
        "kurtosis_y": float(kurtosis(y, fisher=False, bias=False)) if len(y) > 4 else 0.0,
        "dominant_frequency_hz": float(freq[dominant_idx]),
        "shaft_frequency_hz": shaft_hz,
        "one_x_amplitude": float(amp_x[idx1]), "two_x_amplitude": float(amp_x[idx2]),
        "one_x_amplitude_y": float(amp_y[idx1]), "two_x_amplitude_y": float(amp_y[idx2]),
        "phase_1x_y_relative_to_x_deg": phase,
        "fft_bin_width_hz": float(fs / n),
    }
    return metrics, {"frequency": freq, "amp_x": amp_x, "amp_y": amp_y, "fft_x": fft_x, "fft_y": fft_y}


def _display_spectrum(freq: np.ndarray, amp: np.ndarray, max_hz: float, stride: int) -> dict[str, list[float]]:
    mask = freq <= max_hz
    return {"frequency": freq[mask][::stride].round(4).tolist(), "amplitude": amp[mask][::stride].round(8).tolist()}


def simulate_signal(fault: str, rpm: int, seed: int | None = None) -> SimulationResult:
    if fault not in FAULT_BY_ID:
        raise ValueError(f"Unsupported fault category: {fault}")
    if isinstance(rpm, bool) or not isinstance(rpm, (int, np.integer)) or not MIN_RPM <= int(rpm) <= MAX_RPM:
        raise ValueError(f"RPM must be an integer from {MIN_RPM} to {MAX_RPM}, matching the brochure's maximum speed.")
    rpm = int(rpm)
    if seed is None:
        seed = 42 + rpm + sum(ord(c) for c in fault)
    t, x, y = _generate_xy(fault, rpm, int(seed))
    metrics, spec = _spectral_metrics(x, y, rpm, SAMPLE_RATE)
    reference_supported = fault in REFERENCE_CONDITIONS and rpm in REFERENCE_RPMS
    spectrum_max_hz = 250 if reference_supported else 2000
    stride = 1 if reference_supported else 2
    waveform_step = max(1, len(t) // 1250)
    freq, ax, ay = spec["frequency"], spec["amp_x"], spec["amp_y"]
    order = np.arange(0.0, 10.0001, 0.1)
    order_frequency = order * (rpm / 60.0)
    orders_x = np.interp(order_frequency, freq, ax)
    orders_y = np.interp(order_frequency, freq, ay)
    df = pd.DataFrame({
        "time_s": t, "x_vibration_arbitrary_units": x, "y_vibration_arbitrary_units": y,
        "rpm": rpm, "shaft_frequency_hz": rpm / 60.0, "condition": fault,
    })
    reference_note = (
        "Condition and RPM are represented in the supplied reference-plot document; the generated waveform remains synthetic because raw samples were not supplied."
        if reference_supported else
        "Synthetic demonstration only; no matching raw reference waveform was supplied."
    )
    wave = {"time": t[::waveform_step].round(6).tolist(), "value": x[::waveform_step].round(7).tolist()}
    wave_y = {"time": t[::waveform_step].round(6).tolist(), "value": y[::waveform_step].round(7).tolist()}
    return SimulationResult(
        waveform=wave,
        spectrum=_display_spectrum(freq, ax, spectrum_max_hz, stride),
        waveform_y=wave_y,
        spectrum_y=_display_spectrum(freq, ay, spectrum_max_hz, stride),
        order_spectrum={"order": order.round(2).tolist(), "amplitude_x": orders_x.round(7).tolist(), "amplitude_y": orders_y.round(7).tolist()},
        metrics=metrics,
        metadata={
            "fault": fault, "fault_label": FAULT_BY_ID[fault]["label"], "rpm": rpm,
            "sample_rate_hz": SAMPLE_RATE, "duration_s": DURATION_SECONDS,
            "spectrum_max_hz": spectrum_max_hz,
            "fft_bin_width_hz": metrics["fft_bin_width_hz"],
            "amplitude_units": "arbitrary units",
            "model_basis": "synthetic physics-inspired dual-channel signature",
            "channel_names": ["X (radial/horizontal proxy)", "Y (radial/vertical proxy)"],
            "reference_supported": bool(reference_supported), "reference_note": reference_note,
            "assumptions": [
                "Raw vibration samples and measurement units were not supplied; signals are synthetic.",
                "X/Y measurement locations and axis directions are illustrative; actual sensor mounting must be confirmed.",
                "Bearing impact repetition rates are proxies until bearing geometry and rolling-element count are supplied.",
                "Gear mesh uses an illustrative 20-tooth assumption; blade pass uses an illustrative six-blade assumption.",
                "The shaft resonance example uses a placeholder 60 Hz mode; it is not a measured natural frequency.",
                "Reference-condition FFT uses 1 Hz bins from a 1-second synthetic record and displays 0-250 Hz, as in the source plots.",
            ],
        },
        dataframe=df,
    )


def run_sweep(fault: str, direction: str = "runup", points: int = 25) -> dict[str, Any]:
    if direction not in {"runup", "coastdown", "waterfall", "order_tracking"}:
        raise ValueError("Unsupported sweep type.")
    if not 5 <= points <= 51:
        raise ValueError("Sweep points must be between 5 and 51.")
    rpms = np.linspace(MIN_RPM, MAX_RPM, points).round().astype(int)
    if direction == "coastdown":
        rpms = rpms[::-1]
    frequencies = np.arange(0, 251, 5, dtype=float)
    rms_x, rms_y, amp1x, amp2x, waterfall = [], [], [], [], []
    for i, rpm in enumerate(rpms):
        result = simulate_signal(fault, int(rpm), seed=6100 + int(rpm))
        m = result.metrics
        rms_x.append(m["rms_x"]); rms_y.append(m["rms_y"])
        amp1x.append(m["one_x_amplitude"]); amp2x.append(m["two_x_amplitude"])
        full_f = np.fft.rfftfreq(len(result.dataframe), d=1 / SAMPLE_RATE)
        x = result.dataframe["x_vibration_arbitrary_units"].to_numpy()
        a = 2 * np.abs(np.fft.rfft(x)) / len(x)
        waterfall.append(np.interp(frequencies, full_f, a).round(7).tolist())
    return {
        "experiment": direction, "fault": fault, "synthetic": True,
        "rpm": rpms.tolist(), "rms_x": np.asarray(rms_x).round(7).tolist(),
        "rms_y": np.asarray(rms_y).round(7).tolist(),
        "amplitude_1x_x": np.asarray(amp1x).round(7).tolist(),
        "amplitude_2x_x": np.asarray(amp2x).round(7).tolist(),
        "frequencies_hz": frequencies.tolist(), "waterfall": waterfall,
        "note": "Synthetic speed sweep. Resonance/critical-speed behaviour is not fitted to a measured machine response.",
    }


def orbit_data(fault: str, rpm: int) -> dict[str, Any]:
    r = simulate_signal(fault, rpm)
    x = r.waveform["value"]; y = r.waveform_y["value"]
    return {"experiment": "orbit", "x": x, "y": y, "rpm": rpm, "phase_1x_deg": r.metrics["phase_1x_y_relative_to_x_deg"],
            "note": "X-Y orbit is generated from synthetic orthogonal channels. Axis scale and probe orientation are assumed."}


def envelope_analysis(rpm: int, seed: int = 42) -> dict[str, Any]:
    r = simulate_signal("bearing_fault", rpm, seed=seed)
    x = r.dataframe["x_vibration_arbitrary_units"].to_numpy()
    fs = SAMPLE_RATE
    # Synthetic resonance band selection for the bearing demonstration.
    low, high = 700.0, 2400.0
    sos = butter(4, [low, high], btype="bandpass", fs=fs, output="sos")
    band = sosfiltfilt(sos, x)
    envelope = np.abs(hilbert(band))
    env = envelope - np.mean(envelope)
    freq = np.fft.rfftfreq(len(env), d=1/fs)
    amp = 2*np.abs(np.fft.rfft(env))/len(env)
    mask = freq <= 250
    step = 8
    return {
        "experiment": "envelope", "rpm": rpm,
        "time": r.dataframe["time_s"].to_numpy()[::step].round(6).tolist(),
        "envelope": envelope[::step].round(7).tolist(),
        "frequency": freq[mask].round(3).tolist(), "amplitude": amp[mask].round(8).tolist(),
        "band_hz": [low, high], "synthetic": True,
        "note": "Envelope demodulation of a synthetic bearing-impact signal; true bearing defect frequencies require bearing geometry and measured data.",
    }


def modal_bump(kind: str = "modal_ods") -> dict[str, Any]:
    if kind not in {"modal_ods", "bump_test"}:
        raise ValueError("kind must be modal_ods or bump_test")
    fs = 2000; duration = 1.0
    t = np.arange(int(fs*duration))/fs
    modes = [35.0, 60.0, 85.0]  # illustrative modal frequencies
    dampings = [0.025, 0.018, 0.022]
    shapes = [
        [0.35, 0.80, 1.00, 0.60],
        [0.75, 0.20, -0.55, -1.00],
        [0.90, -0.45, 0.35, -0.85],
    ]
    responses = []
    for mode, zeta, amps in zip(modes, dampings, shapes):
        wd = 2*np.pi*mode*np.sqrt(1-zeta*zeta)
        base = np.exp(-zeta*2*np.pi*mode*t)*np.sin(wd*t)
        for point, scale in enumerate(amps, start=1):
            responses.append({"label": f"Mode {mode:g} Hz · Point {point}", "values": (scale*base).round(7).tolist()})
    return {"experiment": kind, "time": t[::4].round(5).tolist(), "series": [
        {"label": f"Point {i+1}", "values": responses[i]["values"][::4]} for i in range(4)
    ], "mode_frequencies_hz": modes, "mode_shapes": shapes, "synthetic": True,
    "note": "Bump-test/modal/ODS demonstration. Frequencies, damping and mode shapes are illustrative placeholders, not measured modal properties."}


def rotor_configuration(kind: str, rpm: int) -> dict[str, Any]:
    """Illustrative multi-rotor / overhung rotor traces; parameters are placeholders."""
    if kind not in {"overhung_rotor", "multi_rotor"}:
        raise ValueError("kind must be overhung_rotor or multi_rotor")
    if not MIN_RPM <= int(rpm) <= MAX_RPM:
        raise ValueError(f"RPM must be in {MIN_RPM}-{MAX_RPM}.")
    fs=4000; t=np.arange(fs)/fs; shaft_hz=int(rpm)/60.0
    # Three response stations with increasing overhang displacement; assumed modal gain.
    signals=[]
    phases=[0.0, np.deg2rad(22), np.deg2rad(65)]
    gains=[0.5, 0.8, 1.35 if kind=="overhung_rotor" else 1.0]
    for phase,gain in zip(phases,gains):
        sig=gain*(0.04*np.sin(2*np.pi*shaft_hz*t+phase)+0.012*np.sin(2*np.pi*2*shaft_hz*t+phase/2))
        sig += 0.003*np.sin(2*np.pi*60*t+phase)
        signals.append(sig.round(7).tolist())
    return {"experiment":kind,"rpm":int(rpm),"time":t[::2].round(5).tolist(),
      "series":[{"label":label,"values":signals[i][::2]} for i,label in enumerate(["Inboard station","Bearing station","Rotor / overhung station"])],
      "synthetic":True,"note":"Illustrative multi-station rotor response. Rotor masses, overhang distance, stiffness, damping and sensor coordinates are not supplied; amplitudes are not calibrated."}


def coupling_study(rpm: int) -> dict[str, Any]:
    """Parametric demonstration of changing a dimensionless coupling-stiffness ratio."""
    if not MIN_RPM <= int(rpm) <= MAX_RPM:
        raise ValueError(f"RPM must be in {MIN_RPM}-{MAX_RPM}.")
    ratios=np.array([0.5,0.75,1.0,1.25,1.5])
    # Simple display transfer curves, not a shaft/coupling FEM or validated drivetrain model.
    one_x=0.05*(1 + 0.55*np.abs(ratios-1.0) + 0.10/ratios)
    two_x=0.018 + 0.040*np.abs(ratios-1.0)**1.25
    return {"experiment":"coupling_study","rpm":int(rpm),"stiffness_ratio":ratios.tolist(),
       "series":[{"label":"1× response X","values":one_x.round(7).tolist()},
                 {"label":"2× response X","values":two_x.round(7).tolist()}],
       "synthetic":True,"note":"Dimensionless stiffness-ratio illustration only. Actual coupling type, stiffness, misalignment, torque and support properties were not supplied."}


def damping_study() -> dict[str, Any]:
    fs=2000; t=np.arange(fs)/fs; fn=60.0; response=[]
    for zeta in (0.01,0.03,0.06):
        wd=2*np.pi*fn*np.sqrt(1-zeta*zeta)
        x=np.exp(-zeta*2*np.pi*fn*t)*np.sin(wd*t)
        response.append({"label":f"Damping ratio {zeta:.2f}","values":x[::4].round(7).tolist()})
    return {"experiment":"damping_study","time":t[::4].round(5).tolist(),"series":response,
      "natural_frequency_hz":fn,"synthetic":True,"note":"60 Hz ring-down and damping ratios are demonstration values only; actual damping and natural frequency require impact/decay measurements."}


def _phasor(amplitude: float, phase_deg: float) -> complex:
    return float(amplitude) * np.exp(1j*np.deg2rad(float(phase_deg)))


def balance_calculation(mode: str, baseline: list[dict[str, float]],
                        trial1_response: list[dict[str, float]],
                        trial_masses_g: list[float], trial_angles_deg: list[float],
                        trial2_response: list[dict[str, float]] | None = None) -> dict[str, Any]:
    """Influence-coefficient balancing calculator using user-entered trial-run data."""
    if mode == "single":
        if len(baseline) != 1 or len(trial1_response) != 1 or len(trial_masses_g) != 1 or len(trial_angles_deg) != 1:
            raise ValueError("Single-plane mode requires one baseline, one trial response, mass and angle.")
        v0 = _phasor(**baseline[0])
        v1 = _phasor(**trial1_response[0])
        u = _phasor(trial_masses_g[0], trial_angles_deg[0])
        alpha = (v1-v0)/u
        if abs(alpha) < 1e-12:
            raise ValueError("Trial-run response change is too small to estimate influence coefficient.")
        correction = -v0/alpha
        return {"mode": mode, "correction_mass_g": float(abs(correction)), "correction_angle_deg": float(np.rad2deg(np.angle(correction)) % 360),
                "influence_coefficient_magnitude": float(abs(alpha)), "influence_coefficient_phase_deg": float(np.rad2deg(np.angle(alpha))),
                "note": "Calculated from entered trial-run phasors; verify repeatability and phase reference before applying physical weights."}
    if mode != "dual":
        raise ValueError("Mode must be single or dual.")
    if len(baseline) != 2 or len(trial1_response) != 2 or trial2_response is None or len(trial2_response) != 2 or len(trial_masses_g) != 2 or len(trial_angles_deg) != 2:
        raise ValueError("Dual-plane mode requires two baseline responses and two trial-run responses at both measurement points.")
    v0 = np.array([_phasor(**p) for p in baseline], dtype=complex)
    v1 = np.array([_phasor(**p) for p in trial1_response], dtype=complex)
    v2 = np.array([_phasor(**p) for p in trial2_response], dtype=complex)
    u1 = _phasor(trial_masses_g[0], trial_angles_deg[0]); u2 = _phasor(trial_masses_g[1], trial_angles_deg[1])
    if abs(u1) <= 0 or abs(u2) <= 0:
        raise ValueError("Trial masses must be positive.")
    influence = np.column_stack(((v1-v0)/u1, (v2-v0)/u2))
    if abs(np.linalg.det(influence)) < 1e-12:
        raise ValueError("Influence matrix is singular; trial weights may not distinguish the two planes.")
    corrections = np.linalg.solve(influence, -v0)
    return {"mode": mode, "corrections": [
        {"plane": i+1, "correction_mass_g": float(abs(u)), "correction_angle_deg": float(np.rad2deg(np.angle(u)) % 360)}
        for i,u in enumerate(corrections)
    ], "influence_matrix_magnitude": np.abs(influence).round(7).tolist(),
    "influence_matrix_phase_deg": np.rad2deg(np.angle(influence)).round(4).tolist(),
    "note": "Influence-coefficient solution from entered two-plane trial data; confirm sign/angle convention, trial-weight radius and machine safety before applying weights."}
