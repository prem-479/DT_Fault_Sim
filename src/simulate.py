from pathlib import Path

import numpy as np
import pandas as pd
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

from scipy.stats import kurtosis


ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT / "data"
OUTPUT_DIR = ROOT / "outputs"


def simulate_vibration(
    fault="normal",
    rpm=1800,
    duration=2.0,
    sample_rate=10000,
    seed=42,
):
    """Generate illustrative synthetic vibration data."""

    if fault not in {"normal", "unbalance", "misalignment", "bearing"}:
        raise ValueError(
            "Fault must be normal, unbalance, misalignment, or bearing."
        )

    if rpm <= 0 or duration <= 0 or sample_rate <= 0:
        raise ValueError("RPM, duration, and sample rate must be positive.")

    rng = np.random.default_rng(seed)

    n = int(duration * sample_rate)
    t = np.arange(n) / sample_rate
    shaft_hz = rpm / 60.0

    # Illustrative baseline vibration, in arbitrary amplitude units.
    signal = 0.08 * np.sin(2 * np.pi * shaft_hz * t)
    signal += 0.025 * np.sin(2 * np.pi * 2 * shaft_hz * t)

    if fault == "unbalance":
        signal += 0.8 * np.sin(2 * np.pi * shaft_hz * t)

    elif fault == "misalignment":
        signal += 0.55 * np.sin(2 * np.pi * 2 * shaft_hz * t)
        signal += 0.12 * np.sin(2 * np.pi * 3 * shaft_hz * t)

    elif fault == "bearing":
        # Simplified periodic impacts exciting a damped resonance.
        impact_interval = 1.0 / (4.5 * shaft_hz)
        impact_times = np.arange(0, duration, impact_interval)
        resonance_hz = 1200.0
        decay = 0.012

        for impact_time in impact_times:
            start = int(impact_time * sample_rate)
            length = min(int(decay * sample_rate), n - start)

            if length <= 0:
                continue

            tau = np.arange(length) / sample_rate
            pulse = (
                0.9
                * np.exp(-tau / 0.003)
                * np.sin(2 * np.pi * resonance_hz * tau)
            )
            signal[start : start + length] += pulse

    signal += rng.normal(0, 0.025, n)

    return t, signal


def main():
    import argparse

    parser = argparse.ArgumentParser(
        description="Generate illustrative machine vibration signals."
    )
    parser.add_argument(
        "--fault",
        choices=["normal", "unbalance", "misalignment", "bearing"],
        default="normal",
    )
    parser.add_argument("--rpm", type=float, default=1800)
    parser.add_argument("--duration", type=float, default=2.0)
    parser.add_argument("--sample-rate", type=int, default=10000)
    args = parser.parse_args()

    DATA_DIR.mkdir(exist_ok=True)
    OUTPUT_DIR.mkdir(exist_ok=True)

    t, signal = simulate_vibration(
        fault=args.fault,
        rpm=args.rpm,
        duration=args.duration,
        sample_rate=args.sample_rate,
    )

    csv_path = DATA_DIR / f"{args.fault}_vibration.csv"
    plot_path = OUTPUT_DIR / f"{args.fault}_vibration.png"

    pd.DataFrame(
        {"time_s": t, "vibration": signal}
    ).to_csv(csv_path, index=False)

    rms = float(np.sqrt(np.mean(signal**2)))
    peak = float(np.max(np.abs(signal)))
    kurt = float(kurtosis(signal, fisher=False))

    frequencies = np.fft.rfftfreq(
        len(signal), d=1 / args.sample_rate
    )
    spectrum = np.abs(np.fft.rfft(signal)) * 2 / len(signal)

    fig, axes = plt.subplots(2, 1, figsize=(11, 7))

    axes[0].plot(t, signal, linewidth=0.7)
    axes[0].set_title(f"Vibration Signal — {args.fault.title()}")
    axes[0].set_xlabel("Time (s)")
    axes[0].set_ylabel("Amplitude (arbitrary units)")
    axes[0].grid(True, alpha=0.3)

    axes[1].plot(frequencies, spectrum, linewidth=0.7)
    axes[1].set_xlim(0, min(2000, args.sample_rate / 2))
    axes[1].set_title("Frequency Spectrum (FFT)")
    axes[1].set_xlabel("Frequency (Hz)")
    axes[1].set_ylabel("Amplitude")
    axes[1].grid(True, alpha=0.3)

    fig.tight_layout()
    fig.savefig(plot_path, dpi=150)
    plt.close(fig)

    print("\n--- Simulation Summary ---")
    print(f"Condition:      {args.fault}")
    print(f"Rotational RPM: {args.rpm:g}")
    print(f"Shaft frequency:{args.rpm / 60:8.2f} Hz")
    print(f"Sample rate:    {args.sample_rate} Hz")
    print(f"RMS:            {rms:.5f}")
    print(f"Peak amplitude: {peak:.5f}")
    print(f"Kurtosis:       {kurt:.5f}")
    print(f"\nCSV saved:      {csv_path}")
    print(f"Plot saved:     {plot_path}")


if __name__ == "__main__":
    main()
