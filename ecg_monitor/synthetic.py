"""Synthetic ECG with exactly known beat times, used as the reference for the tests."""
import numpy as np

# wave: (offset from R [s], width [s], amplitude [mV])
WAVES = {"P": (-0.17, 0.022, 0.12), "Q": (-0.026, 0.009, -0.12), "R": (0.0, 0.011, 1.0),
         "S": (0.028, 0.010, -0.22), "T": (0.26, 0.045, 0.28)}


def beat_times(bpm, duration, first=0.5):
    return np.arange(first, duration - 0.4, 60.0 / bpm)


def ecg_from_beats(times, duration, fs, amplitude=1.0):
    """Sum of Gaussian P, Q, R, S and T waves around every beat time."""
    t = np.arange(round(duration * fs)) / fs
    x = np.zeros_like(t)
    times = np.asarray(times, dtype=float)
    for i, r in enumerate(times):
        rr = np.min(np.abs(np.delete(times, i) - r)) if len(times) > 1 else 1.0
        squeeze = min(1.0, np.sqrt(rr))       # P and T move closer to R at high rates
        for name, (offset, width, amp) in WAVES.items():
            k = squeeze if name in "PT" else 1.0
            x += amp * np.exp(-0.5 * ((t - r - offset * k) / (width * k)) ** 2)
    return amplitude * x


def make_ecg(bpm=70, duration=30.0, fs=360, amplitude=1.0):
    times = beat_times(bpm, duration)
    return ecg_from_beats(times, duration, fs, amplitude), times


def mains(n, fs, freq=50.0, amplitude=0.2):
    return amplitude * np.sin(2 * np.pi * freq * np.arange(n) / fs)


def baseline_wander(n, fs, freq=0.3, amplitude=0.5):
    return amplitude * np.sin(2 * np.pi * freq * np.arange(n) / fs)


def muscle_noise(n, rms=0.1, seed=0):
    return np.random.default_rng(seed).normal(0.0, rms, n)
