#!/usr/bin/env python3
"""Smoke-test signal engine, speed limit, advanced analyses and balance math."""
from __future__ import annotations
import sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from src.signal_engine import (FAULTS,MAX_RPM,REFERENCE_RPMS,REFERENCE_CONDITIONS,
  balance_calculation,envelope_analysis,modal_bump,orbit_data,run_sweep,simulate_signal)


def check(name, condition):
    if not condition: raise AssertionError(name)
    print(f"PASS {name}")


def main():
    check("maximum RPM is 6000",MAX_RPM==6000)
    for fault in FAULTS:
        result=simulate_signal(fault["id"],6000)
        check(f"signal {fault['id']} at 6000 RPM",len(result.waveform["time"])>100 and len(result.waveform_y["value"])==len(result.waveform["value"]))
    try: simulate_signal("healthy",6001)
    except ValueError: rejected=True
    else: rejected=False
    check("6001 RPM is rejected",rejected)
    for fault in REFERENCE_CONDITIONS:
        for rpm in REFERENCE_RPMS:
            r=simulate_signal(fault,rpm)
            check(f"reference case {fault}/{rpm}",r.metadata["reference_supported"] and len(r.spectrum["frequency"])==251 and r.spectrum["frequency"][-1]==250.0 and r.metrics["fft_bin_width_hz"]==1.0 and len(r.order_spectrum["order"])==101)
    runup=run_sweep("healthy","runup",5);coast=run_sweep("healthy","coastdown",5);waterfall=run_sweep("healthy","waterfall",5);orders=run_sweep("single_plane_unbalance","order_tracking",5)
    check("run-up sweep speed direction",runup["rpm"][0]<runup["rpm"][-1])
    check("coast-down sweep speed direction",coast["rpm"][0]>coast["rpm"][-1])
    check("waterfall matrix dimensions",len(waterfall["waterfall"])==5 and len(waterfall["waterfall"][0])==51)
    check("order tracking output",len(orders["amplitude_1x_x"])==5 and len(orders["amplitude_2x_x"])==5)
    env=envelope_analysis(1500);check("envelope spectrum",env["frequency"][0]==0 and env["frequency"][-1]==250 and len(env["envelope"])>100)
    bump=modal_bump("bump_test");ods=modal_bump("modal_ods");check("bump-test time series",len(bump["time"])==len(bump["series"][0]["values"]))
    check("modal/ODS mode set",len(ods["mode_frequencies_hz"])==3)
    orbit=orbit_data("different_plane_unbalance",1500);check("X-Y orbit data",len(orbit["x"])==len(orbit["y"])>100)
    single=balance_calculation("single",[{"amplitude":1.0,"phase_deg":0}], [{"amplitude":2.0,"phase_deg":0}], [5.0],[0.0])
    check("single-plane balancing math",abs(single["correction_mass_g"]-5.0)<1e-6 and abs(single["correction_angle_deg"]-180)<1e-5)
    dual=balance_calculation("dual",[{"amplitude":1,"phase_deg":0},{"amplitude":2,"phase_deg":0}],
       [{"amplitude":2,"phase_deg":0},{"amplitude":2,"phase_deg":0}],
       [1,1],[0,0],[{"amplitude":1,"phase_deg":0},{"amplitude":3,"phase_deg":0}])
    check("dual-plane balancing math",len(dual["corrections"])==2 and all(abs(c["correction_angle_deg"]-180)<1e-5 for c in dual["corrections"]))
    print("\nAll software smoke checks passed. This does not validate synthetic amplitudes against measured machine data.")

if __name__=="__main__": main()
