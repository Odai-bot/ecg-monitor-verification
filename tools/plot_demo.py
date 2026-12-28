"""Draw docs/demo.png: the monitor on ten seconds of a real ECG and on a synthetic asystole."""
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import wfdb

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "tools")]
from ecg_monitor import analyze  # noqa: E402
from ecg_monitor.synthetic import ecg_from_beats, muscle_noise  # noqa: E402
from evaluate_mitbih import DATA, fetch  # noqa: E402

fetch("208")
rec = wfdb.read_record(DATA / "208", layout="uniform")
fs = rec.metadata.fs
start = 330 * fs
real = rec.signals.values[start - 20 * fs:start + 10 * fs, 0]
synthetic = ecg_from_beats(np.arange(0.5, 7, 0.8), 14, fs) + muscle_noise(14 * fs, 0.02)

fig, axes = plt.subplots(2, 1, figsize=(10, 5.2), layout="constrained")
for ax, x, skip, title in [
        (axes[0], real, 20 * fs, "MIT-BIH record 208: normal and ventricular beats"),
        (axes[1], synthetic, 0, "Synthetic asystole: alarm 4 s after the last beat")]:
    result = analyze(x, fs)
    t = (np.arange(x.size) - skip) / fs
    beats = result.beats[result.beats >= skip]
    ax.plot(t[skip:], x[skip:], color="#444", lw=0.9)
    ax.plot(t[beats], x[beats], "v", color="#7A1F2B", ms=7, label="detected beat")
    for alarm in result.alarms:
        if alarm.kind == "ASYSTOLE":
            ax.axvline(alarm.time_s, color="#d62728", ls="--", label="ASYSTOLE alarm")
    ax.set(title=title, ylabel="mV", xlim=(t[skip], t[-1]))
    ax.legend(loc="upper right", ncols=2, fontsize=8)
    ax.spines[["top", "right"]].set_visible(False)
axes[1].set_xlabel("time [s]")
fig.savefig(ROOT / "docs" / "demo.png", dpi=130)
