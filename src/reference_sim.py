from pathlib import Path

import numpy as np
import pandas as pd
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "reference"
PLOTS = ROOT / "outputs" / "reference"

RPMS = [1000, 1500, 2000, 2500]
CONDITIONS = ["healthy", "single_plane_unbalance",
              "different_plane_unbalance"]
FS = 10000
DURATION = 1.0


def generate_signal(condition, rpm, seed=42):
    rng = np.random.default_rng(seed)
    n = int(FS * DURATION)
    t = np.arange(n) / FS
    shaft_hz = rpm / 60.0

    # Illustrative baseline, not calibrated measured amplitude.
    x = (
        0.018 * np.sin(2 * np.pi * shaft_hz * t)
        + 0.008 * np.sin(2 * np.pi * 3 * shaft_hz * t)
        + rng.normal(0, 0.025, n)
    )

    if condition == "single_plane_unbalance":
        x += 0.070 * np.sin(2 * np.pi * shaft_hz * t)
        x += 0.012 * np.sin(2 * np.pi * 2 * shaft_hz * t)

    elif condition == "different_plane_unbalance":
        # Proxy signature only: plane-specific parameters are not
        # identifiable from the report screenshots alone.
        phase = np.deg2rad(35)
        x += 0.050 * np.sin(2 * np.pi * shaft_hz * t + phase)
        x += 0.035 * np.sin(2 * np.pi * 2 * shaft_hz * t)
        x += 0.010 * np.sin(2 * np.pi * 3 * shaft_hz * t)

    return t, x


def main():
    DATA.mkdir(parents=True, exist_ok=True)
    PLOTS.mkdir(parents=True, exist_ok=True)

    summary = []

    for condition in CONDITIONS:
        fig, axes = plt.subplots(2, 1, figsize=(11, 7))

        for rpm in RPMS:
            t, x = generate_signal(
                condition, rpm, seed=42 + rpm
            )
            shaft_hz = rpm / 60.0

            pd.DataFrame({
                "time_s": t,
                "vibration": x,
                "rpm": rpm,
                "condition": condition,
            }).to_csv(
                DATA / f"{condition}_{rpm}rpm.csv",
                index=False,
            )

            rms = float(np.sqrt(np.mean(x ** 2)))
            peak = float(np.max(np.abs(x)))

            freq = np.fft.rfftfreq(len(x), d=1 / FS)
            amp = 2 * np.abs(np.fft.rfft(x)) / len(x)

            summary.append({
                "condition": condition,
                "rpm": rpm,
                "shaft_frequency_hz": shaft_hz,
                "rms_arbitrary_units": rms,
                "peak_arbitrary_units": peak,
            })

            axes[0].plot(t, x, label=f"{rpm} RPM", linewidth=0.7)
            axes[1].plot(freq, amp, label=f"{rpm} RPM", linewidth=0.8)

        axes[0].set_title(f"{condition.replace('_', ' ').title()} — Time Signal")
        axes[0].set_xlabel("Time (s)")
        axes[0].set_ylabel("Amplitude (arbitrary units)")
        axes[0].legend()
        axes[0].grid(True, alpha=0.3)

        axes[1].set_title("Frequency Spectrum")
        axes[1].set_xlabel("Frequency (Hz)")
        axes[1].set_ylabel("Amplitude (arbitrary units)")
        axes[1].set_xlim(0, 200)
        axes[1].legend()
        axes[1].grid(True, alpha=0.3)

        fig.tight_layout()
        fig.savefig(PLOTS / f"{condition}.png", dpi=160)
        plt.close(fig)

    pd.DataFrame(summary).to_csv(
        PLOTS / "summary_metrics.csv", index=False
    )

    print("Reference-based prototype generated.")
    print(f"Data:  {DATA}")
    print(f"Plots: {PLOTS}")
    print("Conditions:", ", ".join(CONDITIONS))
    print("RPM values:", RPMS)
    print("Note: amplitudes are illustrative, not calibrated to the machine.")


if __name__ == "__main__":
    main()
