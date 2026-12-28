"""QRS detector based on Pan and Tompkins (1985): band-pass, derivative, squaring,
moving-window integration, adaptive thresholds, T-wave rejection and search-back."""
import numpy as np
from scipy.ndimage import uniform_filter1d
from scipy.signal import butter, find_peaks, sosfiltfilt

MIN_FS = 100.0
REFRACTORY_S = 0.20       # two ventricular beats cannot be closer than this
T_WAVE_WINDOW_S = 0.36    # a peak this soon after a beat may be its T wave
SEARCH_BACK_FACTOR = 1.66  # look again if no beat for this many average RR intervals
EDGE_S = 0.05             # a QRS cut off by the start or end of the record is not judged
MIN_QRS_MV = 0.05         # band-passed peaks below this are treated as noise


def validate(signal, fs):
    x = np.asarray(signal, dtype=float)
    if x.ndim != 1:
        raise ValueError("signal must be one-dimensional")
    if not np.isfinite(fs) or fs < MIN_FS:
        raise ValueError(f"sampling rate must be at least {MIN_FS:g} Hz")
    if x.size < 2 * fs:
        raise ValueError("signal must be at least 2 seconds long")
    return x


def bandpass(x, fs, low=5.0, high=15.0):
    """Zero-phase band-pass that keeps QRS energy and rejects drift, T waves and mains."""
    return sosfiltfilt(butter(2, [low, high], btype="band", fs=fs, output="sos"), x)


def detect_qrs(signal, fs):
    """Return the sample index of every R peak. `signal` is in millivolts, without NaNs."""
    x = validate(signal, fs)
    if not np.all(np.isfinite(x)):
        raise ValueError("signal contains NaN or infinite samples")

    filtered = bandpass(x, fs)
    slope = np.gradient(filtered) * fs
    energy = uniform_filter1d(slope**2, max(1, round(0.150 * fs)))
    peaks, _ = find_peaks(energy, distance=max(1, round(REFRACTORY_S * fs)))

    half = round(0.10 * fs)

    def locate(p):
        lo = max(0, p - half)
        return lo + int(np.argmax(np.abs(filtered[lo:p + half + 1])))

    def steepness(p):
        return np.max(np.abs(slope[max(0, p - half):p + half + 1]))

    # The filter has no real data beyond the ends of the record, so noise there looks like a beat.
    edge = round(EDGE_S * fs)
    candidates = [p for p in peaks if abs(filtered[locate(p)]) >= MIN_QRS_MV
                  and edge <= locate(p) < x.size - edge]
    if not candidates:
        return np.array([], dtype=int)

    # Learn the starting levels from the first seconds that contain activity. The beats are the
    # largest peaks there; in a noisy signal most of the candidates are noise.
    learn = [energy[p] for p in candidates if p < candidates[0] + 3 * fs]
    signal_level, noise_level = 0.5 * max(learn), 0.0
    accepted, rejected, rr = [], [], []

    def accept(p, weight):
        nonlocal signal_level
        # One very large beat must not blind the detector to the next ones.
        signal_level += weight * (min(energy[p], 4 * signal_level) - signal_level)
        if accepted:
            rr.append(p - accepted[-1])
            del rr[:-8]
        accepted.append(p)
        rejected.clear()

    for p in candidates:
        threshold = noise_level + 0.25 * (signal_level - noise_level)

        if accepted and rr and p - accepted[-1] > SEARCH_BACK_FACTOR * np.mean(rr):
            missed = [q for q in rejected
                      if q - accepted[-1] > T_WAVE_WINDOW_S * fs and energy[q] > 0.5 * threshold]
            if missed:
                accept(max(missed, key=lambda q: energy[q]), 0.25)
                threshold = noise_level + 0.25 * (signal_level - noise_level)

        is_t_wave = (accepted and p - accepted[-1] < T_WAVE_WINDOW_S * fs
                     and steepness(p) < 0.5 * steepness(accepted[-1]))
        if energy[p] > threshold and not is_t_wave:
            accept(p, 0.125)
        else:
            noise_level += 0.125 * (min(energy[p], signal_level) - noise_level)
            rejected.append(p)

    beats = []
    for r in sorted({locate(p) for p in accepted}):
        if not beats or r - beats[-1] >= REFRACTORY_S * fs:
            beats.append(r)
        elif abs(filtered[r]) > abs(filtered[beats[-1]]):
            beats[-1] = r
    return np.array(beats, dtype=int)
