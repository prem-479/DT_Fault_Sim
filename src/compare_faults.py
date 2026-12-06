from pathlib import Path

import numpy as np
import pandas as pd
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
OUTPUTS = ROOT / "outputs"

faults = ["normal", "unbalance", "misalignment", "bearing"]
results = []

fig, axes = plt.subplots(2, 1, figsize=(12, 8))

for fault in faults:
    path = DATA / f"{fault}_vibration.csv"
    df = pd.read_csv(path)

    t = df["time_s"].to_numpy()
    x = df["vibration"].to_numpy()
    fs = 1 / np.mean(np.diff(t))

    rms = np.sqrt(np.mean(x**2))
    peak = np.max(np.abs(x))

    freq = np.fft.rfftfreq(len(x), d=1 / fs)
    amp = 2 * np.abs(np.fft.rfft(x)) / len(x)

    results.append({
        "condition": fault,
        "RMS": rms,
        "Peak": peak,
        "Dominant frequency (Hz)": freq[np.argmax(amp[1:]) + 1],
    })

    # Plot the first 0.15 seconds for readability.
    mask = t <= 0.15
    axes[0].plot(t[mask], x[mask], label=fault)

    axes[1].plot(freq, amp, label=fault)

axes[0].set_title("Vibration Signal Comparison")
axes[0].set_xlabel("Time (s)")
axes[0].set_ylabel("Amplitude (arbitrary units)")
axes[0].legend()
axes[0].grid(True, alpha=0.3)

axes[1].set_title("Frequency Spectrum Comparison")
axes[1].set_xlabel("Frequency (Hz)")
axes[1].set_ylabel("Amplitude")
axes[1].set_xlim(0, 1000)
axes[1].legend()
axes[1].grid(True, alpha=0.3)

fig.tight_layout()
fig.savefig(OUTPUTS / "fault_comparison.png", dpi=160)
plt.close(fig)

report = pd.DataFrame(results)
report.to_csv(OUTPUTS / "fault_metrics.csv", index=False)

print(report.to_string(index=False))
print(f"\nSaved comparison plot: {OUTPUTS / 'fault_comparison.png'}")
print(f"Saved metrics:         {OUTPUTS / 'fault_metrics.csv'}")
