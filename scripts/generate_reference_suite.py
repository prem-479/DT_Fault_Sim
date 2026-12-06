#!/usr/bin/env python3
"""Generate the 12 synthetic reference-condition cases shown in the user's plot file.

This is a repeatable comparison suite, not a digitization of source screenshots.
The original Word document contains raster plots without raw sample arrays.
"""
from __future__ import annotations
import json
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from src.signal_engine import REFERENCE_RPMS, REFERENCE_CONDITIONS, simulate_signal

ROOT=Path.cwd(); OUT=ROOT/"outputs"/"reference_validation"
FAULT_LABELS={"healthy":"Healthy","single_plane_unbalance":"Single-plane unbalance","different_plane_unbalance":"Different-plane unbalance"}


def main():
    OUT.mkdir(parents=True,exist_ok=True)
    rows=[]
    for fault in sorted(REFERENCE_CONDITIONS):
        for rpm in REFERENCE_RPMS:
            result=simulate_signal(fault,rpm)
            df=result.dataframe
            x=df["x_vibration_arbitrary_units"].to_numpy(); y=df["y_vibration_arbitrary_units"].to_numpy(); t=df["time_s"].to_numpy()
            fs=float(result.metadata["sample_rate_hz"]); n=len(t)
            freq=np.fft.rfftfreq(n,1/fs); ax=2*np.abs(np.fft.rfft(x))/n; ay=2*np.abs(np.fft.rfft(y))/n
            # Reference plot frequency axes run around 0-195/250 Hz; 1s at 10 kHz gives 1Hz FFT bins.
            mask=freq<=250; expected=rpm/60.0; i1=int(np.argmin(abs(freq-expected))); i2=int(np.argmin(abs(freq-2*expected)))
            out_csv=OUT/f"{fault}_{rpm}rpm.csv"; df.to_csv(out_csv,index=False)
            fig,axes=plt.subplots(2,2,figsize=(13,8))
            keep=np.arange(0,n,max(1,n//2500))
            axes[0,0].plot(t[keep],x[keep],linewidth=.65);axes[0,0].set_title("X channel · time domain")
            axes[0,1].plot(t[keep],y[keep],linewidth=.65,color="#dd7a47");axes[0,1].set_title("Y channel · time domain")
            axes[1,0].plot(freq[mask],ax[mask],linewidth=.8);axes[1,0].axvline(expected,linestyle="--",alpha=.6);axes[1,0].axvline(2*expected,linestyle=":",alpha=.6);axes[1,0].set_title("X channel · FFT (0–250 Hz)")
            axes[1,1].plot(freq[mask],ay[mask],linewidth=.8,color="#dd7a47");axes[1,1].axvline(expected,linestyle="--",alpha=.6);axes[1,1].axvline(2*expected,linestyle=":",alpha=.6);axes[1,1].set_title("Y channel · FFT (0–250 Hz)")
            for axx in axes.flat:
                axx.grid(True,alpha=.25)
            axes[0,0].set_xlabel("Time (s)");axes[0,1].set_xlabel("Time (s)");axes[1,0].set_xlabel("Frequency (Hz)");axes[1,1].set_xlabel("Frequency (Hz)")
            fig.suptitle(f"{FAULT_LABELS[fault]} · {rpm} RPM — SYNTHETIC REFERENCE CASE")
            fig.tight_layout();fig.savefig(OUT/f"{fault}_{rpm}rpm.png",dpi=150);plt.close(fig)
            m=result.metrics
            rows.append({"condition":fault,"rpm":rpm,"shaft_frequency_expected_hz":expected,
                         "nearest_fft_bin_hz":float(freq[i1]),"x_1x_amplitude_synthetic":float(ax[i1]),
                         "y_1x_amplitude_synthetic":float(ay[i1]),"x_2x_amplitude_synthetic":float(ax[i2]),
                         "y_2x_amplitude_synthetic":float(ay[i2]),"phase_y_relative_x_1x_deg_synthetic":m["phase_1x_y_relative_to_x_deg"],
                         "x_rms_synthetic":m["rms_x"],"y_rms_synthetic":m["rms_y"],"samples":n,"sample_rate_hz":fs,
                         "fft_bin_width_hz":fs/n,"quantitative_source_overlay":"not available - supplied reference is raster image, not raw samples"})
    frame=pd.DataFrame(rows);frame.to_csv(OUT/"reference_matrix_metrics.csv",index=False)
    report='''# Reference plot suite — verification limits\n\nThis report contains all 12 combinations visible in SM_LY-RAI.docx: Healthy, Single-plane Unbalance, and Different-plane Unbalance at 1000, 1500, 2000, and 2500 RPM. Each PNG shows X/Y time traces and 0–250 Hz FFT spectra.\n\n**Important:** outputs are synthetic two-channel examples, not digitized or calibrated reproductions. The source file contains rendered plot images but no underlying numeric arrays, complete sensor-unit metadata, sample export or phase reference. Therefore this suite verifies case coverage, rotational-frequency placement and display range only; it does not establish amplitude agreement with the instrument. Provide raw CSV/TXT data to perform quantitative validation.\n\nThe 1x frequency is expected to be RPM/60. Since the record is 1.0 s long and sampled at 10 kHz, the generated FFT bin spacing is 1 Hz. Frequency bins nearest the exact shaft order are reported in the CSV.\n'''
    (OUT/"REFERENCE_SUITE_REPORT.md").write_text(report)
    print(f"Generated {len(rows)} reference cases in {OUT}")
    print(frame[["condition","rpm","shaft_frequency_expected_hz","nearest_fft_bin_hz","fft_bin_width_hz"]].to_string(index=False))

if __name__=="__main__": main()
